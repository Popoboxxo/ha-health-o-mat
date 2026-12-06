"""JSON-Backup (alle Personen/Datensätze/Zeiträume) nach ``/config/health_o_mat_export/``.

Nutzt ausschließlich ``store.raw_data()`` — kein Parallel-Datenmodell. Das
Dokument ist versioniert (``format``/``version``), damit ein späterer Restore
es sicher validieren kann. Geschrieben wird nur in den privaten Export-Ordner,
nie nach ``/config/www`` (Datenschutzregel).
"""

from __future__ import annotations

import copy
import json
import logging
import os
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    OPTION_LAB_CUSTOM_MARKERS,
    OPTION_LAB_DEFAULT_UNITS,
    OPTION_LAB_HIDDEN_CATEGORIES,
    OPTION_LAB_HIDE_PANEL_DISCLAIMER,
    OPTION_LAB_REF_OVERRIDES,
    OPTION_LAB_RETENTION_MONTHS,
    OPTION_SYMPTOM_ACTIVE_HOURS,
    OPTION_SYMPTOM_CUSTOM,
    OPTION_SYMPTOM_FAVORITES,
    OPTION_SYMPTOM_HIDDEN,
    OPTION_SYMPTOM_HIDE_DISCLAIMER,
)
from .store import HealthOMatStore

_LOGGER = logging.getLogger(__name__)

BACKUP_DIR_NAME = "health_o_mat_export"
BACKUP_FORMAT = "health_o_mat_backup"
BACKUP_VERSION = 3


def _list_counts(items: Any) -> dict[str, int]:
    """Zähler einer Eintragsliste: gesamt / aktiv / gelöscht (voided)."""
    if not isinstance(items, list):
        return {"total": 0, "active": 0, "voided": 0}
    total = sum(1 for item in items if isinstance(item, dict))
    voided = sum(1 for item in items if isinstance(item, dict) and item.get("voided_at"))
    return {"total": total, "active": total - voided, "voided": voided}


def _entry_counts(entry: Any) -> dict[str, dict[str, int]]:
    """Zähler je Person: gesamt / aktiv / gelöscht (voided).

    Quelle sind die v4-Listen (``drinks``/``readings``/``wellbeing_entries``).
    Ein Eintrag ohne ``voided_at`` gilt als aktiv. Für Bestände ohne
    ``wellbeing_entries`` (vor v4) wird das Legacy-Wohlbefinden gezählt:
    Historie + aktueller Wert, alle aktiv.
    """
    data = entry if isinstance(entry, dict) else {}

    if "wellbeing_entries" in data:
        wellbeing = _list_counts(data.get("wellbeing_entries"))
    else:
        legacy_total = 0
        if isinstance(data.get("wellbeing"), dict) and data["wellbeing"].get("status"):
            legacy_total += 1
        history = data.get("wellbeing_history")
        if isinstance(history, list):
            legacy_total += sum(1 for item in history if isinstance(item, dict))
        wellbeing = {"total": legacy_total, "active": legacy_total, "voided": 0}

    return {
        "drinks": _list_counts(data.get("drinks")),
        "readings": _list_counts(data.get("readings")),
        "wellbeing": wellbeing,
        "lab_readings": _list_counts(data.get("lab_readings")),
        "symptom_entries": _list_counts(data.get("symptom_entries")),
    }


def _archive_counts(archive_data: dict | None) -> dict[str, Any]:
    """Zähler des Archiv-Stores je Person (drinks/readings/symptom_entries).

    Symptome wandern seit REQ-HOM-136 mit der gemeinsamen Retention ins Archiv
    (Entscheidung D8); ohne sie hier würden `backup_summary` und der
    Datensatz-Flag sie fälschlich als "nicht gesichert" melden.
    """
    if not isinstance(archive_data, dict):
        return {}
    entries = archive_data.get("entries", {})
    if not isinstance(entries, dict):
        return {}
    counts: dict[str, Any] = {}
    for entry_id, entry in entries.items():
        data = entry if isinstance(entry, dict) else {}
        counts[str(entry_id)] = {
            "drinks": _list_counts(data.get("drinks")),
            "readings": _list_counts(data.get("readings")),
            "symptom_entries": _list_counts(data.get("symptom_entries")),
        }
    return counts


def build_backup_document(
    raw_data: dict,
    created: datetime,
    archive_data: dict | None = None,
    lab_options: dict | None = None,
    symptom_options: dict | None = None,
) -> dict:
    """Versioniertes Backup-Dokument aus den rohen Store-Daten (HA-frei).

    Tiefe Kopie der ``entries``, damit ein späteres Verändern des Dokuments den
    laufenden Store nicht berührt. ``raw_data`` ohne ``entries`` → leeres
    ``entries`` (kein Absturz bei Erstanlage).

    v2 ergänzt (additiv, ``format``/``version``/``created``/``entries`` bleiben):

    - ``schema``: Schema-Stufe des Stores (``None``, wenn nicht vorhanden).
    - ``persons``: ``{entry_id: Anzeigename}`` — die Entry-ID ist der stabile
      Schlüssel, der Name nur Anzeige (Personen-Identität über Instanzen
      hinweg klärt der Restore).
    - ``counts``: je Person ``{drinks, readings, wellbeing}`` mit
      ``{"total", "active", "voided"}``. Gelöschte (voided) Einträge werden
      separat ausgewiesen; ``total`` enthält sie mit.
    - ``archive_entries``/``archive_schema``/``archive_counts``: Inhalt des
      separaten Retention-Archivs, damit ein Restore auch die archivierten
      Zeiträume abdeckt. Ohne Archiv leer (abwärtskompatibel, additiv).

    v3 ergänzt (additiv):

    - ``counts[entry_id]["lab_readings"]``: wie die übrigen Datensatz-Zähler.
    - ``lab_options``: ``{entry_id: {lab_custom_markers, lab_ref_overrides,
      lab_hidden_categories, lab_default_units}}`` — liegt in ``entry.options``,
      nicht im Store, deshalb als separater Parameter statt aus ``raw_data``
      abgeleitet. ``lab_default_units`` ist additiv (Datenvollständigkeit); der
      Restore wendet es in v1 bewusst nicht an (F14, wie ``lab_ref_overrides``).
    """
    entries = raw_data.get("entries", {}) if isinstance(raw_data, dict) else {}
    persons: dict[str, Any] = {}
    counts: dict[str, Any] = {}
    for entry_id, entry in entries.items():
        data = entry if isinstance(entry, dict) else {}
        persons[str(entry_id)] = data.get("person") or ""
        counts[str(entry_id)] = _entry_counts(data)
    archive_entries = archive_data.get("entries", {}) if isinstance(archive_data, dict) else {}
    return {
        "format": BACKUP_FORMAT,
        "version": BACKUP_VERSION,
        "schema": raw_data.get("schema") if isinstance(raw_data, dict) else None,
        "created": created.isoformat(),
        "persons": persons,
        "counts": counts,
        "entries": copy.deepcopy(entries),
        "archive_schema": (archive_data.get("schema") if isinstance(archive_data, dict) else None),
        "archive_counts": _archive_counts(archive_data),
        "archive_entries": copy.deepcopy(archive_entries),
        "lab_options": copy.deepcopy(lab_options) if isinstance(lab_options, dict) else {},
        # Additiv (REQ-HOM-136): Custom-Symptome + Aktivitätsfenster je Person.
        "symptom_options": (
            copy.deepcopy(symptom_options) if isinstance(symptom_options, dict) else {}
        ),
    }


def backup_filename(created: datetime) -> str:
    """Dateiname mit Zeitstempel: ``health_o_mat_backup_<YYYYMMDD-HHMMSS>.json``."""
    return f"health_o_mat_backup_{created.strftime('%Y%m%d-%H%M%S')}.json"


# Store-Listen → öffentliche Datensatz-Namen des Service-Response-Vertrags.
_BACKUP_DATASET_NAMES: dict[str, str] = {
    "drinks": "drinks",
    "readings": "blood_pressure",
    "wellbeing": "wellbeing",
    "symptom_entries": "symptoms",
    "lab_readings": "lab_values",
}


def backup_summary(
    store: HealthOMatStore,
    archive_store: HealthOMatStore | None,
    path: str,
) -> dict[str, Any]:
    """Service-Response des Backups (#71): ``{filename, datasets, rows}``.

    ``filename`` ist der Basename (nie ein absoluter Pfad — Responses landen im
    Automation-Trace), ``datasets`` die tatsächlich enthaltenen Datensätze in
    fester Reihenfolge, ``rows`` die Summe aller gesicherten Einträge
    (Haupt-Store **und** Retention-Archiv).
    """
    flags = dict.fromkeys(_BACKUP_DATASET_NAMES.values(), False)
    rows = 0
    entries = store.raw_data().get("entries", {}) if store is not None else {}
    for entry in entries.values() if isinstance(entries, dict) else []:
        counts = _entry_counts(entry)
        for key, label in _BACKUP_DATASET_NAMES.items():
            total = int((counts.get(key) or {}).get("total", 0))
            if total:
                flags[label] = True
                rows += total
    if archive_store is not None:
        for counts in _archive_counts(archive_store.raw_data()).values():
            for key, label in _BACKUP_DATASET_NAMES.items():
                total = int((counts.get(key) or {}).get("total", 0))
                if total:
                    flags[label] = True
                    rows += total
    return {
        "filename": os.path.basename(str(path)) if path else "",
        "datasets": [label for label, present in flags.items() if present],
        "rows": rows,
    }


async def async_backup(
    hass: HomeAssistant,
    store: HealthOMatStore,
    archive_store: HealthOMatStore | None = None,
) -> str:
    """Service ``health_o_mat.backup`` — schreibt den Voll-Export als JSON.

    Alle Personen und Datensätze, alle Zeiträume; Quelle ist ``raw_data()``.
    ``archive_store`` (Retention) wird — falls vorhanden — mit aufgenommen,
    damit ein späterer Restore auch archivierte Zeiträume abdeckt.
    """
    if store is None:
        raise ServiceValidationError("Health-O-Mat-Speicher nicht verfügbar")

    now = dt_util.now()
    lab_options = {
        entry.entry_id: {
            OPTION_LAB_CUSTOM_MARKERS: entry.options.get(OPTION_LAB_CUSTOM_MARKERS, []),
            OPTION_LAB_REF_OVERRIDES: entry.options.get(OPTION_LAB_REF_OVERRIDES, {}),
            OPTION_LAB_HIDDEN_CATEGORIES: entry.options.get(OPTION_LAB_HIDDEN_CATEGORIES, []),
            # Anzeige-Einheiten (additiv, §7.3): Backup enthält den Key zur
            # Datenvollständigkeit; `restore.py` wendet ihn in v1 nicht an (F14).
            OPTION_LAB_DEFAULT_UNITS: entry.options.get(OPTION_LAB_DEFAULT_UNITS, {}),
            OPTION_LAB_HIDE_PANEL_DISCLAIMER: bool(
                entry.options.get(OPTION_LAB_HIDE_PANEL_DISCLAIMER, False)
            ),
            OPTION_LAB_RETENTION_MONTHS: int(
                entry.options.get(OPTION_LAB_RETENTION_MONTHS, 0) or 0
            ),
        }
        for entry in hass.config_entries.async_entries(DOMAIN)
    }
    symptom_options = {
        entry.entry_id: {
            OPTION_SYMPTOM_CUSTOM: entry.options.get(OPTION_SYMPTOM_CUSTOM, []),
            OPTION_SYMPTOM_ACTIVE_HOURS: int(
                entry.options.get(OPTION_SYMPTOM_ACTIVE_HOURS, 0) or 0
            ),
            OPTION_SYMPTOM_HIDE_DISCLAIMER: bool(
                entry.options.get(OPTION_SYMPTOM_HIDE_DISCLAIMER, False)
            ),
            # Katalog-Kuration (REQ-HOM-136): Sichtbarkeit/Favoriten sichern,
            # damit ein Restore die Auswahl-Sicht der Person wiederherstellt.
            OPTION_SYMPTOM_HIDDEN: list(entry.options.get(OPTION_SYMPTOM_HIDDEN, []) or []),
            OPTION_SYMPTOM_FAVORITES: list(entry.options.get(OPTION_SYMPTOM_FAVORITES, []) or []),
        }
        for entry in hass.config_entries.async_entries(DOMAIN)
    }
    document = build_backup_document(
        store.raw_data(),
        now,
        archive_store.raw_data() if archive_store is not None else None,
        lab_options=lab_options,
        symptom_options=symptom_options,
    )
    path = await async_write_backup_document(hass, document, prefix="backup")

    await hass.services.async_call(
        "persistent_notification",
        "create",
        {"title": "HA Health-O-Mat Backup", "message": f"Backup geschrieben:\n{path}"},
        blocking=False,
    )
    return path


async def async_write_backup_document(
    hass: HomeAssistant, document: dict, *, prefix: str = "pre_restore"
) -> str:
    """Schreibt ein fertiges Backup-Dokument in den Export-Ordner (ohne Notification).

    Für das Pre-Restore-Sicherheitsbackup: es darf keinen Notification-Spam
    erzeugen, muss aber vor jeder Änderung auf der Platte liegen.
    """
    now = dt_util.now()
    stamp = now.strftime("%Y%m%d-%H%M%S")
    name = f"health_o_mat_{prefix}_{stamp}.json"
    export_dir = hass.config.path(BACKUP_DIR_NAME)
    path = os.path.join(export_dir, name)

    def _write() -> None:
        os.makedirs(export_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            json.dump(document, fh, ensure_ascii=False, indent=2)

    await hass.async_add_executor_job(_write)
    return path
