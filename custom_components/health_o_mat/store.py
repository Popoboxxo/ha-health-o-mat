"""Persistenter Speicher (Store) — Quelle der Wahrheit, versioniert.

Schema-Stufen (STORE_SCHEMA_VERSION in const.py):
- v1: Ursprungsschema (drinks, readings, total_ml_lifetime, person, wellbeing*)
- v2: + `inputs` je Person (persistierte BP-Eingaben, REQ-HOM-104)
- v3: + `archived_counts` je Person (Retention/Archiv-Kennzahlen, REQ-HOM-109)
- v4: + `id`/`created_at`/`voided_*` je Eintrag, + `wellbeing_entries`,
  + `audit_log` je Person (Korrigierbarkeit/Audit, REQ-HOM-115)
- v5: + `lab_readings` je Person (Laborwerte, REQ-HOM-122)
- v6: + `symptom_entries` je Person (Symptome, REQ-HOM-136)

Ab v4 ist das Wohlbefinden eine Ereignisliste (`wellbeing_entries`); die
Legacy-Felder `wellbeing`/`wellbeing_history` bleiben als abgeleitete
Kompatibilitäts-Spiegel erhalten. `audit_log` ist append-only und wird je
Person optional gekappt (Default 1000, `0` = unbegrenzt).

Lesepfade für Anzeige/Auswertung nutzen die **aktive Sicht**
(`active_entry`/`active_entries`): voided Einträge (`voided_at` gesetzt) sind
dort herausgefiltert (inkl. `lab_readings`) und die Wellbeing-Spiegel aus den
aktiven Ereignissen neu aufgebaut. `entry()`/`all_entries()` bleiben bewusst
**roh** (Schreibpfad, Backup, Diagnostics-Rohzahlen).

Die Klasse bedient sowohl den Haupt-Store (`MAIN_STORE_KEY`) als auch den
separaten Archiv-Store (`ARCHIVE_STORE_KEY`); beide teilen sich dieselbe
Migrationskette. Migration on-load: fehlende `schema`-Markierung gilt als v1;
die Migrationskette bringt Alt-Bestände idempotent auf die aktuelle Stufe
(REQ-HOM-102).
Kaputtes JSON sichert Home Assistant selbst (Backup `*.corrupt.*` + Repairs-Eintrag) —
hier bleibt der Fall „valides JSON, falsches Schema": Backup als
`*.invalid-schema-<ts>` + Notification + definierter leerer Start (REQ-HOM-103).
"""

from __future__ import annotations

import copy
import logging
import os
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ARCHIVE_STORE_KEY,
    DEFAULT_AUDIT_LIMIT,
    DOMAIN,
    MAIN_STORE_KEY,
    STORE_SCHEMA_VERSION,
    STORE_VERSION,
    SYMPTOM_NOTE_MAX_LEN,
)
from .logic import lab_report_matches

_LOGGER = logging.getLogger(__name__)

# Legacy-Historie des Wohlbefindens bleibt wie bisher auf 100 Einträge begrenzt.
_WELLBEING_HISTORY_LIMIT = 100


#: Schlüssel, die `clear_inputs()` leert (nur Blutdruck-Eingaben, REQ-HOM-104).
#: `inputs` teilt sich seit REQ-HOM-136 mit dem Symptom-Entwurf
#: (`symptom_picker`/`symptom_intensity`), der hier NICHT gelöscht werden darf.
_BP_INPUT_KEYS: tuple[str, ...] = ("sys", "dia", "pulse", "note")


def _now_iso() -> str:
    """Aktueller Zeitpunkt als ISO-String (HA-Zeitzone)."""
    return dt_util.now().isoformat()


def lab_dedupe_key(ts: Any, marker_key: Any) -> tuple[str, str]:
    """Kanonischer Duplikat-Schlüssel eines Laborwerts: ``(ts, marker_key)``.

    Ein Zeitpunkt zählt als *derselbe*, wenn er denselben Instant beschreibt —
    ``…T09:00:00+01:00`` und ``…T08:00:00Z`` sind also ein Duplikat. Nicht
    parsebare Zeitstempel fallen auf ihren Rohstring zurück (kein
    ``datetime.min``-Kollaps, der unabhängige Alt-Werte verschlucken würde).

    HA-frei und damit auch vom Importer/den Tests nutzbar; der Store ist die
    führende Instanz dieser Regel (#71/#72, kanonische Dedupe-Regel).
    """
    raw = "" if ts is None else str(ts).strip()
    try:
        parsed = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return (raw, str(marker_key or ""))
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC).replace(tzinfo=None)
    return (parsed.isoformat(), str(marker_key or ""))


def _existing_lab_keys(entry: dict) -> set[tuple[str, str]]:
    """Duplikat-Schlüssel **aller** (auch voideter) Laborwerte eines Eintrags."""
    keys: set[tuple[str, str]] = set()
    for item in entry.get("lab_readings") or []:
        if not isinstance(item, dict):
            continue
        keys.add(lab_dedupe_key(item.get("ts"), item.get("marker_key")))
    return keys


def _deterministic_id(entry_id: str, kind: str, index: int, ts: Any) -> str:
    """Stabile UUID für migrierte Einträge (uuid5 aus Entry/Kind/Index/ts).

    Deterministisch, damit ein erneuter Lauf (oder ein zweiter Import derselben
    Daten) dieselben IDs erzeugt und Einträge nicht dupliziert.
    """
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{entry_id}:{kind}:{index}:{ts}"))


def _migrate_entry_timestamps(entry_id: str, entry: dict, kind: str) -> None:
    """v4: `id`/`created_at`/Void-Felder je Eintrag einer Liste ergänzen."""
    items = entry.get(kind)
    if not isinstance(items, list):
        return
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        item.setdefault("id", _deterministic_id(entry_id, kind, index, item.get("ts")))
        item.setdefault("created_at", item.get("ts"))
        item.setdefault("voided_at", None)
        item.setdefault("voided_by", None)
        item.setdefault("void_reason", None)


def _wellbeing_event(entry_id: str, index: int, key: str, ts: Any) -> dict:
    """v4: Wohlbefinden-Ereignis mit deterministischer ID."""
    return {
        "id": _deterministic_id(entry_id, "wellbeing", index, ts),
        "ts": ts,
        "key": key,
        "created_at": ts,
        "voided_at": None,
        "voided_by": None,
        "void_reason": None,
    }


def _migrate_wellbeing(entry_id: str, entry: dict) -> None:
    """v4: `wellbeing` + `wellbeing_history` → `wellbeing_entries` (idempotent).

    Bestehende `wellbeing_entries` werden nie überschrieben oder ergänzt —
    sonst würden wiederholte Läufe Einträge duplizieren. Die Historie wird in
    ihrer Ablage-Reihenfolge übernommen (der abgelöste Status trägt seinen
    eigenen Meldezeitpunkt), der aktuelle Wert ist der letzte Eintrag. Fehlende
    oder direkt aufeinanderfolgende doppelte `(key, ts)`-Paare werden defensiv
    übersprungen.
    """
    if "wellbeing_entries" in entry:
        return  # bereits v4-konform (auch wenn leer) — nicht anfassen

    events: list[dict] = []

    def _append(key: Any, ts: Any) -> None:
        if not key:
            return
        if events and events[-1]["key"] == key and events[-1]["ts"] == ts:
            return  # Duplikat (z. B. aktueller Wert zusätzlich in der Historie)
        events.append(_wellbeing_event(entry_id, len(events), str(key), ts))

    history = entry.get("wellbeing_history")
    if isinstance(history, list):
        for item in history:
            if isinstance(item, dict):
                _append(item.get("status"), item.get("ts"))

    current = entry.get("wellbeing")
    if isinstance(current, dict):
        _append(current.get("status"), current.get("ts"))

    entry["wellbeing_entries"] = events


def _migrate_v1_to_v2(data: dict) -> dict:
    """v1 → v2: `inputs`-Dict je Person ergänzen (idempotent)."""
    for entry in data.get("entries", {}).values():
        entry.setdefault("inputs", {})
    return data


def _migrate_v2_to_v3(data: dict) -> dict:
    """v2 → v3: `archived_counts` je Person ergänzen (Retention, idempotent)."""
    for entry in data.get("entries", {}).values():
        entry.setdefault("archived_counts", {"drinks": 0, "readings": 0})
    return data


def _migrate_v3_to_v4(data: dict) -> dict:
    """v3 → v4: IDs/Void-Felder, Wellbeing-Ereignisse, Audit-Log (idempotent)."""
    for entry_id, entry in data.get("entries", {}).items():
        if not isinstance(entry, dict):
            continue
        _migrate_entry_timestamps(entry_id, entry, "drinks")
        _migrate_entry_timestamps(entry_id, entry, "readings")
        _migrate_wellbeing(entry_id, entry)
        entry.setdefault("audit_log", [])
    return data


def _migrate_v4_to_v5(data: dict) -> dict:
    """v4 → v5: `lab_readings`-Liste je Person ergänzen (idempotent)."""
    for entry in data.get("entries", {}).values():
        if isinstance(entry, dict):
            entry.setdefault("lab_readings", [])
    return data


def _migrate_v5_to_v6(data: dict) -> dict:
    """v5 → v6: `symptom_entries`-Liste je Person ergänzen (idempotent).

    Bewusst nur `setdefault`: bestehende Einträge werden weder umgebaut noch
    angereichert. Ein zweiter Lauf ändert nichts (REQ-HOM-136).
    """
    for entry in data.get("entries", {}).values():
        if isinstance(entry, dict):
            entry.setdefault("symptom_entries", [])
    return data


_MIGRATIONS: dict[int, Callable[[dict], dict]] = {
    1: _migrate_v1_to_v2,
    2: _migrate_v2_to_v3,
    3: _migrate_v3_to_v4,
    4: _migrate_v4_to_v5,
    5: _migrate_v5_to_v6,
}


def migrate_store_data(data: dict) -> dict:
    """Bringt Store-Daten idempotent auf ``STORE_SCHEMA_VERSION`` (HA-frei).

    Gemeinsamer Pfad für ``async_load`` und den Restore: ein Backup kann eine
    ältere Schema-Stufe tragen (v1/v2/v3) und wird hier über dieselbe
    Migrationskette normalisiert wie ein persistierter Altbestand. Wiederholte
    Aufrufe ändern nichts (idempotent).
    """
    if not isinstance(data, dict):
        raise ValueError("Store-Daten müssen ein Objekt sein")
    try:
        schema = max(1, int(data.get("schema", 1)))
    except (TypeError, ValueError):
        schema = 1
    for step in range(schema, STORE_SCHEMA_VERSION):
        migration = _MIGRATIONS.get(step)
        if migration:
            data = migration(data)
    data["schema"] = STORE_SCHEMA_VERSION
    return data


class HealthOMatStore:
    """Append-only Historie je Person, persistiert via HA-Store.

    `storage_key` unterscheidet den Haupt-Store vom Archiv-Store; die
    Methoden sind für beide identisch, die Semantik der Aufrufer nicht.
    """

    def __init__(self, hass: HomeAssistant, storage_key: str = MAIN_STORE_KEY) -> None:
        self._hass = hass
        self._storage_key = storage_key
        self._store = Store(
            hass,
            STORE_VERSION,
            storage_key,
            minor_version=STORE_SCHEMA_VERSION,
        )
        self._data: dict = {}

    async def async_load(self) -> None:
        """Laden, migrieren und bei Defekt reparieren (leerer Start)."""
        data = await self._load_with_recovery()
        # bewusst frisches Dict je Instanz (keine geteilte Modul-Referenz!)
        # Auch der leere Start trägt die aktuelle Schema-Markierung, damit
        # Backups/Diagnostics die Stufe korrekt ausweisen.
        self._data = (
            self._migrate(data) if data else {"schema": STORE_SCHEMA_VERSION, "entries": {}}
        )

    def _migrate(self, data: dict) -> dict:
        """Bringt geladene Daten idempotent auf STORE_SCHEMA_VERSION."""
        return migrate_store_data(data)

    async def _load_with_recovery(self) -> dict | None:
        """Load mit Recovery (REQ-HOM-103).

        Kaputtes JSON handhabt Home Assistant selbst (Backup `*.corrupt.<ts>` +
        Repairs-Eintrag im UI) — _store.async_load() liefert dann None.
        Hier bleibt nur der Fall „valides JSON, aber kein Health-O-Mat-Schema":
        Datei sichern, Notification erzeugen, leer starten.
        """
        data = await self._store.async_load()
        if data is None:
            return None  # Erstanlage — oder HA-Corrupt-Recovery (Backup: *.corrupt.*)
        if not isinstance(data, dict) or "entries" not in data:
            await self._handle_invalid_schema()
            return None
        return data

    async def _handle_invalid_schema(self) -> None:
        """Store-Datei mit falschem Schema sichern + Notification (Executor-Job)."""
        _LOGGER.error(
            "Health-O-Mat-Store '%s' ohne 'entries'-Schema — Backup + leerer Start",
            self._storage_key,
        )
        src = self._hass.config.path(".storage", self._storage_key)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dst = f"{src}.invalid-schema-{stamp}"

        def _backup() -> bool:
            if os.path.exists(src):
                os.replace(src, dst)
                return True
            return False

        backed_up = await self._hass.async_add_executor_job(_backup)
        message = (
            f"Der Health-O-Mat-Speicher '{self._storage_key}' hat ein "
            "unerwartetes Format.\n"
            + (
                f"Die Originaldatei wurde gesichert nach:\n{dst}\n"
                if backed_up
                else "Keine Speicherdatei gefunden.\n"
            )
            + "Die Integration startet mit leerem Bestand. "
            + "Bitte das Backup im GitHub-Issue anfügen, wenn Daten vermisst werden."
        )
        await self._hass.services.async_call(
            "persistent_notification",
            "create",
            {"title": "HA Health-O-Mat — Speicherformat unbekannt", "message": message},
            blocking=False,
        )

    def entry(self, entry_id: str) -> dict:
        return self._data["entries"].setdefault(
            entry_id,
            {
                "person": "",
                "drinks": [],
                "readings": [],
                "total_ml_lifetime": 0,
                "inputs": {},
                "archived_counts": {"drinks": 0, "readings": 0},
                "wellbeing_entries": [],
                "audit_log": [],
                "lab_readings": [],
                "symptom_entries": [],
            },
        )

    def all_entries(self) -> dict:
        return self._data["entries"]

    # ------------------------------------------------------------------
    # Aktive Sicht (Anzeige/Auswertung, ohne voided Einträge)
    # ------------------------------------------------------------------
    def active_entry(self, entry_id: str) -> dict:
        """Aktive Sicht eines Eintrags als Kopie (ohne voided Einträge).

        Reiner Lesezugriff: `None`/unbekannte Personen liefern ein leeres Dict,
        der Rohdatensatz wird weder verändert noch angelegt. Die Listen
        (`drinks`/`readings`/`wellbeing_entries`/`lab_readings`/`symptom_entries`)
        enthalten nur aktive Einträge;
        die Legacy-Spiegel `wellbeing`/`wellbeing_history` werden daraus neu
        aufgebaut (aktueller Wert = letzter aktiver, Historie = übrige aktive).
        Alle übrigen Felder (`person`, `total_ml_lifetime`, `inputs`,
        `archived_counts`, `audit_log`, …) werden unverändert übernommen.
        """
        raw = self._data.get("entries", {}).get(entry_id)
        if not isinstance(raw, dict):
            return {}
        return _active_view(raw)

    def active_entries(self) -> dict[str, dict]:
        """Aktive Sicht aller Personen (`{entry_id: aktive Kopie}`)."""
        return {
            entry_id: _active_view(raw)
            for entry_id, raw in self._data.get("entries", {}).items()
            if isinstance(raw, dict)
        }

    # ------------------------------------------------------------------
    # Audit-Log (append-only, optional gekappt)
    # ------------------------------------------------------------------
    def _append_audit(
        self,
        entry_id: str,
        action: str,
        kind: str,
        target_id: str | None = None,
        actor: str | None = None,
        details: dict[str, Any] | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> None:
        """Ein Audit-Ereignis anhängen und den Cap anwenden.

        `details` trägt nur Metadaten (z. B. `{"src": "button"}`), nie
        Gesundheitswerte — die stehen im Eintrag selbst.
        """
        append_audit_event_to_entry(
            self.entry(entry_id),
            action,
            kind,
            target_id=target_id,
            actor=actor,
            details=details,
            audit_limit=audit_limit,
        )

    def append_audit_event(
        self,
        entry_id: str,
        action: str,
        kind: str,
        target_id: str | None = None,
        actor: str | None = None,
        details: dict[str, Any] | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> dict:
        """Öffentliches Audit-Ereignis anhängen — OHNE Save.

        Für den Restore: der Plan wird in-memory aufgebaut und in genau einem
        ``async_set_entries``-Save persistiert. Reguläre Schreibpfade nutzen
        weiterhin ``_append_audit`` + eigenen Save.
        """
        return append_audit_event_to_entry(
            self.entry(entry_id),
            action,
            kind,
            target_id=target_id,
            actor=actor,
            details=details,
            audit_limit=audit_limit,
        )

    @staticmethod
    def _prune_audit(audit: list[dict], audit_limit: int) -> None:
        """Älteste Ereignisse entfernen, damit höchstens `audit_limit` bleiben.

        `0` (oder negativ) = unbegrenzt. Bei genau einem erlaubten Ereignis
        bleibt defensiv nur das neueste erhalten (ein Summary-Ereignis würde
        das Limit selbst sprengen); ab zwei Ereignissen bleibt ein
        `audit_pruned`-Summary am Ende stehen.
        """
        prune_audit_log(audit, audit_limit)

    # ------------------------------------------------------------------
    # Getränke
    # ------------------------------------------------------------------
    async def add_drink(
        self,
        entry_id: str,
        ts_iso: str,
        ml: int,
        drink_type: str,
        src: str,
        created_ts_iso: str | None = None,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> None:
        e = self.entry(entry_id)
        drink = {
            "id": str(uuid.uuid4()),
            "ts": ts_iso,
            "ml": int(ml),
            "type": drink_type,
            "src": src,
            "created_at": created_ts_iso or _now_iso(),
            "voided_at": None,
            "voided_by": None,
            "void_reason": None,
        }
        e["drinks"].append(drink)
        e["total_ml_lifetime"] = int(e.get("total_ml_lifetime", 0)) + int(ml)
        self._append_audit(
            entry_id,
            "drink_added",
            "drinks",
            drink["id"],
            actor,
            {"src": drink["src"]},
            audit_limit,
        )
        await self._async_save()

    async def remove_last_drink(
        self,
        entry_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Undo: letzten **aktiven** Drink voiden (kein Hard-Delete).

        Bewusst KEIN `pop()`: ein bereits gelöschter Eintrag am Listenende
        bliebe sonst hart entfernbar und würde `total_ml_lifetime` doppelt
        kürzen. Der voided Eintrag bleibt in der Rohliste (Audit/Backup).
        """
        drink = self.last_active_drink(entry_id)
        if drink is None:
            return False
        return await self.void_drink(
            entry_id, drink.get("id"), actor=actor, audit_limit=audit_limit
        )

    def last_active_drink(self, entry_id: str) -> dict | None:
        """Letzter nicht-gelöschter Drink (None = kein aktiver Eintrag)."""
        return _last_active(self.entry(entry_id).get("drinks"))

    def active_drinks(self, entry_id: str) -> list[dict]:
        """Nur nicht-gelöschte Getränke (Reihenfolge bleibt Erfassungsreihenfolge)."""
        return [
            item
            for item in self.entry(entry_id).get("drinks", [])
            if isinstance(item, dict) and not item.get("voided_at")
        ]

    async def void_drink(
        self,
        entry_id: str,
        drink_id: str,
        actor: str | None = None,
        reason: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Getränk als gelöscht markieren (kein Hard-Delete) und Lifetime kürzen."""
        e = self.entry(entry_id)
        drink = _find_by_id(e.get("drinks"), drink_id)
        if drink is None or drink.get("voided_at"):
            return False
        drink["voided_at"] = _now_iso()
        drink["voided_by"] = actor
        drink["void_reason"] = reason
        e["total_ml_lifetime"] = max(
            0, int(e.get("total_ml_lifetime", 0)) - int(drink.get("ml", 0))
        )
        self._append_audit(
            entry_id,
            "entry_voided",
            "drinks",
            drink_id,
            actor,
            {"reason": reason} if reason else {},
            audit_limit,
        )
        await self._async_save()
        return True

    async def restore_drink(
        self,
        entry_id: str,
        drink_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Gelöschtes Getränk wiederherstellen und Lifetime wieder addieren."""
        e = self.entry(entry_id)
        drink = _find_by_id(e.get("drinks"), drink_id)
        if drink is None or not drink.get("voided_at"):
            return False
        drink["voided_at"] = None
        drink["voided_by"] = None
        drink["void_reason"] = None
        e["total_ml_lifetime"] = int(e.get("total_ml_lifetime", 0)) + int(drink.get("ml", 0))
        self._append_audit(entry_id, "entry_restored", "drinks", drink_id, actor, {}, audit_limit)
        await self._async_save()
        return True

    async def remove_last_reading(
        self,
        entry_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Undo: letzte **aktive** Blutdruckmessung voiden (N-7).

        Berührt `total_ml_lifetime` bewusst NICHT — Messwerte tragen keine
        Trinkmenge. Leerer Bestand/keine aktive Messung → False (Aufrufer
        entscheidet über den Fehlertext).
        """
        reading = self.last_active_reading(entry_id)
        if reading is None:
            return False
        return await self.void_reading(
            entry_id, reading.get("id"), actor=actor, audit_limit=audit_limit
        )

    def last_active_reading(self, entry_id: str) -> dict | None:
        """Letzte nicht-gelöschte Messung (None = keine aktive Messung)."""
        return _last_active(self.entry(entry_id).get("readings"))

    # ------------------------------------------------------------------
    # Blutdruck-Messungen
    # ------------------------------------------------------------------
    async def add_reading(
        self,
        entry_id: str,
        ts_iso: str,
        sys_: int,
        dia: int,
        pulse: int | None,
        note: str = "",
        src: str = "button",
        created_ts_iso: str | None = None,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
        *,
        consume_pending: bool = True,
    ) -> None:
        """Blutdruckmessung speichern.

        ``consume_pending`` steuert, ob die angefangene Notiz
        (``inputs["note"]``) verbraucht wird. Der Default ``True`` gilt für
        jeden interaktiven Aufrufer (Service, WS-API, Button), bei dem die
        Messung den Entwurf bewusst übernimmt. Der CSV-Import setzt ``False``:
        er schreibt die Notiz aus der Datei und darf einen unabhängigen,
        noch nicht abgesendeten Entwurf des Nutzers nicht stillschweigend
        verwerfen.
        """
        reading: dict = {
            "id": str(uuid.uuid4()),
            "ts": ts_iso,
            "sys": int(sys_),
            "dia": int(dia),
            "pulse": int(pulse) if pulse is not None else None,
            "note": note,
            "src": src,
            "created_at": created_ts_iso or _now_iso(),
            "voided_at": None,
            "voided_by": None,
            "void_reason": None,
        }
        self.entry(entry_id)["readings"].append(reading)
        # Zentraler Choke-Point: eine interaktiv gespeicherte Messung
        # konsumiert die angefangene Notiz. Service, WS und Button rufen alle
        # hier auf — kein dupliziertes Leeren in den einzelnen Handlern. Der
        # Import schaltet das über ``consume_pending=False`` ab, weil sein
        # Notizwert aus der Datei kommt, nicht aus dem Nutzer-Entwurf.
        if consume_pending:
            self.inputs(entry_id).pop("note", None)
        self._append_audit(
            entry_id,
            "reading_added",
            "readings",
            reading["id"],
            actor,
            {"src": src},
            audit_limit,
        )
        await self._async_save()

    def active_readings(self, entry_id: str) -> list[dict]:
        """Nur nicht-gelöschte Messungen."""
        return [
            item
            for item in self.entry(entry_id).get("readings", [])
            if isinstance(item, dict) and not item.get("voided_at")
        ]

    async def void_reading(
        self,
        entry_id: str,
        reading_id: str,
        actor: str | None = None,
        reason: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Messung als gelöscht markieren (kein Hard-Delete)."""
        e = self.entry(entry_id)
        reading = _find_by_id(e.get("readings"), reading_id)
        if reading is None or reading.get("voided_at"):
            return False
        reading["voided_at"] = _now_iso()
        reading["voided_by"] = actor
        reading["void_reason"] = reason
        self._append_audit(
            entry_id,
            "entry_voided",
            "readings",
            reading_id,
            actor,
            {"reason": reason} if reason else {},
            audit_limit,
        )
        await self._async_save()
        return True

    async def restore_reading(
        self,
        entry_id: str,
        reading_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Gelöschte Messung wiederherstellen."""
        e = self.entry(entry_id)
        reading = _find_by_id(e.get("readings"), reading_id)
        if reading is None or not reading.get("voided_at"):
            return False
        reading["voided_at"] = None
        reading["voided_by"] = None
        reading["void_reason"] = None
        self._append_audit(
            entry_id, "entry_restored", "readings", reading_id, actor, {}, audit_limit
        )
        await self._async_save()
        return True

    # ------------------------------------------------------------------
    # Laborwerte (REQ-HOM-122)
    # ------------------------------------------------------------------
    async def add_lab_reading(
        self,
        entry_id: str,
        ts_iso: str,
        marker_key: str,
        value: float,
        unit: str,
        reported_value: float,
        reported_unit: str,
        report_ref: str | None = None,
        created_ts_iso: str | None = None,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> None:
        """Laborwert erfassen; `reported_*` ist der Wert wie im Befund gedruckt.

        Kanonische Dedupe-Regel (#71/#72): ein bereits vorhandener Eintrag mit
        demselben ``(ts, marker_key)`` — auch voided — ist ein Duplikat. Der
        Aufruf endet dann mit ``ValueError("duplicate_marker")``, ohne etwas zu
        schreiben (kein Teilzustand); der Wert wird bewusst NICHT verglichen.
        """
        entry = self.entry(entry_id)
        key = lab_dedupe_key(ts_iso, marker_key)
        if key in _existing_lab_keys(entry):
            raise ValueError("duplicate_marker")
        reading: dict = {
            "id": str(uuid.uuid4()),
            "ts": ts_iso,
            "marker_key": marker_key,
            "value": float(value),
            "unit": unit,
            "reported_value": float(reported_value),
            "reported_unit": reported_unit,
            "report_ref": report_ref,
            "created_at": created_ts_iso or _now_iso(),
            "voided_at": None,
            "voided_by": None,
            "void_reason": None,
        }
        entry.setdefault("lab_readings", []).append(reading)
        self._append_audit(
            entry_id,
            "lab_value_added",
            "lab_readings",
            reading["id"],
            actor,
            {"marker_key": marker_key},
            audit_limit,
        )
        await self._async_save()

    async def add_lab_readings(
        self,
        entry_id: str,
        ts_iso: str,
        rows: list[dict],
        report_ref: str | None = None,
        created_ts_iso: str | None = None,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> list[str]:
        """Mehrere Laborwerte eines Berichts als EIN Vorgang schreiben (§2.8).

        ``rows`` sind bereits validierte, kanonisch konvertierte Zeilen
        (``{marker_key, value, unit, reported_value, reported_unit}``). Genau ein
        Save, genau ein Audit-Eintrag; schlägt der Save fehl, wird der
        In-Memory-Zustand (deepcopy-Snapshot) exakt zurückgesetzt und der Fehler
        weitergereicht.

        Kanonische Dedupe-Regel (#71/#72): existiert ein Wert mit demselben
        ``(ts, marker_key)`` bereits (auch voided) oder doppelt sich eine Zeile
        innerhalb des Berichts, wird **nichts** geschrieben und
        ``ValueError("duplicate_marker")`` gemeldet — der Bericht bleibt
        alles-oder-nichts.
        """
        created = created_ts_iso or _now_iso()
        entry = self.entry(entry_id)
        existing = _existing_lab_keys(entry)
        requested = [lab_dedupe_key(ts_iso, row["marker_key"]) for row in rows]
        if len(set(requested)) != len(requested) or any(key in existing for key in requested):
            raise ValueError("duplicate_marker")
        readings_before = copy.deepcopy(entry.get("lab_readings") or [])
        audit_before = copy.deepcopy(entry.get("audit_log") or [])
        reading_ids: list[str] = []
        marker_keys: list[str] = []
        try:
            for row in rows:
                reading = {
                    "id": str(uuid.uuid4()),
                    "ts": ts_iso,
                    "marker_key": row["marker_key"],
                    "value": float(row["value"]),
                    "unit": row["unit"],
                    "reported_value": float(row["reported_value"]),
                    "reported_unit": row["reported_unit"],
                    "report_ref": report_ref,
                    "created_at": created,
                    "voided_at": None,
                    "voided_by": None,
                    "void_reason": None,
                }
                entry.setdefault("lab_readings", []).append(reading)
                reading_ids.append(reading["id"])
                marker_keys.append(reading["marker_key"])
            self._append_audit(
                entry_id,
                "lab_values_added",
                "lab_readings",
                None,
                actor,
                {
                    "count": len(reading_ids),
                    "marker_keys": marker_keys[:20],
                    "reading_ids": reading_ids[:20],
                    "created_at": created,
                },
                audit_limit,
            )
            await self._async_save()
        except Exception:
            entry["lab_readings"] = readings_before
            entry["audit_log"] = audit_before
            raise
        return reading_ids

    async def add_lab_readings_bulk(
        self,
        entry_id: str,
        groups: list[dict],
        *,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> list[str]:
        """Mehrere Berichte (Gruppen) in EINEM Speichervorgang schreiben.

        Vertrag (#71/#72, O-3): ``groups`` ist eine Liste von
        ``{"ts_iso": str, "report_ref": str | None, "rows": list[dict]}``;
        ``rows`` haben dieselbe Form wie bei :meth:`add_lab_readings`. Für den
        gesamten Aufruf gibt es **genau einen** ``_async_save()`` (sobald
        mindestens eine Zeile geschrieben wurde) und **ein** Audit-Ereignis
        ``lab_values_added`` je Gruppe (= je Bericht).

        Duplikate ``(ts, marker_key)`` (Bestand inkl. voided oder doppelt in
        diesem Aufruf) werden übersprungen — der wiederholbare Import holt
        fehlende Zeilen nach, ohne je zu scheitern (O-3). Schlägt der Save
        fehl, werden ``lab_readings`` **und** ``audit_log`` über den
        deepcopy-Snapshot vollständig zurückgesetzt (kein Teilzustand über
        mehrere Gruppen).

        Returns:
            IDs aller tatsächlich geschriebenen Einträge in Gruppen-/
            Zeilenreihenfolge.
        """
        entry = self.entry(entry_id)
        created = _now_iso()
        readings_before = copy.deepcopy(entry.get("lab_readings") or [])
        audit_before = copy.deepcopy(entry.get("audit_log") or [])
        seen = _existing_lab_keys(entry)
        reading_ids: list[str] = []
        try:
            for group in groups:
                ts_iso = group["ts_iso"]
                report_ref = group.get("report_ref")
                group_ids: list[str] = []
                group_markers: list[str] = []
                for row in group.get("rows") or []:
                    key = lab_dedupe_key(ts_iso, row["marker_key"])
                    if key in seen:
                        continue
                    seen.add(key)
                    reading = {
                        "id": str(uuid.uuid4()),
                        "ts": ts_iso,
                        "marker_key": row["marker_key"],
                        "value": float(row["value"]),
                        "unit": row["unit"],
                        "reported_value": float(row["reported_value"]),
                        "reported_unit": row["reported_unit"],
                        "report_ref": report_ref,
                        "created_at": created,
                        "voided_at": None,
                        "voided_by": None,
                        "void_reason": None,
                    }
                    entry.setdefault("lab_readings", []).append(reading)
                    reading_ids.append(reading["id"])
                    group_ids.append(reading["id"])
                    group_markers.append(reading["marker_key"])
                if not group_ids:
                    continue  # reine Duplikat-Gruppe: kein leeres Audit
                self._append_audit(
                    entry_id,
                    "lab_values_added",
                    "lab_readings",
                    None,
                    actor,
                    {
                        "count": len(group_ids),
                        "marker_keys": group_markers[:20],
                        "reading_ids": group_ids[:20],
                        "created_at": created,
                    },
                    audit_limit,
                )
            if reading_ids:
                await self._async_save()
        except Exception:
            entry["lab_readings"] = readings_before
            entry["audit_log"] = audit_before
            raise
        return reading_ids

    def active_lab_readings(self, entry_id: str, marker_key: str | None = None) -> list[dict]:
        """Nur nicht-gelöschte Laborwerte, optional auf einen Marker gefiltert."""
        items = self.entry(entry_id).get("lab_readings", [])
        if not isinstance(items, list):
            return []
        return [
            item
            for item in items
            if isinstance(item, dict)
            and not item.get("voided_at")
            and (marker_key is None or item.get("marker_key") == marker_key)
        ]

    def last_active_lab_reading(self, entry_id: str, marker_key: str) -> dict | None:
        """Aktueller aktiver Wert EINES Markers — der mit dem größten `ts`.

        Bewusst NICHT "der zuletzt eingetragene": nachgetragene alte Befunde
        (rückdatierter `ts`) dürfen den aktuellen Wert nicht überschreiben.
        Bei identischem `ts`/`created_at` gewinnt der zuletzt eingetragene
        (Tiebreaker = Listen-Index, vgl. stabiler Sort).

        N-6: ``max`` statt ``sorted(...)[-1]`` — O(n) statt O(n log n); die
        Methode läuft pro Refresh ~30-mal (ein Aufruf je Marker in
        ``ws_api._labs_block``).
        """
        items = self.entry(entry_id).get("lab_readings", [])
        if not isinstance(items, list):
            return None
        candidates = [
            item
            for item in items
            if isinstance(item, dict)
            and item.get("marker_key") == marker_key
            and not item.get("voided_at")
        ]
        if not candidates:
            return None
        # Der Index als letzter Schlüsselteil macht die Ordnung total und
        # bewahrt die Semantik der Sortier-Variante: bei Gleichstand gewinnt
        # der zuletzt eingetragene Eintrag.
        return max(
            enumerate(candidates),
            key=lambda pair: (lab_reading_chrono_key(pair[1]), pair[0]),
        )[1]

    async def void_lab_reading(
        self,
        entry_id: str,
        reading_id: str,
        actor: str | None = None,
        reason: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Laborwert als gelöscht markieren (kein Hard-Delete)."""
        e = self.entry(entry_id)
        reading = _find_by_id(e.get("lab_readings"), reading_id)
        if reading is None or reading.get("voided_at"):
            return False
        reading["voided_at"] = _now_iso()
        reading["voided_by"] = actor
        reading["void_reason"] = reason
        self._append_audit(
            entry_id,
            "entry_voided",
            "lab_readings",
            reading_id,
            actor,
            {"reason": reason} if reason else {},
            audit_limit,
        )
        await self._async_save()
        return True

    async def void_lab_report(
        self,
        entry_id: str,
        ts_iso: str,
        report_ref: str | None = None,
        actor: str | None = None,
        reason: str = "report_discarded",
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> list[str]:
        """Alle aktiven Werte eines Berichts voiden (REQ-HOM-128).

        Treffer = gleicher Instant wie ``ts_iso`` und — falls ``report_ref``
        gesetzt ist — exakt derselbe Tag. Ein Save, ein Audit, Rollback bei
        Save-Fehler. Leere Rückgabe = kein aktiver Treffer (kein Write).
        """
        entry = self.entry(entry_id)
        try:
            target = datetime.fromisoformat(ts_iso)
        except (TypeError, ValueError):
            return []
        readings_before = copy.deepcopy(entry.get("lab_readings") or [])
        audit_before = copy.deepcopy(entry.get("audit_log") or [])
        voided_at = _now_iso()
        voided_ids: list[str] = []
        try:
            for reading in entry.get("lab_readings") or []:
                if not isinstance(reading, dict) or reading.get("voided_at"):
                    continue
                if not lab_report_matches(reading, target, report_ref):
                    continue
                reading["voided_at"] = voided_at
                reading["voided_by"] = actor
                reading["void_reason"] = reason
                voided_ids.append(reading["id"])
            if not voided_ids:
                return []
            self._append_audit(
                entry_id,
                "lab_report_voided",
                "lab_readings",
                None,
                actor,
                {
                    "count": len(voided_ids),
                    "reading_ids": voided_ids[:20],
                    "created_at": voided_at,
                },
                audit_limit,
            )
            await self._async_save()
        except Exception:
            entry["lab_readings"] = readings_before
            entry["audit_log"] = audit_before
            raise
        return voided_ids

    async def void_lab_readings_before(
        self,
        entry_id: str,
        cutoff_iso: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
        months: int = 0,
    ) -> list[str]:
        """Labor-Retention: aktive Werte mit ``ts < cutoff`` voiden (REQ-HOM-129).

        Kein Archiv, keine Listenkürzung, keine Änderung an Getränken/BD.
        Idempotent: bereits voidete Einträge werden nie erneut gezählt oder
        geauditet. ``months`` landet nur im Audit-Details-Objekt.
        """
        entry = self.entry(entry_id)
        cutoff = _chrono_sort_key(cutoff_iso)
        readings_before = copy.deepcopy(entry.get("lab_readings") or [])
        audit_before = copy.deepcopy(entry.get("audit_log") or [])
        voided_at = _now_iso()
        voided_ids: list[str] = []
        try:
            for reading in entry.get("lab_readings") or []:
                if not isinstance(reading, dict) or reading.get("voided_at"):
                    continue
                if _chrono_sort_key(reading.get("ts")) >= cutoff:
                    continue
                reading["voided_at"] = voided_at
                reading["voided_by"] = actor
                reading["void_reason"] = "retention"
                voided_ids.append(reading["id"])
            if not voided_ids:
                return []
            self._append_audit(
                entry_id,
                "lab_values_retention",
                "lab_readings",
                None,
                actor,
                {
                    "count": len(voided_ids),
                    "months": int(months),
                    "cutoff": cutoff_iso,
                    "reading_ids": voided_ids[:20],
                    "created_at": voided_at,
                },
                audit_limit,
            )
            await self._async_save()
        except Exception:
            entry["lab_readings"] = readings_before
            entry["audit_log"] = audit_before
            raise
        return voided_ids

    async def restore_lab_reading(
        self,
        entry_id: str,
        reading_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Gelöschten Laborwert wiederherstellen."""
        e = self.entry(entry_id)
        reading = _find_by_id(e.get("lab_readings"), reading_id)
        if reading is None or not reading.get("voided_at"):
            return False
        reading["voided_at"] = None
        reading["voided_by"] = None
        reading["void_reason"] = None
        self._append_audit(
            entry_id, "entry_restored", "lab_readings", reading_id, actor, {}, audit_limit
        )
        await self._async_save()
        return True

    async def remove_last_lab_reading(
        self,
        entry_id: str,
        marker_key: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Undo: letzten AKTIVEN Wert EINES Markers voiden (kein Pop, §5.2)."""
        reading = self.last_active_lab_reading(entry_id, marker_key)
        if reading is None:
            return False
        return await self.void_lab_reading(
            entry_id, reading.get("id"), actor=actor, audit_limit=audit_limit
        )

    async def set_person(self, entry_id: str, person: str) -> None:
        self.entry(entry_id)["person"] = person
        await self._async_save()

    async def set_lifetime_start(self, entry_id: str, ml: int) -> None:
        self.entry(entry_id)["total_ml_lifetime"] = int(ml)
        await self._async_save()

    def inputs(self, entry_id: str) -> dict:
        """Persistierte BP-Eingaben (Systolic/Diastolic/Pulse) je Person."""
        return self.entry(entry_id).setdefault("inputs", {})

    async def set_inputs(self, entry_id: str, key: str, value: int | None) -> None:
        """EINEN Eingabewert setzen (None = leeren) und persistieren."""
        self.inputs(entry_id)[key] = value
        await self._async_save()

    async def clear_inputs(self, entry_id: str) -> None:
        """BP-Eingaben leeren (nach save_measurement).

        Bewusst NUR die Blutdruck-Schlüssel: `inputs` ist seit REQ-HOM-136 auch
        der Speicher für den Symptom-Picker/Intensitäts-Entwurf. Ein blankes
        ``inputs = {}`` (der frühere Stand) würde diese Entwürfe bei jeder
        Blutdruck-Speicherung mitlöschen.
        """
        inputs = self.entry(entry_id).setdefault("inputs", {})
        for key in _BP_INPUT_KEYS:
            inputs.pop(key, None)
        await self._async_save()

    def pending_note(self, entry_id: str) -> str:
        """Angefangene Mess-Notiz aus dem persistierten Eingabe-Dict.

        Wiederverwendung von ``inputs`` (Store-Schema v2, REQ-HOM-104) statt
        eines neuen Feldes — dadurch kein Schema-Bump und kein Migrator.
        Fehlender/``None``-Wert liest sich als leerer String.
        """
        return self.inputs(entry_id).get("note") or ""

    async def set_pending_note(self, entry_id: str, value: str | None) -> None:
        """Angefangene Mess-Notiz setzen (leer/``None`` entfernt den Schlüssel).

        Der Schlüssel wird bei leerem Wert entfernt, damit ``inputs`` nur
        tatsächlich gesetzte Felder enthält (konsistent zu ``set_inputs``).
        """
        text = (value or "").strip()
        if text:
            self.inputs(entry_id)["note"] = text
        else:
            self.inputs(entry_id).pop("note", None)
        await self._async_save()

    # ------------------------------------------------------------------
    # Wohlbefinden (Ereignisliste + Legacy-Spiegel)
    # ------------------------------------------------------------------
    async def set_wellbeing(
        self,
        entry_id: str,
        status: str,
        ts_iso: str,
        created_ts_iso: str | None = None,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> None:
        """Wohlbefinden-Meldung setzen + Historie führen.

        Die Legacy-Spiegel werden nach dem Append aus der Ereignisliste neu
        gebaut (REQ-HOM-120): rückdatierte Meldungen werden dadurch nach
        ihrem Zeitstempel einsortiert, statt die Erfassungsreihenfolge zu
        übernehmen.
        """
        e = self.entry(entry_id)
        event = {
            "id": str(uuid.uuid4()),
            "ts": ts_iso,
            "key": status,
            "created_at": created_ts_iso or _now_iso(),
            "voided_at": None,
            "voided_by": None,
            "void_reason": None,
        }
        e.setdefault("wellbeing_entries", []).append(event)
        _sync_wellbeing_mirrors(e)
        self._append_audit(
            entry_id,
            "wellbeing_added",
            "wellbeing",
            event["id"],
            actor,
            {},
            audit_limit,
        )
        await self._async_save()

    def active_wellbeing_entries(self, entry_id: str) -> list[dict]:
        """Nur nicht-gelöschte Wohlbefinden-Meldungen, chronologisch (nach `ts`).

        Sortiert wie die Legacy-Spiegel: `ts` aufsteigend, Tiebreaker
        `created_at`, Gleichstand behält die Einfüge-Reihenfolge (stabiler
        Sort). Damit ist der letzte Eintrag der zeitlich neueste — nicht der
        zuletzt erfasste (REQ-HOM-120).
        """
        active = [
            item
            for item in self.entry(entry_id).get("wellbeing_entries", [])
            if isinstance(item, dict) and not item.get("voided_at")
        ]
        return sorted(active, key=_event_chrono_key)

    def current_wellbeing(self, entry_id: str) -> dict | None:
        """Aktueller Wohlbefindenswert = letzter nicht-gelöschter Eintrag."""
        active = self.active_wellbeing_entries(entry_id)
        return active[-1] if active else None

    async def void_wellbeing(
        self,
        entry_id: str,
        wellbeing_id: str,
        actor: str | None = None,
        reason: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Wohlbefinden-Meldung als gelöscht markieren + Legacy-Spiegel neu bauen."""
        e = self.entry(entry_id)
        item = _find_by_id(e.get("wellbeing_entries"), wellbeing_id)
        if item is None or item.get("voided_at"):
            return False
        item["voided_at"] = _now_iso()
        item["voided_by"] = actor
        item["void_reason"] = reason
        _sync_wellbeing_mirrors(e)
        self._append_audit(
            entry_id,
            "entry_voided",
            "wellbeing",
            wellbeing_id,
            actor,
            {"reason": reason} if reason else {},
            audit_limit,
        )
        await self._async_save()
        return True

    async def restore_wellbeing(
        self,
        entry_id: str,
        wellbeing_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Gelöschte Wohlbefinden-Meldung wiederherstellen + Spiegel neu bauen."""
        e = self.entry(entry_id)
        item = _find_by_id(e.get("wellbeing_entries"), wellbeing_id)
        if item is None or not item.get("voided_at"):
            return False
        item["voided_at"] = None
        item["voided_by"] = None
        item["void_reason"] = None
        _sync_wellbeing_mirrors(e)
        self._append_audit(
            entry_id, "entry_restored", "wellbeing", wellbeing_id, actor, {}, audit_limit
        )
        await self._async_save()
        return True

    async def remove_last_wellbeing(
        self,
        entry_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Undo: letzte **aktive** Wohlbefinden-Meldung voiden (kein Pop)."""
        item = self.last_active_wellbeing(entry_id)
        if item is None:
            return False
        return await self.void_wellbeing(
            entry_id, item.get("id"), actor=actor, audit_limit=audit_limit
        )

    def last_active_wellbeing(self, entry_id: str) -> dict | None:
        """Letzte nicht-gelöschte Wohlbefinden-Meldung (None = keine)."""
        return _last_active(self.entry(entry_id).get("wellbeing_entries"))

    # ------------------------------------------------------------------
    # Symptome (Ereignisliste, REQ-HOM-136)
    # ------------------------------------------------------------------
    async def add_symptom(
        self,
        entry_id: str,
        ts_iso: str,
        symptom_key: str,
        intensity: int,
        note: str | None = None,
        src: str = "service",
        created_ts_iso: str | None = None,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> None:
        """Symptom-Ereignis anhängen (Punkt-Ereignis, D2).

        `intensity == 0` ist der explizite "beendet"-Eintrag: er beendet das
        Symptom sofort, zählt aber weder als Episode noch in die Tagesbelastung
        (die Aggregation filtert ihn, der Verlauf zeigt ihn).
        """
        entry = self.entry(entry_id)
        # The note cap belongs in the STORE, not only in the two entry points:
        # the REST service truncates and the WS schema rejects >255, but an
        # internal caller (import, restore, future code) would otherwise write
        # an over-long note the panel/CSV contract does not expect. Idempotent
        # for values already within the limit.
        normalized_note = str(note).strip()[:SYMPTOM_NOTE_MAX_LEN] if note else ""
        # An all-whitespace note is "no note", not an empty string: the panel,
        # CSV and backup all treat a missing note as None.
        normalized_note = normalized_note or None
        event = {
            "id": str(uuid.uuid4()),
            "ts": ts_iso,
            "symptom_key": symptom_key,
            "intensity": int(intensity),
            "note": normalized_note,
            "src": src,
            "created_at": created_ts_iso or _now_iso(),
            "voided_at": None,
            "voided_by": None,
            "void_reason": None,
        }
        entry.setdefault("symptom_entries", []).append(event)
        self._append_audit(
            entry_id,
            "symptom_added",
            "symptoms",
            event["id"],
            actor,
            {"symptom_key": symptom_key, "intensity": int(intensity)},
            audit_limit,
        )
        await self._async_save()

    def active_symptom_entries(self, entry_id: str) -> list[dict]:
        """Nur nicht-gelöschte Symptom-Ereignisse, chronologisch (nach `ts`).

        Sortiert auf dem UTC-Instant (`_event_chrono_key`), nicht lexikografisch:
        `…+02:00` und `…Z` sind derselbe Moment trotz abweichender Zeichenfolge
        (REQ-HOM-120). Der letzte Eintrag ist der zeitlich neueste, nicht der
        zuletzt erfasste.
        """
        active = _active_items(self.entry(entry_id).get("symptom_entries"))
        return sorted(active, key=symptom_chrono_key)

    def last_active_symptom(self, entry_id: str) -> dict | None:
        """Zeitlich letztes aktives Symptom-Ereignis (None = keines)."""
        active = self.active_symptom_entries(entry_id)
        return active[-1] if active else None

    async def void_symptom(
        self,
        entry_id: str,
        symptom_id: str,
        actor: str | None = None,
        reason: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Symptom-Ereignis als gelöscht markieren (kein Hard-Delete)."""
        item = _find_by_id(self.entry(entry_id).get("symptom_entries"), symptom_id)
        if item is None or item.get("voided_at"):
            return False
        item["voided_at"] = _now_iso()
        item["voided_by"] = actor
        item["void_reason"] = reason
        self._append_audit(
            entry_id,
            "entry_voided",
            "symptoms",
            symptom_id,
            actor,
            {"reason": reason} if reason else {},
            audit_limit,
        )
        await self._async_save()
        return True

    async def restore_symptom(
        self,
        entry_id: str,
        symptom_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Gelöschtes Symptom-Ereignis wiederherstellen."""
        item = _find_by_id(self.entry(entry_id).get("symptom_entries"), symptom_id)
        if item is None or not item.get("voided_at"):
            return False
        item["voided_at"] = None
        item["voided_by"] = None
        item["void_reason"] = None
        self._append_audit(
            entry_id, "entry_restored", "symptoms", symptom_id, actor, {}, audit_limit
        )
        await self._async_save()
        return True

    async def remove_last_symptom(
        self,
        entry_id: str,
        actor: str | None = None,
        audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ) -> bool:
        """Undo: letztes **aktives** Symptom-Ereignis voiden (kein Pop)."""
        item = self.last_active_symptom(entry_id)
        if item is None:
            return False
        return await self.void_symptom(
            entry_id, item.get("id"), actor=actor, audit_limit=audit_limit
        )

    async def apply_retention(
        self,
        entry_id: str,
        kept_drinks: list,
        kept_readings: list,
        kept_symptoms: list | None = None,
    ) -> None:
        """Retention anwenden: nur die behaltenen Listen speichern (REQ-HOM-109).

        `total_ml_lifetime` bleibt UNVERÄNDERT — Archivieren ist ein reines
        Verschieben der Historie, keine Summenkorrektur. Die Zahl der
        verschobenen Einträge wird in `archived_counts` mitgeführt.

        Schlägt der Save fehl, wird der Entry in-memory auf den Stand vor der
        Mutation zurückgesetzt (S-5): sonst würde der nächste erfolgreiche Save
        den gekürzten RAM-Stand persistieren und die verschobenen Einträge
        wären weg.
        """
        e = self.entry(entry_id)
        previous = copy.deepcopy(e)
        moved_drinks = len(e.get("drinks", [])) - len(kept_drinks)
        moved_readings = len(e.get("readings", [])) - len(kept_readings)
        e["drinks"] = list(kept_drinks)
        e["readings"] = list(kept_readings)
        counts = e.setdefault("archived_counts", {"drinks": 0, "readings": 0})
        counts["drinks"] = int(counts.get("drinks", 0)) + moved_drinks
        counts["readings"] = int(counts.get("readings", 0)) + moved_readings
        if kept_symptoms is not None:
            moved_symptoms = len(e.get("symptom_entries", [])) - len(kept_symptoms)
            e["symptom_entries"] = list(kept_symptoms)
            counts["symptom_entries"] = int(counts.get("symptom_entries", 0)) + moved_symptoms
        try:
            await self._async_save()
        except Exception:
            self._data["entries"][entry_id] = previous
            raise

    async def append_archive(
        self,
        entry_id: str,
        drinks: list,
        readings: list,
        symptoms: list | None = None,
    ) -> None:
        """Verschiebt Einträge in den Archiv-Store (nur anhängen)."""
        e = self._data["entries"].setdefault(entry_id, {"drinks": [], "readings": []})
        e.setdefault("drinks", []).extend(drinks)
        e.setdefault("readings", []).extend(readings)
        if symptoms:
            e.setdefault("symptom_entries", []).extend(symptoms)
        await self._async_save()

    def raw_data(self) -> dict:
        """Rohe Store-Daten (für Tests/Diagnostics)."""
        return self._data

    def raw_entries_copy(self) -> dict:
        """Tiefe Kopie von ``entries`` (Restore-Planung, keine Referenzteilung)."""
        return copy.deepcopy(self._data.get("entries", {}))

    async def async_set_entries(self, entries: dict) -> None:
        """Ersetzt ``entries`` in genau EINEM Save (Restore-Pfad).

        Das Schema bleibt erhalten. Schlägt der Save fehl, wird der vorherige
        In-Memory-Stand wiederhergestellt (kein stiller Teil-Schreibstand).
        """
        if not isinstance(entries, dict):
            raise ValueError("entries müssen ein Objekt sein")
        previous = self._data.get("entries", {})
        self._data["schema"] = STORE_SCHEMA_VERSION
        self._data["entries"] = entries
        try:
            await self._async_save()
        except Exception:
            self._data["entries"] = previous
            raise

    def rebuild_wellbeing_mirrors(self, entry: dict) -> None:
        """Legacy-Spiegel aus ``wellbeing_entries`` neu bauen (Restore-Helfer)."""
        sync_wellbeing_mirrors(entry)

    async def _async_save(self) -> None:
        await self._store.async_save(self._data)


def archive_store_file_exists(hass: HomeAssistant) -> bool:
    """True, wenn die Archiv-Store-Datei existiert.

    Reines Lesen: eine fehlende Datei wird hier NICHT angelegt (kein leerer
    Archiv-Store nur durch einen Blick auf das Dateisystem).
    """
    try:
        path = hass.config.path(".storage", ARCHIVE_STORE_KEY)
        try:
            path = os.fspath(path)
        except TypeError:
            return False
        if not isinstance(path, (str, bytes)):
            # Fakes/MagicMocks im Test: keine echte Datei prüfbar.
            return False
        return os.path.isfile(path)
    except (AttributeError, TypeError, ValueError, OSError):
        return False


async def async_load_archive_store(
    hass: HomeAssistant, *, create: bool = False
) -> HealthOMatStore | None:
    """Archiv-Store aus ``hass.data[DOMAIN]["shared"]`` holen, sonst laden.

    ``create=False`` lädt nur, wenn die Storage-Datei bereits existiert —
    damit ist das Archiv nach einem Neustart auch dann in Backup/Export/
    Restore sichtbar, wenn Retention gerade AUS ist (B-2), ohne eine leere
    Datei anzulegen. ``create=True`` lädt on demand (Restore) und legt bei
    Bedarf einen leeren In-Memory-Store an, der erst beim Schreiben persistiert.
    """
    shared: dict = hass.data.setdefault(DOMAIN, {}).setdefault("shared", {})
    archive = shared.get("archive_store")
    if archive is not None:
        return archive
    if not create and not archive_store_file_exists(hass):
        return None
    archive = HealthOMatStore(hass, storage_key=ARCHIVE_STORE_KEY)
    await archive.async_load()
    shared["archive_store"] = archive
    return archive


def prune_audit_log(audit: list[dict], audit_limit: int) -> None:
    """Audit-Liste in-place auf ``audit_limit`` kappen (0 = unbegrenzt).

    Öffentliche Variante der Store-Logik, damit der Restore denselben Cap
    anwendet, ohne die privaten Interna zu duplizieren.
    """
    limit = int(audit_limit)
    if limit <= 0 or len(audit) <= limit:
        return
    if limit == 1:
        audit[:] = audit[-1:]
        return

    # Ein Platz ist für das (einzige) Summary-Ereignis reserviert. Ältere
    # Summaries werden durch das neue ersetzt statt sich anzusammeln.
    keep = limit - 1
    body = [
        event
        for event in audit
        if isinstance(event, dict) and event.get("action") != "audit_pruned"
    ]
    retained = body[-keep:]
    pruned = len(audit) - len(retained)
    oldest_retained = retained[0].get("ts") if retained else None
    audit[:] = retained + [
        {
            "id": str(uuid.uuid4()),
            "ts": _now_iso(),
            "action": "audit_pruned",
            "kind": "audit",
            "target_id": None,
            "actor": None,
            "details": {"pruned": pruned, "oldest_retained": oldest_retained},
        }
    ]


def append_audit_event_to_entry(
    entry: dict,
    action: str,
    kind: str,
    target_id: str | None = None,
    actor: str | None = None,
    details: dict[str, Any] | None = None,
    audit_limit: int = DEFAULT_AUDIT_LIMIT,
    ts: str | None = None,
) -> dict:
    """Audit-Ereignis an ein Eintrags-Dict anhängen (HA-frei, ohne Save).

    ``details`` trägt nur Metadaten, nie vollständige Gesundheitswerte.
    """
    audit = entry.setdefault("audit_log", [])
    event = {
        "id": str(uuid.uuid4()),
        "ts": ts or _now_iso(),
        "action": action,
        "kind": kind,
        "target_id": target_id,
        "actor": actor,
        "details": details or {},
    }
    audit.append(event)
    prune_audit_log(audit, audit_limit)
    return event


def _find_by_id(items: Any, item_id: str) -> dict | None:
    """Eintrag mit passender `id` in einer Store-Liste suchen."""
    if not isinstance(items, list):
        return None
    for item in items:
        if isinstance(item, dict) and item.get("id") == item_id:
            return item
    return None


def _last_active(items: Any) -> dict | None:
    """Letzter aktiver (nicht voided) Dict-Eintrag einer Store-Liste."""
    if not isinstance(items, list):
        return None
    for item in reversed(items):
        if isinstance(item, dict) and not item.get("voided_at"):
            return item
    return None


def _active_items(items: Any) -> list[dict]:
    """Nur aktive (nicht voided) Dict-Einträge einer Store-Liste."""
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict) and not item.get("voided_at")]


def _active_view(entry: dict) -> dict:
    """HA-freie Kopie eines Eintrags mit ausschließlich aktiven Einträgen.

    Die Listen werden neu angelegt (der Rohdatensatz behält seine Objekte);
    Element-Dicts werden geteilt, weil alle Aufrufer sie nur lesen. Die
    Wellbeing-Spiegel werden aus den aktiven Ereignissen neu aufgebaut —
    dieselbe Semantik wie `_sync_wellbeing_mirrors`.
    """
    view = dict(entry)
    view["drinks"] = _active_items(entry.get("drinks"))
    view["readings"] = _active_items(entry.get("readings"))
    # NB-5: `active_entry()` verspricht "ohne voided" — das gilt auch für die
    # Laborwerte (sonst tauchen gelöschte Befunde in Auswertungen auf).
    view["lab_readings"] = _active_items(entry.get("lab_readings"))
    view["symptom_entries"] = _active_items(entry.get("symptom_entries"))
    if isinstance(entry.get("wellbeing_entries"), list):
        view["wellbeing_entries"] = _active_items(entry.get("wellbeing_entries"))
        _sync_wellbeing_mirrors(view)
    return view


def sync_wellbeing_mirrors(entry: dict) -> None:
    """Öffentlicher Wrapper für ``_sync_wellbeing_mirrors`` (Restore, HA-frei)."""
    _sync_wellbeing_mirrors(entry)


def _chrono_sort_key(value: Any) -> datetime:
    """ISO-Zeitstempel als vergleichbarer (naiver UTC-)Schlüssel.

    Fehlende/kaputte Werte sortieren an den Anfang (``datetime.min``).
    tz-aware Werte werden nach UTC normalisiert; naive Werte (Altbestand
    vor M-3) gelten als lokale Wanduhr-Zeit und werden ebenso umgerechnet.
    So ist der Vergleich innerhalb der Ereignisliste nie ein TypeError und
    naive/aware Mischbestände sortieren chronologisch korrekt.
    """
    try:
        parsed = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return datetime.min
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return parsed.astimezone(UTC).replace(tzinfo=None)


def _event_chrono_key(item: dict) -> tuple[datetime, datetime]:
    """Sortierschlüssel eines Ereignisses: `ts`, dann `created_at`."""
    return (_chrono_sort_key(item.get("ts")), _chrono_sort_key(item.get("created_at")))


# Öffentlicher Alias: auch `ws_api._labs_block` sortiert den Laborverlauf damit —
# ein zweiter (abweichender) Sortierpfad wäre eine Fehlerquelle.
lab_reading_chrono_key = _event_chrono_key
# Dasselbe für Symptome (REQ-HOM-136): Sensor und Panel-Payload nutzen diesen
# Schlüssel, damit Offset-/DST-Mischbestände identisch sortieren.
symptom_chrono_key = _event_chrono_key


def _sync_wellbeing_mirrors(entry: dict) -> None:
    """Legacy-Spiegel `wellbeing`/`wellbeing_history` aus v4-Events neu bauen.

    Aktueller Wert = aktive Meldung mit dem größten `ts` (nicht die zuletzt
    erfasste — rückdatierte Meldungen dürfen den aktuellen Wert nicht
    überschreiben, REQ-HOM-120). Die Historie führt alle übrigen aktiven
    Meldungen chronologisch (Tiebreaker `created_at`, dann Einfüge-Reihenfolge),
    begrenzt auf die letzten 100.
    """
    entries = entry.get("wellbeing_entries")
    if not isinstance(entries, list):
        return
    active = sorted(
        (
            item
            for item in entries
            if isinstance(item, dict) and item.get("key") and not item.get("voided_at")
        ),
        key=_event_chrono_key,
    )
    if not active:
        entry["wellbeing"] = {}
        entry["wellbeing_history"] = []
        return
    current = active[-1]
    entry["wellbeing"] = {"status": current["key"], "ts": current.get("ts")}
    entry["wellbeing_history"] = [
        {"ts": item.get("ts"), "status": item["key"]} for item in active[:-1]
    ][-_WELLBEING_HISTORY_LIMIT:]
