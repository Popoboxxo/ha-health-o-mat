"""WebSocket-API für die Health-O-Mat-Oberfläche (Card/Panel).

Lese-Kommandos, die der Frontend-Schicht die echte Bindung liefern
(docs/CONCEPT-UI.md, Abschnitt 5.2). Entities werden AUSSCHLIESSLICH über den
stabilen `unique_id`-Suffix `{entry_id}_{key}` aus der Entity-Registry
aufgelöst — nie über geratene `entity_id`s (Lehre aus ha-go-gauge: Slugs
ändern sich mit Name/Sprache, unique_ids nicht).

Die Kommandos sind idempotent registrierbar (Marker im Shared-Bereich) und
liefern für unbekannte/nicht geladene `entry_id`s einen sauberen WS-Fehler
statt eines Crashs.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import errors, logic, parser, symptom_parser
from .areas import AREA_LABS, AREA_SYMPTOMS, AREAS, OPTION_AREAS, active_areas
from .const import (
    AUDIT_LIMIT_OPTION,
    DEFAULT_DAILY_GOAL_ML,
    DEFAULT_DIA_THRESHOLD,
    DEFAULT_QUICK_DRINKS,
    DEFAULT_RETENTION_MONTHS,
    DEFAULT_SYS_THRESHOLD,
    DOMAIN,
    DRINK_LEXICON,
    LAB_CATEGORIES,
    LAB_DEFAULT_UNITS,
    LAB_MARKERS,
    LAB_REPORT_REF_MAX_LEN,
    LAB_UNITS,
    MAX_AMOUNT_ML,
    MAX_AUDIT_LIMIT,
    MAX_BP_VALUE,
    MAX_DAILY_GOAL_ML,
    MAX_IMPORT_CONTENT_BYTES,
    MAX_PERSON_DISPLAY_LEN,
    MAX_QUICK_DRINK_KEY_LEN,
    MAX_QUICK_DRINK_LABEL_LEN,
    MAX_RETENTION_MONTHS,
    MAX_SYMPTOM_ACTIVE_HOURS,
    MIN_BP_VALUE,
    MIN_DAILY_GOAL_ML,
    MIN_SYMPTOM_ACTIVE_HOURS,
    OPTION_LAB_CUSTOM_MARKERS,
    OPTION_LAB_DEFAULT_UNITS,
    OPTION_LAB_HIDDEN_CATEGORIES,
    OPTION_LAB_HIDE_PANEL_DISCLAIMER,
    OPTION_LAB_REF_OVERRIDES,
    OPTION_SYMPTOM_ACTIVE_HOURS,
    OPTION_SYMPTOM_CUSTOM,
    OPTION_SYMPTOM_FAVORITES,
    OPTION_SYMPTOM_HIDDEN,
    OPTION_SYMPTOM_HIDE_DISCLAIMER,
    OPTION_WELLBEING_CONFIRM,
    SYMPTOM_INTENSITY_MAX,
    SYMPTOM_INTENSITY_MIN,
    SYMPTOM_NOTE_MAX_LEN,
    WELLBEING_IMAGES_OPTION,
    WELLBEING_STATES,
)
from .entity import effective_person, signal_refresh
from .frontend import shared_data
from .importer import list_import_files as _list_import_files
from .panel import OPTION_ENABLE_SIDEBAR_PANEL
from .store import HealthOMatStore, lab_reading_chrono_key, symptom_chrono_key
from .ui_store import HealthOMatUiStore

try:  # HA-Kernkomponente; Import bleibt tolerant, damit das Paket auch ohne
    # WebSocket-Komponente importierbar ist (Frontend-Ebene ist optional).
    from homeassistant.components import websocket_api
except ImportError:  # pragma: no cover - nur ohne WebSocket-Komponente
    websocket_api = None  # type: ignore[assignment]

try:  # Registry-Helfer: ein fehlendes Registry-Modul darf das Paket nicht killen.
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er
except ImportError:  # pragma: no cover - nur ohne Registry-Module
    dr = None  # type: ignore[assignment]
    er = None  # type: ignore[assignment]

_LOGGER = logging.getLogger(__name__)

# Logischer UI-Schlüssel → unique_id-Suffix der Entity (siehe sensor.py).
ENTITY_SUFFIXES: dict[str, str] = {
    "drinks_today": "sensor_drinks_today",
    "percent": "sensor_goal_percent",
    "lifetime": "sensor_lifetime_total",
    "bp_sys": "sensor_bp_sys",
    "bp_dia": "sensor_bp_dia",
    "bp_pulse": "sensor_bp_pulse",
    "bp_category": "sensor_bp_category",
    "wellbeing": "sensor_wellbeing_since",
    "drinks_history": "sensor_drinks_history",
    "bp_history": "sensor_bp_history",
    # Rein additiv (keine bestehenden Schlüssel umbenannt/entfernt): kompakte
    # Karten-Zusatzwerte. Die Sensoren existieren bereits (REQ-HOM-002/003/004).
    "drinks_trend": "sensor_drinks_trend",
    "bp_trend": "sensor_bp_trend",
    "goal_streak": "sensor_goal_streak",
    "caffeine_today": "sensor_caffeine_today",
    # Rein additiv (REQ-HOM-112): numerischer Wohlbefinden-Score.
    "wellbeing_score": "sensor_wellbeing_score",
}

# Payload-Obergrenzen (N-1: keine unbegrenzten Attribute/Payloads).
BP_ENTRIES_LIMIT = 30
WELLBEING_HISTORY_LIMIT = 30

WS_MARKER = "ws_api_registered"

COMMAND_LIST_PERSONS = "health_o_mat/list_persons"
COMMAND_PANEL_DATA = "health_o_mat/panel_data"
COMMAND_BOOK_DRINK = "health_o_mat/book_drink"
COMMAND_UNDO_LAST = "health_o_mat/undo_last"
COMMAND_SAVE_MEASUREMENT = "health_o_mat/save_measurement"
COMMAND_ADD_LAB_VALUE = "health_o_mat/add_lab_value"
COMMAND_GET_LAB_VALUE = "health_o_mat/get_lab_value"
COMMAND_ADD_LAB_REPORT = "health_o_mat/add_lab_report"
COMMAND_REMOVE_LAB_REPORT = "health_o_mat/remove_lab_report"
COMMAND_REMOVE_LAST_LAB_VALUE = "health_o_mat/remove_last_lab_value"
COMMAND_SET_WELLBEING = "health_o_mat/set_wellbeing"
COMMAND_ADD_SYMPTOM = "health_o_mat/add_symptom"
COMMAND_ADD_SYMPTOM_TEXT = "health_o_mat/add_symptom_text"
COMMAND_UNDO_SYMPTOM = "health_o_mat/undo_symptom"
COMMAND_LIST_HISTORY = "health_o_mat/list_history"
COMMAND_VOID_ENTRY = "health_o_mat/void_entry"
COMMAND_RESTORE_ENTRY = "health_o_mat/restore_entry"
COMMAND_SUBSCRIBE = "health_o_mat/subscribe"
COMMAND_GET_UI_SETTINGS = "health_o_mat/get_ui_settings"
COMMAND_SET_UI_SETTINGS = "health_o_mat/set_ui_settings"
COMMAND_GET_SETTINGS = "health_o_mat/get_settings"
COMMAND_SET_SETTINGS = "health_o_mat/set_settings"
COMMAND_EXPORT_CSV = "health_o_mat/export_csv"
COMMAND_START_PERSON_FLOW = "health_o_mat/start_person_flow"
COMMAND_DELETE_PERSON = "health_o_mat/delete_person"
COMMAND_BACKUP = "health_o_mat/backup"
COMMAND_RESTORE_BACKUP = "health_o_mat/restore_backup"
COMMAND_LIST_IMPORT_FILES = "health_o_mat/list_import_files"
COMMAND_IMPORT_CSV = "health_o_mat/import_csv"

# Admin-only (Konzept §8.4, Entscheidung 4): Settings lesen/schreiben und
# Export sind Verwaltungsvorgänge. Die Alltags-Schreibkommandos
# (book_drink/undo_last/save_measurement/set_wellbeing) bleiben für ALLE
# angemeldeten User offen — bewusst KEIN Admin-Gate dort.
ADMIN_ONLY_COMMANDS: frozenset[str] = frozenset(
    {
        COMMAND_GET_SETTINGS,
        COMMAND_SET_SETTINGS,
        COMMAND_EXPORT_CSV,
        COMMAND_START_PERSON_FLOW,
        COMMAND_DELETE_PERSON,
        COMMAND_BACKUP,
        COMMAND_RESTORE_BACKUP,
        COMMAND_LIST_IMPORT_FILES,
        COMMAND_IMPORT_CSV,
    }
)

# Untergrenze für eine Getränke-Buchung (Obergrenze ist MAX_AMOUNT_ML aus const).
MIN_DRINK_ML = 1

# Undo-Ziel-Typen (empfängt die schon normalisierte Form).
UNDO_DRINK = "drinks"
UNDO_BLOOD_PRESSURE = "blood_pressure"
UNDO_WELLBEING = "wellbeing"
UNDO_SYMPTOMS = "symptoms"
_UNDO_ALIASES: dict[str, str] = {
    "drink": UNDO_DRINK,
    "drinks": UNDO_DRINK,
    "blood_pressure": UNDO_BLOOD_PRESSURE,
    "wellbeing": UNDO_WELLBEING,
    "symptom": UNDO_SYMPTOMS,
    "symptoms": UNDO_SYMPTOMS,
}

# Shared-Bereich: Lazy-Singleton des Per-User-UI-Stores.
UI_STORE_MARKER = "ui_store"
UI_STORE_LOADED_MARKER = "ui_store_loaded"

# WS-Fehlercodes (defensiv: die Konstante fehlt evtl. in Fake-/Teil-Umgebungen).
if websocket_api is not None:  # pragma: no branch - websocket_api ist fast immer da
    ERR_NOT_FOUND = getattr(websocket_api, "ERR_NOT_FOUND", "not_found")
    ERR_INVALID_FORMAT = getattr(websocket_api, "ERR_INVALID_FORMAT", "invalid_format")
    ERR_UNAUTHORIZED = getattr(websocket_api, "ERR_UNAUTHORIZED", "unauthorized")
else:  # pragma: no cover - nur ohne WS-Komponente
    ERR_NOT_FOUND = "not_found"
    ERR_INVALID_FORMAT = "invalid_format"
    ERR_UNAUTHORIZED = "unauthorized"

# Eigener Fehlercode: der bestehende `export_csv`-Service meldet fachliche
# Probleme als `ServiceValidationError` (z. B. „Keine Daten zum Exportieren").
ERR_EXPORT_FAILED = "export_failed"
ERR_BACKUP_FAILED = "backup_failed"
ERR_RESTORE_FAILED = "restore_failed"
# CSV-Import (#72): fachliche Fehler (Datei fehlt, Whitelist-Verletzung, …).
ERR_IMPORT_FAILED = "import_failed"
# Upload-Grenze (#72): eigener Code, damit die UI die Ursache eindeutig zeigen kann.
ERR_CONTENT_TOO_LARGE = "content_too_large"


# --- Admin-/Settings-Kommandos (L3, Konzept §4.5/§8.4) ---------------------
# Persistenz läuft AUSSCHLIESSLICH über `async_update_entry(entry, options=…)`
# (löst den bestehenden Options-Listener `_options_updated` aus) bzw. über den
# bestehenden `health_o_mat.export_csv`-Service — kein Zweitweg, kein direkter
# Runtime-Schreibzugriff.

# Options-Schlüssel, die die Admin-Maske liest/schreibt — exakt die Schlüssel
# des Options-Flows (config_flow.py), inkl. `enable_sidebar_panel` aus panel.py.
SETTINGS_KEYS: tuple[str, ...] = (
    "daily_goal_ml",
    "daily_reset_hour",
    "person_display",
    "quick_drinks",
    "drink_lexicon",
    WELLBEING_IMAGES_OPTION,
    OPTION_WELLBEING_CONFIRM,
    "sys_threshold",
    "dia_threshold",
    "retention_months",
    OPTION_ENABLE_SIDEBAR_PANEL,
    OPTION_AREAS,
    AUDIT_LIMIT_OPTION,
    OPTION_LAB_CUSTOM_MARKERS,
    OPTION_LAB_DEFAULT_UNITS,
    OPTION_LAB_REF_OVERRIDES,
    OPTION_LAB_HIDDEN_CATEGORIES,
    OPTION_LAB_HIDE_PANEL_DISCLAIMER,
    OPTION_SYMPTOM_ACTIVE_HOURS,
    OPTION_SYMPTOM_CUSTOM,
    OPTION_SYMPTOM_FAVORITES,
    OPTION_SYMPTOM_HIDDEN,
    OPTION_SYMPTOM_HIDE_DISCLAIMER,
)

# Datensätze des bestehenden `health_o_mat.export_csv`-Service (services.yaml).
EXPORT_DATASETS: tuple[str, ...] = (
    "drinks",
    "blood_pressure",
    "symptoms",
    "lab_values",
    "all",
)
DEFAULT_EXPORT_DATASET = "all"

DEFAULT_QUICK_DRINK_ICON = "mdi:cup-water"


def _any_value(value: Any) -> Any:
    """Passthrough-Validator für die WS-Whitelist der Settings-Kommandos.

    HA-WebSocket-Schemas sind `PREVENT_EXTRA`, unbekannte Felder werden also
    schon am Transportrand abgewiesen. Die WERTE werden bewusst nicht hier,
    sondern feldgenau in `parse_settings_message()` geprüft — nur so gibt es
    präzise Meldungen (Feldpfad, Lexikon-Zeilennummer) statt generischer
    Schema-Fehler.
    """
    return value


def _strict_bool(value: Any) -> bool:
    """Strikter Boolean-Validator für Options-Schalter.

    `vol.Boolean()` bzw. `vol.Coerce(bool)` würden `"true"`, `"false"` und
    `1`/`0` stillschweigend umwandeln. Für Options-Schalter ist das eine
    stille Verhaltensänderung — deshalb akzeptiert dieser Validator
    ausschließlich echte JSON-Booleans.
    """
    if isinstance(value, bool):
        return value
    raise vol.Invalid(
        f"erwartet true oder false (Boolean), erhalten {type(value).__name__} {value!r}"
    )


def _strict_int(value: Any) -> int:
    """Strikter Ganzzahl-Validator (kein Coerce, Booleans sind keine Zahlen).

    `vol.Coerce(int)` würde `"1000"` und `1000.7` stillschweigend umwandeln.
    Für `audit_limit` ist das eine stille Verhaltensänderung — das Admin-Feld
    liefert echte JSON-Ganzzahlen, alles andere wird abgewiesen.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise vol.Invalid(f"erwartet eine ganze Zahl, erhalten {type(value).__name__} {value!r}")
    return value


# Feldgenaue Validierung eines `set_settings`-Payloads.
SETTINGS_SCHEMA = vol.Schema(
    {
        # Grenzen identisch zu config_flow.py/number.py (eine Quelle in const.py —
        # vorher drei divergierende Bounds, siehe
        # docs/concept-multi-unit-conversion-plan.md §3 Schritt 1).
        vol.Optional("daily_goal_ml"): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_DAILY_GOAL_ML, max=MAX_DAILY_GOAL_ML)
        ),
        vol.Optional("daily_reset_hour"): vol.All(vol.Coerce(int), vol.Range(min=0, max=23)),
        vol.Optional("person_display"): vol.All(str, vol.Length(max=MAX_PERSON_DISPLAY_LEN)),
        # Quick-Drinks: dieselben 4 Felder, die der Options-Flow schreibt
        # (config_flow.quick_drinks_from_user_input) — gleiche Repräsentation.
        vol.Optional("quick_drinks"): vol.All(
            [
                vol.Schema(
                    {
                        vol.Required("key"): vol.All(str, vol.Length(max=MAX_QUICK_DRINK_KEY_LEN)),
                        vol.Required("label"): vol.All(
                            str, vol.Length(max=MAX_QUICK_DRINK_LABEL_LEN)
                        ),
                        vol.Required("ml"): vol.All(
                            vol.Coerce(int), vol.Range(min=MIN_DRINK_ML, max=MAX_AMOUNT_ML)
                        ),
                        vol.Optional("icon", default=DEFAULT_QUICK_DRINK_ICON): str,
                    }
                )
            ],
            vol.Length(min=1),
        ),
        # Eigene Wellbeing-Bilder: optionale Map key -> URL/Pfad. Die
        # Normalisierung (nur erlaubte Keys/Formate) passiert in
        # `parse_settings_message` über `logic.normalize_wellbeing_images`.
        vol.Optional(WELLBEING_IMAGES_OPTION): dict,
        # Wohlbefinden-Bestätigung (REQ-HOM-114): STRIKT bool, kein Coerce —
        # `vol.Boolean()` würde "true"/1 akzeptieren und still umdeuten.
        vol.Optional(OPTION_WELLBEING_CONFIRM): _strict_bool,
        # Symptome (REQ-HOM-136): strikt bool / strikt int, kein Coerce.
        vol.Optional(OPTION_SYMPTOM_HIDE_DISCLAIMER): _strict_bool,
        vol.Optional(OPTION_SYMPTOM_ACTIVE_HOURS): vol.All(
            _strict_int,
            vol.Range(min=MIN_SYMPTOM_ACTIVE_HOURS, max=MAX_SYMPTOM_ACTIVE_HOURS),
        ),
        vol.Optional(OPTION_SYMPTOM_CUSTOM): list,
        # Katalog-Sichtbarkeit/Favoriten (REQ-HOM-136): reine Anzeige-Filter.
        vol.Optional(OPTION_SYMPTOM_HIDDEN): list,
        vol.Optional(OPTION_SYMPTOM_FAVORITES): list,
        # Panel-Disclaimer-Schalter (REQ-HOM-125): strikt bool, kein Coerce.
        vol.Optional(OPTION_LAB_HIDE_PANEL_DISCLAIMER): _strict_bool,
        vol.Optional("sys_threshold"): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_BP_VALUE, max=MAX_BP_VALUE)
        ),
        vol.Optional("dia_threshold"): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_BP_VALUE, max=MAX_BP_VALUE)
        ),
        # Retention: 0 = AUS (exakt bisheriges Verhalten, REQ-HOM-109).
        vol.Optional("retention_months"): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=MAX_RETENTION_MONTHS)
        ),
        vol.Optional(OPTION_ENABLE_SIDEBAR_PANEL): vol.Boolean(),
        vol.Optional(OPTION_AREAS): vol.Schema(
            {vol.Optional(area): vol.Boolean() for area in AREAS}
        ),
        # Audit-Log-Cap: strikt int, 0 = unbegrenzt, Obergrenze schützt vor
        # Zahlendrehern (das Log würde sonst unbegrenzt wachsen).
        vol.Optional(AUDIT_LIMIT_OPTION): vol.All(
            _strict_int, vol.Range(min=0, max=MAX_AUDIT_LIMIT)
        ),
        # Laborwerte-Einstellungen (REQ-HOM-122): Vertrag der Container-Typen.
        # Die konkreten Felder werden in `parse_settings_message` VOR dem
        # Schema-Lauf abgefangen und über `logic.normalize_lab_*` normalisiert
        # (unbekannte Marker/Kategorien fallen weg) — gleiches Muster wie bei
        # `wellbeing_images`; diese Einträge halten die Typen an einer Stelle
        # sichtbar und greifen, falls ein Feld doch bis zum Schema durchläuft.
        vol.Optional(OPTION_LAB_CUSTOM_MARKERS): list,
        # Nur Typ-Dokumentation: der Wert wird in `parse_settings_message`
        # VOR dem Schema-Lauf gepoppt und normalisiert (F7) — er darf das
        # Schema nie erreichen.
        vol.Optional(OPTION_LAB_DEFAULT_UNITS): dict,
        vol.Optional(OPTION_LAB_REF_OVERRIDES): dict,
        vol.Optional(OPTION_LAB_HIDDEN_CATEGORIES): list,
    }
)


# --- Reine Auflösungs-/Rechenfunktionen (HA-frei testbar) -------------------


def _registry_pair(item: Any) -> tuple[str | None, str | None]:
    """(unique_id, entity_id) eines Registry-Eintrags — Dict oder Objekt."""
    if isinstance(item, dict):
        return item.get("unique_id"), item.get("entity_id")
    return getattr(item, "unique_id", None), getattr(item, "entity_id", None)


def resolve_entity_ids(entries: Iterable[Any], entry_id: str) -> dict[str, str | None]:
    """Logische Schlüssel → echte `entity_id`, aufgelöst über den unique_id-Suffix.

    Reine Funktion: Nimmt die Registry-Einträge EINES Config-Entries und bildet
    jeden in `ENTITY_SUFFIXES` definierten Schlüssel auf `{entry_id}_{suffix}`
    ab. Nicht auflösbare Entities → `None` (die UI blendet sie aus, kein Crash).
    """
    by_unique_id: dict[str, str] = {}
    for item in entries:
        unique_id, entity_id = _registry_pair(item)
        if unique_id and entity_id:
            by_unique_id[unique_id] = entity_id
    return {
        logical: by_unique_id.get(f"{entry_id}_{suffix}")
        for logical, suffix in ENTITY_SUFFIXES.items()
    }


def pace_label(pace: dict[str, Any], today_ml: int, goal_ml: int) -> str | None:
    """UI-Pace-String aus dem `logic.hydration_pace`-Ergebnis (stabiler Vertrag).

    Das L2-Panel-JS liest `today.pace` als STRING mit den Werten
    `goal_reached` | `ahead` | `on_track` | `behind` (oder `None` ohne Ziel).
    `goal_reached` wird hier vergeben (`actual_ml >= goal_ml`), die Logik-Schicht
    liefert nur ahead/on_track/behind. Ohne (positives) Ziel → None.
    """
    if goal_ml <= 0:
        return None
    if today_ml >= goal_ml:
        return "goal_reached"
    status = pace.get("status")
    return status if isinstance(status, str) else None


def _as_int(value: Any, default: int) -> int:
    """Defensive Ganzzahl-Konvertierung (ungültig/fehlend → default)."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _round_or_none(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _wellbeing_state(key: Any) -> dict | None:
    """Zustandseintrag (label/emoji) zu einem Wohlbefinden-Key."""
    for state in WELLBEING_STATES:
        if state["key"] == key:
            return state
    return None


def normalize_undo_kind(kind: Any) -> str | None:
    """Freies `kind` → kanonisches Undo-Ziel (None = unbekannt/ungültig).

    Akzeptiert die Service-Aliase (`drink`/`drinks` → Getränke,
    `blood_pressure` → Blutdruck, `wellbeing` → Wohlbefinden) und behandelt
    fehlend/leer wie Getränke (Rückwärtskompatibilität zur bisherigen
    Service-Semantik).
    """
    if kind is None or kind == "":
        return UNDO_DRINK
    if not isinstance(kind, str):
        return None
    return _UNDO_ALIASES.get(kind.strip().lower())


def user_id_of(connection: Any) -> str | None:
    """HA-User-ID einer WebSocket-Verbindung (None, wenn anonym/nicht verfügbar)."""
    user = getattr(connection, "user", None)
    uid = getattr(user, "id", None)
    return str(uid) if uid else None


# --- Aufbau der Antwort-Payloads -------------------------------------------


def list_persons(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Alle konfigurierten Personen für die Mehr-Personen-Übersicht.

    `person_slug` ist der STABILE Deep-Link-Anker (`entry.data["person"]`) und
    `areas` die aktivierten Feature-Flächen — beides additiv zum bestehenden
    Vertrag (entry_id/display_name/device_id).
    """
    try:
        entries = hass.config_entries.async_entries(DOMAIN)
    except Exception:  # noqa: BLE001 - Config-Entries-API defensiv
        _LOGGER.exception("Health-O-Mat: Config-Entries nicht lesbar")
        return []
    persons = [
        {
            "entry_id": entry.entry_id,
            "display_name": effective_person(entry),
            "device_id": _device_id(hass, entry.entry_id),
            "person_slug": entry.data.get("person", ""),
            "areas": active_areas(getattr(entry, "options", None)),
        }
        for entry in entries
    ]
    persons.sort(key=lambda person: person["display_name"].lower())
    return persons


def build_panel_data(hass: HomeAssistant, entry_id: str, now: datetime) -> dict[str, Any] | None:
    """Antwort-Payload für `health_o_mat/panel_data`.

    `None` = unbekannte oder nicht geladene `entry_id` (Aufrufer sendet dann
    einen WS-Fehler). Alle Werte stammen aus dem Store bzw. den HA-freien
    `logic`-Funktionen — kein Zweit-Datenmodell.
    """
    entry = _runtime_entry(hass, entry_id)
    if entry is None:
        return None
    store = _store(hass)
    # Aktive Sicht: voided Einträge erscheinen weder in today/bp/wellbeing noch
    # in der Undo-Verfügbarkeit (M2a). Rohdaten bleiben dem Schreibpfad/Backup
    # vorbehalten.
    data = store.active_entry(entry_id) if store is not None else {}

    options = getattr(entry, "options", None) or {}
    reset_hour = _as_int(options.get("daily_reset_hour"), 0)
    goal_ml = _goal_ml(entry)

    drinks = data.get("drinks") or []
    readings = _sorted_readings(data.get("readings") or [])
    sums = logic.today_sums(drinks, now, hour=reset_hour)
    today_ml = int(sums["total_ml"])
    y_start, y_end = logic.yesterday_window(now, hour=reset_hour)
    yesterday_ml = int(logic.window_sums(drinks, y_start, y_end)["total_ml"])
    pace = logic.hydration_pace(drinks, now, goal_ml, hour=reset_hour)

    return {
        "entry_id": entry_id,
        "person": effective_person(entry),
        "person_slug": entry.data.get("person", ""),
        "areas": active_areas(options),
        # Stabiler Service-Anker für Karten-Schreibzugriffe: `get_runtime_data`
        # matcht Service-Calls gegen `entry.data["person"]`, NICHT gegen den
        # Anzeigenamen (`person` kann per `options.person_display` abweichen).
        "person_anchor": entry.data.get("person", ""),
        "goal_ml": goal_ml,
        "reset_hour": reset_hour,
        "today": {
            "ml": today_ml,
            "percent": round(today_ml / goal_ml * 100, 1) if goal_ml > 0 else 0.0,
            "count": int(sums["count"]),
            "breakdown": dict(sums["breakdown"]),
            "yesterday_ml": yesterday_ml,
            # String-Label (stabiler UI-Vertrag) + additive Detailwerte aus
            # `logic.hydration_pace` (neue Keys, nichts Bestehendes umbenannt).
            "pace": pace_label(pace, today_ml, goal_ml),
            "expected_ml": pace["expected_ml"],
            "delta_ml": pace["delta_ml"],
            "forecast_ml": pace["forecast_ml"],
        },
        # Additiv: Undo-Verfügbarkeit, damit die UI den Button deaktivieren
        # kann, statt einen Service-/WS-Fehler ("keine Getränke") auszulösen.
        # `data` ist die aktive Sicht — voided Einträge zählen hier nicht (M2a).
        "undo": {
            "drink": bool(data.get("drinks")),
            "blood_pressure": bool(readings),
        },
        "bp": _bp_block(entry, readings, now),
        "wellbeing": _wellbeing_block(data, entry),
        # Additiv (REQ-HOM-136): Gesamtleiste + Katalog + Verlauf. Bei
        # deaktiviertem Bereich ein leerer Block statt eines Sonderfalls im
        # Frontend.
        "symptoms": (
            _symptoms_block(entry, data, now)
            if active_areas(options).get(AREA_SYMPTOMS)
            else _empty_symptoms_block()
        ),
        # Additiv (REQ-HOM-122): alle Kategorien + effektiven Marker (Katalog +
        # Custom) mit letztem aktivem Wert, Referenzbereich und Verlauf. Nur
        # wenn die Lab-Fläche aktiv ist — sonst leerer Block statt Sonderfall
        # im Frontend.
        "labs": (
            _labs_block(entry, store, now)
            if active_areas(options).get(AREA_LABS)
            else {"categories": [], "markers": {}}
        ),
        # Additiv: die vollständige Skala inkl. eigener Bilder, damit Karte und
        # Panel dieselbe Quelle nutzen (Label/Emoji/Bild je Key).
        "wellbeing_scale": logic.wellbeing_scale(_wellbeing_images(entry)),
        # Additiv: die konfigurierten Quick-Drinks, damit Karte und Editor die
        # Auswahl kennen, ohne das admin-only `get_settings` aufzurufen.
        "quick_drinks": _quick_drinks(entry),
        # Additiv (REQ-HOM-114): Bestätigung vor der Übernahme einer
        # Wohlbefinden-Meldung — der Detail-Tab braucht die Option, ohne das
        # admin-only `get_settings` aufzurufen.
        OPTION_WELLBEING_CONFIRM: bool(options.get(OPTION_WELLBEING_CONFIRM, False)),
        # Additiv (REQ-HOM-125): Disclaimer-Zustand für den Lab-Tab — NICHT über
        # das admin-only `get_settings`, sonst wäre er für Nicht-Admins leer.
        OPTION_LAB_HIDE_PANEL_DISCLAIMER: bool(
            options.get(OPTION_LAB_HIDE_PANEL_DISCLAIMER, False)
        ),
        "entities": entity_ids_for_entry(hass, entry_id),
    }


def _bp_block(entry: Any, readings: list[dict], now: datetime) -> dict[str, Any]:
    """Blutdruck-Block: letzte Messung, 7-Tage-Mittel, Kategorie, Warnung, Verlauf."""
    last = readings[-1] if readings else None
    sys_value = last.get("sys") if last else None
    dia_value = last.get("dia") if last else None
    return {
        "sys": sys_value,
        "dia": dia_value,
        "pulse": last.get("pulse") if last else None,
        "at": last.get("ts") if last else None,
        "avg7": {
            "sys": _round_or_none(logic.avg_over_window(readings, "sys", now)),
            "dia": _round_or_none(logic.avg_over_window(readings, "dia", now)),
            "pulse": _round_or_none(logic.avg_over_window(readings, "pulse", now)),
        },
        "category": logic.bp_category(sys_value, dia_value) if last else None,
        "warning": _above_threshold(entry, sys_value, dia_value),
        "entries": [dict(reading) for reading in readings[-BP_ENTRIES_LIMIT:]],
    }


def _above_threshold(entry: Any, systolic: Any, diastolic: Any) -> bool:
    """True if the given (latest) reading reaches or exceeds a threshold."""
    if systolic is None and diastolic is None:
        return False
    sys_threshold = _runtime_int(entry, "sys_threshold", DEFAULT_SYS_THRESHOLD)
    dia_threshold = _runtime_int(entry, "dia_threshold", DEFAULT_DIA_THRESHOLD)
    return _at_or_above(systolic, sys_threshold) or _at_or_above(diastolic, dia_threshold)


def _at_or_above(value: Any, threshold: int) -> bool:
    """Defensive `>=` comparison (None/invalid → False).

    Deliberate behaviour change (O-5 = A): the panel/card warning now uses the
    same boundary as the binary sensor (`binary_sensor.py`, `>=`). The
    hypertension guideline reads the threshold as "from 140/90 mmHg on", so
    exactly 140/90 already counts as elevated. The previous `>` comparison
    made panel and binary sensor disagree on the boundary itself.
    """
    if value is None:
        return False
    try:
        return int(value) >= int(threshold)
    except (TypeError, ValueError):
        return False


def _wellbeing_images(entry: Any) -> dict[str, str]:
    """Normalisierte eigene Wellbeing-Bilder aus den Entry-Options."""
    options = getattr(entry, "options", None) or {}
    return logic.normalize_wellbeing_images(options.get(WELLBEING_IMAGES_OPTION))


def _wellbeing_block(data: dict, entry: Any = None) -> dict[str, Any]:
    """Wohlbefinden-Block: letzte Meldung (Key/Label/Emoji/Bild) + Verlauf."""
    current = data.get("wellbeing") or {}
    key = current.get("status") or None
    state = _wellbeing_state(key) or {}
    images = _wellbeing_images(entry) if entry is not None else {}
    return {
        "key": key,
        "label": state.get("label"),
        "emoji": state.get("emoji"),
        "image": images.get(key),
        "at": current.get("ts") or None,
        # Rein additiv (REQ-HOM-112): numerischer Score zur aktuellen Meldung.
        "score": logic.wellbeing_score(key),
        "scale_max": len(WELLBEING_STATES),
        "history": _wellbeing_history(data.get("wellbeing_history"), images),
    }


def _wellbeing_history(items: Any, images: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Letzte Meldungen des Verlaufs, angereichert mit Label/Emoji/Bild."""
    if not isinstance(items, list):
        return []
    images = images or {}
    history: list[dict[str, Any]] = []
    for item in items[-WELLBEING_HISTORY_LIMIT:]:
        if not isinstance(item, dict):
            continue
        key = item.get("status")
        if not key:
            continue
        state = _wellbeing_state(key) or {}
        history.append(
            {
                "key": key,
                "label": state.get("label"),
                "emoji": state.get("emoji"),
                "image": images.get(key),
                # Rein additiv (REQ-HOM-112): Score je Verlaufseintrag.
                "score": logic.wellbeing_score(key),
                "ts": item.get("ts"),
            }
        )
    return history


# --- Symptome (REQ-HOM-136) ------------------------------------------------

# Obergrenze des Symptom-Verlaufs im `panel_data`-Block (Payload-Grenze N-1,
# gleiche Regel wie `HISTORY_ATTRIBUTE_LIMIT`).
SYMPTOM_HISTORY_LIMIT = 100


def _symptom_catalog_order(symptoms: Mapping[str, dict], picker_order: list[str]) -> list[str]:
    """Katalog-Keys in Anzeige-Reihenfolge, aber VOLLSTÄNDIG.

    `picker_order` enthält nur die sichtbaren Keys (Favoriten zuerst). Für die
    Panel-Daten brauchen wir zusätzlich die ausgeblendeten, damit die UI den
    Ausblend-Zustand darstellen kann und Historien-Namen auflösbar bleiben —
    die kommen hinter die sichtbaren, in ihrer ursprünglichen Reihenfolge.
    """
    ordered = [key for key in picker_order if key in symptoms]
    ordered.extend(key for key in symptoms if key not in ordered)
    return ordered


def _symptom_label(symptom_key: Any, symptoms: Mapping[str, dict]) -> str | None:
    """Anzeigename eines Symptoms (Katalog/Custom) für Panel und Karte."""
    definition = symptoms.get(str(symptom_key or ""))
    if not isinstance(definition, Mapping):
        return None
    return definition.get("name_de") or definition.get("name") or definition.get("name_en")


def _symptoms_block(entry: Any, data: dict, now: datetime) -> dict[str, Any]:
    """Symptom-Block für `panel_data` (REQ-HOM-136) — kein Zweit-Datenmodell.

    Enthält den effektiven Katalog (Katalog + Custom), die Gesamtleiste
    (Tagesbelastung, 7-Tage-Trend, aktive Symptome), die Häufigkeit der letzten
    30 Tage und die letzten `SYMPTOM_HISTORY_LIMIT` Ereignisse. Werte stammen
    ausschließlich aus der aktiven Store-Sicht; voided Einträge werden nie
    sichtbar.
    """
    options = getattr(entry, "options", None) or {}
    custom = options.get(OPTION_SYMPTOM_CUSTOM)
    # `symptoms` is the RESOLUTION view (labels for existing history); the
    # picker order comes from the DISPLAY view. Keeping them apart is what lets
    # a hidden symptom keep its name in the history.
    symptoms = logic.effective_symptoms(custom)
    picker_order = logic.symptom_picker_options(
        custom, options.get(OPTION_SYMPTOM_HIDDEN), options.get(OPTION_SYMPTOM_FAVORITES)
    )
    hidden_keys = set(logic.normalize_symptom_hidden(options.get(OPTION_SYMPTOM_HIDDEN), custom))
    favorite_keys = set(
        logic.normalize_symptom_favorites(options.get(OPTION_SYMPTOM_FAVORITES), custom)
    )
    entries = data.get("symptom_entries") or []
    active_hours = logic.symptom_active_hours_from_options(options)
    reset_hour = _as_int(options.get("daily_reset_hour"), 0)

    # Sortierung auf dem INSTANT, nicht lexikografisch auf dem String:
    # `…+02:00` und `…Z` beschreiben denselben Moment trotz abweichender
    # Zeichenfolge (Offset-/DST-Falle, siehe `_history_instant`).
    history: list[dict[str, Any]] = []
    for item in sorted(
        (item for item in entries if isinstance(item, Mapping)),
        key=symptom_chrono_key,
        reverse=True,
    )[:SYMPTOM_HISTORY_LIMIT]:
        history.append(
            {
                "id": item.get("id"),
                "ts": item.get("ts"),
                "symptom_key": item.get("symptom_key"),
                "symptom_label": _symptom_label(item.get("symptom_key"), symptoms),
                "intensity": item.get("intensity"),
                "note": item.get("note"),
                "src": item.get("src"),
            }
        )

    return {
        "scale_min": SYMPTOM_INTENSITY_MIN,
        "scale_max": SYMPTOM_INTENSITY_MAX,
        "active_window_hours": active_hours,
        # The catalog is ordered for the PICKER (favorites first, hidden last);
        # every entry still carries its name so history labels resolve, and
        # `hidden`/`favorite` let the UI render the curation state.
        "catalog": [
            {
                "key": key,
                "name": symptoms[key].get("name_de") or symptoms[key].get("name"),
                "name_en": symptoms[key].get("name_en") or symptoms[key].get("name"),
                "icon": symptoms[key].get("icon"),
                "is_custom": bool(symptoms[key].get("is_custom")),
                "hidden": key in hidden_keys,
                "favorite": key in favorite_keys,
            }
            for key in _symptom_catalog_order(symptoms, picker_order)
        ],
        "picker": picker_order,
        "today": logic.symptom_day_load(entries, now, hour=reset_hour),
        "trend": logic.symptom_trend(entries, now),
        "active": logic.symptom_active(entries, now, active_hours),
        "frequency": logic.symptom_frequency(entries, now, 30),
        "history": history,
        "hide_disclaimer": bool(options.get(OPTION_SYMPTOM_HIDE_DISCLAIMER, False)),
    }


def _empty_symptoms_block() -> dict[str, Any]:
    """Leerer Symptom-Block für deaktivierte Bereiche (kein Sonderfall im UI)."""
    return {
        "scale_min": SYMPTOM_INTENSITY_MIN,
        "scale_max": SYMPTOM_INTENSITY_MAX,
        "active_window_hours": logic.symptom_active_hours_from_options(None),
        "catalog": [],
        "picker": [],
        "today": {"load": 0, "episodes": 0, "max_intensity": 0, "by_symptom": {}},
        "trend": None,
        "active": [],
        "frequency": {},
        "history": [],
        "hide_disclaimer": False,
    }


# --- Laborwerte (REQ-HOM-122) ----------------------------------------------

# Obergrenze des Verlaufs je Marker im `panel_data`-Block (Payload-Grenze N-1).
_LAB_HISTORY_LIMIT = 14


def _last_report(store: Any, entry_id: str) -> dict[str, Any]:
    """Bericht mit dem neuesten gemeinsamen Zeitpunkt (§6.2).

    „Bericht" = alle aktiven Marker, deren neuester aktiver Wert denselben
    Instant trägt (Offset-Schreibweisen zählen zusammen). ``report_ref`` ist der
    erste nicht-leere Tag dieses Berichts — die Verwerfen-Aktion (§6.5) sendet
    ihn mit, damit nur genau dieser Bericht getroffen wird.
    """
    empty = {"ts": None, "marker_keys": [], "report_ref": None}
    if store is None:
        return empty
    newest: dict[str, dict] = {}
    for reading in store.active_lab_readings(entry_id):
        key = reading.get("marker_key")
        if not key:
            continue
        current = newest.get(key)
        if current is None or lab_reading_chrono_key(reading) > lab_reading_chrono_key(current):
            newest[key] = reading
    if not newest:
        return empty
    latest_instant = max(lab_reading_chrono_key(item)[0] for item in newest.values())
    members = [
        item for item in newest.values() if lab_reading_chrono_key(item)[0] == latest_instant
    ]
    anchor = max(members, key=lab_reading_chrono_key)
    report_ref = next((item.get("report_ref") for item in members if item.get("report_ref")), None)
    return {
        "ts": anchor.get("ts"),
        "marker_keys": sorted(str(item.get("marker_key")) for item in members),
        "report_ref": report_ref,
    }


def _labs_block(entry: Any, store: Any, now: datetime) -> dict[str, Any]:
    """Labor-Block für `panel_data` (REQ-HOM-122) — kein Zweit-Datenmodell.

    Enthält ALLE Kategorien (inkl. `hidden`-Flag) und ALLE effektiven Marker
    (Katalog + Custom), damit Card/Panel ohne weiteren WS-Request filtern,
    sortieren und den Warn-Status berechnen können (§7.3 der Spec). Werte
    kommen ausschließlich aus der AKTIVEN Store-Sicht (`last_active_lab_reading`
    / `active_lab_readings`) — voided Einträge werden nie sichtbar.
    """
    options = getattr(entry, "options", None) or {}
    custom_markers = options.get(OPTION_LAB_CUSTOM_MARKERS)
    ref_overrides = logic.normalize_lab_ref_overrides(options.get(OPTION_LAB_REF_OVERRIDES))
    hidden = set(logic.normalize_lab_hidden_categories(options.get(OPTION_LAB_HIDDEN_CATEGORIES)))
    # Einmal vor der Marker-Schleife (F7 / §7.1): Overrides der Anzeige-Einheiten,
    # validiert gegen die effektiven (Katalog- und Custom-)Marker.
    display_defaults = logic.normalize_lab_default_units(
        options.get(OPTION_LAB_DEFAULT_UNITS), custom_markers
    )

    # `name` bleibt die deutsche Anzeige (Abwärtskompatibilität); `name_de`/
    # `name_en` erlauben Card und Panel die sprachabhängige Darstellung.
    categories = [
        {
            "key": category["key"],
            "name": category["name_de"],
            "name_de": category["name_de"],
            "name_en": category.get("name_en") or category["name_de"],
            "hidden": category["key"] in hidden,
        }
        for category in LAB_CATEGORIES
    ]

    markers: dict[str, Any] = {}
    for marker_key, marker_def in logic.effective_lab_markers(custom_markers).items():
        overrides_for_marker = None if marker_def.get("is_custom") else ref_overrides
        ref_min, ref_max = logic.resolve_lab_reference(marker_key, marker_def, overrides_for_marker)
        last = store.last_active_lab_reading(entry.entry_id, marker_key) if store else None
        # NB-1: Der Verlauf ist chronologisch (aufsteigend) sortiert — die
        # Einfüge-Reihenfolge ist bei nachgetragenen Befunden nicht chronologisch.
        history_items = (
            sorted(
                store.active_lab_readings(entry.entry_id, marker_key=marker_key),
                key=lab_reading_chrono_key,
            )[-_LAB_HISTORY_LIMIT:]
            if store
            else []
        )
        value = last.get("value") if last else None
        name_de = marker_def.get("name_de") or marker_def.get("name") or marker_key
        allowed_units = logic.lab_allowed_units(marker_def)
        markers[marker_key] = {
            "category": marker_def.get("category"),
            "name": marker_def.get("name") or name_de,
            "name_de": name_de,
            "name_en": marker_def.get("name_en") or name_de,
            "unit": marker_def.get("canonical_unit"),
            # Additiv (REQ-HOM-123): Alt-Einheiten fürs Einheiten-Dropdown.
            # Katalog: `alt_units`; Custom: die `alt_units`-Map.
            "alt_units": dict(marker_def.get("alt_units") or {}),
            # Additiv (§7.1): aufgelöste Anzeige-Einheit + alle zulässigen
            # Einheiten (kanonisch zuerst, deterministisch) für die UI-Selects.
            "default_unit": logic.resolve_lab_display_unit(
                marker_key, marker_def, display_defaults
            ),
            "allowed_units": allowed_units,
            # REQ-HOM-133 (#73): Vorwarnung in der Eingabe-UI — der Server
            # lehnt eine leere Einheit bei diesen Markern mit `unit_required` ab.
            "require_explicit_unit": bool(marker_def.get("require_explicit_unit")),
            "ref_min": ref_min,
            "ref_max": ref_max,
            "is_custom": bool(marker_def.get("is_custom")),
            "value": value,
            "ts": last.get("ts") if last else None,
            "in_range": logic.lab_marker_in_range(value, ref_min, ref_max),
            "reported_value": last.get("reported_value") if last else None,
            "reported_unit": last.get("reported_unit") if last else None,
            "report_ref": last.get("report_ref") if last else None,
            "history": [
                {"ts": item.get("ts"), "value": item.get("value")} for item in history_items
            ],
        }

    return {
        "categories": categories,
        "markers": markers,
        "last_report": _last_report(store, entry.entry_id),
    }


# --- HA-Zugriffe (defensiv) -------------------------------------------------


def _runtime_entry(hass: HomeAssistant, entry_id: str) -> Any | None:
    """Config-Entry einer LAUFENDEN Person (None = unbekannt/nicht geladen)."""
    registry = hass.data.get(DOMAIN)
    if not isinstance(registry, dict):
        return None
    info = registry.get(entry_id)
    if not isinstance(info, dict) or "coordinator" not in info:
        return None
    try:
        return hass.config_entries.async_get_entry(entry_id)
    except Exception:  # noqa: BLE001 - Config-Entries-API defensiv
        _LOGGER.exception("Health-O-Mat: Config-Entry %s nicht lesbar", entry_id)
        return None


def _store(hass: HomeAssistant) -> Any | None:
    """Shared-Store (None, wenn die Integration noch nicht geladen ist)."""
    registry = hass.data.get(DOMAIN)
    if not isinstance(registry, dict):
        return None
    shared = registry.get("shared")
    if not isinstance(shared, dict):
        return None
    return shared.get("store")


def _registry(hass: HomeAssistant) -> dict[str, Any]:
    """Runtime-Registry der Integration (leer, wenn nicht geladen)."""
    registry = hass.data.get(DOMAIN)
    return registry if isinstance(registry, dict) else {}


def _coordinator(hass: HomeAssistant, entry_id: str) -> Any | None:
    """Coordinator einer geladenen Person (None = unbekannt/nicht geladen)."""
    info = _registry(hass).get(entry_id)
    if isinstance(info, dict):
        return info.get("coordinator")
    return None


def _entry_ready(hass: HomeAssistant, entry_id: str) -> bool:
    """True, wenn `entry_id` zu einer geladenen Person mit Coordinator gehört."""
    return _coordinator(hass, entry_id) is not None


def _entry_options(hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
    """`entry.options` einer geladenen Person (leeres Dict wenn unbekannt)."""
    entry = _runtime_entry(hass, entry_id)
    options = getattr(entry, "options", None) if entry is not None else None
    return dict(options) if isinstance(options, Mapping) else {}


def _send_entry_error(connection: Any, msg: dict[str, Any], entry_id: str) -> None:
    """Sauberer WS-Fehler für eine unbekannte/nicht geladene Person."""
    connection.send_error(
        msg["id"],
        ERR_NOT_FOUND,
        f"Unbekannte oder nicht geladene Person: {entry_id}",
    )


async def _ui_store(hass: HomeAssistant) -> HealthOMatUiStore:
    """Per-User-UI-Store lazily anlegen/laden (idempotent, pro Prozess einmal)."""
    shared = shared_data(hass)
    store = shared.get(UI_STORE_MARKER)
    if store is None:
        store = HealthOMatUiStore(hass)
        shared[UI_STORE_MARKER] = store
    if not shared.get(UI_STORE_LOADED_MARKER):
        await store.async_load()
        shared[UI_STORE_LOADED_MARKER] = True
    return store


def _device_id(hass: HomeAssistant, entry_id: str) -> str | None:
    """Device-ID des Personen-Devices (None, wenn nicht vorhanden)."""
    if dr is None:  # pragma: no cover - nur ohne Device-Registry
        return None
    try:
        devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)
    except Exception:  # noqa: BLE001 - Device-Registry optional/versionsabhängig
        return None
    return devices[0].id if devices else None


def entity_ids_for_entry(hass: HomeAssistant, entry_id: str) -> dict[str, str | None]:
    """Logische Schlüssel → `entity_id` für einen Config-Entry (Registry-Lookup)."""
    if er is None:  # pragma: no cover - nur ohne Entity-Registry
        return dict.fromkeys(ENTITY_SUFFIXES)
    try:
        entries = er.async_entries_for_config_entry(er.async_get(hass), entry_id)
    except Exception:  # noqa: BLE001 - Entity-Registry optional/versionsabhängig
        _LOGGER.exception("Health-O-Mat: Entity-Registry nicht lesbar")
        return dict.fromkeys(ENTITY_SUFFIXES)
    return resolve_entity_ids(entries, entry_id)


def _sorted_readings(readings: Iterable[dict]) -> list[dict]:
    """Messungen nach Zeitstempel sortiert (ungültige ts sortieren nach vorn)."""
    return sorted(
        (reading for reading in readings if isinstance(reading, dict)),
        key=lambda reading: str(reading.get("ts") or ""),
    )


def _goal_ml(entry: Any) -> int:
    """Tagesziel in ml: Runtime-Spiegel, sonst Options, sonst Default."""
    runtime_goal = getattr(getattr(entry, "runtime_data", None), "daily_goal_ml", None)
    if runtime_goal:
        return _as_int(runtime_goal, DEFAULT_DAILY_GOAL_ML)
    options = getattr(entry, "options", None) or {}
    return _as_int(options.get("daily_goal_ml"), DEFAULT_DAILY_GOAL_ML)


def _runtime_int(entry: Any, attribute: str, default: int) -> int:
    """Ganzzahliger Runtime-Wert (z. B. BP-Schwelle) mit Default."""
    value = getattr(getattr(entry, "runtime_data", None), attribute, None)
    return default if value is None else _as_int(value, default)


def _audit_limit(hass: HomeAssistant, entry_id: str) -> int:
    """Audit-Cap der Person aus `entry.options` (Default 1000, 0 = unbegrenzt)."""
    entry = _runtime_entry(hass, entry_id)
    options = getattr(entry, "options", None) if entry is not None else None
    return logic.audit_limit_from_options(options)


def parse_entry_ts(value: Any, now: datetime) -> str | None:
    """Optionales WS-Feld `ts` validieren (REQ-HOM-120).

    ``None`` = kein Zeitpunkt übergeben (Aufrufer setzt "jetzt").
    ``ValueError`` bei ungültigem, zu neuem oder vor 1900 liegendem Wert.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    parsed = logic.parse_entry_timestamp(value, now=now)
    if parsed is None:
        raise ValueError(logic.build_error("invalid_ts", {"value": value})["message"])
    return parsed.isoformat()


# --- Historie / Korrekturen (REQ-HOM-115) -----------------------------------

# `list_history`-Fenster: die drei Bestands-Kinds bleiben ohne `limit`
# unbegrenzt (kein Bruch für Bestands-Clients), Laborwerte sind mengenmäßig
# groß und bekommen deshalb einen Default. Jedes explizit gesetzte `limit`
# über dem Cap wird abgelehnt statt still gekappt (O-4).
HISTORY_LAB_DEFAULT_LIMIT: int = 200
HISTORY_LIMIT_MAX: int = 1000


def _history_instant(value: Any) -> datetime | None:
    """ISO-Zeitstempel → UTC-Instant (``None`` = nicht interpretierbar).

    Verglichen wird auf dem INSTANT, nicht lexikografisch auf dem String:
    ``…+02:00`` und ``…Z`` beschreiben denselben Moment trotz abweichender
    Zeichenfolge (Offset-/DST-Falle, RVW-08).
    """
    parsed = logic.parse_entry_timestamp(value)
    return parsed.astimezone(UTC) if parsed is not None else None


def _history_item(
    kind: str, item: Mapping[str, Any], *, include_report_ref: bool = False
) -> dict[str, Any]:
    """Einen Roh-Eintrag auf den stabilen History-Vertrag abbilden.

    Immer enthalten: `id`, `ts`, `created_at`, `voided_at`, `voided_by`,
    `void_reason` — plus die typischen Felder des jeweiligen Ziels. Fehlende
    Felder werden zu `None` (kein KeyError bei Altbeständen).

    `report_ref` (Laborwert) ist personenbezogen sensibel und wird nur auf
    ausdrückliche Anforderung (`include_report_ref`) mitgeliefert.
    """
    entry: dict[str, Any] = {
        "id": item.get("id"),
        "ts": item.get("ts"),
        "created_at": item.get("created_at"),
        "voided_at": item.get("voided_at"),
        "voided_by": item.get("voided_by"),
        "void_reason": item.get("void_reason"),
    }
    if kind == UNDO_DRINK:
        entry.update(
            ml=item.get("ml"),
            type=item.get("type"),
            src=item.get("src"),
        )
    elif kind == UNDO_BLOOD_PRESSURE:
        entry.update(
            sys=item.get("sys"),
            dia=item.get("dia"),
            pulse=item.get("pulse"),
            note=item.get("note"),
            src=item.get("src"),
        )
    elif kind == logic.HISTORY_KIND_LAB:
        entry.update(
            marker_key=item.get("marker_key"),
            value=item.get("value"),
            unit=item.get("unit"),
            reported_value=item.get("reported_value"),
            reported_unit=item.get("reported_unit"),
        )
        if include_report_ref:
            entry["report_ref"] = item.get("report_ref")
    elif kind == logic.HISTORY_KIND_SYMPTOMS:
        entry.update(
            symptom_key=item.get("symptom_key"),
            intensity=item.get("intensity"),
            note=item.get("note"),
            src=item.get("src"),
        )
    else:  # wellbeing
        entry.update(key=item.get("key"))
    return entry


def build_history(
    store: Any,
    entry_id: str,
    kind: str,
    include_voided: bool = False,
    *,
    since: datetime | None = None,
    offset: int = 0,
    limit: int | None = None,
    include_report_ref: bool = False,
) -> tuple[list[dict[str, Any]], bool]:
    """Roh-Historie einer Person für ein Ziel, neueste zuerst (+ ``has_more``).

    Liest bewusst die ROHLISTE (`store.entry`), nicht die aktive Sicht: nur so
    sind gelöschte Einträge inkl. `voided_at`/`voided_by`/`void_reason`
    nachvollziehbar. `include_voided=False` (Default) filtert sie heraus.

    Filter/Sortierung laufen auf dem UTC-Instant (`since` inklusive), damit
    Offset- und DST-Varianten desselben Moments gleich behandeln; `offset`
    und `limit` bilden danach ein deterministisches Fenster. `has_more` ist
    nur bei gesetztem `limit` aussagekräftig (sonst ``False``).
    """
    list_name = logic.HISTORY_LIST_BY_KIND[kind]
    raw = store.entry(entry_id) if store is not None else {}
    items = raw.get(list_name) if isinstance(raw, dict) else None
    if not isinstance(items, list):
        return [], False
    selected = [
        item
        for item in items
        if isinstance(item, Mapping) and (include_voided or not item.get("voided_at"))
    ]
    if since is not None:
        since_instant = since.astimezone(UTC)
        # Inklusiv (`>=`): `since` ist eine Untergrenze, kein exklusiver Cut.
        # Einträge ohne interpretierbaren Zeitstempel können die Grenze nicht
        # belegen und fallen im Filter heraus.
        selected = [
            item
            for item in selected
            if (instant := _history_instant(item.get("ts"))) is not None
            and instant >= since_instant
        ]
    selected.sort(
        key=lambda item: (
            _history_instant(item.get("ts")) or datetime.min.replace(tzinfo=UTC),
            str(item.get("created_at") or ""),
        ),
        reverse=True,
    )
    total = len(selected)
    window = selected[max(offset, 0) :]
    if limit is not None:
        window = window[: max(limit, 0)]
    has_more = limit is not None and total > max(offset, 0) + limit
    return (
        [_history_item(kind, item, include_report_ref=include_report_ref) for item in window],
        has_more,
    )


# --- WebSocket-Kommandos ----------------------------------------------------


def _require_exactly_one_import_source(value: dict[str, Any]) -> dict[str, Any]:
    """Schema-Nachprüfung (#72): genau `filename` **oder** `content`, nie beides.

    ``vol.Exclusive`` allein weist nur „beides" ab; „keines" muss die
    Nachprüfung übernehmen, damit HA ein sauberes ``invalid_format`` liefert.
    """
    has_filename = bool(str(value.get("filename") or "").strip())
    has_content = isinstance(value.get("content"), str) and value.get("content") != ""
    if has_filename == has_content:
        raise vol.Invalid("Genau eines von 'filename' oder 'content' angeben")
    return value


async def async_register_ws_api(hass: HomeAssistant) -> None:
    """Registriert die Kommandos genau EINMAL pro HA-Prozess (idempotent).

    Registrierung in der expliziten Form (`async_register_command` mit
    Handler + Schema) statt per Dekorator: so bleibt dieses Modul auch ohne
    importierbare WebSocket-Komponente ladbar. `async_response` wrappt die
    Coroutinen in den vom WS-Dispatcher erwarteten (synchronen) Handler.
    """
    if websocket_api is None:  # pragma: no cover - nur ohne WS-Komponente
        _LOGGER.warning("Health-O-Mat: WebSocket-Komponente fehlt — Karte ohne Live-Daten")
        return
    shared = shared_data(hass)
    if shared.get(WS_MARKER):
        return

    def _schema(command: str, extra: dict[Any, Any]) -> Any:
        return websocket_api.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {vol.Required("type"): command, **extra}
        )

    commands: tuple[tuple[str, Any, dict[Any, Any]], ...] = (
        (COMMAND_LIST_PERSONS, websocket_list_persons, {}),
        (COMMAND_PANEL_DATA, websocket_panel_data, {vol.Required("entry_id"): str}),
        (
            COMMAND_BOOK_DRINK,
            websocket_book_drink,
            {
                vol.Required("entry_id"): str,
                vol.Required("ml"): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_DRINK_ML, max=MAX_AMOUNT_ML)
                ),
                vol.Optional("drink_type"): str,
                vol.Optional("ts"): str,
            },
        ),
        (
            COMMAND_UNDO_LAST,
            websocket_undo_last,
            {vol.Required("entry_id"): str, vol.Optional("kind"): str},
        ),
        (
            COMMAND_LIST_HISTORY,
            websocket_list_history,
            {
                vol.Required("entry_id"): str,
                vol.Required("kind"): str,
                vol.Optional("include_voided", default=False): _strict_bool,
                # Pagination: `limit` ist explizit auf den Cap begrenzt —
                # Über-Cap-Werte werden als `invalid_format` abgewiesen (kein
                # stilles Kappen). `limit=None` (fehlend) bleibt "unbegrenzt".
                vol.Optional("limit"): vol.All(
                    _strict_int, vol.Range(min=1, max=HISTORY_LIMIT_MAX)
                ),
                vol.Optional("offset", default=0): vol.All(_strict_int, vol.Range(min=0)),
                vol.Optional("since"): str,
                vol.Optional("include_report_ref", default=False): _strict_bool,
            },
        ),
        # Eintrags-ID bewusst als `item_id`: das Feld `id` ist im
        # HA-WS-Protokoll die Message-ID (BASE_COMMAND_MESSAGE_SCHEMA, strikt
        # int) — eine Eintrags-UUID kann dort nicht reisen.
        (
            COMMAND_VOID_ENTRY,
            websocket_void_entry,
            {
                vol.Required("entry_id"): str,
                vol.Required("kind"): str,
                vol.Required("item_id"): str,
            },
        ),
        (
            COMMAND_RESTORE_ENTRY,
            websocket_restore_entry,
            {
                vol.Required("entry_id"): str,
                vol.Required("kind"): str,
                vol.Required("item_id"): str,
            },
        ),
        (
            COMMAND_SAVE_MEASUREMENT,
            websocket_save_measurement,
            {
                vol.Required("entry_id"): str,
                vol.Required("sys"): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_BP_VALUE, max=MAX_BP_VALUE)
                ),
                vol.Required("dia"): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_BP_VALUE, max=MAX_BP_VALUE)
                ),
                vol.Optional("pulse"): vol.Coerce(int),
                vol.Optional("note"): str,
                vol.Optional("ts"): str,
            },
        ),
        (
            COMMAND_ADD_LAB_VALUE,
            websocket_add_lab_value,
            {
                vol.Required("entry_id"): str,
                vol.Required("marker"): str,
                vol.Required("value"): vol.Coerce(float),
                vol.Optional("unit"): str,
                vol.Optional("ts"): str,
                vol.Optional("report_ref"): str,
            },
        ),
        (
            COMMAND_GET_LAB_VALUE,
            websocket_get_lab_value,
            {
                vol.Required("entry_id"): str,
                vol.Required("marker"): str,
                vol.Optional("target_unit"): str,
            },
        ),
        (
            COMMAND_ADD_LAB_REPORT,
            websocket_add_lab_report,
            {
                vol.Required("entry_id"): str,
                vol.Optional("ts"): str,
                vol.Optional("report_ref"): str,
                vol.Required("values"): [
                    vol.Schema(
                        {
                            # Leerzeilen sind erlaubt (§2.3): alle drei Felder
                            # Optional; die Pflicht-Semantik prüft der Handler.
                            vol.Optional("marker"): str,
                            vol.Optional("value"): vol.Any(str, int, float),
                            vol.Optional("unit"): vol.Any(str, None),
                        }
                    )
                ],
            },
        ),
        (
            COMMAND_REMOVE_LAB_REPORT,
            websocket_remove_lab_report,
            {
                vol.Required("entry_id"): str,
                vol.Required("ts"): str,
                vol.Optional("report_ref"): str,
            },
        ),
        (
            COMMAND_REMOVE_LAST_LAB_VALUE,
            websocket_remove_last_lab_value,
            {vol.Required("entry_id"): str, vol.Required("marker"): str},
        ),
        (
            COMMAND_ADD_SYMPTOM,
            websocket_add_symptom,
            {
                vol.Required("entry_id"): str,
                vol.Required("symptom"): str,
                # Coerce(float) + fachliche Ganzzahlprüfung im Handler: liefert
                # den stabilen Code `invalid_intensity` statt einer generischen
                # Schema-Meldung (Muster `add_symptom`-Service).
                vol.Required("intensity"): vol.Coerce(float),
                vol.Optional("note"): vol.All(str, vol.Length(max=SYMPTOM_NOTE_MAX_LEN)),
                vol.Optional("ts"): str,
            },
        ),
        (
            COMMAND_ADD_SYMPTOM_TEXT,
            websocket_add_symptom_text,
            {
                vol.Required("entry_id"): str,
                vol.Required("text"): vol.All(str, vol.Length(min=1, max=120)),
                vol.Optional("ts"): str,
            },
        ),
        (
            COMMAND_UNDO_SYMPTOM,
            websocket_undo_symptom,
            {vol.Required("entry_id"): str},
        ),
        (
            COMMAND_SET_WELLBEING,
            websocket_set_wellbeing,
            {
                vol.Required("entry_id"): str,
                vol.Optional("key"): str,
                vol.Optional("score"): vol.Coerce(int),
                vol.Optional("ts"): str,
            },
        ),
        (COMMAND_SUBSCRIBE, websocket_subscribe, {vol.Optional("entry_id"): str}),
        (COMMAND_GET_UI_SETTINGS, websocket_get_ui_settings, {}),
        (
            COMMAND_SET_UI_SETTINGS,
            websocket_set_ui_settings,
            {
                vol.Optional("selected_person"): vol.Any(str, None),
                vol.Optional("prefs"): dict,
            },
        ),
        (COMMAND_GET_SETTINGS, websocket_get_settings, {vol.Required("entry_id"): str}),
        (
            COMMAND_SET_SETTINGS,
            websocket_set_settings,
            {
                vol.Required("entry_id"): str,
                # Whitelist statt Vorab-Validierung: HA-Schemas sind PREVENT_EXTRA,
                # die Feldprüfung passiert feldgenau in `parse_settings_message`
                # (präzise Meldungen inkl. Lexikon-Zeilennummer).
                **{vol.Optional(key): _any_value for key in SETTINGS_KEYS},
            },
        ),
        (
            COMMAND_EXPORT_CSV,
            websocket_export_csv,
            {vol.Optional("entry_id"): str, vol.Optional("dataset"): _any_value},
        ),
        (COMMAND_START_PERSON_FLOW, websocket_start_person_flow, {}),
        (
            COMMAND_DELETE_PERSON,
            websocket_delete_person,
            {vol.Required("entry_id"): str, vol.Required("confirm"): str},
        ),
        (COMMAND_BACKUP, websocket_backup, {}),
        (COMMAND_LIST_IMPORT_FILES, websocket_list_import_files, {}),
        (
            COMMAND_RESTORE_BACKUP,
            websocket_restore_backup,
            {
                vol.Required("filename"): str,
                vol.Optional("mode", default="merge"): vol.In(["merge", "replace"]),
                vol.Optional("persons"): [str],
                vol.Optional("datasets"): [str],
                vol.Optional("from"): str,
                vol.Optional("to"): str,
                vol.Optional("person_map"): dict,
                vol.Optional("dry_run", default=False): bool,
                vol.Optional("confirm"): str,
                vol.Optional("restore_audit", default=False): bool,
            },
        ),
        (
            COMMAND_IMPORT_CSV,
            websocket_import_csv,
            {
                vol.Required("entry_id"): str,
                # Genau eine Quelle (D7): beide oder keine → invalid_format.
                vol.Exclusive("filename", "import_source"): str,
                vol.Exclusive("content", "import_source"): str,
                vol.Optional("dataset", default="all"): vol.In(
                    ["drinks", "blood_pressure", "symptoms", "lab_values", "all"]
                ),
            },
        ),
    )
    for command, handler, extra in commands:
        wrapped = websocket_api.async_response(handler)
        schema = _schema(command, extra)
        if command == COMMAND_IMPORT_CSV:
            # `vol.Exclusive` wehrt nur "beides" ab; "keines" muss zusätzlich
            # als `invalid_format` abgewiesen werden (#72).
            schema = vol.All(schema, _require_exactly_one_import_source)
        if command in ADMIN_ONLY_COMMANDS:
            # HAs `require_admin` ist ein SYNCHRONER Wrapper und ruft den inneren
            # Handler ohne `await` — die Reihenfolge ist deshalb zwingend
            # `require_admin(async_response(handler))` (umgekehrt erzeugt
            # `async_response` einen Task für `None`).
            wrapped = _admin_guard(wrapped)
        websocket_api.async_register_command(hass, command, wrapped, schema)
    shared[WS_MARKER] = True


async def websocket_list_persons(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/list_persons` → alle Personen mit Anzeigename und Device-ID."""
    connection.send_result(msg["id"], {"persons": list_persons(hass)})


async def websocket_panel_data(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/panel_data` → kompletter Karten-Payload einer Person."""
    entry_id = msg["entry_id"]
    # Die Aggregation läuft über den gesamten Store (Drinks, Readings, Labor).
    # Auf dem Event-Loop blockiert ein großer Bestand State-Updates und damit
    # auch das Panel → in den Executor auslagern.
    payload = await hass.async_add_executor_job(build_panel_data, hass, entry_id, dt_util.now())
    if payload is None:
        code = websocket_api.ERR_NOT_FOUND if websocket_api is not None else "not_found"
        connection.send_error(
            msg["id"],
            code,
            f"Unbekannte oder nicht geladene Person: {entry_id}",
        )
        return
    connection.send_result(msg["id"], payload)


# --- Schreibkommandos (Panel, L2) -------------------------------------------
# Alle Schreiber laufen über DIESELBEN Store-Methoden und denselben
# Signalweg (`signal_refresh`) wie die Services — kein Zweitweg für Daten.


async def websocket_book_drink(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/book_drink` → Getränk buchen (ml 1..MAX_AMOUNT_ML)."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    ml = _as_int(msg.get("ml"), 0)
    if ml < MIN_DRINK_ML or ml > MAX_AMOUNT_ML:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "amount_out_of_range",
            {"min": MIN_DRINK_ML, "max": MAX_AMOUNT_ML},
        )
        return
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, "invalid_ts", {"value": msg.get("ts")}
        )
        return
    await store.add_drink(
        entry_id,
        ts_iso,
        ml,
        msg.get("drink_type") or "Eigen",
        "panel",
        created_ts_iso=now.isoformat(),
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


async def websocket_undo_last(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/undo_last` → letzten aktiven Eintrag voiden (drinks|bp|wellbeing)."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    kind = normalize_undo_kind(msg.get("kind"))
    if kind is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "invalid_undo_kind",
            {"kind": msg.get("kind"), "allowed": ", ".join(sorted(_UNDO_ALIASES))},
        )
        return
    remove_last = getattr(store, logic.REMOVE_LAST_METHOD_BY_KIND[kind])
    removed = await remove_last(
        entry_id,
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    if not removed:
        errors.send_ws_error(
            connection, msg["id"], ERR_NOT_FOUND, "nothing_to_remove", {"kind": kind}
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


async def websocket_list_history(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/list_history` → Roh-Historie eines Ziels (neueste zuerst).

    Lesbar für alle angemeldeten User (wie `panel_data`) — Alltags-Korrekturen
    sind kein Verwaltungsvorgang.

    Fenster: `limit` (fehlend = unbegrenzt, außer Labor mit Default 200),
    `offset`, `since` (UTC-Instant, inklusiv) und `has_more` im Ergebnis. Die
    Handler-Prüfung ist bewusst doppelt zum Schema: direkte Handler-Aufrufe
    (Tests/interne Pfade) umgehen den Transportrand.
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    kind = logic.normalize_history_kind(msg.get("kind"))
    if kind is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "invalid_history_kind",
            {"kind": msg.get("kind"), "allowed": ", ".join(logic.HISTORY_KINDS)},
        )
        return
    limit = msg.get("limit")
    if limit is not None:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= HISTORY_LIMIT_MAX
        ):
            errors.send_ws_error(
                connection,
                msg["id"],
                ERR_INVALID_FORMAT,
                "limit_out_of_range",
                {"min": 1, "max": HISTORY_LIMIT_MAX},
            )
            return
    elif kind == logic.HISTORY_KIND_LAB:
        limit = HISTORY_LAB_DEFAULT_LIMIT
    offset = msg.get("offset") or 0
    if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
        errors.send_ws_error(connection, msg["id"], ERR_INVALID_FORMAT, "offset_invalid")
        return
    since = None
    raw_since = msg.get("since")
    if raw_since is not None:
        # Leerstring = "nicht gesetzt" (Formulare senden gelegentlich ""); jeder
        # andere Nicht-String ist dagegen ein Formatfehler statt ein stiller
        # "kein Filter".
        if not isinstance(raw_since, str):
            errors.send_ws_error(
                connection,
                msg["id"],
                ERR_INVALID_FORMAT,
                "invalid_since",
                {"expected": "ISO 8601 timestamp"},
            )
            return
        if raw_since.strip():
            since = logic.parse_entry_timestamp(raw_since, now=dt_util.now())
            if since is None:
                errors.send_ws_error(
                    connection,
                    msg["id"],
                    ERR_INVALID_FORMAT,
                    "invalid_since",
                    {"expected": "ISO 8601 timestamp"},
                )
                return
    entries, has_more = build_history(
        store,
        entry_id,
        kind,
        include_voided=bool(msg.get("include_voided")),
        since=since,
        offset=offset,
        limit=limit,
        include_report_ref=bool(msg.get("include_report_ref")),
    )
    connection.send_result(
        msg["id"],
        {"kind": kind, "entries": entries, "has_more": has_more},
    )


def _entry_item_id(msg: Mapping[str, Any]) -> str | None:
    """Eintrags-ID aus einem WS-Payload (Schema-Feld `item_id`).

    `id` ist im HA-WS-Protokoll die Message-ID und daher kein Eintrags-Slot;
    als Kompatibilitäts-Fallback wird ein STRING-`id` (nur bei direkten
    Handler-Aufrufen möglich) akzeptiert.
    """
    item_id = msg.get("item_id")
    if isinstance(item_id, str) and item_id:
        return item_id
    legacy = msg.get("id")
    return legacy if isinstance(legacy, str) and legacy else None


async def _set_entry_voided(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
    *,
    restore: bool,
) -> None:
    """Gemeinsamer Pfad für `void_entry`/`restore_entry` (kein Zweitweg)."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    kind = logic.normalize_history_kind(msg.get("kind"))
    if kind is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "invalid_history_kind",
            {"kind": msg.get("kind"), "allowed": ", ".join(logic.HISTORY_KINDS)},
        )
        return
    item_id = _entry_item_id(msg)
    methods = logic.RESTORE_METHOD_BY_KIND if restore else logic.VOID_METHOD_BY_KIND
    changed = await getattr(store, methods[kind])(
        entry_id,
        item_id,
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    if not changed:
        errors.send_ws_error(
            connection, msg["id"], ERR_NOT_FOUND, "entry_not_found", {"kind": kind}
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"], {"ok": True, "kind": kind, "id": item_id})


async def websocket_void_entry(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/void_entry` → Eintrag als gelöscht markieren (kein Hard-Delete)."""
    await _set_entry_voided(hass, connection, msg, restore=False)


async def websocket_restore_entry(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/restore_entry` → gelöschten Eintrag wiederherstellen."""
    await _set_entry_voided(hass, connection, msg, restore=True)


def resolve_reading_note(store: HealthOMatStore, entry_id: str, note: str | None) -> str:
    """Notiz einer zu speichernden Messung auflösen (REQ-HOM-010).

    Eine explizit übergebene Notiz gewinnt immer; fehlt sie (``None``/leer),
    wird die angefangene Notiz der Person aus der Text-Entity
    ``measurement_note`` übernommen. Gemeinsamer Helfer für den Service
    ``add_blood_pressure`` und das WS-Kommando ``save_measurement``, damit
    beide Pfade identisch reagieren. Er liegt hier, weil ``__init__`` dieses
    Modul bereits importiert (kein Zyklus). Das Leeren der angefangenen Notiz
    bleibt zentral in ``HealthOMatStore.add_reading``.
    """
    return note or store.pending_note(entry_id)


async def websocket_save_measurement(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/save_measurement` → Blutdruckmessung speichern."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    sys_value = _as_int(msg.get("sys"), 0)
    dia_value = _as_int(msg.get("dia"), 0)
    if not (MIN_BP_VALUE <= sys_value <= MAX_BP_VALUE) or not (
        MIN_BP_VALUE <= dia_value <= MAX_BP_VALUE
    ):
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "bp_out_of_range",
            {"min": MIN_BP_VALUE, "max": MAX_BP_VALUE},
        )
        return
    pulse = msg.get("pulse")
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, "invalid_ts", {"value": msg.get("ts")}
        )
        return
    await store.add_reading(
        entry_id,
        ts_iso,
        sys_value,
        dia_value,
        int(pulse) if pulse is not None else None,
        resolve_reading_note(store, entry_id, msg.get("note")),
        "panel",
        created_ts_iso=now.isoformat(),
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


def _resolve_lab_marker_or_error(
    connection: Any, msg: dict[str, Any], options: Any
) -> tuple[str, dict] | None:
    """Marker (Alias/Katalog/Custom) auflösen oder `unknown_marker` melden.

    Gemeinsamer Validierungsschritt beider Labor-Kommandos — dieselbe
    HA-freie Logik wie der `health_o_mat.add_lab_value`-Service, aber als
    Karten-Fehlermeldung statt Service-Toast.
    """
    resolved = logic.resolve_lab_marker(msg.get("marker"), options.get(OPTION_LAB_CUSTOM_MARKERS))
    if resolved is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "unknown_marker",
            {"marker": msg.get("marker")},
        )
    return resolved


async def websocket_add_lab_value(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/add_lab_value` → Laborwert erfassen (REQ-HOM-122).

    Fehler (unbekannter Marker, Pflicht-Einheit fehlt, nicht unterstützte
    Einheit) kommen als `connection.send_error` zurück, damit die Card/das
    Panel sie als Karten-Fehlermeldung statt als HA-Service-Toast zeigen
    (§7.1 der Spec) — bewusst NICHT über `hass.services.async_call`.
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    entry = _runtime_entry(hass, entry_id)
    if store is None or entry is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    options = getattr(entry, "options", None) or {}
    resolved = _resolve_lab_marker_or_error(connection, msg, options)
    if resolved is None:
        return
    marker_key, marker_def = resolved
    # REQ-HOM-133: Leerstring/Whitespace ist "keine Angabe" — erst danach
    # greift die Einheiten-Pflicht (konsistent zum Batch-Pfad in logic.py).
    raw_unit = str(msg.get("unit") or "").strip() or None
    if raw_unit is None and marker_def.get("require_explicit_unit"):
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "unit_required",
            {"marker": msg.get("marker")},
        )
        return
    try:
        reported_value = logic.coerce_lab_number(msg.get("value"))
        if reported_value is None:
            errors.send_ws_error(
                connection,
                msg["id"],
                ERR_INVALID_FORMAT,
                "invalid_value",
                {"marker": msg.get("marker")},
            )
            return
        canonical_value, canonical_unit = logic.convert_lab_value(
            marker_def, reported_value, raw_unit
        )
    except (TypeError, ValueError):
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "unsupported_unit",
            {"marker": msg.get("marker"), "unit": raw_unit},
        )
        return
    report_ref = (msg.get("report_ref") or "").strip()[:LAB_REPORT_REF_MAX_LEN] or None
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, "invalid_ts", {"value": msg.get("ts")}
        )
        return
    try:
        await store.add_lab_reading(
            entry_id,
            ts_iso,
            marker_key,
            canonical_value,
            canonical_unit,
            reported_value,
            raw_unit or canonical_unit,
            report_ref=report_ref,
            created_ts_iso=now.isoformat(),
            actor=user_id_of(connection),
            audit_limit=_audit_limit(hass, entry_id),
        )
    except ValueError:
        # Kanonische Dedupe-Regel (#71/#72): gleiches (ts, marker_key) → kein
        # zweiter Wert, kein Teilzustand. Der Fehlercode ist stabil.
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "duplicate_marker",
            {"marker": msg.get("marker")},
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


def _lab_error_result(error: dict[str, Any]) -> dict[str, Any]:
    """Fachfehler-Envelope der Batch-Kommandos (§3)."""
    return {"ok": False, "error": error}


async def websocket_add_lab_report(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/add_lab_report` → Bericht als EINEN Vorgang (REQ-HOM-123).

    Reihenfolge wie beim Service (§2.5): Entry → Zeitpunkt → Zeilen. Fachfehler
    kommen als Ergebnis-Envelope (strukturiert), `send_error` bleibt Entry-/
    Transportfehlern vorbehalten.
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    entry = _runtime_entry(hass, entry_id)
    if store is None or entry is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    options = getattr(entry, "options", None) or {}
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        connection.send_result(
            msg["id"],
            _lab_error_result(logic.lab_report_error("invalid_ts", {"value": msg.get("ts")})),
        )
        return
    rows, error = logic.validate_lab_report_rows(
        msg.get("values"), options.get(OPTION_LAB_CUSTOM_MARKERS)
    )
    if error is not None:
        connection.send_result(msg["id"], _lab_error_result(error))
        return
    report_ref = (msg.get("report_ref") or "").strip()[:LAB_REPORT_REF_MAX_LEN] or None
    try:
        await store.add_lab_readings(
            entry_id,
            ts_iso,
            rows,
            report_ref=report_ref,
            created_ts_iso=now.isoformat(),
            actor=user_id_of(connection),
            audit_limit=_audit_limit(hass, entry_id),
        )
    except ValueError:
        # Der Store meldet nur den Code (ohne Zeilen-/Markerbezug). `rows` ist
        # hier immer nicht-leer (leere Berichte scheitern vorher), der erste
        # Marker dient als Platzhalter-Anker wie im Service-Pfad.
        marker = rows[0]["marker_key"] if rows else "-"
        connection.send_result(
            msg["id"],
            _lab_error_result(logic.lab_report_error("duplicate_marker", {"marker": marker})),
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"], {"ok": True, "written": len(rows), "ts": ts_iso})


async def websocket_remove_lab_report(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/remove_lab_report` → Bericht verwerfen (REQ-HOM-128)."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    entry = _runtime_entry(hass, entry_id)
    if store is None or entry is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg["ts"], now)
    except ValueError:
        ts_iso = None
    if ts_iso is None:
        connection.send_result(
            msg["id"],
            _lab_error_result(logic.lab_report_error("invalid_ts", {"value": msg["ts"]})),
        )
        return
    report_ref = (msg.get("report_ref") or "").strip()[:LAB_REPORT_REF_MAX_LEN] or None
    voided = await store.void_lab_report(
        entry_id,
        ts_iso,
        report_ref=report_ref,
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    if not voided:
        connection.send_result(
            msg["id"],
            _lab_error_result(logic.lab_report_error("no_active_report", {"ts": ts_iso})),
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"], {"ok": True, "voided": len(voided)})


async def websocket_remove_last_lab_value(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/remove_last_lab_value` → zeitlich neuesten aktiven Wert entfernen.

    Entfernt wird der aktive Wert mit dem größten `ts` — ausdrücklich NICHT
    zwingend der zuletzt eingegebene: ein nachgetragener, rückdatierter Befund
    darf den aktuellen Wert nicht verdrängen (vgl.
    ``HealthOMatStore.last_active_lab_reading``).
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    entry = _runtime_entry(hass, entry_id)
    if store is None or entry is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    options = getattr(entry, "options", None) or {}
    resolved = _resolve_lab_marker_or_error(connection, msg, options)
    if resolved is None:
        return
    marker_key, _marker_def = resolved
    changed = await store.remove_last_lab_reading(
        entry_id,
        marker_key,
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    if not changed:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "no_active_value",
            {"marker": msg.get("marker")},
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


def _match_lab_target_unit(marker_def: dict, requested: str) -> str | None:
    """Angeforderte Zieleinheit gegen die erlaubten Einheiten matchen (Katalogschreibweise).

    Case-/Whitespace-insensitiv; `None` bei keinem Treffer (Aufrufer meldet
    `unsupported_unit`). Bewusst lokal statt über `logic`s modulprivaten
    Matcher — dieselbe Quelle (`logic.lab_allowed_units`), kein neuer
    Konvertierungscode.
    """
    normalized = requested.strip().casefold()
    for unit in logic.lab_allowed_units(marker_def):
        if unit.strip().casefold() == normalized:
            return unit
    return None


async def websocket_get_lab_value(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/get_lab_value` → aktueller Laborwert in einer Zieleinheit.

    Produktiver Lese-Pfad (Multi-Unit-Konzept Schritt 4, Scope: nur Labor):
    liest den kanonischen Store-Wert (`last_active_lab_reading`, Felder
    `value`/`unit`) und rechnet ihn ON-READ über
    `logic.convert_lab_display_value` in `target_unit` um — dieselbe Funktion,
    die REQ-HOM-134 bisher nur für die Anzeige nutzte; für diesen Scope ist das
    dort dokumentierte "kein Produktionsaufrufer" jetzt widerrufen (siehe
    Docstring dort). Kein neues Store-Feld nötig: `value`/`unit` sind bereits
    die kanonische Quelle für JEDE Zieleinheit; `reported_value`/
    `reported_unit` laufen nur als Herkunfts-Metadaten im Response mit.

    Fehlt `target_unit`, greift dieselbe Präzedenz wie im Panel
    (`entry.options["lab_default_units"]` -> Werkseinstellung -> kanonisch,
    `logic.resolve_lab_display_unit`).
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    entry = _runtime_entry(hass, entry_id)
    if store is None or entry is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    options = getattr(entry, "options", None) or {}
    resolved = _resolve_lab_marker_or_error(connection, msg, options)
    if resolved is None:
        return
    marker_key, marker_def = resolved
    requested_unit = str(msg.get("target_unit") or "").strip() or None
    if requested_unit is not None:
        target_unit = _match_lab_target_unit(marker_def, requested_unit)
        if target_unit is None:
            errors.send_ws_error(
                connection,
                msg["id"],
                ERR_INVALID_FORMAT,
                "unsupported_unit",
                {"marker": msg.get("marker"), "unit": requested_unit},
            )
            return
    else:
        custom_markers = options.get(OPTION_LAB_CUSTOM_MARKERS)
        display_defaults = logic.normalize_lab_default_units(
            options.get(OPTION_LAB_DEFAULT_UNITS), custom_markers
        )
        target_unit = logic.resolve_lab_display_unit(marker_key, marker_def, display_defaults)
    reading = store.last_active_lab_reading(entry_id, marker_key)
    if reading is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "no_active_value",
            {"marker": msg.get("marker")},
        )
        return
    converted = logic.convert_lab_display_value(marker_def, reading.get("value"), target_unit)
    if converted is None:
        # Defensiv: ein bereits validiert gespeichertes Reading hat immer
        # einen numerischen `value` — dieser Zweig sollte in der Praxis nie
        # greifen, verhindert aber einen Crash bei einem korrupten Eintrag.
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "invalid_value",
            {"marker": msg.get("marker")},
        )
        return
    display_value, display_unit = converted
    connection.send_result(
        msg["id"],
        {
            "marker": marker_key,
            "value": display_value,
            "unit": display_unit,
            "decimals": logic.lab_display_decimals(display_value),
            "canonical_value": reading.get("value"),
            "canonical_unit": reading.get("unit"),
            "reported_value": reading.get("reported_value"),
            "reported_unit": reading.get("reported_unit"),
            "ts": reading.get("ts"),
        },
    )


async def websocket_set_wellbeing(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/set_wellbeing` → Wohlbefinden per Key ODER Score melden."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    key = msg.get("key")
    score = msg.get("score")
    allowed = [state["key"] for state in WELLBEING_STATES]
    if key is None and score is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "wellbeing_target_missing",
            {"max": len(allowed)},
        )
        return
    if key is None:
        key = logic.wellbeing_key_for_score(score)
        if key is None:
            errors.send_ws_error(
                connection,
                msg["id"],
                ERR_INVALID_FORMAT,
                "wellbeing_score_invalid",
                {"min": 1, "max": len(allowed)},
            )
            return
    if _wellbeing_state(key) is None:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "wellbeing_key_unknown",
            {"allowed": ", ".join(allowed)},
        )
        return
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, "invalid_ts", {"value": msg.get("ts")}
        )
        return
    await store.set_wellbeing(
        entry_id,
        key,
        ts_iso,
        created_ts_iso=now.isoformat(),
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


async def websocket_add_symptom(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/add_symptom` → Symptom-Ereignis erfassen (REQ-HOM-136).

    `intensity == 0` ist der explizite "beendet"-Eintrag. Der Handler prüft
    Symptom und Intensität selbst (Tests/interne Pfade umgehen das Schema) und
    liefert ausschließlich Katalog-Fehlercodes.
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    options = _entry_options(hass, entry_id)
    raw_symptom = msg.get("symptom")
    candidates = logic.resolve_symptom_candidates(raw_symptom, options.get(OPTION_SYMPTOM_CUSTOM))
    if not candidates:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "unknown_symptom",
            {"symptom": raw_symptom},
        )
        return
    if len(candidates) > 1:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "symptom_ambiguous",
            {"symptom": raw_symptom},
        )
        return
    symptom_key = candidates[0]
    try:
        intensity_value = float(msg.get("intensity"))
    except (TypeError, ValueError):
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "invalid_intensity",
            {"value": msg.get("intensity")},
        )
        return
    if not intensity_value.is_integer() or not (
        SYMPTOM_INTENSITY_MIN <= int(intensity_value) <= SYMPTOM_INTENSITY_MAX
    ):
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "invalid_intensity",
            {"value": msg.get("intensity")},
        )
        return
    raw_note = msg.get("note")
    note = str(raw_note).strip() if raw_note else None
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, "invalid_ts", {"value": msg.get("ts")}
        )
        return
    await store.add_symptom(
        entry_id,
        ts_iso,
        symptom_key,
        int(intensity_value),
        note=note or None,
        src="panel",
        created_ts_iso=now.isoformat(),
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


async def websocket_add_symptom_text(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/add_symptom_text` → Freitext-Eingabe parsen und buchen.

    Die Grammatik lebt **ausschließlich** in `symptom_parser` (Python) — ein
    zweiter Parser im Frontend würde still auseinanderdriften. Der Handler
    liefert dieselben Katalog-Fehlercodes wie der strukturierte Pfad und
    schreibt im Fehlerfall nichts.
    """
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    options = _entry_options(hass, entry_id)
    custom = options.get(OPTION_SYMPTOM_CUSTOM)
    result = symptom_parser.parse_symptom(msg.get("text"), symptoms=custom)
    if not result.ok:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            result.error or "unknown_symptom",
            {"symptom": msg.get("text")},
        )
        return
    now = dt_util.now()
    try:
        ts_iso = parse_entry_ts(msg.get("ts"), now) or now.isoformat()
    except ValueError:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, "invalid_ts", {"value": msg.get("ts")}
        )
        return
    await store.add_symptom(
        entry_id,
        ts_iso,
        result.symptom_key,
        int(result.intensity or 0),
        note=result.note or None,
        src="panel",
        created_ts_iso=now.isoformat(),
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    signal_refresh(hass, entry_id)
    connection.send_result(
        msg["id"],
        {
            "symptom_key": result.symptom_key,
            "intensity": result.intensity,
            "note": result.note,
        },
    )


async def websocket_undo_symptom(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/undo_symptom` → letztes aktives Symptom voiden."""
    entry_id = msg["entry_id"]
    store = _store(hass)
    if store is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    removed = await store.remove_last_symptom(
        entry_id,
        actor=user_id_of(connection),
        audit_limit=_audit_limit(hass, entry_id),
    )
    if not removed:
        errors.send_ws_error(
            connection, msg["id"], ERR_NOT_FOUND, "nothing_to_remove", {"kind": UNDO_SYMPTOMS}
        )
        return
    signal_refresh(hass, entry_id)
    connection.send_result(msg["id"])


# --- Live-Subscription ------------------------------------------------------


def _wait_for_refresh(connection: Any, msg_id: int, entry_id: str, coordinator: Any) -> Any:
    """Coordinator-Listener, der jeder Refresh als `refresh`-Event pusht."""

    def _on_update() -> None:
        connection.send_event(msg_id, {"type": "refresh", "entry_id": entry_id})

    return coordinator.async_add_listener(_on_update)


def _unsubscriber(removers: list[Any]) -> Any:
    """Sammel-Unsubscribe für eine Subscription (defensiv/idempotent)."""

    def _unsubscribe() -> None:
        for remove in removers:
            try:
                remove()
            except Exception:  # noqa: BLE001 - Abmelden ist nie kritisch
                _LOGGER.debug("Health-O-Mat: WS-Listener nicht abmeldbar", exc_info=True)

    return _unsubscribe


async def websocket_subscribe(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/subscribe` → Live-Refresh-Events für eine/alle Personen."""
    entry_id = msg.get("entry_id")
    if entry_id is not None:
        if not _entry_ready(hass, entry_id):
            _send_entry_error(connection, msg, entry_id)
            return
        targets = [(entry_id, _coordinator(hass, entry_id))]
    else:
        targets = [
            (key, info.get("coordinator"))
            for key, info in _registry(hass).items()
            if isinstance(info, dict) and info.get("coordinator") is not None
        ]
    removers = [
        _wait_for_refresh(connection, msg["id"], key, coordinator) for key, coordinator in targets
    ]
    connection.subscriptions[msg["id"]] = _unsubscriber(removers)
    connection.send_result(msg["id"])


# --- UI-Einstellungen je HA-Nutzer ------------------------------------------


async def websocket_get_ui_settings(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/get_ui_settings` → gespeicherte Settings des HA-Nutzers."""
    store = await _ui_store(hass)
    connection.send_result(msg["id"], store.get(user_id_of(connection)))


async def websocket_set_ui_settings(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/set_ui_settings` → Settings des HA-Nutzers persistieren."""
    user_id = user_id_of(connection)
    if user_id is None:
        connection.send_error(msg["id"], ERR_UNAUTHORIZED, "Kein angemeldeter Benutzer")
        return
    store = await _ui_store(hass)
    updates: dict[str, Any] = {}
    if "selected_person" in msg:
        updates["selected_person"] = msg["selected_person"]
    if "prefs" in msg:
        updates["prefs"] = msg["prefs"]
    connection.send_result(msg["id"], await store.async_set(user_id, **updates))


# --- Admin/Settings + Export (L3) -------------------------------------------
# Schreibrechte (Konzept §8.4, Entscheidung 4): Settings/Export admin-only,
# Alltag (Buchen/Melden) für alle. Die Sperre sitzt doppelt: HA-seitig als
# `require_admin`-Wrapper (falls die installierte HA-Version ihn anbietet) und
# im Handler als expliziter `connection.user.is_admin`-Check — fail-closed,
# damit auch Umgebungen ohne `require_admin` (Fake-/Teil-Stacks) geschützt sind.


def is_admin_connection(connection: Any) -> bool:
    """True nur bei angemeldetem User mit `is_admin` (fehlend/None → False)."""
    user = getattr(connection, "user", None)
    if user is None:
        return False
    return bool(getattr(user, "is_admin", False))


def _admin_guard(handler: Any) -> Any:
    """Wrappt einen (bereits synchronen) Handler in HAs `require_admin`.

    Fehlt `require_admin` (ältere HA-Version, Fake-Umgebung), bleibt der
    explizite Check in den Handlern die wirksame Sperre.
    """
    require_admin = getattr(websocket_api, "require_admin", None)
    if require_admin is None:  # pragma: no cover - nur ohne require_admin
        return handler
    return require_admin(handler)


def _send_unauthorized(connection: Any, msg: dict[str, Any]) -> None:
    """Nicht-Admin → derselbe Fehlercode, den HAs `require_admin` auslöst."""
    connection.send_error(
        msg["id"],
        ERR_UNAUTHORIZED,
        "Dieses Kommando ist Administratoren vorbehalten",
    )


def _option_int(entry: Any, key: str, mirror_attr: str, default: int) -> int:
    """Ganzzahlige Einstellung: Options → Runtime-Spiegel → Default.

    `entry.options` ist die Quelle der Wahrheit; der Runtime-Spiegel
    (`entry.runtime_data`) wird nur als Fallback gelesen, wenn die Option noch
    nie gesetzt wurde.
    """
    options = getattr(entry, "options", None) or {}
    if options.get(key) is not None:
        return _as_int(options[key], default)
    mirror = getattr(getattr(entry, "runtime_data", None), mirror_attr, None)
    return default if mirror is None else _as_int(mirror, default)


def _lexicon_pairs(lexicon: Any) -> dict[str, tuple[str, int]]:
    """Lexikon defensiv normalisieren: {wort: (Typ, ml)}.

    Options-Werte überleben einen JSON-Roundtrip (HA persistiert sie), Tupel
    kommen also als 2-elementige Listen zurück — beide Formen sind gültig.
    Unbrauchbare Einträge werden übersprungen statt zu crashen.
    """
    if not isinstance(lexicon, Mapping):
        return {}
    pairs: dict[str, tuple[str, int]] = {}
    for word, value in lexicon.items():
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            continue
        pairs[str(word)] = (str(value[0]), _as_int(value[1], 0))
    return pairs


def format_lexicon_text(lexicon: Any) -> str:
    """Lexikon (Dict-Repräsentation) → Textform des Options-Flows.

    Nutzt exakt `parser.format_lexicon` — dieselbe Serialisierung wie der
    Options-Flow (config_flow.async_step_drink_lexicon), keine zweite Quelle.
    Fallback auf das Standard-Lexikon, wenn nichts Brauchbares gespeichert ist.
    """
    pairs = _lexicon_pairs(lexicon) or _lexicon_pairs(DRINK_LEXICON)
    return parser.format_lexicon(pairs)


def _quick_drinks(entry: Any) -> list[dict[str, Any]]:
    """Quick-Drinks der Option, sonst das Standard-Set (frische Kopien)."""
    options = getattr(entry, "options", None) or {}
    stored = options.get("quick_drinks")
    source = stored if isinstance(stored, list) and stored else DEFAULT_QUICK_DRINKS
    return [
        {
            "key": str(item.get("key") or ""),
            "label": str(item.get("label") or ""),
            "ml": _as_int(item.get("ml"), 0),
            "icon": str(item.get("icon") or DEFAULT_QUICK_DRINK_ICON),
        }
        for item in source
        if isinstance(item, Mapping)
    ]


def build_settings(entry: Any) -> dict[str, Any]:
    """Antwort-Payload für `get_settings` (auch Pflichtformat der set-Antwort).

    Alle Werte kommen ausschließlich aus `entry.options` (mit Options-Flow-
    Defaults, wenn nichts gesetzt ist) — kein Zweit-Datenmodell.
    """
    options = getattr(entry, "options", None) or {}
    custom_markers = logic.normalize_lab_custom_markers(options.get(OPTION_LAB_CUSTOM_MARKERS))
    effective_markers = logic.effective_lab_markers(custom_markers)
    return {
        "daily_goal_ml": _option_int(
            entry, "daily_goal_ml", "daily_goal_ml", DEFAULT_DAILY_GOAL_ML
        ),
        "daily_reset_hour": _as_int(options.get("daily_reset_hour"), 0),
        "person_display": effective_person(entry),
        "quick_drinks": _quick_drinks(entry),
        "drink_lexicon": format_lexicon_text(options.get("drink_lexicon")),
        WELLBEING_IMAGES_OPTION: logic.normalize_wellbeing_images(
            options.get(WELLBEING_IMAGES_OPTION)
        ),
        OPTION_WELLBEING_CONFIRM: bool(options.get(OPTION_WELLBEING_CONFIRM, False)),
        "sys_threshold": _option_int(
            entry, "sys_threshold", "sys_threshold", DEFAULT_SYS_THRESHOLD
        ),
        "dia_threshold": _option_int(
            entry, "dia_threshold", "dia_threshold", DEFAULT_DIA_THRESHOLD
        ),
        "retention_months": _as_int(options.get("retention_months"), DEFAULT_RETENTION_MONTHS),
        OPTION_ENABLE_SIDEBAR_PANEL: bool(options.get(OPTION_ENABLE_SIDEBAR_PANEL, False)),
        OPTION_AREAS: active_areas(options),
        # Audit-Cap: ungültige/negative Werte fallen auf den Default zurück,
        # 0 bleibt "unbegrenzt" (logic.audit_limit_from_options).
        AUDIT_LIMIT_OPTION: logic.audit_limit_from_options(options),
        OPTION_LAB_CUSTOM_MARKERS: custom_markers,
        # Anzeige-Einheiten (§7.2): nur LESEN und normalisieren — `build_settings`
        # persistiert nichts (F13). Overrides gegen die gespeicherten Marker.
        OPTION_LAB_DEFAULT_UNITS: logic.normalize_lab_default_units(
            options.get(OPTION_LAB_DEFAULT_UNITS), custom_markers
        ),
        OPTION_LAB_REF_OVERRIDES: logic.normalize_lab_ref_overrides(
            options.get(OPTION_LAB_REF_OVERRIDES)
        ),
        OPTION_LAB_HIDDEN_CATEGORIES: logic.normalize_lab_hidden_categories(
            options.get(OPTION_LAB_HIDDEN_CATEGORIES)
        ),
        OPTION_LAB_HIDE_PANEL_DISCLAIMER: bool(
            options.get(OPTION_LAB_HIDE_PANEL_DISCLAIMER, False)
        ),
        # Symptome (REQ-HOM-136): normalisierte Custom-Symptome, effektives
        # Aktivitätsfenster und Disclaimer-Schalter.
        OPTION_SYMPTOM_CUSTOM: logic.normalize_symptom_custom(options.get(OPTION_SYMPTOM_CUSTOM)),
        OPTION_SYMPTOM_ACTIVE_HOURS: logic.symptom_active_hours_from_options(options),
        OPTION_SYMPTOM_HIDE_DISCLAIMER: bool(options.get(OPTION_SYMPTOM_HIDE_DISCLAIMER, False)),
        # Katalog-Sichtbarkeit/Favoriten (REQ-HOM-136): normalisiert gegen den
        # effektiven Katalog (Katalog + Custom), damit entfernte Keys still
        # wegfallen statt die Admin-Maske mit Leichen zu füllen.
        OPTION_SYMPTOM_HIDDEN: logic.normalize_symptom_hidden(
            options.get(OPTION_SYMPTOM_HIDDEN), options.get(OPTION_SYMPTOM_CUSTOM)
        ),
        OPTION_SYMPTOM_FAVORITES: logic.normalize_symptom_favorites(
            options.get(OPTION_SYMPTOM_FAVORITES), options.get(OPTION_SYMPTOM_CUSTOM)
        ),
        # Read-only Referenzdaten aus const.py — die Admin-Maske baut daraus die
        # Referenzbereich-Tabelle auf, ohne einen zweiten WS-Request. Kein
        # Options-Schlüssel, wird von `set_settings` ignoriert (nicht in
        # SETTINGS_KEYS) und nie zurückgeschrieben.
        "lab_catalog": {"categories": LAB_CATEGORIES, "markers": LAB_MARKERS},
        # Read-only Referenz für die Kurations-Tabelle (REQ-HOM-136): der
        # EFFEKTIVE Katalog (Katalog + Custom), damit die Maske verborgene und
        # favorisierte Einträge ohne zweiten Request darstellen kann.
        "symptom_catalog": [
            {
                "key": key,
                "name": definition.get("name_de") or definition.get("name"),
                "name_de": definition.get("name_de") or definition.get("name"),
                "is_custom": bool(definition.get("is_custom")),
            }
            for key, definition in logic.effective_symptoms(
                options.get(OPTION_SYMPTOM_CUSTOM)
            ).items()
        ],
        # Read-only Anzeige-Einheiten (§7.2): Werkseinstellungen (damit die
        # Admin-Maske „Standard (…)" rendern kann), erlaubte Einheiten ALLER
        # effektiven Marker (einzige Quelle der Anzeige-Selects, F11) und die
        # kuratierte Einheitenliste NUR für das Custom-Marker-Formular.
        "lab_default_units_factory": dict(LAB_DEFAULT_UNITS),
        "lab_allowed_units": {
            key: logic.lab_allowed_units(marker_def)
            for key, marker_def in effective_markers.items()
        },
        "lab_units": list(LAB_UNITS),
    }


def _invalid_setting(field: str) -> dict[str, Any]:
    """Strukturiertes `invalid_setting`-Objekt für einen abgelehnten Schlüssel."""
    return logic.build_error("invalid_setting", {"field": field})


def parse_settings_message(
    msg: Mapping[str, Any],
    *,
    previous_markers: Any = None,
    previous_symptoms: Any = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """WS-Payload → (Options-Updates, Fehlerobjekt). Reine Funktion.

    Es werden ausschließlich bekannte Settings-Schlüssel übernommen. Skalare
    Felder laufen durch `SETTINGS_SCHEMA` (Bereiche aus const.py), das
    `drink_lexicon` durch `parser.parse_lexicon_text()` — dieselbe Funktion, die
    der Options-Flow benutzt, also exakt dieselbe Dict-Repräsentation
    (`{wort: (Typ, ml)}`).

    Das zweite Element ist ein strukturiertes Fehlerobjekt
    (:func:`logic.build_error` mit ``invalid_setting`` und dem ersten
    abgelehnten Top-Level-Schlüssel als ``field``). Der konkrete
    Validator-Detailtext (z. B. die Lexikon-Zeilennummer) bleibt im Log — er
    wäre Freitext und damit kein vertragsfähiger Fehler-Param (§14).

    `previous_markers` sind die aktuell gespeicherten Custom-Marker: ein
    eingehender Marker ohne `key`, dessen `name` exakt einem gespeicherten
    entspricht, erbt dessen `key` (REQ-HOM-130, A-2) — der `key` ist Teil der
    `unique_id`, ein Neu-Slug würde die Entity verschieben.
    """
    raw = {key: msg[key] for key in SETTINGS_KEYS if key in msg}
    if not raw:
        # Kein Settings-Schlüssel im Payload: kein Feldname verfügbar, also der
        # neutrale Sammelbegriff (wie der Fallback des Schemas unten).
        return {}, _invalid_setting("settings")

    updates: dict[str, Any] = {}
    if WELLBEING_IMAGES_OPTION in raw:
        raw_images = raw.pop(WELLBEING_IMAGES_OPTION)
        if not isinstance(raw_images, dict):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s",
                WELLBEING_IMAGES_OPTION,
                type(raw_images).__name__,
            )
            return {}, _invalid_setting(WELLBEING_IMAGES_OPTION)
        updates[WELLBEING_IMAGES_OPTION] = logic.normalize_wellbeing_images(raw_images)

    if "drink_lexicon" in raw:
        raw_text = raw.pop("drink_lexicon")
        if not isinstance(raw_text, str):
            _LOGGER.debug(
                "Health-O-Mat: invalid drink_lexicon payload type %s",
                type(raw_text).__name__,
            )
            return {}, _invalid_setting("drink_lexicon")
        try:
            updates["drink_lexicon"] = parser.parse_lexicon_text(raw_text)
        except ValueError as err:
            _LOGGER.debug("Health-O-Mat: invalid drink_lexicon: %s", err)
            return {}, _invalid_setting("drink_lexicon")

    if OPTION_LAB_CUSTOM_MARKERS in raw:
        raw_markers = raw.pop(OPTION_LAB_CUSTOM_MARKERS)
        if not isinstance(raw_markers, list):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s",
                OPTION_LAB_CUSTOM_MARKERS,
                type(raw_markers).__name__,
            )
            return {}, _invalid_setting(OPTION_LAB_CUSTOM_MARKERS)
        # Normalisierung statt Durchreichen: brauchbare Einträge bekommen einen
        # stabilen `key` (Slug), unbrauchbare (ohne name/unit) fallen weg. Die
        # gespeicherten Marker schützen einen fehlenden `key` vor Drift (A-2).
        updates[OPTION_LAB_CUSTOM_MARKERS] = logic.normalize_lab_custom_markers(
            raw_markers, previous_markers
        )

    if OPTION_SYMPTOM_CUSTOM in raw:
        raw_symptoms = raw.pop(OPTION_SYMPTOM_CUSTOM)
        if not isinstance(raw_symptoms, list):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s",
                OPTION_SYMPTOM_CUSTOM,
                type(raw_symptoms).__name__,
            )
            return {}, _invalid_setting(OPTION_SYMPTOM_CUSTOM)
        # Normalisierung statt Durchreichen: stabile Slugs, Kollisions-Suffixe
        # und `previous`-Vererbung gegen Client-Drift (Muster Labor-Marker).
        updates[OPTION_SYMPTOM_CUSTOM] = logic.normalize_symptom_custom(
            raw_symptoms, previous_symptoms
        )

    # Katalog-Sichtbarkeit/Favoriten (REQ-HOM-136). Vor dem Schema-Lauf poppen
    # und gegen den effektiven Katalog normalisieren; die Custom-Liste kann im
    # selben Request stecken, deshalb wird sie hier mit aufgelöst.
    effective_custom = updates.get(OPTION_SYMPTOM_CUSTOM, previous_symptoms)
    for key, normalizer in (
        (OPTION_SYMPTOM_HIDDEN, logic.normalize_symptom_hidden),
        (OPTION_SYMPTOM_FAVORITES, logic.normalize_symptom_favorites),
    ):
        if key not in raw:
            continue
        raw_values = raw.pop(key)
        if not isinstance(raw_values, list):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s", key, type(raw_values).__name__
            )
            return {}, _invalid_setting(key)
        updates[key] = normalizer(raw_values, effective_custom)

    if OPTION_LAB_DEFAULT_UNITS in raw:
        # F7: VOR `SETTINGS_SCHEMA(raw)` poppen — sonst überschreibt der
        # Schema-Lauf die normalisierte Map (das Schema ist `PREVENT_EXTRA`,
        # der Rohwert darf es nie erreichen).
        raw_defaults = raw.pop(OPTION_LAB_DEFAULT_UNITS)
        if not isinstance(raw_defaults, dict):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s",
                OPTION_LAB_DEFAULT_UNITS,
                type(raw_defaults).__name__,
            )
            return {}, _invalid_setting(OPTION_LAB_DEFAULT_UNITS)
        # Gegen den NEUEN Marker-Satz validieren: dasselbe Payload kann Marker
        # UND Defaults ändern; ohne Marker im Payload bleibt der gespeicherte
        # Satz maßgeblich.
        new_markers = updates.get(OPTION_LAB_CUSTOM_MARKERS)
        if new_markers is None:
            new_markers = previous_markers
        updates[OPTION_LAB_DEFAULT_UNITS] = logic.normalize_lab_default_units(
            raw_defaults, new_markers
        )

    if OPTION_LAB_REF_OVERRIDES in raw:
        raw_overrides = raw.pop(OPTION_LAB_REF_OVERRIDES)
        if not isinstance(raw_overrides, dict):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s",
                OPTION_LAB_REF_OVERRIDES,
                type(raw_overrides).__name__,
            )
            return {}, _invalid_setting(OPTION_LAB_REF_OVERRIDES)
        # Nur bekannte Katalog-Marker mit numerischen Grenzen bleiben erhalten.
        updates[OPTION_LAB_REF_OVERRIDES] = logic.normalize_lab_ref_overrides(raw_overrides)

    if OPTION_LAB_HIDDEN_CATEGORIES in raw:
        raw_hidden = raw.pop(OPTION_LAB_HIDDEN_CATEGORIES)
        if not isinstance(raw_hidden, list):
            _LOGGER.debug(
                "Health-O-Mat: invalid %s payload type %s",
                OPTION_LAB_HIDDEN_CATEGORIES,
                type(raw_hidden).__name__,
            )
            return {}, _invalid_setting(OPTION_LAB_HIDDEN_CATEGORIES)
        updates[OPTION_LAB_HIDDEN_CATEGORIES] = logic.normalize_lab_hidden_categories(raw_hidden)

    try:
        updates.update(SETTINGS_SCHEMA(raw))
    except vol.Invalid as err:
        _LOGGER.debug("Health-O-Mat: invalid settings payload: %s", err)
        field = str(err.path[0]) if err.path else "settings"
        return {}, _invalid_setting(field)
    return updates, None


async def websocket_get_settings(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/get_settings` → Admin-Maske einer Person (nur Admin)."""
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    entry_id = msg["entry_id"]
    entry = _runtime_entry(hass, entry_id)
    if entry is None:
        _send_entry_error(connection, msg, entry_id)
        return
    connection.send_result(msg["id"], build_settings(entry))


async def websocket_set_settings(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/set_settings` → Einstellungen einer Person (nur Admin).

    Persistiert ausschließlich über `async_update_entry(entry, options=merged)`:
    das ist der Pfad, an dem der bestehende Options-Listener `_options_updated`
    hängt (Sync von Runtime-Spiegel, Retention, Panel-Status, Refresh).
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    entry_id = msg["entry_id"]
    entry = _runtime_entry(hass, entry_id)
    if entry is None:
        _send_entry_error(connection, msg, entry_id)
        return
    current_options_for_parse = getattr(entry, "options", None) or {}
    updates, error = parse_settings_message(
        msg,
        previous_markers=current_options_for_parse.get(OPTION_LAB_CUSTOM_MARKERS),
        previous_symptoms=current_options_for_parse.get(OPTION_SYMPTOM_CUSTOM),
    )
    if error is not None:
        errors.send_ws_error(
            connection, msg["id"], ERR_INVALID_FORMAT, error["code"], error["params"]
        )
        return
    current_options = getattr(entry, "options", None) or {}
    if "areas" in updates:
        # S-13: partielle `areas`-Updates mit den aktuell aktiven Werten merken,
        # sonst würde ein fehlender Unterschlüssel als "aktiv" gelten und einen
        # zuvor deaktivierten Bereich wieder einschalten.
        updates["areas"] = {**active_areas(current_options), **updates["areas"]}
    merged = {**current_options, **updates}
    hass.config_entries.async_update_entry(entry, options=merged)
    connection.send_result(msg["id"], build_settings(entry))


async def websocket_export_csv(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/export_csv` → bestehenden CSV-Service auslösen (nur Admin).

    Kein Zweitweg: der Service schreibt nach /config/health_o_mat_export/ und
    kennt Person-/Dataset-Filter sowie das Retention-Archiv. Ohne `entry_id`
    wird — wie beim Service — über alle Personen exportiert.
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    dataset = msg.get("dataset") or DEFAULT_EXPORT_DATASET
    if dataset not in EXPORT_DATASETS:
        errors.send_ws_error(
            connection,
            msg["id"],
            ERR_INVALID_FORMAT,
            "unknown_dataset",
            {"allowed": ", ".join(EXPORT_DATASETS)},
        )
        return

    entry_id = msg.get("entry_id")
    service_data: dict[str, Any] = {"dataset": dataset}
    if entry_id is not None:
        entry = _runtime_entry(hass, entry_id)
        if entry is None:
            _send_entry_error(connection, msg, entry_id)
            return
        # Der Service filtert über den Store-Personen-Schlüssel, der dem
        # effektiven Anzeigenamen entspricht (store.set_person im Setup).
        service_data["person"] = effective_person(entry)

    try:
        await hass.services.async_call(DOMAIN, "export_csv", service_data, blocking=True)
    except HomeAssistantError as err:
        # Deckt `ServiceValidationError` (fachlich, z. B. „Keine Daten") und
        # `ServiceNotFound` (kein Entry geladen) ab — beides strukturiert
        # zurückmelden statt als `unknown_error` zu verpuffen. Das Relais reicht
        # vorhandene `translation_*`-Felder unverändert durch (§7.7).
        errors.relay_error(connection, msg["id"], ERR_EXPORT_FAILED, err)
        return

    connection.send_result(
        msg["id"],
        {
            "ok": True,
            "entry_id": entry_id,
            "person": service_data.get("person"),
            "dataset": dataset,
        },
    )


async def websocket_start_person_flow(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/start_person_flow` → Config-Flow zum Anlegen einer Person (nur Admin)."""
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    async_init = getattr(getattr(hass, "config_entries", None), "async_init", None)
    if async_init is None:
        errors.send_ws_error(connection, msg["id"], ERR_INVALID_FORMAT, "config_flow_unavailable")
        return
    try:
        flow = await async_init(DOMAIN, context={"source": "user"})
    except Exception:  # noqa: BLE001 - Flow-Start darf nie den WS-Handler sprengen
        # Die Roh-Exception bleibt im Log (§14) — nicht in `params`/`message`.
        _LOGGER.exception("Health-O-Mat: Config-Flow konnte nicht gestartet werden")
        errors.send_ws_error(connection, msg["id"], ERR_INVALID_FORMAT, "config_flow_failed")
        return
    flow_id = flow.get("flow_id") if isinstance(flow, Mapping) else None
    connection.send_result(msg["id"], {"flow_id": flow_id})


async def websocket_delete_person(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/delete_person` → Person nach Doppelbestätigung entfernen (nur Admin).

    Die Bestätigung (`confirm`) muss EXAKT dem stabilen Slug
    `entry.data["person"]` entsprechen — so kann nie versehentlich eine andere
    Person gelöscht werden.
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    entry_id = msg["entry_id"]
    entry = _runtime_entry(hass, entry_id)
    if entry is None:
        _send_entry_error(connection, msg, entry_id)
        return
    slug = entry.data.get("person", "")
    if msg["confirm"] != slug:
        errors.send_ws_error(connection, msg["id"], ERR_INVALID_FORMAT, "confirm_mismatch")
        return
    await hass.config_entries.async_remove(entry_id)
    connection.send_result(msg["id"], {"ok": True, "entry_id": entry_id})


async def websocket_backup(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/backup` → bestehenden Backup-Service auslösen (nur Admin).

    Kein Zweitweg: es wird genau der `health_o_mat.backup`-Service aufgerufen.
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    try:
        await hass.services.async_call(DOMAIN, "backup", {}, blocking=True)
    except HomeAssistantError as err:
        errors.relay_error(connection, msg["id"], ERR_BACKUP_FAILED, err)
        return
    connection.send_result(msg["id"], {"ok": True})


async def websocket_list_import_files(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/list_import_files` → JSON-Backups in Import-/Export-Ordner.

    Nur Admin (Restore-Verwaltung). Geliefert werden ausschließlich Basisnamen
    regulärer ``.json``-Dateien; Pfade, Traversal, Unterordner und Symlinks
    bleiben außen vor. Der Export-Ordner macht Backup-/Pre-Restore-Dateien in
    der Restore-UI sichtbar (S-11).
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    # Verzeichnis-Scan im Executor: `os.listdir`/`os.path.*` sind blockierendes
    # I/O und dürfen den Event-Loop nicht anhalten (HA blockiert sonst mit
    # "Detected blocking call inside the event loop").
    files = await hass.async_add_executor_job(_list_import_files, hass.config.config_dir)
    connection.send_result(msg["id"], {"files": files})


async def websocket_import_csv(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """`health_o_mat/import_csv` → CSV aus Datei ODER Upload importieren (#72).

    Admin-only (fail-closed über `is_admin_connection`; zusätzlich in
    `ADMIN_ONLY_COMMANDS`, damit HAs `require_admin`-Wrapper greift). Es gilt
    **genau eine** Quelle: `filename` (Whitelist Import-/privat­er Export-Ordner
    über `safe_import_path`) oder `content` (UTF-8-Text, ≤ 2 MiB, nie auf
    Platte geschrieben). Rückgabe ist der `import_csv`-Response-Kontrakt
    `{imported, skipped, rejected, errors}` (#71).
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    entry_id = msg["entry_id"]
    store = _store(hass)
    entry = _runtime_entry(hass, entry_id)
    if store is None or entry is None or not _entry_ready(hass, entry_id):
        _send_entry_error(connection, msg, entry_id)
        return
    filename = (msg.get("filename") or "").strip()
    content = msg.get("content")
    has_content = isinstance(content, str) and content != ""
    if bool(filename) == has_content:
        errors.send_ws_error(connection, msg["id"], ERR_INVALID_FORMAT, "invalid_import_source")
        return
    if has_content:
        try:
            size = len(content.encode("utf-8"))
        except UnicodeEncodeError:
            errors.send_ws_error(connection, msg["id"], ERR_INVALID_FORMAT, "content_not_utf8")
            return
        # Längenprüfung VOR dem Parsen — zu großer Inhalt wird abgelehnt, nie
        # abgeschnitten (Event-Loop-Schutz, kein Schreibzugriff).
        if size > MAX_IMPORT_CONTENT_BYTES:
            errors.send_ws_error(
                connection,
                msg["id"],
                ERR_CONTENT_TOO_LARGE,
                "content_too_large",
                {"max": MAX_IMPORT_CONTENT_BYTES},
            )
            return
    from .importer import async_import_csv

    try:
        # Explizite Parameter statt Fake-ServiceCall über die Modulgrenze:
        # der Actor landet so im Audit, und ein späterer `call.context`-Zugriff
        # kann nicht still brechen (#WP1-03).
        result = await async_import_csv(
            hass,
            store,
            entry_id,
            audit_limit=_audit_limit(hass, entry_id),
            content=content if has_content else None,
            filename=filename or None,
            dataset=msg.get("dataset", "all"),
            actor=user_id_of(connection),
        )
    except HomeAssistantError as err:
        errors.relay_error(connection, msg["id"], ERR_IMPORT_FAILED, err)
        return
    connection.send_result(msg["id"], result)


async def websocket_restore_backup(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any]
) -> None:
    """`health_o_mat/restore_backup` → JSON-Backup kontrolliert einspielen (nur Admin).

    Teilt sich den Pfad mit dem Service (`restore.async_restore_command`):
    derselbe Plan-/Apply-Vertrag, dieselbe Bestätigungspflicht für `replace`.
    Bei `dry_run` wird nichts geschrieben; die Antwort enthält den Plan.
    """
    if not is_admin_connection(connection):
        _send_unauthorized(connection, msg)
        return
    data = {key: value for key, value in msg.items() if key not in ("id", "type")}
    from .restore import RestoreError, async_restore_command

    try:
        result = await async_restore_command(hass, data, actor=user_id_of(connection))
    except (RestoreError, HomeAssistantError) as err:
        errors.relay_error(connection, msg["id"], ERR_RESTORE_FAILED, err)
        return
    connection.send_result(msg["id"], result)
