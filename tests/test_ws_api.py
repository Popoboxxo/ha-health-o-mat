"""Tests: ws_api.py — Entity-Resolver, Personenliste, panel_data-Shape.

Läuft ohne Home-Assistant-Runtime: `hass`, Registries und Store sind minimale
Fakes. Die Auflösung logischer Schlüssel → `entity_id` geschieht ausschließlich
über den stabilen `unique_id`-Suffix `{entry_id}_{key}` (kein Raten von
`entity_id`s).
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import types
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

# Fake-Paket für relative Imports
_PKG = "_hom_ws_test_pkg"
_pkg = types.ModuleType(_PKG)
_pkg.__path__ = [_COMPONENT_DIR]
sys.modules.setdefault(_PKG, _pkg)


def _load(name: str):
    spec = importlib.util.spec_from_file_location(
        f"{_PKG}.{name}", os.path.join(_COMPONENT_DIR, f"{name}.py")
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"{_PKG}.{name}"] = module
    spec.loader.exec_module(module)
    return module


ws_api = _load("ws_api")
# `ws_api` importiert `const` bereits beim Laden — dasselbe Modul-Objekt
# weiterverwenden statt neu zu laden (sonst zwei Katalog-Objekte).
const = sys.modules[f"{_PKG}.const"]

DOMAIN = "health_o_mat"
NOW = datetime(2026, 10, 15, 12, 0)


# --- Fakes ------------------------------------------------------------------


class RegEntry:
    """Minimaler Entity-Registry-Eintrag (Objektform)."""

    def __init__(self, unique_id, entity_id) -> None:
        self.unique_id = unique_id
        self.entity_id = entity_id


class FakeConfigEntries:
    """Config-Entries-Fake inkl. `async_update_entry`-Spur.

    `async_update_entry` protokolliert VOR dem Setzen die alten Options
    (`before`) — so lässt sich belegen, dass das Kommando nicht direkt in
    `entry.options` schreibt. Danach werden die registrierten
    update-Listener aufgerufen, genau wie HA es beim echten Pfad tut
    (`entry.add_update_listener` → `_options_updated`).
    """

    def __init__(self, entries: list) -> None:
        self.entries = list(entries)
        self.updates: list[dict] = []
        self.flows: list[dict] = []
        self.flow_result: dict = {"flow_id": "flow-1"}
        self.removed: list[str] = []

    def async_entries(self, domain: str) -> list:
        return list(self.entries)

    def async_get_entry(self, entry_id: str):
        for entry in self.entries:
            if entry.entry_id == entry_id:
                return entry
        return None

    async def async_init(self, domain: str, context: dict | None = None):
        """Flow-Start-Fake: zeichnet (domain, context) auf und liefert `flow_result`."""
        self.flows.append({"domain": domain, "context": context})
        return dict(self.flow_result)

    async def async_remove(self, entry_id: str) -> None:
        self.removed.append(entry_id)
        self.entries = [entry for entry in self.entries if entry.entry_id != entry_id]

    def async_update_entry(self, entry, **kwargs) -> bool:
        self.updates.append({"entry_id": entry.entry_id, "before": dict(entry.options), **kwargs})
        for key, value in kwargs.items():
            setattr(entry, key, value)
        for listener in list(getattr(entry, "_update_listeners", [])):
            listener(entry)
        return True


class FakeHass:
    def __init__(self, entries: list | None = None) -> None:
        self.data: dict = {}
        self.config_entries = FakeConfigEntries(entries or [])
        # HA-Executor-API: führt die Funktion inline aus und protokolliert den
        # Aufruf — so lässt sich belegen, dass I/O nicht auf dem Loop läuft.
        self.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))


class FakeConnection:
    def __init__(self, user_id: str | None = "user-1", is_admin: bool = False) -> None:
        self.results: list[tuple] = []
        self.errors: list[tuple] = []
        # ``translation_*`` keyword arguments per ``send_error`` call (REQ-HOM-127);
        # ``errors`` stays a 3-tuple list so the existing assertions keep working.
        self.error_kwargs: list[tuple] = []
        self.events: list[tuple] = []
        self.subscriptions: dict = {}
        self.user = SimpleNamespace(id=user_id, is_admin=is_admin) if user_id else None

    def send_result(self, msg_id, result=None) -> None:
        self.results.append((msg_id, result))

    def send_error(self, msg_id, code, message, **kwargs) -> None:
        self.errors.append((msg_id, code, message))
        if kwargs:
            self.error_kwargs.append((msg_id, kwargs))

    def send_event(self, msg_id, event) -> None:
        self.events.append((msg_id, event))


class FakeCoordinator:
    """Coordinator-Fake: Listener-Verwaltung wie `DataUpdateCoordinator`."""

    def __init__(self) -> None:
        self.listeners: list = []
        self.updated: list = []

    def async_add_listener(self, update_callback, context=None):
        self.listeners.append(update_callback)

        def _remove() -> None:
            if update_callback in self.listeners:
                self.listeners.remove(update_callback)

        return _remove

    def async_set_updated_data(self, data) -> None:
        self.updated.append(data)
        for listener in list(self.listeners):
            listener()


def _entry(
    entry_id: str = "e1",
    person: str = "Caro",
    display: str | None = None,
    options: dict | None = None,
    goal: int = 2000,
    sys_threshold: int = 140,
    dia_threshold: int = 90,
):
    opts = dict(options or {})
    if display is not None:
        opts["person_display"] = display
    entry = SimpleNamespace(
        entry_id=entry_id,
        data={"person": person},
        options=opts,
        runtime_data=SimpleNamespace(
            daily_goal_ml=goal,
            sys_threshold=sys_threshold,
            dia_threshold=dia_threshold,
        ),
    )
    # update-Listener-Verwaltung wie beim echten ConfigEntry (nur für den
    # Options-Pfad genutzt: `entry.add_update_listener(_options_updated)`).
    entry._update_listeners = []
    entry.add_update_listener = lambda listener: (
        entry._update_listeners.append(listener) or (lambda: None)
    )
    return entry


def _store(data: dict):
    """Store-Fake: `data` ist bereits die aktive Sicht (wie im Produktionspfad)."""
    store = MagicMock()
    store.all_entries.return_value = data
    store.active_entry.side_effect = lambda entry_id: data.get(entry_id, {})
    # Aktive Lab-Sicht: der generische Panel-Fake hat keine Lab-Daten.
    store.last_active_lab_reading.return_value = None
    store.active_lab_readings.return_value = []
    return store


def _write_store() -> MagicMock:
    """Store-Fake mit async-Write-Methoden (Aufrufe + Rückgaben injizierbar)."""
    store = MagicMock()
    store.all_entries.return_value = {}
    store.active_entry.return_value = {}
    store.add_drink = AsyncMock()
    store.add_reading = AsyncMock()
    store.set_wellbeing = AsyncMock()
    store.add_lab_reading = AsyncMock()
    store.add_lab_readings = AsyncMock()
    store.void_lab_report = AsyncMock(return_value=["r1"])
    store.remove_last_lab_reading = AsyncMock(return_value=True)
    store.remove_last_drink = AsyncMock(return_value=True)
    store.remove_last_reading = AsyncMock(return_value=True)
    store.remove_last_wellbeing = AsyncMock(return_value=True)
    store.void_drink = AsyncMock(return_value=True)
    store.void_reading = AsyncMock(return_value=True)
    store.void_wellbeing = AsyncMock(return_value=True)
    store.void_lab_reading = AsyncMock(return_value=True)
    store.restore_drink = AsyncMock(return_value=True)
    store.restore_reading = AsyncMock(return_value=True)
    store.restore_wellbeing = AsyncMock(return_value=True)
    store.restore_lab_reading = AsyncMock(return_value=True)
    return store


def _write_hass(store, entries: list, coordinators: dict | None = None) -> FakeHass:
    """Fake-Hass mit Shared-Store + Runtime-Registry (je Entry ein Coordinator)."""
    hass = FakeHass(entries)
    registry: dict = {"shared": {"store": store}}
    for entry in entries:
        coordinator = (coordinators or {}).get(entry.entry_id, FakeCoordinator())
        registry[entry.entry_id] = {
            "coordinator": coordinator,
            "store": store,
            "data": MagicMock(),
        }
    hass.data[DOMAIN] = registry
    return hass


# --- Resolver (rein) --------------------------------------------------------


def test_resolve_entity_ids_maps_by_unique_id_suffix():
    """Logische Schlüssel werden über `{entry_id}_{suffix}` aufgelöst."""
    entries = [
        RegEntry("e1_sensor_drinks_today", "sensor.health_o_mat_caro_drinks_today"),
        RegEntry("e1_sensor_bp_sys", "sensor.health_o_mat_caro_blood_pressure_systolic"),
        RegEntry("e1_sensor_wellbeing_since", "sensor.health_o_mat_caro_wellbeing_last_reported"),
    ]

    mapping = ws_api.resolve_entity_ids(entries, "e1")

    assert set(mapping) == set(ws_api.ENTITY_SUFFIXES)
    assert mapping["drinks_today"] == "sensor.health_o_mat_caro_drinks_today"
    assert mapping["bp_sys"] == "sensor.health_o_mat_caro_blood_pressure_systolic"
    assert mapping["wellbeing"] == "sensor.health_o_mat_caro_wellbeing_last_reported"
    # Fehlende Entities → None, kein Crash
    assert mapping["percent"] is None
    assert mapping["bp_history"] is None


def test_resolve_entity_ids_never_leaks_other_entries():
    """Fremde Entries und unvollständige Einträge werden ignoriert (kein Raten)."""
    entries = [
        RegEntry("e2_sensor_drinks_today", "sensor.health_o_mat_max_drinks_today"),
        RegEntry(None, "sensor.health_o_mat_caro_drinks_today"),
        RegEntry("e1_sensor_drinks_today", None),
    ]

    mapping = ws_api.resolve_entity_ids(entries, "e1")

    assert mapping["drinks_today"] is None
    assert "sensor.health_o_mat_max_drinks_today" not in mapping.values()
    assert "sensor.health_o_mat_caro_drinks_today" not in mapping.values()


def test_resolve_entity_ids_accepts_mapping_entries():
    """Auch Dict-förmige Registry-Einträge (z. B. aus Tests/Serialisierung) zählen."""
    entries = [{"unique_id": "e1_sensor_goal_percent", "entity_id": "sensor.caro_goal_percent"}]

    assert ws_api.resolve_entity_ids(entries, "e1")["percent"] == "sensor.caro_goal_percent"


def test_entity_ids_for_entry_tolerates_registry_failure(monkeypatch):
    """Bricht die Entity-Registry weg, kommt eine vollständige None-Map zurück."""
    monkeypatch.setattr(ws_api.er, "async_get", MagicMock(side_effect=RuntimeError("boom")))

    mapping = ws_api.entity_ids_for_entry(FakeHass(), "e1")

    assert set(mapping) == set(ws_api.ENTITY_SUFFIXES)
    assert all(value is None for value in mapping.values())


def test_entity_ids_for_entry_uses_registry_per_config_entry(monkeypatch):
    """Der Resolver fragt die Registry gezielt für den Config-Entry ab."""
    seen: list[str] = []

    def _entries(registry, entry_id):
        seen.append(entry_id)
        return [RegEntry(f"{entry_id}_sensor_bp_category", "sensor.caro_bp_category")]

    monkeypatch.setattr(ws_api.er, "async_get", lambda hass: object())
    monkeypatch.setattr(ws_api.er, "async_entries_for_config_entry", _entries)

    mapping = ws_api.entity_ids_for_entry(FakeHass(), "e7")

    assert seen == ["e7"]
    assert mapping["bp_category"] == "sensor.caro_bp_category"


# --- pace_label (String-Vertrag der UI) -------------------------------------


def test_pace_label_maps_status_and_goal_reached():
    """`pace_label` bildet den Logik-Status auf den UI-String ab (+goal_reached)."""
    assert ws_api.pace_label({"status": "ahead"}, 1500, 2000) == "ahead"
    assert ws_api.pace_label({"status": "on_track"}, 1000, 2000) == "on_track"
    assert ws_api.pace_label({"status": "behind"}, 500, 2000) == "behind"
    # Ziel erreicht (auch exakt) hat Vorrang vor dem Logik-Status.
    assert ws_api.pace_label({"status": "ahead"}, 2000, 2000) == "goal_reached"
    assert ws_api.pace_label({"status": "ahead"}, 2500, 2000) == "goal_reached"


def test_pace_label_without_goal_is_none():
    """Ohne (positives) Tagesziel gibt es keinen Soll-Verlauf → None."""
    assert ws_api.pace_label({"status": None}, 500, 0) is None
    assert ws_api.pace_label({"status": None}, 500, -1) is None


def test_pace_label_tolerates_missing_status():
    """Fehlender/ungültiger Status → None statt eines falschen Labels."""
    assert ws_api.pace_label({}, 500, 2000) is None
    assert ws_api.pace_label({"status": 42}, 500, 2000) is None


# --- list_persons -----------------------------------------------------------


def test_list_persons_returns_entries_sorted_with_device_id(monkeypatch):
    """Personenliste: entry_id + Anzeigename (Options-Override) + Device-ID."""
    hass = FakeHass([_entry("e2", person="Max"), _entry("e1", person="caro", display="Caro")])
    monkeypatch.setattr(ws_api.dr, "async_get", lambda hass: object())
    monkeypatch.setattr(
        ws_api.dr,
        "async_entries_for_config_entry",
        lambda registry, entry_id: [SimpleNamespace(id=f"dev-{entry_id}")],
    )

    persons = ws_api.list_persons(hass)

    assert persons == [
        {
            "entry_id": "e1",
            "display_name": "Caro",
            "device_id": "dev-e1",
            "person_slug": "caro",
            "areas": {
                "drink": True,
                "bp": True,
                "wellbeing": True,
                "symptoms": True,
                "labs": True,
            },
        },
        {
            "entry_id": "e2",
            "display_name": "Max",
            "device_id": "dev-e2",
            "person_slug": "Max",
            "areas": {
                "drink": True,
                "bp": True,
                "wellbeing": True,
                "symptoms": True,
                "labs": True,
            },
        },
    ]


def test_list_persons_includes_slug_and_areas(monkeypatch):
    """`person_slug` ist der stabile entry.data-Anker, `areas` die aktiven Flächen."""
    entry = _entry("e1", person="caro", display="Caro (Privat)", options={"areas": {"bp": False}})
    hass = FakeHass([entry])
    monkeypatch.setattr(ws_api.dr, "async_get", lambda hass: object())
    monkeypatch.setattr(ws_api.dr, "async_entries_for_config_entry", lambda registry, entry_id: [])

    person = ws_api.list_persons(hass)[0]

    assert person["person_slug"] == "caro"  # entry.data["person"], NICHT der Anzeigename
    assert person["person_slug"] != person["display_name"]
    assert person["areas"] == {
        "drink": True,
        "bp": False,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }


def test_list_persons_without_device(monkeypatch):
    """Ohne Device-Eintrag bleibt device_id None (kein Crash)."""
    hass = FakeHass([_entry("e1", person="Caro")])
    monkeypatch.setattr(ws_api.dr, "async_get", lambda hass: object())
    monkeypatch.setattr(ws_api.dr, "async_entries_for_config_entry", lambda registry, entry_id: [])

    assert ws_api.list_persons(hass)[0]["device_id"] is None


def test_list_persons_survives_config_entry_failure(monkeypatch):
    """Config-Entries nicht lesbar → leere Liste statt Exception."""
    hass = FakeHass()
    monkeypatch.setattr(hass.config_entries, "async_entries", MagicMock(side_effect=RuntimeError))

    assert ws_api.list_persons(hass) == []


# --- panel_data -------------------------------------------------------------


def _panel_hass(store_data: dict, entry, registry_entries: list, monkeypatch) -> FakeHass:
    hass = FakeHass([entry])
    hass.data[DOMAIN] = {
        "shared": {"store": _store(store_data)},
        entry.entry_id: {
            "coordinator": MagicMock(),
            "store": _store(store_data),
            "data": MagicMock(),
        },
    }
    monkeypatch.setattr(ws_api.er, "async_get", lambda hass: object())
    monkeypatch.setattr(
        ws_api.er,
        "async_entries_for_config_entry",
        lambda registry, entry_id: list(registry_entries),
    )
    monkeypatch.setattr(ws_api.dt_util, "now", lambda: NOW)
    return hass


def _sample_store_data() -> dict:
    return {
        "e1": {
            "person": "Caro",
            "total_ml_lifetime": 1234,
            "drinks": [
                {"ts": "2026-10-14T20:00:00", "ml": 500, "type": "Wasser", "src": "button"},
                {"ts": "2026-10-15T03:00:00", "ml": 200, "type": "Kaffee", "src": "service"},
                {"ts": "2026-10-15T08:00:00", "ml": 300, "type": "Wasser", "src": "service"},
            ],
            "readings": [
                {"ts": "2026-10-14T09:00:00", "sys": 120, "dia": 80, "pulse": 60},
                {"ts": "2026-10-15T09:30:00", "sys": 150, "dia": 95, "pulse": 70},
            ],
            "wellbeing": {"status": "good", "ts": "2026-10-15T10:00:00"},
            "wellbeing_history": [{"status": "okay", "ts": "2026-10-14T10:00:00"}],
        }
    }


def _registry_entries() -> list:
    return [
        RegEntry("e1_sensor_drinks_today", "sensor.caro_drinks_today"),
        RegEntry("e1_sensor_goal_percent", "sensor.caro_goal_percent"),
        RegEntry("e1_sensor_lifetime_total", "sensor.caro_lifetime_total"),
        RegEntry("e1_sensor_bp_sys", "sensor.caro_bp_sys"),
        RegEntry("e1_sensor_bp_dia", "sensor.caro_bp_dia"),
        RegEntry("e1_sensor_bp_pulse", "sensor.caro_bp_pulse"),
        RegEntry("e1_sensor_bp_category", "sensor.caro_bp_category"),
        RegEntry("e1_sensor_wellbeing_since", "sensor.caro_wellbeing_since"),
        RegEntry("e1_sensor_drinks_history", "sensor.caro_drinks_history"),
        RegEntry("e1_sensor_bp_history", "sensor.caro_bp_history"),
    ]


def test_panel_data_full_payload(monkeypatch):
    """panel_data liefert das definierte Shape mit korrekten Werten (reset_hour=4)."""
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 4})
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_panel_data(
            hass, connection, {"id": 1, "type": ws_api.COMMAND_PANEL_DATA, "entry_id": "e1"}
        )
    )

    assert connection.errors == []
    msg_id, payload = connection.results[0]
    assert msg_id == 1

    # Kopf
    assert payload["entry_id"] == "e1"
    assert payload["person"] == "Caro"
    assert payload["person_slug"] == "Caro"
    assert payload["areas"] == {
        "drink": True,
        "bp": True,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }
    assert payload["goal_ml"] == 2000
    assert payload["reset_hour"] == 4

    # Heute (Tagesgrenze 04:00 → 03:00-Buchung zählt zum Vortag)
    today = payload["today"]
    assert today["ml"] == 300
    assert today["percent"] == 15.0
    assert today["count"] == 1
    assert today["breakdown"] == {"Wasser": 300}
    assert today["yesterday_ml"] == 700
    assert today["pace"] == "behind"

    # Blutdruck
    bp = payload["bp"]
    assert (bp["sys"], bp["dia"], bp["pulse"]) == (150, 95, 70)
    assert bp["at"] == "2026-10-15T09:30:00"
    assert bp["avg7"] == {"sys": 135.0, "dia": 87.5, "pulse": 65.0}
    assert bp["category"] == "grade_1"
    assert bp["warning"] is True
    assert len(bp["entries"]) == 2

    # Wohlbefinden
    wellbeing = payload["wellbeing"]
    assert wellbeing["key"] == "good"
    assert wellbeing["label"] == "Gut"
    assert wellbeing["emoji"] == "🙂"
    assert wellbeing["at"] == "2026-10-15T10:00:00"
    assert wellbeing["history"] == [
        {
            "key": "okay",
            "label": "Okay",
            "emoji": "😐",
            "image": None,
            "score": 5,
            "ts": "2026-10-14T10:00:00",
        }
    ]

    # Entity-Bindung (unique_id-Suffix, nicht geraten)
    assert payload["entities"]["drinks_today"] == "sensor.caro_drinks_today"
    assert payload["entities"]["bp_history"] == "sensor.caro_bp_history"
    assert set(payload["entities"]) == set(ws_api.ENTITY_SUFFIXES)


# L2-Panel-JS liest `today.pace` als String; diese Menge ist der stabile Vertrag.
_PACE_LABELS = {"goal_reached", "ahead", "on_track", "behind"}


@pytest.mark.parametrize(
    ("ml", "expected_pace"),
    [
        (1300, "ahead"),  # Soll bei Halbzeit 1000, Toleranz 200 → +300
        (1000, "on_track"),  # exakt auf dem Soll
        (600, "behind"),  # -400 → unter dem Band
        (2000, "goal_reached"),  # Ziel erreicht (Vorrang vor "ahead")
    ],
)
def test_panel_data_pace_uses_logic_hydration_pace(monkeypatch, ml, expected_pace):
    """`today.pace` liefert echte Labels aus `logic.hydration_pace` (reset_hour=0)."""
    data = {"e1": {"drinks": [{"ts": "2026-10-15T09:00:00", "ml": ml, "type": "Wasser"}]}}
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 0})
    hass = _panel_hass(data, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["today"]["pace"] == expected_pace
    assert payload["today"]["pace"] in _PACE_LABELS


def test_panel_data_pace_detail_fields_are_additive(monkeypatch):
    """Zusätzliche Detailwerte (expected/delta/forecast) ohne Umbenennung."""
    data = {"e1": {"drinks": [{"ts": "2026-10-15T09:00:00", "ml": 1300, "type": "Wasser"}]}}
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 0})
    hass = _panel_hass(data, entry, [], monkeypatch)

    today = ws_api.build_panel_data(hass, "e1", NOW)["today"]

    # Bestehender Vertrag unverändert …
    assert today["ml"] == 1300
    assert today["percent"] == 65.0
    assert today["pace"] == "ahead"
    # … plus neue, rein additive Felder.
    assert today["expected_ml"] == 1000.0
    assert today["delta_ml"] == 300.0
    assert today["forecast_ml"] == 2600.0


def test_panel_data_pace_detail_fields_without_goal_are_none(monkeypatch):
    """Ohne Ziel: pace + Detailwerte None (kein Soll-Verlauf), kein Crash."""
    entry = _entry(goal=0, options={"daily_goal_ml": 0, "daily_reset_hour": 0})
    hass = _panel_hass({"e1": {"drinks": []}}, entry, [], monkeypatch)

    today = ws_api.build_panel_data(hass, "e1", NOW)["today"]

    assert today["pace"] is None
    assert today["expected_ml"] is None
    assert today["delta_ml"] is None
    assert today["forecast_ml"] is None


def test_panel_data_pace_never_emits_unknown_label(monkeypatch):
    """`today.pace` bleibt über alle Ist-Stände auf die bekannten Labels begrenzt."""
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 0})
    for ml in (0, 100, 600, 1000, 1300, 2000, 5000):
        data = {"e1": {"drinks": [{"ts": "2026-10-15T09:00:00", "ml": ml, "type": "Wasser"}]}}
        hass = _panel_hass(data, entry, [], monkeypatch)

        assert ws_api.build_panel_data(hass, "e1", NOW)["today"]["pace"] in _PACE_LABELS


def test_panel_data_person_anchor_is_stable_service_anchor(monkeypatch):
    """`person` = Anzeigename, `person_anchor` = stabiler Service-Anker (entry.data)."""
    entry = _entry("e1", person="caro", display="Caro (Privat)")
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    # Anzeigename (options.person_display überschreibt)
    assert payload["person"] == "Caro (Privat)"
    # Stabiler Service-Anker = entry.data["person"], den `get_runtime_data` matcht
    assert payload["person_anchor"] == "caro"
    assert payload["person_anchor"] != payload["person"]


def test_panel_data_person_anchor_without_display_override(monkeypatch):
    """Ohne Options-Override sind Anzeigename und Service-Anker identisch."""
    entry = _entry("e1", person="Caro")
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["person"] == "Caro"
    assert payload["person_anchor"] == "Caro"


def test_panel_data_carries_slug_and_areas(monkeypatch):
    """`person_slug` (stabil) + `areas` (deaktivierter Bereich) im Panel-Payload."""
    entry = _entry("e1", person="caro", display="Caro", options={"areas": {"drink": False}})
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["person_slug"] == "caro"
    assert payload["areas"] == {
        "drink": False,
        "bp": True,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }


# Top-Level-Vertrag des Panel-Payloads (additiv erweitert um `quick_drinks`).
_PANEL_TOP_LEVEL_KEYS = {
    "entry_id",
    "person",
    "person_slug",
    "areas",
    "person_anchor",
    "goal_ml",
    "reset_hour",
    "today",
    "undo",
    "bp",
    "wellbeing",
    "wellbeing_scale",
    "quick_drinks",
    "wellbeing_confirm",
    "lab_hide_panel_disclaimer",
    "symptoms",
    "labs",
    "entities",
}


def test_panel_data_top_level_keys_are_additive(monkeypatch):
    """`quick_drinks` kommt hinzu, alle bestehenden Keys bleiben unverändert."""
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 4})
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert set(payload) == _PANEL_TOP_LEVEL_KEYS


def test_panel_data_quick_drinks_from_options(monkeypatch):
    """Konfigurierte Quick-Drinks (Key/Label/ml/Icon) landen im Panel-Payload."""
    configured = [
        {"key": "slot_0", "label": "Kaffee", "ml": 250, "icon": "mdi:coffee"},
        {"key": "slot_1", "label": "Wasser", "ml": 500, "icon": "mdi:glass-water"},
    ]
    entry = _entry(options={"quick_drinks": configured})
    hass = _panel_hass({}, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["quick_drinks"] == [
        {"key": "slot_0", "label": "Kaffee", "ml": 250, "icon": "mdi:coffee"},
        {"key": "slot_1", "label": "Wasser", "ml": 500, "icon": "mdi:glass-water"},
    ]


def test_panel_data_quick_drinks_default_fallback(monkeypatch):
    """Ohne Option: Standard-Set als frische Kopien (kein geteiltes Dict)."""
    entry = _entry()
    hass = _panel_hass({}, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["quick_drinks"] == ws_api.DEFAULT_QUICK_DRINKS
    assert payload["quick_drinks"][0] is not ws_api.DEFAULT_QUICK_DRINKS[0]
    assert payload["quick_drinks"][0]["key"] == "glas_wasser"
    assert payload["quick_drinks"][0]["ml"] == 200


def test_panel_data_unknown_entry_sends_error(monkeypatch):
    """Unbekannte/nicht geladene entry_id → sauberer WS-Fehler, kein Crash."""
    hass = FakeHass([_entry()])
    hass.data[DOMAIN] = {"shared": {}}
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_panel_data(
            hass, connection, {"id": 9, "type": ws_api.COMMAND_PANEL_DATA, "entry_id": "nope"}
        )
    )

    assert connection.results == []
    assert connection.errors[0][0] == 9
    assert connection.errors[0][1] == "not_found"


def test_panel_data_without_store_or_readings(monkeypatch):
    """Entry ohne Store-Daten: vollständiges Shape, alle Werte leer/None."""
    entry = _entry(goal=0, options={"daily_goal_ml": 0, "daily_reset_hour": 0})
    hass = _panel_hass({}, entry, [], monkeypatch)
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_panel_data(
            hass, connection, {"id": 2, "type": ws_api.COMMAND_PANEL_DATA, "entry_id": "e1"}
        )
    )

    payload = connection.results[0][1]
    assert payload["goal_ml"] == 0
    assert payload["today"]["ml"] == 0
    assert payload["today"]["percent"] == 0.0  # kein Ziel → kein ZeroDivisionError
    assert payload["today"]["pace"] is None
    assert payload["bp"]["sys"] is None
    assert payload["bp"]["avg7"] == {"sys": None, "dia": None, "pulse": None}
    assert payload["bp"]["category"] is None
    assert payload["bp"]["warning"] is False
    assert payload["bp"]["entries"] == []
    assert payload["wellbeing"]["key"] is None
    assert payload["wellbeing"]["history"] == []
    assert all(value is None for value in payload["entities"].values())


def test_panel_data_warning_respects_thresholds(monkeypatch):
    """Warnung ab Erreichen der (Runtime-)Schwellen — Grenze inklusive (O-5 = A)."""
    data = {
        "e1": {
            "drinks": [],
            "readings": [{"ts": "2026-10-15T09:00:00", "sys": 140, "dia": 90, "pulse": 60}],
        }
    }
    entry = _entry(sys_threshold=140, dia_threshold=90)
    hass = _panel_hass(data, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)
    assert payload is not None
    # Exakt auf der Schwelle zählt bereits als Warnung (Hypertonie "ab 140/90")
    # — identisch zum Binary Sensor, der ebenfalls `>=` prüft.
    assert payload["bp"]["warning"] is True

    data["e1"]["readings"] = [{"ts": "2026-10-15T09:00:00", "sys": 141, "dia": 90, "pulse": 60}]
    assert ws_api.build_panel_data(hass, "e1", NOW)["bp"]["warning"] is True


def test_panel_data_warning_below_threshold(monkeypatch):
    """Knapp unter der Schwelle (139/89) warnt das Panel nicht."""
    data = {
        "e1": {
            "drinks": [],
            "readings": [{"ts": "2026-10-15T09:00:00", "sys": 139, "dia": 89, "pulse": 60}],
        }
    }
    entry = _entry(sys_threshold=140, dia_threshold=90)
    hass = _panel_hass(data, entry, [], monkeypatch)

    assert ws_api.build_panel_data(hass, "e1", NOW)["bp"]["warning"] is False


def test_panel_data_caps_bp_entries(monkeypatch):
    """Der Verlauf ist auf die letzten 30 Messungen begrenzt (Payload-Größe)."""
    readings = [
        {"ts": f"2026-09-{day:02d}T09:00:00", "sys": 120, "dia": 80, "pulse": 60}
        for day in range(1, 31)
    ]
    readings.append({"ts": "2026-10-14T23:00:00", "sys": 199, "dia": 99, "pulse": 99})
    data = {"e1": {"drinks": [], "readings": readings}}
    hass = _panel_hass(data, _entry(), [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert len(payload["bp"]["entries"]) == ws_api.BP_ENTRIES_LIMIT
    assert payload["bp"]["entries"][-1]["sys"] == 199  # neueste Messung zuletzt
    assert payload["bp"]["sys"] == 199


def test_panel_data_survives_broken_store(monkeypatch):
    """Fehlender Shared-Store → Null-Payload statt Exception."""
    entry = _entry()
    hass = FakeHass([entry])
    hass.data[DOMAIN] = {entry.entry_id: {"coordinator": MagicMock()}}
    monkeypatch.setattr(ws_api.er, "async_get", lambda hass: object())
    monkeypatch.setattr(ws_api.er, "async_entries_for_config_entry", lambda registry, entry_id: [])

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["today"]["ml"] == 0
    assert payload["bp"]["entries"] == []


# --- Registrierung ----------------------------------------------------------

_ALL_COMMANDS = (
    ws_api.COMMAND_LIST_PERSONS,
    ws_api.COMMAND_PANEL_DATA,
    ws_api.COMMAND_BOOK_DRINK,
    ws_api.COMMAND_UNDO_LAST,
    ws_api.COMMAND_LIST_HISTORY,
    ws_api.COMMAND_VOID_ENTRY,
    ws_api.COMMAND_RESTORE_ENTRY,
    ws_api.COMMAND_SAVE_MEASUREMENT,
    ws_api.COMMAND_ADD_LAB_VALUE,
    ws_api.COMMAND_GET_LAB_VALUE,
    ws_api.COMMAND_ADD_LAB_REPORT,
    ws_api.COMMAND_REMOVE_LAB_REPORT,
    ws_api.COMMAND_REMOVE_LAST_LAB_VALUE,
    ws_api.COMMAND_ADD_SYMPTOM,
    ws_api.COMMAND_ADD_SYMPTOM_TEXT,
    ws_api.COMMAND_UNDO_SYMPTOM,
    ws_api.COMMAND_SET_WELLBEING,
    ws_api.COMMAND_SUBSCRIBE,
    ws_api.COMMAND_GET_UI_SETTINGS,
    ws_api.COMMAND_SET_UI_SETTINGS,
    ws_api.COMMAND_GET_SETTINGS,
    ws_api.COMMAND_SET_SETTINGS,
    ws_api.COMMAND_EXPORT_CSV,
    ws_api.COMMAND_START_PERSON_FLOW,
    ws_api.COMMAND_DELETE_PERSON,
    ws_api.COMMAND_BACKUP,
    ws_api.COMMAND_LIST_IMPORT_FILES,
    ws_api.COMMAND_RESTORE_BACKUP,
    ws_api.COMMAND_IMPORT_CSV,
)


def test_register_ws_api_is_idempotent_and_schema_validates(monkeypatch):
    """Zweimaliges Registrieren erzeugt keine Duplikate; Schemas sind strikt."""
    hass = FakeHass()
    calls: list[tuple] = []

    def _spy(hass, command, handler, schema):
        calls.append((command, handler, schema))

    monkeypatch.setattr(ws_api.websocket_api, "async_register_command", _spy)

    asyncio.run(ws_api.async_register_ws_api(hass))
    asyncio.run(ws_api.async_register_ws_api(hass))

    assert [command for command, _handler, _schema in calls] == list(_ALL_COMMANDS)
    assert ws_api.shared_data(hass)[ws_api.WS_MARKER] is True

    # async_response wandelt die Coroutine in den (synchronen) WS-Handler
    for _command, handler, _schema in calls:
        assert not asyncio.iscoroutinefunction(handler)

    schemas = {command: schema for command, _handler, schema in calls}

    # panel_data: entry_id Pflicht
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_PANEL_DATA]({"id": 1, "type": ws_api.COMMAND_PANEL_DATA})
    assert (
        schemas[ws_api.COMMAND_PANEL_DATA](
            {"id": 1, "type": ws_api.COMMAND_PANEL_DATA, "entry_id": "e1"}
        )["entry_id"]
        == "e1"
    )

    # book_drink: ml Pflicht und bereichsgeprüft
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_BOOK_DRINK](
            {"id": 1, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1"}
        )
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_BOOK_DRINK](
            {"id": 1, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1", "ml": 0}
        )
    assert (
        schemas[ws_api.COMMAND_BOOK_DRINK](
            {"id": 1, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1", "ml": 250}
        )["ml"]
        == 250
    )

    # list_history: entry_id + kind Pflicht, include_voided strikt bool
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_LIST_HISTORY](
            {"id": 1, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1"}
        )
    assert (
        schemas[ws_api.COMMAND_LIST_HISTORY](
            {
                "id": 1,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": "drinks",
            }
        )["include_voided"]
        is False
    )
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_LIST_HISTORY](
            {
                "id": 1,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": "drinks",
                "include_voided": "true",
            }
        )

    # list_history: Pagination/Fenster — strikt int, `limit` hart auf den Cap
    # begrenzt (Über-Cap = Schema-Fehler, kein stilles Kappen), `offset` >= 0.
    history_schema = schemas[ws_api.COMMAND_LIST_HISTORY]
    defaults = history_schema(
        {"id": 1, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": "drinks"}
    )
    assert defaults["offset"] == 0
    assert defaults["include_report_ref"] is False
    assert "limit" not in defaults
    assert (
        history_schema(
            {
                "id": 1,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": "drinks",
                "limit": 1000,
            }
        )["limit"]
        == 1000
    )
    assert (
        history_schema(
            {
                "id": 1,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": "drinks",
                "since": "2026-10-14T08:00:00Z",
            }
        )["since"]
        == "2026-10-14T08:00:00Z"
    )
    for invalid_extra in (
        {"limit": 1001},
        {"limit": 0},
        {"limit": "10"},
        {"offset": -1},
        {"include_report_ref": "true"},
    ):
        with pytest.raises(vol.Invalid):
            history_schema(
                {
                    "id": 1,
                    "type": ws_api.COMMAND_LIST_HISTORY,
                    "entry_id": "e1",
                    "kind": "drinks",
                    **invalid_extra,
                }
            )

    # void_entry/restore_entry: item_id Pflicht (`id` ist die Message-ID)
    for command in (ws_api.COMMAND_VOID_ENTRY, ws_api.COMMAND_RESTORE_ENTRY):
        with pytest.raises(vol.Invalid):
            schemas[command]({"id": 1, "type": command, "entry_id": "e1", "kind": "drinks"})
        assert (
            schemas[command](
                {
                    "id": 1,
                    "type": command,
                    "entry_id": "e1",
                    "kind": "wellbeing",
                    "item_id": "w1",
                }
            )["item_id"]
            == "w1"
        )

    # save_measurement: sys/dia Pflicht und bereichsgeprüft
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_SAVE_MEASUREMENT](
            {"id": 1, "type": ws_api.COMMAND_SAVE_MEASUREMENT, "entry_id": "e1", "sys": 120}
        )
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_SAVE_MEASUREMENT](
            {
                "id": 1,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 10,
            }
        )

    # set_wellbeing: key ODER score (die Pflichtprüfung macht der Handler)
    assert (
        schemas[ws_api.COMMAND_SET_WELLBEING](
            {"id": 1, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "key": "good"}
        )["key"]
        == "good"
    )
    assert (
        schemas[ws_api.COMMAND_SET_WELLBEING](
            {"id": 1, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "score": 7}
        )["score"]
        == 7
    )

    # subscribe: entry_id optional (ohne → alle Personen)
    assert schemas[ws_api.COMMAND_SUBSCRIBE]({"id": 1, "type": ws_api.COMMAND_SUBSCRIBE})["id"] == 1

    # set_ui_settings: selected_person + prefs optional
    assert schemas[ws_api.COMMAND_SET_UI_SETTINGS](
        {"id": 1, "type": ws_api.COMMAND_SET_UI_SETTINGS, "prefs": {"compact": True}}
    )["prefs"] == {"compact": True}

    # get_settings: entry_id Pflicht
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_GET_SETTINGS]({"id": 1, "type": ws_api.COMMAND_GET_SETTINGS})

    # set_settings: entry_id Pflicht, Settings-Felder durchgereicht (Wertprüfung
    # übernimmt parse_settings_message), unbekannte Felder hart abgewiesen.
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_SET_SETTINGS]({"id": 1, "type": ws_api.COMMAND_SET_SETTINGS})
    parsed = schemas[ws_api.COMMAND_SET_SETTINGS](
        {
            "id": 1,
            "type": ws_api.COMMAND_SET_SETTINGS,
            "entry_id": "e1",
            "daily_goal_ml": 2500,
            "quick_drinks": [{"key": "a", "label": "A", "ml": 200, "icon": "mdi:cup-water"}],
        }
    )
    assert parsed["daily_goal_ml"] == 2500
    assert parsed["quick_drinks"][0]["ml"] == 200
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_SET_SETTINGS](
            {"id": 1, "type": ws_api.COMMAND_SET_SETTINGS, "entry_id": "e1", "bogus": 1}
        )

    # export_csv: entry_id/dataset optional, unbekannte Felder abgewiesen
    assert (
        schemas[ws_api.COMMAND_EXPORT_CSV](
            {"id": 1, "type": ws_api.COMMAND_EXPORT_CSV, "entry_id": "e1", "dataset": "drinks"}
        )["dataset"]
        == "drinks"
    )
    assert (
        schemas[ws_api.COMMAND_EXPORT_CSV]({"id": 1, "type": ws_api.COMMAND_EXPORT_CSV})["id"] == 1
    )
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_EXPORT_CSV]({"id": 1, "type": ws_api.COMMAND_EXPORT_CSV, "bogus": 1})

    # delete_person: entry_id + confirm sind Pflicht
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_DELETE_PERSON](
            {"id": 1, "type": ws_api.COMMAND_DELETE_PERSON, "entry_id": "e1"}
        )
    assert (
        schemas[ws_api.COMMAND_DELETE_PERSON](
            {
                "id": 1,
                "type": ws_api.COMMAND_DELETE_PERSON,
                "entry_id": "e1",
                "confirm": "caro",
            }
        )["confirm"]
        == "caro"
    )

    # start_person_flow / backup: keine Parameter
    assert (
        schemas[ws_api.COMMAND_START_PERSON_FLOW](
            {"id": 1, "type": ws_api.COMMAND_START_PERSON_FLOW}
        )["id"]
        == 1
    )
    assert schemas[ws_api.COMMAND_BACKUP]({"id": 1, "type": ws_api.COMMAND_BACKUP})["id"] == 1
    assert (
        schemas[ws_api.COMMAND_RESTORE_BACKUP](
            {
                "id": 1,
                "type": ws_api.COMMAND_RESTORE_BACKUP,
                "filename": "backup.json",
            }
        )["mode"]
        == "merge"
    )


def test_settings_schema_daily_goal_ml_matches_options_flow_bounds():
    """ws_api.SETTINGS_SCHEMA muss dieselben daily_goal_ml-Grenzen durchsetzen wie
    der Options-Flow/die Number-Entity (eine Quelle: const.MIN/MAX_DAILY_GOAL_ML),
    nicht mehr die vorherige losere `vol.Range(min=1)`-Prüfung."""
    assert ws_api.SETTINGS_SCHEMA({"daily_goal_ml": 2000})["daily_goal_ml"] == 2000
    for bogus in (1, 499, 50_000_000):
        with pytest.raises(vol.Invalid):
            ws_api.SETTINGS_SCHEMA({"daily_goal_ml": bogus})


def test_settings_schema_enforces_text_length_limits():
    """person_display und quick_drinks[].key/label waren vorher plain `str` ohne
    Obergrenze — ein überlanger Wert muss jetzt abgewiesen werden."""
    with pytest.raises(vol.Invalid):
        ws_api.SETTINGS_SCHEMA({"person_display": "x" * (ws_api.MAX_PERSON_DISPLAY_LEN + 1)})
    assert ws_api.SETTINGS_SCHEMA({"person_display": "x" * ws_api.MAX_PERSON_DISPLAY_LEN})

    with pytest.raises(vol.Invalid):
        ws_api.SETTINGS_SCHEMA(
            {
                "quick_drinks": [
                    {
                        "key": "x" * (ws_api.MAX_QUICK_DRINK_KEY_LEN + 1),
                        "label": "A",
                        "ml": 200,
                    }
                ]
            }
        )
    with pytest.raises(vol.Invalid):
        ws_api.SETTINGS_SCHEMA(
            {
                "quick_drinks": [
                    {
                        "key": "a",
                        "label": "x" * (ws_api.MAX_QUICK_DRINK_LABEL_LEN + 1),
                        "ml": 200,
                    }
                ]
            }
        )
    assert ws_api.SETTINGS_SCHEMA(
        {
            "quick_drinks": [
                {
                    "key": "x" * ws_api.MAX_QUICK_DRINK_KEY_LEN,
                    "label": "x" * ws_api.MAX_QUICK_DRINK_LABEL_LEN,
                    "ml": 200,
                }
            ]
        }
    )


def test_register_ws_api_uses_real_registration():
    """Echte Registrierung (ohne Mock): alle Kommandos + Schemas landen in hass.data."""
    hass = FakeHass()

    asyncio.run(ws_api.async_register_ws_api(hass))

    handlers = hass.data["websocket_api"]
    assert set(handlers) == set(_ALL_COMMANDS)

    for handler, _schema in handlers.values():
        assert not asyncio.iscoroutinefunction(handler)  # async_response → sync

    _handler, book_schema = handlers[ws_api.COMMAND_BOOK_DRINK]
    with pytest.raises(vol.Invalid):
        book_schema({"id": 3, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1"})  # ml fehlt


def test_register_ws_api_guards_exactly_the_admin_commands(monkeypatch):
    """Der Admin-Guard wird NUR auf die admin-only Kommandos angewendet."""
    hass = FakeHass()
    calls: list[tuple] = []
    guarded: list = []

    class _Guarded:
        """Marker: `_admin_guard` wurde für diesen Handler aufgerufen."""

        def __init__(self, inner) -> None:
            self.inner = inner

    def _spy_register(hass, command, handler, schema):
        calls.append((command, isinstance(handler, _Guarded)))

    def _spy_guard(handler):
        guarded.append(handler)
        return _Guarded(handler)

    monkeypatch.setattr(ws_api.websocket_api, "async_register_command", _spy_register)
    monkeypatch.setattr(ws_api, "_admin_guard", _spy_guard)

    asyncio.run(ws_api.async_register_ws_api(hass))

    assert len(calls) == len(_ALL_COMMANDS)
    assert len(guarded) == len(ws_api.ADMIN_ONLY_COMMANDS)
    for command, is_guarded in calls:
        assert is_guarded is (command in ws_api.ADMIN_ONLY_COMMANDS)


def test_list_persons_handler_sends_result(monkeypatch):
    """`health_o_mat/list_persons` antwortet im definierten Shape."""
    hass = FakeHass([_entry("e1", person="Caro")])
    monkeypatch.setattr(ws_api.dr, "async_get", lambda hass: object())
    monkeypatch.setattr(ws_api.dr, "async_entries_for_config_entry", lambda registry, entry_id: [])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_persons(
            hass, connection, {"id": 5, "type": ws_api.COMMAND_LIST_PERSONS}
        )
    )

    assert connection.results == [
        (
            5,
            {
                "persons": [
                    {
                        "entry_id": "e1",
                        "display_name": "Caro",
                        "device_id": None,
                        "person_slug": "Caro",
                        "areas": {
                            "drink": True,
                            "bp": True,
                            "wellbeing": True,
                            "symptoms": True,
                            "labs": True,
                        },
                    }
                ]
            },
        )
    ]


# --- Undo-Kind-Normalisierung (rein) ----------------------------------------


def test_normalize_undo_kind_aliases():
    """`drink`/`drinks` → Getränke, `blood_pressure` → BP, fehlend → Getränke."""
    assert ws_api.normalize_undo_kind(None) == "drinks"
    assert ws_api.normalize_undo_kind("") == "drinks"
    assert ws_api.normalize_undo_kind("drink") == "drinks"
    assert ws_api.normalize_undo_kind("DRINKS") == "drinks"
    assert ws_api.normalize_undo_kind(" blood_pressure ") == "blood_pressure"
    assert ws_api.normalize_undo_kind("tea") is None
    assert ws_api.normalize_undo_kind(5) is None


# --- book_drink -------------------------------------------------------------


def _now(monkeypatch) -> None:
    monkeypatch.setattr(ws_api.dt_util, "now", lambda: NOW)


def test_book_drink_calls_store_and_refreshes(monkeypatch):
    """book_drink bucht ml+Typ über `store.add_drink` und triggert den Refresh."""
    _now(monkeypatch)
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {
                "id": 1,
                "type": ws_api.COMMAND_BOOK_DRINK,
                "entry_id": "e1",
                "ml": 250,
                "drink_type": "Kaffee",
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [(1, None)]
    store.add_drink.assert_awaited_once()
    entry_id, ts, ml, drink_type, src = store.add_drink.await_args.args
    assert (entry_id, ml, drink_type) == ("e1", 250, "Kaffee")
    assert ts == NOW.isoformat()
    assert coordinator.updated == [NOW.isoformat()]


def test_book_drink_defaults_drink_type_to_eigen(monkeypatch):
    """Ohne `drink_type` wird der neutrale Standardtyp 'Eigen' gebucht."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {"id": 2, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1", "ml": 300},
        )
    )

    assert store.add_drink.await_args.args[3] == "Eigen"


@pytest.mark.parametrize("ml", [0, -5, 10001])
def test_book_drink_invalid_ml_sends_error(monkeypatch, ml):
    """ml außerhalb 1..10000 → `invalid_format`, kein Store-Schreibzugriff."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {"id": 3, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1", "ml": ml},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    store.add_drink.assert_not_called()


def test_book_drink_unknown_entry_sends_error(monkeypatch):
    """Unbekannte/nicht geladene entry_id → sauberer WS-Fehler (kein Crash)."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {"id": 4, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "nope", "ml": 250},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "not_found"
    store.add_drink.assert_not_called()


# --- undo_last --------------------------------------------------------------


def test_undo_last_drinks_default(monkeypatch):
    """Ohne kind entfernt undo_last das letzte Getränk."""
    _now(monkeypatch)
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 1, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1"},
        )
    )

    assert connection.results == [(1, None)]
    store.remove_last_drink.assert_awaited_once_with("e1", actor="user-1", audit_limit=1000)
    store.remove_last_reading.assert_not_called()
    assert coordinator.updated == [NOW.isoformat()]


def test_undo_last_drink_alias(monkeypatch):
    """Der Alias `drink` (Singular) zielt ebenfalls auf Getränke."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 2, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1", "kind": "drink"},
        )
    )

    store.remove_last_drink.assert_awaited_once_with("e1", actor="user-1", audit_limit=1000)
    store.remove_last_reading.assert_not_called()


def test_undo_last_blood_pressure(monkeypatch):
    """kind='blood_pressure' entfernt die letzte Messung."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {
                "id": 3,
                "type": ws_api.COMMAND_UNDO_LAST,
                "entry_id": "e1",
                "kind": "blood_pressure",
            },
        )
    )

    store.remove_last_reading.assert_awaited_once_with("e1", actor="user-1", audit_limit=1000)
    store.remove_last_drink.assert_not_called()


def test_undo_last_empty_sends_error(monkeypatch):
    """Leerer Bestand → `not_found`-Fehler statt stiller Erfolg."""
    _now(monkeypatch)
    store = _write_store()
    store.remove_last_drink = AsyncMock(return_value=False)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 4, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1"},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "not_found"


def test_undo_last_unknown_kind_sends_error(monkeypatch):
    """Unbekanntes kind → `invalid_format`, kein Store-Zugriff."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 5, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1", "kind": "tea"},
        )
    )

    assert connection.errors[0][1] == "invalid_format"
    store.remove_last_drink.assert_not_called()
    store.remove_last_reading.assert_not_called()


# --- save_measurement -------------------------------------------------------


def test_save_measurement_saves_and_refreshes(monkeypatch):
    """Gültige Messung geht (inkl. pulse/note) an `store.add_reading`."""
    _now(monkeypatch)
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 1,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 130,
                "dia": 85,
                "pulse": 68,
                "note": "morgens",
            },
        )
    )

    assert connection.results == [(1, None)]
    entry_id, ts, sys_, dia, pulse, note, src = store.add_reading.await_args.args
    assert (entry_id, sys_, dia, pulse, note) == ("e1", 130, 85, 68, "morgens")
    assert ts == NOW.isoformat()
    assert coordinator.updated == [NOW.isoformat()]


def test_save_measurement_pulse_optional(monkeypatch):
    """Ohne pulse bleibt der Wert None (kein Coerce in die Store-Methode)."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 2,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 80,
            },
        )
    )

    assert store.add_reading.await_args.args[4] is None


def test_req_hom_010_save_measurement_clears_pending_note(monkeypatch):
    """[REQ-HOM-010] WS-Speichern übernimmt die explizite Notiz und leert das Feld."""
    _now(monkeypatch)
    store = _real_store()
    asyncio.run(store.set_pending_note("e1", "morgens"))
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 3,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 80,
                "note": "abends",
            },
        )
    )

    assert connection.errors == []
    assert store.entry("e1")["readings"][0]["note"] == "abends"
    assert store.pending_note("e1") == ""


def test_req_hom_010_save_measurement_uses_pending_note(monkeypatch):
    """[REQ-HOM-010] Ohne WS-Notiz fließt die angefangene Notiz mit."""
    _now(monkeypatch)
    store = _real_store()
    asyncio.run(store.set_pending_note("e1", "morgens"))
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 4,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 80,
            },
        )
    )

    assert connection.errors == []
    assert store.entry("e1")["readings"][0]["note"] == "morgens"
    assert store.pending_note("e1") == ""


def test_req_hom_010_save_measurement_without_any_note(monkeypatch):
    """[REQ-HOM-010] Keine angefangene und keine WS-Notiz → `note` bleibt leer."""
    _now(monkeypatch)
    store = _real_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 5,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 80,
            },
        )
    )

    assert connection.errors == []
    assert store.entry("e1")["readings"][0]["note"] == ""
    assert store.pending_note("e1") == ""


def test_resolve_reading_note_prefers_explicit_note():
    """[REQ-HOM-010] Gemeinsamer Helfer: explizit vor angefangen, sonst leer."""
    store = _real_store()
    asyncio.run(store.set_pending_note("e1", "morgens"))

    assert ws_api.resolve_reading_note(store, "e1", "abends") == "abends"
    assert ws_api.resolve_reading_note(store, "e1", None) == "morgens"
    assert ws_api.resolve_reading_note(store, "e1", "") == "morgens"
    assert ws_api.resolve_reading_note(store, "e2", None) == ""


@pytest.mark.parametrize(
    "sys_value,dia_value",
    [(10, 80), (300, 80), (120, 10), (120, 999)],
)
def test_save_measurement_out_of_range_sends_error(monkeypatch, sys_value, dia_value):
    """sys/dia außerhalb MIN_BP_VALUE..MAX_BP_VALUE → `invalid_format`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 3,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": sys_value,
                "dia": dia_value,
            },
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    store.add_reading.assert_not_called()


def test_save_measurement_unknown_entry_sends_error(monkeypatch):
    """Unbekannte entry_id → `not_found`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 4,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "nope",
                "sys": 120,
                "dia": 80,
            },
        )
    )

    assert connection.errors[0][1] == "not_found"
    store.add_reading.assert_not_called()


# --- set_wellbeing ----------------------------------------------------------


def test_set_wellbeing_valid_key(monkeypatch):
    """Gültiger Wohlbefinden-Key wird mit Zeitstempel persistiert."""
    _now(monkeypatch)
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 1, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "key": "good"},
        )
    )

    assert connection.results == [(1, None)]
    store.set_wellbeing.assert_awaited_once_with(
        "e1",
        "good",
        NOW.isoformat(),
        created_ts_iso=NOW.isoformat(),
        actor="user-1",
        audit_limit=1000,
    )
    assert coordinator.updated == [NOW.isoformat()]


@pytest.mark.parametrize("key", ["bogus", "", None, 5])
def test_set_wellbeing_invalid_key_sends_error(monkeypatch, key):
    """Unbekannter/leerer Key → `invalid_format`, kein Schreibzugriff."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 2, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "key": key},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    store.set_wellbeing.assert_not_called()


def test_set_wellbeing_accepts_numeric_score(monkeypatch):
    """Numerischer Score wird auf den kanonischen Key abgebildet."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 3, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "score": 7},
        )
    )

    assert connection.results == [(3, None)]
    store.set_wellbeing.assert_awaited_once_with(
        "e1",
        "good",
        NOW.isoformat(),
        created_ts_iso=NOW.isoformat(),
        actor="user-1",
        audit_limit=1000,
    )


def test_set_wellbeing_requires_key_or_score(monkeypatch):
    """Weder key noch score → `invalid_format`, kein Schreibzugriff."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 4, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1"},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    store.set_wellbeing.assert_not_called()


# --- subscribe --------------------------------------------------------------


def test_subscribe_registers_listener_and_pushes_refresh():
    """Ein Coordinator-Refresh pusht `{type:refresh, entry_id}` an die Verbindung."""
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_subscribe(
            hass,
            connection,
            {"id": 7, "type": ws_api.COMMAND_SUBSCRIBE, "entry_id": "e1"},
        )
    )

    assert connection.results == [(7, None)]
    assert len(coordinator.listeners) == 1
    assert 7 in connection.subscriptions

    ws_api.signal_refresh(hass, "e1")

    assert connection.events == [(7, {"type": "refresh", "entry_id": "e1"})]


def test_subscribe_unsubscribe_stops_events():
    """Nach dem Unsubscribe kommen keine weiteren Events (Listener entfernt)."""
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_subscribe(
            hass,
            connection,
            {"id": 8, "type": ws_api.COMMAND_SUBSCRIBE, "entry_id": "e1"},
        )
    )
    ws_api.signal_refresh(hass, "e1")

    connection.subscriptions[8]()

    assert coordinator.listeners == []
    ws_api.signal_refresh(hass, "e1")
    assert len(connection.events) == 1  # nur das Event vor dem Unsubscribe


def test_subscribe_without_entry_listens_all_persons():
    """Ohne entry_id werden ALLE geladenen Personen abonniert."""
    store = _write_store()
    c1, c2 = FakeCoordinator(), FakeCoordinator()
    hass = _write_hass(store, [_entry("e1"), _entry("e2")], {"e1": c1, "e2": c2})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_subscribe(hass, connection, {"id": 9, "type": ws_api.COMMAND_SUBSCRIBE})
    )

    assert len(c1.listeners) == 1
    assert len(c2.listeners) == 1

    ws_api.signal_refresh(hass, "e2")
    assert connection.events == [(9, {"type": "refresh", "entry_id": "e2"})]

    connection.subscriptions[9]()
    assert c1.listeners == [] and c2.listeners == []


def test_subscribe_unknown_entry_sends_error():
    """Unbekannte entry_id → `not_found`, keine Subscription registriert."""
    hass = _write_hass(_write_store(), [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_subscribe(
            hass,
            connection,
            {"id": 10, "type": ws_api.COMMAND_SUBSCRIBE, "entry_id": "nope"},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "not_found"
    assert connection.subscriptions == {}


# --- UI-Einstellungen -------------------------------------------------------


class FakeUiStore:
    """Minimaler In-Memory-Ersatz für `HealthOMatUiStore` (pro User)."""

    instances: list = []

    def __init__(self, hass) -> None:
        self.users: dict = {}
        self.loads = 0
        FakeUiStore.instances.append(self)

    async def async_load(self) -> None:
        self.loads += 1

    def get(self, user_id):
        return dict(self.users.get(user_id) or {"selected_person": None, "prefs": {}})

    async def async_set(self, user_id, **updates):
        current = dict(self.users.get(user_id) or {"selected_person": None, "prefs": {}})
        for key, value in updates.items():
            if key == "prefs" and isinstance(value, dict):
                current["prefs"] = {**current.get("prefs", {}), **value}
            else:
                current[key] = value
        self.users[user_id] = current
        return dict(current)


def test_ui_settings_roundtrip_per_user(monkeypatch):
    """get/set_ui_settings persistieren je HA-Nutzer; Lazy-Init ist idempotent."""
    FakeUiStore.instances = []
    monkeypatch.setattr(ws_api, "HealthOMatUiStore", FakeUiStore)
    hass = FakeHass()
    connection = FakeConnection(user_id="user-42")

    asyncio.run(
        ws_api.websocket_get_ui_settings(
            hass, connection, {"id": 1, "type": ws_api.COMMAND_GET_UI_SETTINGS}
        )
    )
    assert connection.results[0][1] == {"selected_person": None, "prefs": {}}

    asyncio.run(
        ws_api.websocket_set_ui_settings(
            hass,
            connection,
            {
                "id": 2,
                "type": ws_api.COMMAND_SET_UI_SETTINGS,
                "selected_person": "e1",
                "prefs": {"compact": True},
            },
        )
    )
    assert connection.results[1][1] == {"selected_person": "e1", "prefs": {"compact": True}}

    asyncio.run(
        ws_api.websocket_get_ui_settings(
            hass, connection, {"id": 3, "type": ws_api.COMMAND_GET_UI_SETTINGS}
        )
    )
    assert connection.results[2][1] == {"selected_person": "e1", "prefs": {"compact": True}}

    # Lazy-Init: genau EINE Instanz, genau EIN Load über drei Aufrufe.
    assert len(FakeUiStore.instances) == 1
    assert FakeUiStore.instances[0].loads == 1


def test_ui_settings_isolated_between_users(monkeypatch):
    """Settings sind je HA-Nutzer getrennt (kein Überschreiben)."""
    FakeUiStore.instances = []
    monkeypatch.setattr(ws_api, "HealthOMatUiStore", FakeUiStore)
    hass = FakeHass()
    user_a = FakeConnection(user_id="user-a")
    user_b = FakeConnection(user_id="user-b")

    asyncio.run(
        ws_api.websocket_set_ui_settings(
            hass,
            user_a,
            {
                "id": 1,
                "type": ws_api.COMMAND_SET_UI_SETTINGS,
                "selected_person": "e1",
            },
        )
    )
    asyncio.run(
        ws_api.websocket_get_ui_settings(
            hass, user_b, {"id": 2, "type": ws_api.COMMAND_GET_UI_SETTINGS}
        )
    )

    assert user_a.results[0][1]["selected_person"] == "e1"
    assert user_b.results[0][1] == {"selected_person": None, "prefs": {}}


def test_set_ui_settings_prefs_merge(monkeypatch):
    """`prefs` werden flach gemergt (bestehende Schlüssel bleiben)."""
    FakeUiStore.instances = []
    monkeypatch.setattr(ws_api, "HealthOMatUiStore", FakeUiStore)
    hass = FakeHass()
    connection = FakeConnection(user_id="user-1")

    asyncio.run(
        ws_api.websocket_set_ui_settings(
            hass,
            connection,
            {"id": 1, "type": ws_api.COMMAND_SET_UI_SETTINGS, "prefs": {"compact": True}},
        )
    )
    asyncio.run(
        ws_api.websocket_set_ui_settings(
            hass,
            connection,
            {"id": 2, "type": ws_api.COMMAND_SET_UI_SETTINGS, "prefs": {"theme": "dark"}},
        )
    )

    assert connection.results[1][1]["prefs"] == {"compact": True, "theme": "dark"}


def test_set_ui_settings_without_user_sends_error(monkeypatch):
    """Ohne angemeldeten Benutzer → `unauthorized`, nichts persistiert."""
    FakeUiStore.instances = []
    monkeypatch.setattr(ws_api, "HealthOMatUiStore", FakeUiStore)
    hass = FakeHass()
    connection = FakeConnection(user_id=None)

    asyncio.run(
        ws_api.websocket_set_ui_settings(
            hass,
            connection,
            {"id": 5, "type": ws_api.COMMAND_SET_UI_SETTINGS, "selected_person": "e1"},
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    assert FakeUiStore.instances == []  # gar nicht erst initialisiert


# --- Admin/Settings + Export (L3) -------------------------------------------
# Schreibrechte: Settings/Export admin-only, Alltag (book_drink & Co.) für alle.

SETTINGS_DEFAULTS = {
    "daily_goal_ml": 2000,
    "daily_reset_hour": 0,
    "person_display": "Caro",
    "sys_threshold": 140,
    "dia_threshold": 90,
    "retention_months": 0,
    "audit_limit": 1000,
    "enable_sidebar_panel": False,
    "wellbeing_confirm": False,
    # Additiv (REQ-HOM-125): Disclaimer-Schalter, Default sichtbar.
    "lab_hide_panel_disclaimer": False,
}


def _settings_hass(entry) -> FakeHass:
    """Fake-Hass mit geladenem Entry, Shared-Store und Service-Aufruf-Spy."""
    hass = _write_hass(_write_store(), [entry])
    hass.services = SimpleNamespace(async_call=AsyncMock())
    return hass


def _settings_msg(command: str, msg_id: int = 1, **extra) -> dict:
    return {"id": msg_id, "type": command, **extra}


def _admin_connection() -> FakeConnection:
    return FakeConnection(is_admin=True)


# --- get_settings -----------------------------------------------------------


def test_get_settings_returns_options_in_options_flow_shape():
    """`get_settings` liefert exakt die Options (inkl. Textform des Lexikons)."""
    entry = _entry(
        "e1",
        options={
            "daily_goal_ml": 2500,
            "daily_reset_hour": 5,
            "person_display": "Caro (Privat)",
            "quick_drinks": [
                {
                    "key": "glas_wasser",
                    "label": "Glas Wasser",
                    "ml": 200,
                    "icon": "mdi:glass-water",
                }
            ],
            # JSON-Roundtrip der Options: Lexikon-Werte kommen als Listen zurück.
            "drink_lexicon": {"wasser": ["Wasser", 250], "kaffee": ["Kaffee", 250]},
            "sys_threshold": 135,
            "dia_threshold": 85,
            "retention_months": 6,
            "enable_sidebar_panel": True,
        },
    )
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_get_settings(
            hass, connection, _settings_msg(ws_api.COMMAND_GET_SETTINGS, entry_id="e1")
        )
    )

    assert connection.errors == []
    assert connection.results == [
        (
            1,
            {
                "daily_goal_ml": 2500,
                "daily_reset_hour": 5,
                "person_display": "Caro (Privat)",
                "quick_drinks": [
                    {
                        "key": "glas_wasser",
                        "label": "Glas Wasser",
                        "ml": 200,
                        "icon": "mdi:glass-water",
                    }
                ],
                "drink_lexicon": "wasser=Wasser,250\nkaffee=Kaffee,250",
                "wellbeing_images": {},
                "sys_threshold": 135,
                "dia_threshold": 85,
                "retention_months": 6,
                "enable_sidebar_panel": True,
                "wellbeing_confirm": False,
                "audit_limit": 1000,
                "areas": {
                    "drink": True,
                    "bp": True,
                    "wellbeing": True,
                    "symptoms": True,
                    "labs": True,
                },
                # REQ-HOM-122: additive Lab-Felder + read-only Katalog.
                "lab_custom_markers": [],
                "lab_default_units": {},
                "lab_ref_overrides": {},
                "lab_hidden_categories": [],
                "lab_hide_panel_disclaimer": False,
                "lab_catalog": {
                    "categories": const.LAB_CATEGORIES,
                    "markers": const.LAB_MARKERS,
                },
                # REQ-HOM-134: Read-only Anzeige-Einheiten.
                "lab_default_units_factory": dict(const.LAB_DEFAULT_UNITS),
                "lab_allowed_units": {
                    key: ws_api.logic.lab_allowed_units(marker)
                    for key, marker in ws_api.logic.effective_lab_markers().items()
                },
                "lab_units": list(const.LAB_UNITS),
                # REQ-HOM-136: Symptome (Custom normalisiert, Fenster, Disclaimer)
                # plus die Katalog-Kuration (Sichtbarkeit/Favoriten).
                "symptom_custom": [],
                "symptom_active_hours": 12,
                "symptom_hide_panel_disclaimer": False,
                "symptom_hidden": [],
                "symptom_favorites": [],
                # Read-only Katalog für die Kurations-Tabelle der Admin-Maske.
                "symptom_catalog": [
                    {
                        "key": key,
                        "name": definition.get("name_de") or definition.get("name"),
                        "name_de": definition.get("name_de") or definition.get("name"),
                        "is_custom": bool(definition.get("is_custom")),
                    }
                    for key, definition in ws_api.logic.effective_symptoms().items()
                ],
            },
        )
    ]


def test_get_settings_defaults_when_options_empty():
    """Leere Options → Options-Flow-Defaults (Ziel aus Runtime-Spiegel)."""
    entry = _entry("e1", person="Caro")

    result = ws_api.build_settings(entry)

    assert {key: result[key] for key in SETTINGS_DEFAULTS} == SETTINGS_DEFAULTS
    assert [qd["key"] for qd in result["quick_drinks"]] == [
        qd["key"] for qd in ws_api.DEFAULT_QUICK_DRINKS
    ]
    assert result["drink_lexicon"].startswith("wasser=Wasser,250")
    assert result["drink_lexicon"] == ws_api.format_lexicon_text(ws_api.DRINK_LEXICON)


def test_get_settings_empty_quick_drinks_option_falls_back_to_default():
    """Eine leere quick_drinks-Option fällt auf das Standard-Set zurück."""
    entry = _entry("e1", options={"quick_drinks": []})

    assert len(ws_api.build_settings(entry)["quick_drinks"]) == len(ws_api.DEFAULT_QUICK_DRINKS)


def test_get_settings_uses_runtime_mirror_for_untouched_options():
    """Nie gesetzte Option → Runtime-Spiegel (kein hartkodierter Default)."""
    entry = _entry("e1", goal=2800, sys_threshold=125, dia_threshold=75)

    result = ws_api.build_settings(entry)

    assert result["daily_goal_ml"] == 2800
    assert result["sys_threshold"] == 125
    assert result["dia_threshold"] == 75


def test_get_settings_includes_areas_default_all_active():
    """Ohne `areas`-Option sind alle Bereiche aktiv (fehlender Schlüssel = aktiv)."""
    entry = _entry("e1")

    assert ws_api.build_settings(entry)["areas"] == {
        "drink": True,
        "bp": True,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }


def test_get_settings_reflects_disabled_area():
    """Ein explizit auf False gesetzter Bereich erscheint deaktiviert."""
    entry = _entry("e1", options={"areas": {"wellbeing": False}})

    assert ws_api.build_settings(entry)["areas"] == {
        "drink": True,
        "bp": True,
        "wellbeing": False,
        "symptoms": True,
        "labs": True,
    }


def test_set_settings_persists_areas():
    """`areas` wird über den Options-Pfad persistiert und zurückgespiegelt."""
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                areas={"drink": False, "bp": True, "wellbeing": True},
            ),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]["areas"]
    assert stored == {
        "drink": False,
        "bp": True,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }
    assert connection.results[0][1]["areas"] == {
        "drink": False,
        "bp": True,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }


def test_parse_settings_message_accepts_areas():
    """Ein gültiges `areas`-Dict wird unverändert übernommen."""
    updates, error = ws_api.parse_settings_message({"areas": {"drink": False}})

    assert error is None
    assert updates == {"areas": {"drink": False}}


@pytest.mark.parametrize(
    "areas",
    [
        {"bogus": True},  # unbekannter Bereich → PREVENT_EXTRA des Nested-Schemas
        {"drink": "vielleicht"},  # falscher Wertetyp → vol.Boolean- Fehler
        "kein-dict",
    ],
)
def test_parse_settings_message_rejects_invalid_areas(areas):
    """Ungültige `areas`-Angaben → Fehler statt stiller Übernahme."""
    updates, error = ws_api.parse_settings_message({"areas": areas})

    assert updates == {}
    assert error is not None


def test_set_settings_rejects_invalid_area_value():
    """Falscher Bereichstyp → `invalid_format` mit Feldpfad, kein Schreibzugriff."""
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS, entry_id="e1", areas={"drink": "vielleicht"}
            ),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    assert "area" in connection.errors[0][2]
    assert hass.config_entries.updates == []


def test_get_settings_unknown_entry_sends_error():
    """Unbekannte/nicht geladene entry_id → `not_found`."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_get_settings(
            hass, connection, _settings_msg(ws_api.COMMAND_GET_SETTINGS, entry_id="nope")
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "not_found"


@pytest.mark.parametrize("user_id", [None, "user-1"])
def test_get_settings_requires_admin(user_id):
    """Ohne Admin-Recht (oder ohne User) → `unauthorized`, kein Ergebnis."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = FakeConnection(user_id=user_id, is_admin=False)

    asyncio.run(
        ws_api.websocket_get_settings(
            hass, connection, _settings_msg(ws_api.COMMAND_GET_SETTINGS, entry_id="e1")
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"


# --- set_settings -----------------------------------------------------------


def test_set_settings_persists_via_async_update_entry_and_fires_listener():
    """Schreibt NUR über `async_update_entry` (Options-Listener-Pfad)."""
    entry = _entry("e1", options={"daily_goal_ml": 2000, "retention_months": 3})
    hass = _settings_hass(entry)
    listener = MagicMock()
    entry.add_update_listener(listener)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                daily_goal_ml=3000,
                daily_reset_hour=4,
            ),
        )
    )

    assert connection.errors == []
    # Genau EIN Schreibzugriff — über genau den Listener-Pfad.
    assert len(hass.config_entries.updates) == 1
    record = hass.config_entries.updates[0]
    assert record["entry_id"] == "e1"
    # Kein Direktschreiben vor dem Aufruf: die alten Options waren noch unverändert.
    assert record["before"] == {"daily_goal_ml": 2000, "retention_months": 3}
    # Merge: nur die übergebenen Felder ändern sich, der Rest bleibt erhalten.
    assert record["options"] == {
        "daily_goal_ml": 3000,
        "daily_reset_hour": 4,
        "retention_months": 3,
    }
    assert entry.options == record["options"]
    listener.assert_called_once_with(entry)

    # Antwort = neue Settings (gleiches Format wie get_settings).
    result = connection.results[0][1]
    assert result["daily_goal_ml"] == 3000
    assert result["daily_reset_hour"] == 4
    assert result["retention_months"] == 3
    assert set(result) == set(SETTINGS_DEFAULTS) | {
        "quick_drinks",
        "drink_lexicon",
        "wellbeing_images",
        "areas",
        # REQ-HOM-122: additive Lab-Felder + read-only Katalog.
        "lab_custom_markers",
        "lab_ref_overrides",
        "lab_hidden_categories",
        "lab_catalog",
        # REQ-HOM-134: Anzeige-Einheiten + read-only Listen.
        "lab_default_units",
        "lab_default_units_factory",
        "lab_allowed_units",
        "lab_units",
        # REQ-HOM-136: Symptom-Einstellungen + Katalog-Kuration.
        "symptom_custom",
        "symptom_active_hours",
        "symptom_hide_panel_disclaimer",
        "symptom_hidden",
        "symptom_favorites",
        "symptom_catalog",
    }


def test_set_settings_persists_canonical_quick_drinks():
    """Quick-Drinks werden in der Options-Flow-Repräsentation persistiert."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                quick_drinks=[
                    {"key": "slot_0", "label": "Glas Wasser", "ml": 200},
                    {"key": "slot_1", "label": "Kaffee", "ml": 250, "icon": "mdi:coffee"},
                ],
            ),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]["quick_drinks"]
    # Fehlendes icon bekommt den Standard; Reihenfolge bleibt erhalten.
    assert stored == [
        {"key": "slot_0", "label": "Glas Wasser", "ml": 200, "icon": "mdi:cup-water"},
        {"key": "slot_1", "label": "Kaffee", "ml": 250, "icon": "mdi:coffee"},
    ]


def test_set_settings_persists_person_display_and_panel_toggle():
    """person_display und enable_sidebar_panel landen (typkorrekt) in den Options."""
    entry = _entry("e1", person="caro")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                person_display="Caro",
                enable_sidebar_panel=True,
            ),
        )
    )

    stored = hass.config_entries.updates[0]["options"]
    assert stored["person_display"] == "Caro"
    assert stored["enable_sidebar_panel"] is True
    assert connection.results[0][1]["person_display"] == "Caro"
    assert connection.results[0][1]["enable_sidebar_panel"] is True


def test_set_settings_retention_zero_disables_archiving():
    """retention_months=0 schaltet das Archiv ab (nicht „nicht gesetzt")."""
    entry = _entry("e1", options={"retention_months": 12})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", retention_months=0),
        )
    )

    assert hass.config_entries.updates[0]["options"]["retention_months"] == 0
    assert connection.results[0][1]["retention_months"] == 0


def test_set_settings_lexicon_parsed_like_the_options_flow():
    """Lexikon-Text → exakt die Dict-Repräsentation des Options-Flows."""
    text = "# Kommentar\nWasser=Wasser,500\nKaffee=Kaffee,250\n"
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", drink_lexicon=text),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]["drink_lexicon"]
    expected = ws_api.parser.parse_lexicon_text(text)
    assert expected == {"wasser": ("Wasser", 500), "kaffee": ("Kaffee", 250)}
    assert stored == expected
    # Antwort enthält wieder die Textform (Hin- und Rückweg sind stabil).
    assert connection.results[0][1]["drink_lexicon"] == "wasser=Wasser,500\nkaffee=Kaffee,250"


@pytest.mark.parametrize(
    "text,line",
    [
        ("wasser=Wasser,250\nkaputt\nkaffee=Kaffee,250", 2),
        ("wasser=Wasser,250\nkaffee=Kaffee\n", 2),
        ("wasser=Wasser,250\nkaffee=Kaffee,0\n", 2),
        ("wasser=Wasser,250\n=Kaffee,250\n", 2),
    ],
)
def test_set_settings_invalid_lexicon_reports_field_and_logs_line(caplog, text, line):
    """Ungültige Lexikon-Zeile → `invalid_setting`/`drink_lexicon`, Detail im Log.

    REQ-HOM-127: der Validator-Detailtext (inkl. Zeilennummer) ist Freitext und
    damit kein vertragsfähiger Fehler-Param — er bleibt im Debug-Log.
    """
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    with caplog.at_level("DEBUG", logger=ws_api._LOGGER.name):
        asyncio.run(
            ws_api.websocket_set_settings(
                hass,
                connection,
                _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", drink_lexicon=text),
            )
        )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    assert connection.error_kwargs[-1][1]["translation_key"] == "invalid_setting"
    assert connection.error_kwargs[-1][1]["translation_placeholders"] == {"field": "drink_lexicon"}
    assert f"Zeile {line}" in caplog.text
    assert hass.config_entries.updates == []  # nichts persistiert


def test_set_settings_lexicon_wrong_type_sends_error():
    """drink_lexicon muss Text sein (kein stiller No-op)."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", drink_lexicon=42),
        )
    )

    assert connection.errors[0][1] == "invalid_format"
    assert "drink_lexicon" in connection.errors[0][2]
    assert hass.config_entries.updates == []


@pytest.mark.parametrize(
    "payload",
    [
        {"daily_goal_ml": 0},
        {"daily_goal_ml": -10},
        {"daily_goal_ml": "viel"},
        {"daily_reset_hour": 24},
        {"daily_reset_hour": -1},
        {"sys_threshold": 10},
        {"sys_threshold": 999},
        {"dia_threshold": 10},
        {"dia_threshold": 999},
        {"retention_months": -1},
        {"retention_months": "x"},
        {"quick_drinks": []},
        {"quick_drinks": "kein-liste"},
        {"quick_drinks": [{"key": "a", "label": "A"}]},
        {"quick_drinks": [{"key": "a", "label": "A", "ml": 0}]},
        {"quick_drinks": [{"key": "a", "label": "A", "ml": 99999}]},
        {"enable_sidebar_panel": "vielleicht"},
    ],
)
def test_set_settings_rejects_invalid_values(payload):
    """Bereichs-/Typfehler → `invalid_format` mit Feldpfad, kein Schreibzugriff."""
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", **payload),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    field = next(iter(payload))
    assert field in connection.errors[0][2]
    assert hass.config_entries.updates == []
    assert entry.options == {"daily_goal_ml": 2000}


def test_set_settings_without_any_field_sends_error():
    """Payload ohne bekanntes Feld → klarer Fehler statt stillem Erfolg."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass, connection, _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1")
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    assert connection.error_kwargs[-1][1]["translation_key"] == "invalid_setting"
    assert connection.error_kwargs[-1][1]["translation_placeholders"] == {"field": "settings"}
    assert hass.config_entries.updates == []


def test_set_settings_accepts_boundary_values():
    """Grenzwerte der Bereiche sind gültig (daily_reset_hour 0/23, Schwellen)."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                daily_reset_hour=23,
                sys_threshold=40,
                dia_threshold=260,
                retention_months=ws_api.MAX_RETENTION_MONTHS,
                daily_goal_ml=ws_api.MIN_DAILY_GOAL_ML,
            ),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]
    assert (stored["daily_reset_hour"], stored["sys_threshold"]) == (23, 40)
    assert (stored["dia_threshold"], stored["retention_months"]) == (260, 120)
    assert stored["daily_goal_ml"] == ws_api.MIN_DAILY_GOAL_ML


def test_set_settings_non_admin_denied_without_any_write():
    """Nicht-Admin → `unauthorized` und KEIN Options-Schreibzugriff."""
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", daily_goal_ml=3000),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    assert hass.config_entries.updates == []
    assert entry.options == {"daily_goal_ml": 2000}


def test_set_settings_unknown_entry_sends_error():
    """Unbekannte entry_id → `not_found`, kein Schreibzugriff."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="nope", daily_goal_ml=2500),
        )
    )

    assert connection.errors[0][1] == "not_found"
    assert hass.config_entries.updates == []


def test_parse_settings_message_ignores_non_settings_keys():
    """Nur bekannte Settings-Schlüssel werden übernommen (id/type bleiben außen vor)."""
    updates, error = ws_api.parse_settings_message(
        {"id": 1, "type": ws_api.COMMAND_SET_SETTINGS, "entry_id": "e1", "daily_goal_ml": 2500}
    )

    assert error is None
    assert updates == {"daily_goal_ml": 2500}


# --- export_csv -------------------------------------------------------------


def test_export_csv_trigger_calls_existing_service():
    """Der Trigger ruft den BESTEHENDEN Service mit Personen-Anker auf."""
    entry = _entry("e1", person="caro", display="Caro (Privat)")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1", dataset="drinks"),
        )
    )

    assert connection.errors == []
    hass.services.async_call.assert_awaited_once_with(
        ws_api.DOMAIN,
        "export_csv",
        {"dataset": "drinks", "person": "Caro (Privat)"},
        blocking=True,
    )
    assert connection.results == [
        (
            1,
            {
                "ok": True,
                "entry_id": "e1",
                "person": "Caro (Privat)",
                "dataset": "drinks",
            },
        )
    ]


def test_export_csv_without_entry_exports_all_persons():
    """Ohne entry_id → wie der Service: alle Personen, Dataset-Default 'all'."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV))
    )

    hass.services.async_call.assert_awaited_once_with(
        ws_api.DOMAIN, "export_csv", {"dataset": "all"}, blocking=True
    )
    assert connection.results[0][1]["person"] is None
    assert connection.results[0][1]["dataset"] == "all"


def test_export_csv_unknown_dataset_sends_error():
    """Unbekannter Datensatz → `invalid_format`, kein Service-Aufruf."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1", dataset="pdf"),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    hass.services.async_call.assert_not_called()


def test_req_hom_122_export_datasets_include_lab_values():
    """[REQ-HOM-122] Der WS-Export kennt den `lab_values`-Datensatz."""
    assert "lab_values" in ws_api.EXPORT_DATASETS
    assert set(ws_api.EXPORT_DATASETS) == {
        "drinks",
        "blood_pressure",
        "symptoms",
        "lab_values",
        "all",
    }


def test_req_hom_122_export_csv_forwards_lab_values_dataset():
    """[REQ-HOM-122] `dataset=lab_values` wird unverändert an den Service gereicht."""
    entry = _entry("e1", person="caro", display="Caro (Privat)")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1", dataset="lab_values"),
        )
    )

    assert connection.errors == []
    hass.services.async_call.assert_awaited_once_with(
        ws_api.DOMAIN,
        "export_csv",
        {"dataset": "lab_values", "person": "Caro (Privat)"},
        blocking=True,
    )
    assert connection.results[0][1]["dataset"] == "lab_values"


def test_export_csv_unknown_entry_sends_error():
    """Unbekannte entry_id → `not_found`, kein Service-Aufruf."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(
            hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="nope")
        )
    )

    assert connection.errors[0][1] == "not_found"
    hass.services.async_call.assert_not_called()


@pytest.mark.parametrize("exc_type", [ServiceValidationError, HomeAssistantError])
def test_export_csv_service_error_is_structured(exc_type):
    """HA-Fehler des Services → eigener, strukturierter Fehlercode."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    hass.services.async_call = AsyncMock(side_effect=exc_type("Keine Daten zum Exportieren"))
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(
            hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1")
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "export_failed"
    assert connection.errors[0][2] == "Keine Daten zum Exportieren"


def test_export_csv_requires_admin():
    """Nicht-Admin → `unauthorized`, der Service wird nicht aufgerufen."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_export_csv(
            hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1")
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    hass.services.async_call.assert_not_called()


# --- Personen-Verwaltung: start_person_flow / delete_person / backup ---------


def test_start_person_flow_returns_flow_id():
    """`start_person_flow` startet den Config-Flow und gibt die flow_id zurück."""
    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_start_person_flow(
            hass, connection, _settings_msg(ws_api.COMMAND_START_PERSON_FLOW)
        )
    )

    assert connection.errors == []
    assert connection.results == [(1, {"flow_id": "flow-1"})]
    assert hass.config_entries.flows == [{"domain": ws_api.DOMAIN, "context": {"source": "user"}}]


def test_start_person_flow_requires_admin():
    """Nicht-Admin → `unauthorized`, kein Flow-Start."""
    hass = _settings_hass(_entry("e1"))
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_start_person_flow(
            hass, connection, _settings_msg(ws_api.COMMAND_START_PERSON_FLOW)
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    assert hass.config_entries.flows == []


def test_start_person_flow_without_async_init_is_structured():
    """Fehlende `async_init`-API → strukturierter Fehler statt Crash."""
    hass = _settings_hass(_entry("e1"))
    hass.config_entries = SimpleNamespace()
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_start_person_flow(
            hass, connection, _settings_msg(ws_api.COMMAND_START_PERSON_FLOW)
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"


def test_start_person_flow_raising_async_init_is_structured():
    """Wirft der Flow-Start, kommt ein strukturierter Fehler statt eines Crashs."""
    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    async def _boom(domain, context=None):
        raise RuntimeError("flow backend down")

    hass.config_entries.async_init = _boom

    asyncio.run(
        ws_api.websocket_start_person_flow(
            hass, connection, _settings_msg(ws_api.COMMAND_START_PERSON_FLOW)
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"


def test_delete_person_removes_entry_on_matching_confirmation():
    """Korrekte Bestätigung (== Slug) entfernt GENAU diesen Entry."""
    entry = _entry("e1", person="caro")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_delete_person(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_DELETE_PERSON, entry_id="e1", confirm="caro"),
        )
    )

    assert connection.errors == []
    assert hass.config_entries.removed == ["e1"]
    assert connection.results == [(1, {"ok": True, "entry_id": "e1"})]


@pytest.mark.parametrize("confirm", ["falsch", "Caro", "", "caro "])
def test_delete_person_mismatched_confirmation_is_rejected(confirm):
    """Nicht exakt passende Bestätigung → `invalid_format`, KEIN Entfernen."""
    entry = _entry("e1", person="caro")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_delete_person(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_DELETE_PERSON, entry_id="e1", confirm=confirm),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "invalid_format"
    assert hass.config_entries.removed == []


def test_delete_person_requires_admin():
    """Nicht-Admin → `unauthorized`, kein Entfernen."""
    hass = _settings_hass(_entry("e1", person="caro"))
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_delete_person(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_DELETE_PERSON, entry_id="e1", confirm="caro"),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    assert hass.config_entries.removed == []


def test_delete_person_unknown_entry_sends_error():
    """Unbekannte entry_id → `not_found`, kein Entfernen."""
    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_delete_person(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_DELETE_PERSON, entry_id="nope", confirm="x"),
        )
    )

    assert connection.errors[0][1] == "not_found"
    assert hass.config_entries.removed == []


def test_backup_triggers_existing_service():
    """`backup` ruft den bestehenden `health_o_mat.backup`-Service genau so auf."""
    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    asyncio.run(ws_api.websocket_backup(hass, connection, _settings_msg(ws_api.COMMAND_BACKUP)))

    hass.services.async_call.assert_awaited_once_with(ws_api.DOMAIN, "backup", {}, blocking=True)
    assert connection.errors == []
    assert connection.results == [(1, {"ok": True})]


def test_backup_service_error_is_structured():
    """Service-Fehler → eigener, strukturierter Fehlercode `backup_failed`."""
    hass = _settings_hass(_entry("e1"))
    hass.services.async_call = AsyncMock(side_effect=HomeAssistantError("Sicherung fehlgeschlagen"))
    connection = _admin_connection()

    asyncio.run(ws_api.websocket_backup(hass, connection, _settings_msg(ws_api.COMMAND_BACKUP)))

    assert connection.results == []
    assert connection.errors[0][1] == "backup_failed"
    assert connection.errors[0][2] == "Sicherung fehlgeschlagen"


def test_backup_requires_admin():
    """Nicht-Admin → `unauthorized`, der Service wird nicht aufgerufen."""
    hass = _settings_hass(_entry("e1"))
    connection = FakeConnection(is_admin=False)

    asyncio.run(ws_api.websocket_backup(hass, connection, _settings_msg(ws_api.COMMAND_BACKUP)))

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    hass.services.async_call.assert_not_called()


# --- Admin-Gate: Alltag bleibt offen ----------------------------------------


def test_is_admin_connection_fail_closed():
    """Kein/teilweiser User → kein Admin-Recht (fail-closed)."""
    assert ws_api.is_admin_connection(FakeConnection(is_admin=True)) is True
    assert ws_api.is_admin_connection(FakeConnection(is_admin=False)) is False
    assert ws_api.is_admin_connection(FakeConnection(user_id=None)) is False
    assert ws_api.is_admin_connection(SimpleNamespace(user=None)) is False
    assert ws_api.is_admin_connection(SimpleNamespace(user=SimpleNamespace())) is False


def test_admin_only_commands_are_marked():
    """Settings/Export und Personen-Verwaltung sind admin-only — Alltag nicht."""
    assert ws_api.ADMIN_ONLY_COMMANDS == {
        ws_api.COMMAND_GET_SETTINGS,
        ws_api.COMMAND_SET_SETTINGS,
        ws_api.COMMAND_EXPORT_CSV,
        ws_api.COMMAND_START_PERSON_FLOW,
        ws_api.COMMAND_DELETE_PERSON,
        ws_api.COMMAND_BACKUP,
        ws_api.COMMAND_RESTORE_BACKUP,
        ws_api.COMMAND_LIST_IMPORT_FILES,
        ws_api.COMMAND_IMPORT_CSV,
    }
    for command in (
        ws_api.COMMAND_BOOK_DRINK,
        ws_api.COMMAND_UNDO_LAST,
        ws_api.COMMAND_SAVE_MEASUREMENT,
        ws_api.COMMAND_SET_WELLBEING,
        ws_api.COMMAND_PANEL_DATA,
    ):
        assert command not in ws_api.ADMIN_ONLY_COMMANDS


def test_everyday_write_commands_stay_open_for_non_admins(monkeypatch):
    """Buchen/Melden funktioniert weiterhin für Nicht-Admins."""
    _now(monkeypatch)
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {
                "id": 1,
                "type": ws_api.COMMAND_BOOK_DRINK,
                "entry_id": "e1",
                "ml": 250,
            },
        )
    )
    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 2, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "key": "good"},
        )
    )

    assert connection.errors == []
    store.add_drink.assert_awaited_once()
    store.set_wellbeing.assert_awaited_once()


def test_admin_guard_wraps_with_require_admin_when_available(monkeypatch):
    """Ist `require_admin` vorhanden, wird der (synchrone) Handler gewrappt."""
    calls: list = []

    def _fake_require_admin(handler):
        calls.append(handler)

        def _guarded(hass, connection, msg):
            return handler(hass, connection, msg)

        return _guarded

    monkeypatch.setattr(ws_api.websocket_api, "require_admin", _fake_require_admin, raising=False)
    handler = object()

    assert ws_api._admin_guard(handler) is not handler
    assert calls == [handler]


def test_admin_guard_falls_back_without_require_admin(monkeypatch):
    """Ohne `require_admin` bleibt der explizite Handler-Check die Sperre."""
    monkeypatch.delattr(ws_api.websocket_api, "require_admin", raising=False)
    handler = object()

    assert ws_api._admin_guard(handler) is handler


def test_format_lexicon_text_tolerates_broken_stored_value():
    """Unbrauchbar gespeichertes Lexikon → Standard-Lexikon (kein Crash)."""
    assert ws_api.format_lexicon_text(None).startswith("wasser=Wasser,250")
    assert ws_api.format_lexicon_text({"kaputt": "kein-paar"}).startswith("wasser=Wasser,250")
    assert ws_api.format_lexicon_text({"wasser": ["Wasser", 250]}) == "wasser=Wasser,250"


# --- REQ-HOM-112: Wohlbefinden-Score im Payload ----------------------------

# Score-Skala: 1 = schlechtester … N = bester Wert (Index + 1).
_EXPECTED_WELLBEING_SCORES = {
    "very_bad": 1,
    "awful": 2,
    "bad": 3,
    "poor": 4,
    "okay": 5,
    "mixed": 6,
    "good": 7,
    "very_good": 8,
    "great": 9,
    "excellent": 10,
}

# ENTITY_SUFFIXES vor REQ-HOM-112 — die Erweiterung muss rein ADDITIV sein
# (kein Schlüssel entfernt, kein Suffix umbenannt: das würde Entity-IDs und
# damit Automatisierungen/Dashboards zerstören).
_ENTITY_SUFFIXES_BEFORE_WELLBEING_SCORE = {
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
    "drinks_trend": "sensor_drinks_trend",
    "bp_trend": "sensor_bp_trend",
    "goal_streak": "sensor_goal_streak",
    "caffeine_today": "sensor_caffeine_today",
}


@pytest.mark.parametrize(("key", "expected"), sorted(_EXPECTED_WELLBEING_SCORES.items()))
def test_req_hom_112_wellbeing_block_contains_current_score(key, expected):
    """[REQ-HOM-112] Der Wohlbefinden-Block trägt den Score der letzten Meldung."""
    block = ws_api._wellbeing_block({"wellbeing": {"status": key, "ts": "2026-10-15T10:00:00"}})

    assert block["score"] == expected
    assert block["key"] == key


def test_req_hom_112_wellbeing_block_score_is_none_without_message():
    """[REQ-HOM-112] Ohne Meldung ist der Score None (nicht 0)."""
    assert ws_api._wellbeing_block({})["score"] is None
    assert ws_api._wellbeing_block({"wellbeing": {}})["score"] is None
    assert ws_api._wellbeing_block({"wellbeing": {"status": None}})["score"] is None


def test_req_hom_112_wellbeing_block_score_is_none_for_unknown_status():
    """[REQ-HOM-112] Unbekannter Status ⇒ Score None (defensiv, kein 0)."""
    block = ws_api._wellbeing_block({"wellbeing": {"status": "super_good"}})

    assert block["score"] is None
    assert block["score"] != 0


def test_req_hom_112_wellbeing_history_entries_contain_score():
    """[REQ-HOM-112] Jeder Verlaufseintrag trägt seinen Score."""
    history = ws_api._wellbeing_history(
        [
            {"status": "very_bad", "ts": "2026-10-13T10:00:00"},
            {"status": "okay", "ts": "2026-10-14T10:00:00"},
            {"status": "great", "ts": "2026-10-15T10:00:00"},
        ]
    )

    assert [entry["score"] for entry in history] == [1, 5, 9]
    assert [entry["key"] for entry in history] == ["very_bad", "okay", "great"]


def test_req_hom_112_wellbeing_history_unknown_key_has_none_score():
    """[REQ-HOM-112] Verlaufseintrag mit unbekanntem Key ⇒ Score None (defensiv)."""
    history = ws_api._wellbeing_history([{"status": "super_good", "ts": "2026-10-15T10:00:00"}])

    assert len(history) == 1
    assert history[0]["score"] is None
    assert history[0]["score"] != 0


def test_req_hom_112_panel_data_wellbeing_block_contains_score(monkeypatch):
    """[REQ-HOM-112] `panel_data` liefert den Score im Wohlbefinden-Block."""
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 4})
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload["wellbeing"]["key"] == "good"
    assert payload["wellbeing"]["score"] == 7
    assert payload["wellbeing"]["history"][0]["score"] == 5


def test_req_hom_112_panel_data_wellbeing_score_is_none_without_message(monkeypatch):
    """[REQ-HOM-112] `panel_data` ohne Meldung ⇒ Score None (nicht 0)."""
    store_data = _sample_store_data()
    store_data["e1"].pop("wellbeing")
    entry = _entry(options={"daily_goal_ml": 2000, "daily_reset_hour": 4})
    hass = _panel_hass(store_data, entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload["wellbeing"]["key"] is None
    assert payload["wellbeing"]["score"] is None
    assert payload["wellbeing"]["score"] != 0


def test_req_hom_112_entity_suffixes_contains_wellbeing_score():
    """[REQ-HOM-112] `ENTITY_SUFFIXES` kennt den Score-Sensor (Suffix = unique_id)."""
    assert ws_api.ENTITY_SUFFIXES["wellbeing_score"] == "sensor_wellbeing_score"


def test_req_hom_112_entity_suffixes_extension_is_additive():
    """[REQ-HOM-112] Die Erweiterung ist rein additiv — alle Alt-Schlüssel bleiben.

    Ein umbenannter/entfernter Schlüssel würde die unique_id (und damit die
    Entity-ID) der Bestands-User ändern — daher explizit abgesichert.
    """
    for logical, suffix in _ENTITY_SUFFIXES_BEFORE_WELLBEING_SCORE.items():
        assert logical in ws_api.ENTITY_SUFFIXES, f"Alt-Schlüssel '{logical}' fehlt"
        assert ws_api.ENTITY_SUFFIXES[logical] == suffix, (
            f"Suffix von '{logical}' wurde geändert — unique_id/Entity-ID wäre gebrochen"
        )

    assert set(ws_api.ENTITY_SUFFIXES) == set(_ENTITY_SUFFIXES_BEFORE_WELLBEING_SCORE) | {
        "wellbeing_score"
    }


def test_panel_data_includes_wellbeing_scale_and_images(monkeypatch):
    """panel_data liefert die Skala inkl. eigener Bilder je Key."""
    entry = _entry(
        options={
            "daily_goal_ml": 2000,
            "wellbeing_images": {"good": "stufe7.png", "bogus": "x.png"},
        }
    )
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert [item["score"] for item in payload["wellbeing_scale"]] == list(range(1, 11))
    good = next(item for item in payload["wellbeing_scale"] if item["key"] == "good")
    assert good["image"] == "/local/stufe7.png"
    assert payload["wellbeing"]["image"] == "/local/stufe7.png"
    assert all(item["key"] != "bogus" for item in payload["wellbeing_scale"])


def test_panel_data_reports_undo_availability(monkeypatch):
    """panel_data marks whether a drink/reading exists for undo."""
    entry = _entry(options={"daily_goal_ml": 2000})
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["undo"] == {"drink": True, "blood_pressure": True}


def test_panel_data_reports_no_undo_without_entries(monkeypatch):
    """Empty store => both undo flags false (UI disables the button)."""
    entry = _entry(options={"daily_goal_ml": 2000})
    hass = _panel_hass({}, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["undo"] == {"drink": False, "blood_pressure": False}


def test_get_settings_includes_normalized_wellbeing_images():
    """Admin settings expose normalized per-key images."""
    entry = _entry(
        "e1",
        options={"wellbeing_images": {"good": "stufe7.png", "bogus": "x.png"}},
    )

    assert ws_api.build_settings(entry)["wellbeing_images"] == {"good": "/local/stufe7.png"}


def test_parse_settings_message_normalizes_wellbeing_images():
    """set_settings accepts and normalizes image maps."""
    updates, error = ws_api.parse_settings_message(
        {"wellbeing_images": {"very_bad": "/local/1.png", "unknown": "x.png"}}
    )

    assert error is None
    assert updates == {"wellbeing_images": {"very_bad": "/local/1.png"}}


def test_parse_settings_message_rejects_non_object_wellbeing_images():
    """A non-object image payload is rejected with a field error."""
    updates, error = ws_api.parse_settings_message({"wellbeing_images": "x"})

    assert updates == {}
    assert error is not None
    assert error["code"] == "invalid_setting"
    assert error["params"]["field"] == "wellbeing_images"


# --- REQ-HOM-114: Wohlbefinden-Bestätigung vor Übernahme --------------------


def test_req_hom_114_get_settings_wellbeing_confirm_defaults_false():
    """[REQ-HOM-114] Ohne Option liefert `get_settings` den Default `false`."""
    entry = _entry("e1")

    result = ws_api.build_settings(entry)

    assert result[ws_api.OPTION_WELLBEING_CONFIRM] is False


def test_req_hom_114_get_settings_returns_configured_wellbeing_confirm():
    """[REQ-HOM-114] Eine gesetzte Option kommt als `true` zurück."""
    entry = _entry("e1", options={"wellbeing_confirm": True})

    assert ws_api.build_settings(entry)["wellbeing_confirm"] is True


def test_req_hom_114_set_settings_accepts_bool_and_persists_options():
    """[REQ-HOM-114] `set_settings` persistiert echte Booleans via Options-Pfad."""
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", wellbeing_confirm=True),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]
    assert stored["wellbeing_confirm"] is True
    # Bestehende Optionen bleiben erhalten (Merge, kein Ersetzen).
    assert stored["daily_goal_ml"] == 2000
    assert connection.results[0][1]["wellbeing_confirm"] is True


@pytest.mark.parametrize("value", ["true", "false", 1, 0])
def test_req_hom_114_set_settings_rejects_non_boolean_wellbeing_confirm(value):
    """[REQ-HOM-114] Nur echte JSON-Booleans: Strings und Zahlen werden abgelehnt."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", wellbeing_confirm=value),
        )
    )

    assert connection.results == []
    assert hass.config_entries.updates == []
    code, message = connection.errors[0][1], connection.errors[0][2]
    assert code == "invalid_format"
    assert message == "invalid_setting (field=wellbeing_confirm)"


@pytest.mark.parametrize(
    "mixed",
    [
        {"daily_goal_ml": 2500, "wellbeing_confirm": "true"},
        # Zweiter Fall deckt den echten Teil-Update-Pfad ab: `drink_lexicon`
        # wird VOR dem Skalar-Schema übernommen — bei einem Schema-Fehler darf
        # es trotzdem nicht in den Updates landen.
        {
            "daily_goal_ml": 2500,
            "drink_lexicon": "wasser=Wasser,250",
            "wellbeing_confirm": "true",
        },
    ],
)
def test_req_hom_114_parse_settings_message_rejects_mixed_partial_update(mixed):
    """[REQ-HOM-114] Ein ungültiger Schalter verwirft den GANZEN Payload.

    Sonst würde ein gemischtes `set_settings` die gültigen Felder
    stillschweigend persistieren, obwohl der Aufruf als Ganzes fehlschlägt.
    """

    updates, error = ws_api.parse_settings_message(mixed)
    assert updates == {}
    assert error is not None
    assert error["code"] == "invalid_setting"
    assert error["params"]["field"] == "wellbeing_confirm"

    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", **mixed),
        )
    )

    assert connection.results == []
    assert hass.config_entries.updates == [], "es wurde ein Teil-Update persistiert"
    assert connection.errors[0][1] == "invalid_format"
    assert connection.error_kwargs[-1][1]["translation_placeholders"] == {
        "field": "wellbeing_confirm"
    }


def test_req_hom_114_parse_settings_message_roundtrip():
    """[REQ-HOM-114] `parse_settings_message` → Options → `build_settings`."""
    updates, error = ws_api.parse_settings_message({"wellbeing_confirm": True})

    assert error is None
    assert updates == {"wellbeing_confirm": True}

    entry = _entry("e1", options=updates)
    assert ws_api.build_settings(entry)["wellbeing_confirm"] is True


def test_req_hom_114_parse_settings_message_rejects_string_bool():
    """[REQ-HOM-114] `"false"` ist kein Boolean — präzise Feldmeldung."""
    updates, error = ws_api.parse_settings_message({"wellbeing_confirm": "false"})

    assert updates == {}
    assert error is not None
    assert error["code"] == "invalid_setting"
    assert error["params"]["field"] == "wellbeing_confirm"
    assert "Boolean" not in error["message"], "Validator-Detailtext gehört ins Log"


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, False),
        ({"wellbeing_confirm": False}, False),
        ({"wellbeing_confirm": True}, True),
    ],
)
def test_req_hom_114_panel_data_carries_wellbeing_confirm(monkeypatch, options, expected):
    """[REQ-HOM-114] Der Detail-Tab kennt die Option ohne `get_settings`."""
    entry = _entry("e1", options=options)
    hass = _panel_hass({}, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload is not None
    assert payload["wellbeing_confirm"] is expected
    assert isinstance(payload["wellbeing_confirm"], bool)


# ============================================================================
# M2a: panel_data zeigt keine voided Einträge
# ============================================================================


def _load_store_module():
    """Store-Modul im selben Fake-Paket (auch bei früherem Laden wiederverwenden)."""
    name = f"{_PKG}.store"
    if name in sys.modules:
        return sys.modules[name]
    return _load("store")


def _real_store():
    """HealthOMatStore mit gemocktem HA-Store-Backend (leerer Start)."""
    store = _load_store_module().HealthOMatStore(MagicMock())
    store._store = MagicMock()
    store._store.async_load = AsyncMock(return_value=None)
    store._store.async_save = AsyncMock(return_value=None)
    asyncio.run(store.async_load())
    return store


def _panel_hass_for_store(store, entry, monkeypatch) -> FakeHass:
    hass = _write_hass(store, [entry])
    monkeypatch.setattr(ws_api.er, "async_get", lambda hass: object())
    monkeypatch.setattr(ws_api.er, "async_entries_for_config_entry", lambda registry, entry_id: [])
    monkeypatch.setattr(ws_api.dt_util, "now", lambda: NOW)
    return hass


def test_m2a_panel_data_excludes_voided_entries(monkeypatch):
    """[M2a] Voided Drinks/Readings/Wellbeing fehlen in today/bp/wellbeing."""
    store = _real_store()
    asyncio.run(store.add_drink("e1", "2026-10-15T08:00:00", 300, "Wasser", "button"))
    asyncio.run(store.add_drink("e1", "2026-10-15T09:00:00", 900, "Kaffee", "button"))
    asyncio.run(store.void_drink("e1", store.entry("e1")["drinks"][1]["id"]))
    asyncio.run(store.add_reading("e1", "2026-10-15T09:00:00", 120, 80, 60))
    asyncio.run(store.add_reading("e1", "2026-10-15T10:00:00", 200, 120, 99))
    asyncio.run(store.void_reading("e1", store.entry("e1")["readings"][1]["id"]))
    asyncio.run(store.set_wellbeing("e1", "good", "2026-10-15T08:00:00"))
    asyncio.run(store.set_wellbeing("e1", "okay", "2026-10-15T09:00:00"))
    asyncio.run(store.set_wellbeing("e1", "bad", "2026-10-15T10:00:00"))
    asyncio.run(store.void_wellbeing("e1", store.entry("e1")["wellbeing_entries"][2]["id"]))

    entry = _entry(options={"daily_goal_ml": 2000})
    hass = _panel_hass_for_store(store, entry, monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload["today"]["ml"] == 300
    assert payload["today"]["count"] == 1
    assert payload["today"]["breakdown"] == {"Wasser": 300}
    assert payload["today"]["yesterday_ml"] == 0

    assert payload["bp"]["sys"] == 120
    assert payload["bp"]["dia"] == 80
    assert payload["bp"]["pulse"] == 60
    entries = payload["bp"]["entries"]
    assert len(entries) == 1
    assert entries[0]["id"] == store.entry("e1")["readings"][0]["id"]
    assert (entries[0]["sys"], entries[0]["dia"], entries[0]["pulse"]) == (120, 80, 60)
    assert payload["bp"]["avg7"]["sys"] == 120.0
    assert payload["bp"]["warning"] is False

    assert payload["wellbeing"]["key"] == "okay"
    assert payload["wellbeing"]["at"] == "2026-10-15T09:00:00"
    assert [item["key"] for item in payload["wellbeing"]["history"]] == ["good"]

    assert payload["undo"] == {"drink": True, "blood_pressure": True}


def test_m2a_panel_data_undo_flags_require_active_entries(monkeypatch):
    """[M2a] undo-Flags sind nur true, wenn aktive Einträge existieren."""
    store = _real_store()
    asyncio.run(store.add_drink("e1", "2026-10-15T08:00:00", 300, "Wasser", "button"))
    asyncio.run(store.void_drink("e1", store.entry("e1")["drinks"][0]["id"]))
    asyncio.run(store.add_reading("e1", "2026-10-15T09:00:00", 120, 80, 60))
    asyncio.run(store.void_reading("e1", store.entry("e1")["readings"][0]["id"]))

    entry = _entry(options={"daily_goal_ml": 2000})
    hass = _panel_hass_for_store(store, entry, monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload["undo"] == {"drink": False, "blood_pressure": False}
    assert payload["today"]["ml"] == 0
    assert payload["today"]["count"] == 0
    assert payload["bp"]["entries"] == []
    assert payload["bp"]["sys"] is None
    assert payload["bp"]["category"] is None
    assert payload["wellbeing"]["key"] is None


def test_m2a_panel_data_keeps_contract_keys_with_voided_entries(monkeypatch):
    """[M2a] Voided ändert nur Werte, nie das Payload-Vertragsgerüst."""
    store = _real_store()
    asyncio.run(store.add_drink("e1", "2026-10-15T08:00:00", 300, "Wasser", "button"))
    asyncio.run(store.add_drink("e1", "2026-10-15T09:00:00", 900, "Kaffee", "button"))
    asyncio.run(store.void_drink("e1", store.entry("e1")["drinks"][1]["id"]))
    entry = _entry(options={"daily_goal_ml": 2000})
    hass = _panel_hass_for_store(store, entry, monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert set(payload) == {
        "entry_id",
        "person",
        "person_slug",
        "areas",
        "person_anchor",
        "goal_ml",
        "reset_hour",
        "today",
        "undo",
        "bp",
        "wellbeing",
        "wellbeing_scale",
        "quick_drinks",
        "wellbeing_confirm",
        "lab_hide_panel_disclaimer",
        "symptoms",
        "labs",
        "entities",
    }
    assert payload["goal_ml"] == 2000
    assert payload["areas"] == {
        "drink": True,
        "bp": True,
        "wellbeing": True,
        "symptoms": True,
        "labs": True,
    }
    assert payload["today"]["percent"] == 15.0


# --- M2b: Historie + Void/Restore + Audit-Cap -------------------------------


def _history_store(items_by_list: dict[str, list[dict]]) -> MagicMock:
    """Store-Fake, dessen `entry()` die übergebenen Rohlisten liefert."""
    raw = {
        "drinks": [],
        "readings": [],
        "wellbeing_entries": [],
        **items_by_list,
    }
    store = _write_store()
    store.entry = MagicMock(return_value=raw)
    return store


def _history_entry(kind: str, item_id: str, ts: str, *, voided_at=None, **extra) -> dict:
    return {
        "id": item_id,
        "ts": ts,
        "created_at": extra.pop("created_at", ts),
        "voided_at": voided_at,
        "voided_by": extra.pop("voided_by", None),
        "void_reason": extra.pop("void_reason", None),
        **extra,
    }


def test_list_history_defaults_to_active_entries_only():
    """`list_history` filtert voided Einträge standardmäßig heraus."""
    store = _history_store(
        {
            "drinks": [
                _history_entry(
                    "drinks", "d1", "2026-10-14T08:00:00", ml=250, type="Wasser", src="button"
                ),
                _history_entry(
                    "drinks",
                    "d2",
                    "2026-10-14T09:00:00",
                    voided_at="2026-10-14T10:00:00",
                    voided_by="user-1",
                    void_reason="tippfehler",
                    ml=500,
                    type="Kaffee",
                    src="button",
                ),
            ]
        }
    )
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {"id": 1, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": "drinks"},
        )
    )

    assert connection.errors == []
    payload = connection.results[0][1]
    assert payload["kind"] == "drinks"
    assert [item["id"] for item in payload["entries"]] == ["d1"]
    assert payload["entries"][0]["ml"] == 250
    assert payload["entries"][0]["voided_at"] is None


def test_list_history_include_voided_sorted_desc_and_normalized():
    """`include_voided` liefert die Rohhistorie, ts absteigend, Felder normalisiert."""
    store = _history_store(
        {
            "readings": [
                _history_entry(
                    "blood_pressure",
                    "r1",
                    "2026-10-14T08:00:00",
                    sys=120,
                    dia=80,
                    pulse=60,
                    note="",
                ),
                _history_entry(
                    "blood_pressure",
                    "r2",
                    "2026-10-14T09:00:00",
                    created_at="2026-10-14T09:00:05",
                    voided_at="2026-10-14T09:30:00",
                    voided_by="user-9",
                    void_reason="falsch",
                    sys=130,
                    dia=85,
                    pulse=65,
                    note="morgens",
                ),
            ]
        }
    )
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {
                "id": 2,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": "readings",
                "include_voided": True,
            },
        )
    )

    payload = connection.results[0][1]
    assert payload["kind"] == "blood_pressure"
    assert [item["id"] for item in payload["entries"]] == ["r2", "r1"]
    first = payload["entries"][0]
    assert first["voided_by"] == "user-9"
    assert first["void_reason"] == "falsch"
    assert (first["sys"], first["dia"], first["pulse"], first["note"]) == (130, 85, 65, "morgens")
    assert first["created_at"] == "2026-10-14T09:00:05"


def test_list_history_wellbeing_kind():
    """`kind=wellbeing` liest die Ereignisliste inkl. `key`."""
    store = _history_store(
        {
            "wellbeing_entries": [
                _history_entry("wellbeing", "w1", "2026-10-14T08:00:00", key="good"),
                _history_entry("wellbeing", "w2", "2026-10-14T09:00:00", key="bad"),
            ]
        }
    )
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {"id": 3, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": "wellbeing"},
        )
    )

    entries = connection.results[0][1]["entries"]
    assert [item["key"] for item in entries] == ["bad", "good"]


def test_list_history_unknown_kind_sends_error():
    """Unbekanntes Ziel → `invalid_format`, kein Store-Zugriff."""
    store = _history_store({})
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {"id": 4, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": "tea"},
        )
    )

    assert connection.errors[0][1] == "invalid_format"
    assert connection.results == []


# --- Issue #70: Laborwerte im Verlauf ---------------------------------------

_LAB_HISTORY_KEYS = {
    "id",
    "ts",
    "created_at",
    "voided_at",
    "voided_by",
    "void_reason",
    "marker_key",
    "value",
    "unit",
    "reported_value",
    "reported_unit",
}


def _lab_entry(item_id: str, ts: str, **extra) -> dict:
    """Labor-Rohzeile im Store-Shape (`lab_readings`)."""
    value = extra.pop("value", 32.0)
    unit = extra.pop("unit", "U/L")
    extra.setdefault("reported_value", value)
    extra.setdefault("reported_unit", unit)
    extra.setdefault("marker_key", "alt")
    extra.setdefault("report_ref", None)
    return _history_entry("lab_values", item_id, ts, value=value, unit=unit, **extra)


def _run_list_history(store, **extra):
    """`list_history` direkt aufrufen und das Ergebnis-Payload zurückgeben."""
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    message = {
        "id": 10,
        "type": ws_api.COMMAND_LIST_HISTORY,
        "entry_id": "e1",
        "kind": "lab_values",
        **extra,
    }
    asyncio.run(ws_api.websocket_list_history(hass, connection, message))
    return connection


@pytest.mark.parametrize("alias", ["lab_values", "lab_value", "lab_readings"])
def test_list_history_lab_values_accepts_all_aliases(alias):
    """[Issue #70] Alle drei Schreibweisen lösen auf `lab_values` auf."""
    store = _history_store({"lab_readings": [_lab_entry("l1", "2026-10-14T08:00:00Z")]})
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {"id": 11, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": alias},
        )
    )

    assert connection.errors == []
    payload = connection.results[0][1]
    assert payload["kind"] == "lab_values"
    assert [item["id"] for item in payload["entries"]] == ["l1"]


def test_list_history_lab_values_shape_sorted_by_instant_without_report_ref():
    """[Issue #70] Shape + Instant-Sortierung; `report_ref` bleibt standardmäßig weg."""
    store = _history_store(
        {
            "lab_readings": [
                # 09:00+02:00 = 07:00Z kommt VOR 08:00Z — lexikografisch wäre es
                # umgekehrt (`09` > `08`); die Sortierung läuft auf dem Instant.
                _lab_entry("l_offset", "2026-10-14T09:00:00+02:00", report_ref="ref-1"),
                _lab_entry("l_utc", "2026-10-14T08:00:00Z", marker_key="crp", unit="mg/L"),
            ]
        }
    )

    connection = _run_list_history(store)

    assert connection.errors == []
    payload = connection.results[0][1]
    assert [item["id"] for item in payload["entries"]] == ["l_utc", "l_offset"]
    for item in payload["entries"]:
        assert set(item) == _LAB_HISTORY_KEYS, "report_ref darf ohne Opt-in fehlen"
    first = payload["entries"][0]
    assert (first["marker_key"], first["value"], first["unit"]) == ("crp", 32.0, "mg/L")
    assert first["reported_value"] == 32.0
    assert first["reported_unit"] == "mg/L"


def test_list_history_lab_values_report_ref_opt_in():
    """[Issue #70] `include_report_ref=true` liefert `report_ref` je Eintrag."""
    store = _history_store(
        {
            "lab_readings": [
                _lab_entry("l1", "2026-10-14T08:00:00Z", report_ref="https://example/x.pdf"),
                _lab_entry("l2", "2026-10-14T09:00:00Z", report_ref=None),
            ]
        }
    )

    connection = _run_list_history(store, include_report_ref=True)

    entries = connection.results[0][1]["entries"]
    assert [item["report_ref"] for item in entries] == [None, "https://example/x.pdf"]


def test_list_history_lab_values_include_voided_filter():
    """[Issue #70] Default filtert voided; `include_voided=true` enthält sie."""
    store = _history_store(
        {
            "lab_readings": [
                _lab_entry("active", "2026-10-14T08:00:00Z"),
                _lab_entry(
                    "voided",
                    "2026-10-14T09:00:00Z",
                    voided_at="2026-10-14T10:00:00Z",
                    voided_by="user-1",
                    void_reason="tippfehler",
                ),
            ]
        }
    )

    default_payload = _run_list_history(store).results[0][1]
    assert [item["id"] for item in default_payload["entries"]] == ["active"]

    all_payload = _run_list_history(store, include_voided=True).results[0][1]
    assert [item["id"] for item in all_payload["entries"]] == ["voided", "active"]
    assert all_payload["entries"][0]["void_reason"] == "tippfehler"


def test_list_history_pagination_offset_limit_and_has_more():
    """[Issue #70] Fenster ist deterministisch; `has_more` nur bei gesetztem `limit`."""
    readings = [_lab_entry(f"l{index}", f"2026-10-14T0{index}:00:00Z") for index in range(1, 6)]
    store = _history_store({"lab_readings": readings})

    first_page = _run_list_history(store, limit=2).results[0][1]
    assert [item["id"] for item in first_page["entries"]] == ["l5", "l4"]
    assert first_page["has_more"] is True

    second_page = _run_list_history(store, limit=3, offset=2).results[0][1]
    assert [item["id"] for item in second_page["entries"]] == ["l3", "l2", "l1"]
    assert second_page["has_more"] is False

    # Bestands-Regression: Getränke bleiben ohne `limit` unbegrenzt.
    drinks_store = _history_store(
        {
            "drinks": [
                _history_entry("drinks", f"d{index}", f"2026-10-14T0{index}:00:00Z", ml=250)
                for index in range(1, 6)
            ]
        }
    )
    hass = _write_hass(drinks_store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {"id": 12, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": "drinks"},
        )
    )
    drinks_payload = connection.results[0][1]
    assert len(drinks_payload["entries"]) == 5
    assert drinks_payload["has_more"] is False


def test_list_history_lab_values_default_limit_is_200():
    """[Issue #70] Labor ohne `limit` → Default 200 (mit `has_more`)."""
    readings = [_lab_entry(f"l{index}", "2026-10-14T08:00:00Z") for index in range(201)]
    store = _history_store({"lab_readings": readings})

    payload = _run_list_history(store).results[0][1]

    assert len(payload["entries"]) == ws_api.HISTORY_LAB_DEFAULT_LIMIT == 200
    assert payload["has_more"] is True


@pytest.mark.parametrize("kind", ["lab_values", "drinks", "blood_pressure", "wellbeing"])
def test_list_history_limit_cap_accepts_1000_and_rejects_1001(kind):
    """[Issue #70, O-4] Über-Cap wird abgelehnt (kein stilles Kappen)."""
    store = _history_store({})
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {
                "id": 13,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": kind,
                "limit": 1000,
            },
        )
    )
    assert connection.errors == []
    assert connection.results[0][1]["has_more"] is False

    for invalid_limit in (1001, 0, -1, "10", True):
        connection = FakeConnection()
        asyncio.run(
            ws_api.websocket_list_history(
                hass,
                connection,
                {
                    "id": 14,
                    "type": ws_api.COMMAND_LIST_HISTORY,
                    "entry_id": "e1",
                    "kind": kind,
                    "limit": invalid_limit,
                },
            )
        )
        assert connection.errors[0][1] == "invalid_format"
        assert connection.results == []


def test_list_history_since_compares_utc_instant_not_strings():
    """[Issue #70] `since` filtert inklusiv auf dem Instant (Offset/DST-sicher)."""
    store = _history_store(
        {
            "lab_readings": [
                # 09:00+02:00 = 07:00Z — lexikografisch > "08:00:00Z", instant aber davor.
                _lab_entry("offset_before", "2026-10-14T09:00:00+02:00"),
                _lab_entry("exactly_at", "2026-10-14T08:00:00Z"),
                _lab_entry("after", "2026-10-14T08:00:01Z"),
            ]
        }
    )

    payload = _run_list_history(store, since="2026-10-14T08:00:00Z").results[0][1]

    assert [item["id"] for item in payload["entries"]] == ["after", "exactly_at"]


def test_list_history_invalid_since_sends_error():
    """[Issue #70, F4] Kaputter/nicht-stringiger `since` → `invalid_format`."""
    store = _history_store({"lab_readings": [_lab_entry("l1", "2026-10-14T08:00:00Z")]})

    for invalid_since in ("gestern", 42, True, ["2026-10-14T08:00:00Z"]):
        connection = _run_list_history(store, since=invalid_since)
        assert connection.errors[0][1] == "invalid_format"
        assert connection.results == []

    # Leerstring = "nicht gesetzt" (kein Filter), kein Fehler.
    empty = _run_list_history(store, since="")
    assert empty.errors == []
    assert [item["id"] for item in empty.results[0][1]["entries"]] == ["l1"]


def test_list_history_unknown_kind_lists_lab_values_exactly_once():
    """[Issue #70, RVW-05] `lab_values` steht genau einmal in der erlaubten Liste."""
    store = _history_store({})
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {"id": 15, "type": ws_api.COMMAND_LIST_HISTORY, "entry_id": "e1", "kind": "tea"},
        )
    )

    message = connection.errors[0][2]
    assert message.count("lab_values") == 1
    assert "wellbeing, symptoms, lab_values" in message


def test_void_and_restore_entry_lab_values_delegate_and_refresh(monkeypatch):
    """[Issue #70] WS-Void/Restore unterstützen `lab_values` (gleicher Tabellenpfad)."""
    _now(monkeypatch)
    store = _history_store({})
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})

    void_connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            void_connection,
            {
                "id": 16,
                "type": ws_api.COMMAND_VOID_ENTRY,
                "entry_id": "e1",
                "kind": "lab_values",
                "item_id": "l1",
            },
        )
    )
    store.void_lab_reading.assert_awaited_once_with("e1", "l1", actor="user-1", audit_limit=1000)
    assert void_connection.results == [(16, {"ok": True, "kind": "lab_values", "id": "l1"})]

    restore_connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_restore_entry(
            hass,
            restore_connection,
            {
                "id": 17,
                "type": ws_api.COMMAND_RESTORE_ENTRY,
                "entry_id": "e1",
                "kind": "lab_value",
                "item_id": "l1",
            },
        )
    )
    store.restore_lab_reading.assert_awaited_once_with("e1", "l1", actor="user-1", audit_limit=1000)
    assert restore_connection.results == [(17, {"ok": True, "kind": "lab_values", "id": "l1"})]
    assert coordinator.updated == [NOW.isoformat(), NOW.isoformat()]


class _MutableLabStore:
    """Minimaler In-Memory-Store für den Void/Restore-Roundtrip (AK 5)."""

    def __init__(self, readings: list[dict]) -> None:
        self._raw = {"lab_readings": readings}

    def entry(self, entry_id: str) -> dict:
        return self._raw

    async def void_lab_reading(self, entry_id, reading_id, *, actor=None, audit_limit=0):
        for reading in self._raw["lab_readings"]:
            if reading["id"] == reading_id and not reading.get("voided_at"):
                reading["voided_at"] = NOW.isoformat()
                return True
        return False

    async def restore_lab_reading(self, entry_id, reading_id, *, actor=None, audit_limit=0):
        for reading in self._raw["lab_readings"]:
            if reading["id"] == reading_id and reading.get("voided_at"):
                reading["voided_at"] = None
                return True
        return False


def test_lab_values_void_restore_roundtrip_visible_in_history(monkeypatch):
    """[Issue #70, AK 5] Voiden blendet aus, Restoren liefert den Eintrag zurück."""
    _now(monkeypatch)
    store = _MutableLabStore([_lab_entry("l1", "2026-10-14T08:00:00Z")])
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})

    def _history(**extra):
        connection = FakeConnection()
        asyncio.run(
            ws_api.websocket_list_history(
                hass,
                connection,
                {
                    "id": 20,
                    "type": ws_api.COMMAND_LIST_HISTORY,
                    "entry_id": "e1",
                    "kind": "lab_values",
                    **extra,
                },
            )
        )
        assert connection.errors == []
        return connection.results[0][1]["entries"]

    assert [item["id"] for item in _history()] == ["l1"]

    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            FakeConnection(),
            {
                "id": 21,
                "type": ws_api.COMMAND_VOID_ENTRY,
                "entry_id": "e1",
                "kind": "lab_values",
                "item_id": "l1",
            },
        )
    )
    assert _history() == []
    voided = _history(include_voided=True)
    assert [item["id"] for item in voided] == ["l1"]
    assert voided[0]["voided_at"] == NOW.isoformat()

    asyncio.run(
        ws_api.websocket_restore_entry(
            hass,
            FakeConnection(),
            {
                "id": 22,
                "type": ws_api.COMMAND_RESTORE_ENTRY,
                "entry_id": "e1",
                "kind": "lab_values",
                "item_id": "l1",
            },
        )
    )
    restored = _history()
    assert [item["id"] for item in restored] == ["l1"]
    assert restored[0]["voided_at"] is None
    assert len(coordinator.updated) == 2


def test_void_entry_lab_values_missing_target_sends_not_found():
    """[Issue #70] Unbekannte/bereits voidete Labor-ID → `not_found`, kein Refresh."""
    store = _history_store({})
    store.void_lab_reading = AsyncMock(return_value=False)
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            connection,
            {
                "id": 18,
                "type": ws_api.COMMAND_VOID_ENTRY,
                "entry_id": "e1",
                "kind": "lab_values",
                "item_id": "nope",
            },
        )
    )

    assert connection.errors[0][1] == "not_found"
    assert coordinator.updated == []


def test_void_entry_calls_store_void_with_actor_and_audit_limit(monkeypatch):
    """`void_entry` delegiert an `store.void_*` und refresht."""
    _now(monkeypatch)
    store = _history_store({})
    coordinator = FakeCoordinator()
    hass = _write_hass(
        store,
        [_entry("e1", options={"audit_limit": 250})],
        {"e1": coordinator},
    )
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            connection,
            {
                "id": 5,
                "type": ws_api.COMMAND_VOID_ENTRY,
                "entry_id": "e1",
                "kind": "blood_pressure",
                "item_id": "r1",
            },
        )
    )

    store.void_reading.assert_awaited_once_with("e1", "r1", actor="user-1", audit_limit=250)
    assert connection.results == [(5, {"ok": True, "kind": "blood_pressure", "id": "r1"})]
    assert coordinator.updated == [NOW.isoformat()]


def test_void_entry_missing_target_sends_not_found():
    """Bereits gelöscht/unbekannt → `not_found`, kein Refresh."""
    store = _history_store({})
    store.void_drink = AsyncMock(return_value=False)
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            connection,
            {
                "id": 6,
                "type": ws_api.COMMAND_VOID_ENTRY,
                "entry_id": "e1",
                "kind": "drinks",
                "item_id": "nope",
            },
        )
    )

    assert connection.errors[0][1] == "not_found"
    assert coordinator.updated == []


def test_restore_entry_calls_store_restore():
    """`restore_entry` delegiert an `store.restore_*`."""
    store = _history_store({})
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_restore_entry(
            hass,
            connection,
            {
                "id": 7,
                "type": ws_api.COMMAND_RESTORE_ENTRY,
                "entry_id": "e1",
                "kind": "wellbeing",
                "item_id": "w1",
            },
        )
    )

    store.restore_wellbeing.assert_awaited_once_with("e1", "w1", actor="user-1", audit_limit=1000)
    assert connection.results == [(7, {"ok": True, "kind": "wellbeing", "id": "w1"})]


def test_undo_last_wellbeing(monkeypatch):
    """`undo_last` unterstützt kind=wellbeing (Void statt Pop)."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 8, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1", "kind": "wellbeing"},
        )
    )

    store.remove_last_wellbeing.assert_awaited_once_with("e1", actor="user-1", audit_limit=1000)
    assert connection.results == [(8, None)]


def test_undo_last_wellbeing_empty_sends_error(monkeypatch):
    """Keine aktive Wellbeing-Meldung → `not_found` mit passendem Text."""
    _now(monkeypatch)
    store = _write_store()
    store.remove_last_wellbeing = AsyncMock(return_value=False)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 9, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1", "kind": "wellbeing"},
        )
    )

    assert connection.errors[0][1] == "not_found"
    assert connection.error_kwargs[-1][1]["translation_key"] == "nothing_to_remove"
    assert connection.error_kwargs[-1][1]["translation_placeholders"] == {"kind": "wellbeing"}


def test_book_drink_forwards_actor_and_audit_limit(monkeypatch):
    """WS-Schreibpfade übergeben Akteur und Audit-Cap aus den Options."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1", options={"audit_limit": 0})])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {"id": 10, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1", "ml": 250},
        )
    )

    _args, kwargs = store.add_drink.await_args
    assert kwargs == {
        "created_ts_iso": NOW.isoformat(),
        "actor": "user-1",
        "audit_limit": 0,
    }


def test_settings_audit_limit_default_zero_and_validation():
    """`audit_limit` ist strikt (int >= 0, max 1_000_000), 0 = unbegrenzt."""
    assert ws_api.build_settings(_entry("e1"))["audit_limit"] == 1000

    updates, error = ws_api.parse_settings_message({"audit_limit": 0})
    assert error is None and updates == {"audit_limit": 0}

    updates, error = ws_api.parse_settings_message({"audit_limit": 2500})
    assert error is None and updates == {"audit_limit": 2500}

    for bad in (-1, "1000", 1000.5, True, 1_000_001):
        _updates, error = ws_api.parse_settings_message({"audit_limit": bad})
        assert error is not None, bad
        assert error["code"] == "invalid_setting", bad
        assert error["params"]["field"] == "audit_limit", bad


# --- restore_backup (M2c) ---------------------------------------------------


def _restore_module():
    return importlib.import_module(f"{_PKG}.restore")


def test_restore_backup_requires_admin(monkeypatch):
    """[M2c] Nicht-Admin → `unauthorized`, kein Restore-Aufruf."""
    restore = _restore_module()
    called = AsyncMock()
    monkeypatch.setattr(restore, "async_restore_command", called)
    hass = _settings_hass(_entry("e1"))
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_restore_backup(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_RESTORE_BACKUP, filename="backup.json"),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    called.assert_not_awaited()


def test_restore_backup_dry_run_returns_plan(monkeypatch):
    """[M2c] Admin + Dry-Run → Plan wird unverändert zurückgegeben."""
    restore = _restore_module()
    payload = {
        "plan": {"mode": "merge", "totals": {"added": 1}},
        "applied": False,
        "dry_run": True,
        "backup_path": None,
    }
    called = AsyncMock(return_value=payload)
    monkeypatch.setattr(restore, "async_restore_command", called)
    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_restore_backup(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_RESTORE_BACKUP,
                filename="backup.json",
                dry_run=True,
                persons=["Max"],
            ),
        )
    )

    assert connection.results == [(1, payload)]
    data = called.await_args.args[1]
    kwargs = called.await_args.kwargs
    assert data["filename"] == "backup.json"
    assert data["dry_run"] is True
    assert data["persons"] == ["Max"]
    assert kwargs["actor"] == "user-1"


def test_restore_backup_error_is_structured(monkeypatch):
    """[M2c] Restore-Fehler → eigener Fehlercode `restore_failed`."""
    restore = _restore_module()
    monkeypatch.setattr(
        restore,
        "async_restore_command",
        AsyncMock(side_effect=restore.RestoreError("Backup-Version 9 zu neu")),
    )
    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_restore_backup(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_RESTORE_BACKUP, filename="backup.json"),
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == "restore_failed"
    assert "Version 9" in connection.errors[0][2]


# --- REQ-HOM-120: Rückdatierung über die WebSocket-Schreibpfade --------------


def test_req_hom_120_book_drink_sends_backdated_ts(monkeypatch):
    """[REQ-HOM-120] `book_drink` trennt `ts` (Rückdatierung) von `created_at`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {
                "id": 1,
                "type": ws_api.COMMAND_BOOK_DRINK,
                "entry_id": "e1",
                "ml": 250,
                "ts": "2026-10-15T09:30:00",
            },
        )
    )

    assert connection.errors == []
    assert store.add_drink.await_args.args[1].startswith("2026-10-15T09:30:00")
    assert store.add_drink.await_args.kwargs["created_ts_iso"] == NOW.isoformat()


def test_req_hom_120_save_measurement_sends_backdated_ts(monkeypatch):
    """[REQ-HOM-120] `save_measurement` übernimmt das optionale `ts`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 2,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 80,
                "ts": "2026-10-15T07:15:00",
            },
        )
    )

    assert connection.errors == []
    assert store.add_reading.await_args.args[1].startswith("2026-10-15T07:15:00")
    assert store.add_reading.await_args.kwargs["created_ts_iso"] == NOW.isoformat()


def test_req_hom_120_set_wellbeing_sends_backdated_ts(monkeypatch):
    """[REQ-HOM-120] `set_wellbeing` übernimmt das optionale `ts`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {
                "id": 3,
                "type": ws_api.COMMAND_SET_WELLBEING,
                "entry_id": "e1",
                "key": "good",
                "ts": "2026-10-14T20:00:00",
            },
        )
    )

    assert connection.errors == []
    assert store.set_wellbeing.await_args.args[2].startswith("2026-10-14T20:00:00")
    assert store.set_wellbeing.await_args.kwargs["created_ts_iso"] == NOW.isoformat()


@pytest.mark.parametrize("ts", ["kaputt", "2026-10-15T13:00:00", "1899-12-31T23:59:59"])
@pytest.mark.parametrize(
    ("handler", "message", "method"),
    [
        (
            ws_api.websocket_book_drink,
            {"ml": 250},
            "add_drink",
        ),
        (
            ws_api.websocket_save_measurement,
            {"sys": 120, "dia": 80},
            "add_reading",
        ),
        (
            ws_api.websocket_set_wellbeing,
            {"key": "good"},
            "set_wellbeing",
        ),
    ],
)
def test_req_hom_120_ws_rejects_invalid_ts(monkeypatch, ts, handler, message, method):
    """[REQ-HOM-120] Ungültig/zukünftig/zu alt → `invalid_format`, kein Schreibzugriff."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        handler(
            hass,
            connection,
            {
                "id": 9,
                "type": "health_o_mat/test",
                "entry_id": "e1",
                **message,
                "ts": ts,
            },
        )
    )

    assert connection.results == []
    assert len(connection.errors) == 1
    assert connection.errors[0][1] == ws_api.ERR_INVALID_FORMAT
    assert connection.error_kwargs[-1][1]["translation_key"] == "invalid_ts"
    assert connection.error_kwargs[-1][1]["translation_placeholders"] == {"value": ts}
    getattr(store, method).assert_not_awaited()


def test_req_hom_120_ws_without_ts_keeps_now(monkeypatch):
    """[REQ-HOM-120] Ohne `ts` bleibt "jetzt" (rückwärtskompatibel)."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {"id": 4, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "e1", "ml": 250},
        )
    )

    assert store.add_drink.await_args.args[1] == NOW.isoformat()


# --- M3b: list_import_files (Admin-Restore-UI, REQ-HOM-116) -----------------


def _import_dir(tmp_path):
    folder = tmp_path / "health_o_mat_import"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def test_list_import_files_lists_only_regular_files_sorted(tmp_path):
    """[M3b] Nur reguläre Dateien, sortiert, keine Verzeichnisse/Symlinks."""
    folder = _import_dir(tmp_path)
    (folder / "zeta.json").write_text("{}", encoding="utf-8")
    (folder / "Alpha.json").write_text("{}", encoding="utf-8")
    (folder / "beta.json").write_text("{}", encoding="utf-8")
    (folder / "unterordner").mkdir()
    (folder / ".versteckt.json").write_text("{}", encoding="utf-8")
    outside = tmp_path / "aussen.json"
    outside.write_text("{}", encoding="utf-8")
    (folder / "symlink.json").symlink_to(outside)

    files = ws_api._list_import_files(str(tmp_path))

    assert files == ["Alpha.json", "beta.json", "zeta.json"]


def test_list_import_files_missing_folder_is_empty(tmp_path):
    """[M3b] Ein fehlender Import-Ordner ist kein Fehler."""
    assert ws_api._list_import_files(str(tmp_path)) == []


def test_list_import_files_ws_command_is_admin_only_and_returns_names(tmp_path):
    """[M3b] WS-Kommando ist admin-only und liefert ausschließlich Basisnamen."""
    folder = _import_dir(tmp_path)
    (folder / "backup.json").write_text("{}", encoding="utf-8")

    hass = FakeHass()
    hass.config = SimpleNamespace(config_dir=str(tmp_path))
    connection = FakeConnection(is_admin=True)

    asyncio.run(ws_api.websocket_list_import_files(hass, connection, {"id": 7}))

    assert connection.errors == []
    assert connection.results == [(7, {"files": ["backup.json"]})]
    assert ws_api.COMMAND_LIST_IMPORT_FILES in ws_api.ADMIN_ONLY_COMMANDS


def test_list_import_files_ws_command_runs_scan_in_executor(tmp_path):
    """[M3b] Der Verzeichnis-Scan läuft im Executor, nicht auf dem Event-Loop."""
    folder = _import_dir(tmp_path)
    (folder / "backup.json").write_text("{}", encoding="utf-8")

    hass = FakeHass()
    hass.config = SimpleNamespace(config_dir=str(tmp_path))
    connection = FakeConnection(is_admin=True)

    asyncio.run(ws_api.websocket_list_import_files(hass, connection, {"id": 9}))

    hass.async_add_executor_job.assert_awaited_once()
    func, config_dir = hass.async_add_executor_job.await_args.args
    assert func is ws_api._list_import_files
    assert config_dir == str(tmp_path)
    assert connection.errors == []
    assert connection.results == [(9, {"files": ["backup.json"]})]


def test_list_import_files_ws_command_rejects_non_admin(tmp_path):
    """[M3b] Nicht-Admins erhalten keine Dateiliste (Server-Gate, nicht nur UI)."""
    folder = _import_dir(tmp_path)
    (folder / "backup.json").write_text("{}", encoding="utf-8")

    hass = FakeHass()
    hass.config = SimpleNamespace(config_dir=str(tmp_path))
    connection = FakeConnection(is_admin=False)

    asyncio.run(ws_api.websocket_list_import_files(hass, connection, {"id": 8}))

    assert connection.results == []
    assert connection.errors


# --- Review-Fix S-13 --------------------------------------------------------


def test_set_settings_partial_areas_keeps_disabled_keys():
    """[S-13] Partielles `areas`-Update reaktiviert keine bestehenden False-Werte."""
    entry = _entry("e1", options={"daily_goal_ml": 2000, "areas": {"wellbeing": False}})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                areas={"drink": False},
            ),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]["areas"]
    assert stored == {
        "drink": False,
        "bp": True,
        "wellbeing": False,
        "symptoms": True,
        "labs": True,
    }
    assert connection.results[0][1]["areas"] == stored


# --- REQ-HOM-122: Laborwerte-Einstellungen (Task 13) ------------------------


def test_req_hom_122_build_settings_includes_lab_catalog():
    """`get_settings` liefert den Referenzkatalog read-only mit (kein 2. Request)."""
    entry = _entry("e1", person="caro")

    settings = ws_api.build_settings(entry)

    assert settings["lab_catalog"]["categories"] == const.LAB_CATEGORIES
    assert "alt" in settings["lab_catalog"]["markers"]
    assert settings["lab_custom_markers"] == []
    assert settings["lab_ref_overrides"] == {}
    assert settings["lab_hidden_categories"] == []


def test_req_hom_122_build_settings_returns_normalized_overrides():
    """Verwaiste/ungültige Overrides erscheinen nicht in der Antwort."""
    entry = _entry(
        "e1",
        options={"lab_ref_overrides": {"alt": {"ref_min": 5}, "not_a_marker": {"ref_min": 1}}},
    )

    settings = ws_api.build_settings(entry)

    assert settings["lab_ref_overrides"] == {"alt": {"ref_min": 5}}


def test_req_hom_122_parse_settings_message_normalizes_custom_markers():
    msg = {
        "lab_custom_markers": [
            {"name": "Vitamin D", "category": "other", "unit": "ng/mL"},
        ]
    }

    updates, error = ws_api.parse_settings_message(msg)

    assert error is None
    assert updates["lab_custom_markers"][0]["key"] == "vitamin_d"


def test_req_hom_122_parse_settings_message_normalizes_hidden_categories():
    updates, error = ws_api.parse_settings_message(
        {"lab_hidden_categories": ["thyroid", "not_a_category"]}
    )

    assert error is None
    assert updates["lab_hidden_categories"] == ["thyroid"]


@pytest.mark.parametrize(
    "payload",
    [
        {"lab_custom_markers": "nope"},
        {"lab_ref_overrides": "nope"},
        {"lab_hidden_categories": "nope"},
    ],
)
def test_req_hom_122_parse_settings_message_rejects_wrong_container_types(payload):
    """Falscher Containertyp → strukturiertes `invalid_setting` mit Feldnamen."""
    updates, error = ws_api.parse_settings_message(payload)

    assert updates == {}
    assert error is not None
    assert error["code"] == "invalid_setting"
    assert error["params"]["field"] == next(iter(payload))


def test_req_hom_122_set_settings_persists_normalized_lab_settings():
    """`set_settings` schreibt die normalisierten Lab-Optionen über den Options-Pfad."""
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                lab_ref_overrides={"alt": {"ref_max": 40}, "bogus": {"ref_max": 1}},
                lab_hidden_categories=["liver", "bogus"],
            ),
        )
    )

    assert connection.errors == []
    stored = hass.config_entries.updates[0]["options"]
    assert stored["lab_ref_overrides"] == {"alt": {"ref_max": 40}}
    assert stored["lab_hidden_categories"] == ["liver"]
    assert "daily_goal_ml" in stored
    assert connection.results[0][1]["lab_ref_overrides"] == {"alt": {"ref_max": 40}}


# --- Laborwerte (REQ-HOM-122) ----------------------------------------------


def _lab_panel_hass(entry, monkeypatch, store_data: dict | None = None):
    """`_panel_hass` plus konfigurierte aktive Lab-Sicht am Store-Fake."""
    hass = _panel_hass(store_data or {"e1": {}}, entry, _registry_entries(), monkeypatch)
    store = hass.data[DOMAIN]["shared"]["store"]
    store.last_active_lab_reading.return_value = None
    store.active_lab_readings.return_value = []
    return hass, store


def test_req_hom_122_panel_data_includes_labs_block(monkeypatch):
    """`panel_data["labs"]` liefert alle Kategorien und alle effektiven Marker."""
    hass, _store_mock = _lab_panel_hass(_entry(), monkeypatch)

    data = ws_api.build_panel_data(hass, "e1", NOW)

    assert "labs" in data
    assert [category["key"] for category in data["labs"]["categories"]] == [
        "liver",
        "kidney",
        "electrolytes",
        "lipids",
        "thyroid",
        "blood_count",
        "inflammation",
        "digestion",
        "drug_levels",
        "metabolism",
        "other",
    ]
    assert "alt" in data["labs"]["markers"]
    alt = data["labs"]["markers"]["alt"]
    assert alt["value"] is None
    assert alt["ts"] is None
    assert alt["in_range"] is None
    assert alt["history"] == []
    assert (alt["ref_min"], alt["ref_max"]) == (10, 50)
    assert alt["is_custom"] is False


def test_req_hom_122_panel_data_labs_names_carry_both_languages(monkeypatch):
    """Kategorien/Marker tragen `name_de` UND `name_en` (i18n-UI), `name` bleibt."""
    entry = _entry(
        options={
            "lab_custom_markers": [{"name": "Vitamin D", "unit": "ng/mL", "ref_min": 30}],
        }
    )
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    labs = ws_api.build_panel_data(hass, "e1", NOW)["labs"]

    liver = next(c for c in labs["categories"] if c["key"] == "liver")
    assert liver["name"] == "Leber", "`name` muss als deutscher Kompatibilitätswert bleiben"
    assert liver["name_de"] == "Leber"
    assert liver["name_en"] == "Liver"

    alt = labs["markers"]["alt"]
    assert alt["name_de"] == "ALT (GPT)"
    assert alt["name_en"] == "ALT (ALT/GPT)"
    assert alt["name"] == "ALT (GPT)"

    # Custom-Marker haben keine Sprachvarianten — beide Keys fallen auf den
    # nutzervergebenen Namen zurück.
    custom = labs["markers"]["vitamin_d"]
    assert custom["name_de"] == "Vitamin D"
    assert custom["name_en"] == "Vitamin D"


def test_req_hom_122_panel_data_labs_marker_includes_history_and_subline(monkeypatch):
    """Letzter aktiver Wert, Befund-Zusatzzeile und Verlauf landen im Marker."""
    hass, store = _lab_panel_hass(_entry(), monkeypatch)
    reading = {
        "ts": "2026-10-31T09:00:00+01:00",
        "value": 97.24,
        "unit": "µmol/L",
        "reported_value": 1.1,
        "reported_unit": "mg/dL",
        "report_ref": None,
    }
    store.last_active_lab_reading.return_value = reading
    store.active_lab_readings.return_value = [reading]

    data = ws_api.build_panel_data(hass, "e1", NOW)

    marker = data["labs"]["markers"]["creatinine"]
    assert marker["value"] == 97.24
    assert marker["ts"] == "2026-10-31T09:00:00+01:00"
    assert marker["in_range"] is True
    assert marker["reported_value"] == 1.1
    assert marker["reported_unit"] == "mg/dL"
    assert marker["history"] == [{"ts": "2026-10-31T09:00:00+01:00", "value": 97.24}]
    store.last_active_lab_reading.assert_any_call("e1", "creatinine")
    store.active_lab_readings.assert_any_call("e1", marker_key="creatinine")


def test_req_hom_122_panel_data_labs_history_is_capped(monkeypatch):
    """Der Verlauf je Marker ist auf die letzten 14 aktiven Werte begrenzt (N-1)."""
    hass, store = _lab_panel_hass(_entry(), monkeypatch)
    items = [
        {"ts": f"2026-10-{day:02d}T09:00:00+01:00", "value": float(day)} for day in range(1, 21)
    ]
    store.active_lab_readings.return_value = items

    history = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]["alt"]["history"]

    assert len(history) == 14
    assert history[0]["value"] == 7.0
    assert history[-1]["value"] == 20.0


def test_req_hom_122_panel_data_labs_history_is_chronological(monkeypatch):
    """[NB-1] Der Verlauf ist nach `ts` aufsteigend sortiert, nicht nach Eingabe."""
    hass, store = _lab_panel_hass(_entry(), monkeypatch)
    # Erfassungs-Reihenfolge: neuer Wert zuerst, danach der nachgetragene alte.
    items = [
        {"ts": "2026-11-03T09:00:00+01:00", "value": 40.0},
        {"ts": "2026-10-30T09:00:00+01:00", "value": 25.0},
        {"ts": "2026-10-20T09:00:00+01:00", "value": 20.0},
    ]
    store.active_lab_readings.return_value = items

    history = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]["alt"]["history"]

    assert [item["value"] for item in history] == [20.0, 25.0, 40.0]


def test_req_hom_122_panel_data_labs_history_cap_keeps_newest(monkeypatch):
    """[NB-1] Die 14er-Grenze schneidet die ÄLTESTEN Werte ab (unsortierter Input)."""
    hass, store = _lab_panel_hass(_entry(), monkeypatch)
    items = [
        {"ts": f"2026-10-{day:02d}T09:00:00+01:00", "value": float(day)}
        for day in range(20, 0, -1)  # absteigend erfasst/nachgetragen
    ]
    store.active_lab_readings.return_value = items

    history = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]["alt"]["history"]

    assert len(history) == 14
    assert history[0]["value"] == 7.0
    assert history[-1]["value"] == 20.0


def test_req_hom_122_panel_data_labs_category_hidden_flag(monkeypatch):
    """`lab_hidden_categories` setzt nur das `hidden`-Flag, filtert nichts weg."""
    entry = _entry(options={"lab_hidden_categories": ["thyroid"]})
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    data = ws_api.build_panel_data(hass, "e1", NOW)

    thyroid = next(c for c in data["labs"]["categories"] if c["key"] == "thyroid")
    liver = next(c for c in data["labs"]["categories"] if c["key"] == "liver")
    assert thyroid["hidden"] is True
    assert liver["hidden"] is False


def test_req_hom_122_panel_data_labs_applies_reference_overrides(monkeypatch):
    """Referenz-Overrides wirken auf Katalog-Marker, nicht auf Custom-Marker."""
    entry = _entry(
        options={
            "lab_ref_overrides": {"alt": {"ref_max": 40}},
            "lab_custom_markers": [{"name": "Vitamin D", "unit": "ng/mL", "ref_min": 30}],
        }
    )
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    markers = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]

    assert markers["alt"]["ref_max"] == 40
    assert markers["vitamin_d"]["is_custom"] is True
    assert markers["vitamin_d"]["ref_min"] == 30


def test_req_hom_122_panel_data_labs_ignores_voided_raw_readings(monkeypatch):
    """Voided Rohdaten bleiben unsichtbar — Quelle ist die aktive Store-Sicht."""
    store_data = {
        "e1": {
            "lab_readings": [
                {
                    "marker_key": "alt",
                    "value": 99.0,
                    "ts": "2026-10-15T08:00:00",
                    "voided_at": "2026-10-15T09:00:00",
                }
            ]
        }
    }
    hass, _store_mock = _lab_panel_hass(_entry(), monkeypatch, store_data)

    marker = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]["alt"]

    assert marker["value"] is None
    assert marker["history"] == []


def test_req_hom_122_panel_data_labs_area_disabled_is_empty_block(monkeypatch):
    """Deaktivierte Lab-Fläche → leerer Block (additiver Vertrag bleibt stabil)."""
    entry = _entry(options={"areas": {"labs": False}})
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    labs = ws_api.build_panel_data(hass, "e1", NOW)["labs"]

    assert labs == {"categories": [], "markers": {}}


def test_req_hom_122_websocket_add_lab_value_converts_and_stores(monkeypatch):
    """Alt-Einheit wird in die kanonische Einheit umgerechnet, Befundwert bleibt."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 11,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "creatinine",
                "value": 1.1,
                "unit": "mg/dL",
                "report_ref": "  Labor 10/2026  ",
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [(11, None)]
    store.add_lab_reading.assert_awaited_once()
    call = store.add_lab_reading.await_args
    assert call.args == ("e1", NOW.isoformat(), "creatinine", 97.24, "µmol/L", 1.1, "mg/dL")
    assert call.kwargs["report_ref"] == "Labor 10/2026"
    assert call.kwargs["created_ts_iso"] == NOW.isoformat()


def test_req_hom_122_websocket_add_lab_value_resolves_marker_alias(monkeypatch):
    """Alias (`gpt`) wird auf den Katalog-Key (`alt`) abgebildet."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 12,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "gpt",
                "value": 32.0,
            },
        )
    )

    assert connection.errors == []
    assert store.add_lab_reading.await_args.args[2] == "alt"
    assert store.add_lab_reading.await_args.args[3:5] == (32.0, "U/L")


def test_req_hom_122_websocket_add_lab_value_unknown_marker_sends_error(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 13,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "not_a_marker",
                "value": 1,
            },
        )
    )

    assert connection.errors == [(13, "invalid_format", "unknown_marker (marker=not_a_marker)")]
    assert connection.results == []
    store.add_lab_reading.assert_not_awaited()


def test_req_hom_122_websocket_add_lab_value_requires_explicit_unit(monkeypatch):
    """Marker mit `require_explicit_unit` ohne `unit` → `unit_required`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 14,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "urine_protein_creatinine_ratio",
                "value": 10,
            },
        )
    )

    assert connection.errors == [
        (14, "invalid_format", "unit_required (marker=urine_protein_creatinine_ratio)")
    ]
    store.add_lab_reading.assert_not_awaited()


def test_req_hom_133_websocket_add_lab_value_blank_unit_required(monkeypatch):
    """[REQ-HOM-133] Leerstring/Whitespace → `unit_required` (nicht `unsupported_unit`)."""
    _now(monkeypatch)
    for blank in ("", "   "):
        store = _write_store()
        hass = _write_hass(store, [_entry("e1")])
        connection = FakeConnection()

        asyncio.run(
            ws_api.websocket_add_lab_value(
                hass,
                connection,
                {
                    "id": 16,
                    "type": ws_api.COMMAND_ADD_LAB_VALUE,
                    "entry_id": "e1",
                    "marker": "hba1c",
                    "value": 42,
                    "unit": blank,
                },
            )
        )

        assert connection.errors == [(16, "invalid_format", "unit_required (marker=hba1c)")]
        store.add_lab_reading.assert_not_awaited()


def test_req_hom_133_websocket_add_lab_value_hba1c_percent_unsupported(monkeypatch):
    """[REQ-HOM-133/D3] HbA1c in `%` bleibt `unsupported_unit`."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 17,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "hba1c",
                "value": 6.5,
                "unit": "%",
            },
        )
    )

    assert connection.errors == [(17, "invalid_format", "unsupported_unit (marker=hba1c, unit=%)")]
    store.add_lab_reading.assert_not_awaited()


def test_req_hom_122_websocket_add_lab_value_rejects_unsupported_unit(monkeypatch):
    """Unbekannte Einheit wird NIE stillschweigend als kanonisch interpretiert."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 15,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "alt",
                "value": 32,
                "unit": "furlong",
            },
        )
    )

    assert connection.errors == [
        (15, "invalid_format", "unsupported_unit (marker=alt, unit=furlong)")
    ]
    store.add_lab_reading.assert_not_awaited()


def test_req_hom_122_websocket_add_lab_value_unloaded_person_sends_not_found(monkeypatch):
    """Unbekannte/nicht geladene Person → bestehender `_send_entry_error`-Pfad."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 16,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "alt",
                "value": 32,
            },
        )
    )

    assert len(connection.errors) == 1
    assert connection.errors[0][1] == "not_found"
    assert connection.results == []
    store.add_lab_reading.assert_not_awaited()


# --- get_lab_value (Multi-Unit-Lese-Pfad, Schritt 4) ------------------------


def _lab_reading(
    value: float = 97.24,
    unit: str = "µmol/L",
    reported_value: float = 1.1,
    reported_unit: str = "mg/dL",
    ts: str = "2026-10-15T12:00:00",
) -> dict:
    return {
        "value": value,
        "unit": unit,
        "reported_value": reported_value,
        "reported_unit": reported_unit,
        "ts": ts,
    }


def test_req_hom_134_websocket_get_lab_value_converts_to_requested_unit():
    """Kanonischer Store-Wert wird on-read in die angeforderte Zieleinheit umgerechnet."""
    store = _write_store()
    store.last_active_lab_reading.return_value = _lab_reading()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 20,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "creatinine",
                "target_unit": "mg/dL",
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [
        (
            20,
            {
                "marker": "creatinine",
                "value": 1.1,
                "unit": "mg/dL",
                "decimals": 3,
                "canonical_value": 97.24,
                "canonical_unit": "µmol/L",
                "reported_value": 1.1,
                "reported_unit": "mg/dL",
                "ts": "2026-10-15T12:00:00",
            },
        )
    ]
    store.last_active_lab_reading.assert_called_once_with("e1", "creatinine")


def test_req_hom_134_websocket_get_lab_value_unknown_marker_sends_error():
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 21,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "not_a_marker",
                "target_unit": "mg/dL",
            },
        )
    )

    assert connection.errors == [(21, "invalid_format", "unknown_marker (marker=not_a_marker)")]
    assert connection.results == []


def test_req_hom_134_websocket_get_lab_value_unsupported_target_unit_sends_error():
    """Zieleinheit, die weder kanonisch noch in `alt_units` ist, wird abgewiesen."""
    store = _write_store()
    store.last_active_lab_reading.return_value = _lab_reading()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 22,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "creatinine",
                "target_unit": "furlong",
            },
        )
    )

    assert connection.errors == [
        (22, "invalid_format", "unsupported_unit (marker=creatinine, unit=furlong)")
    ]
    assert connection.results == []


def test_req_hom_134_websocket_get_lab_value_falls_back_to_default_unit():
    """Fehlendes `target_unit` greift auf `entry.options['lab_default_units']` zurück."""
    store = _write_store()
    store.last_active_lab_reading.return_value = _lab_reading()
    entry = _entry("e1", options={const.OPTION_LAB_DEFAULT_UNITS: {"creatinine": "mg/dL"}})
    hass = _write_hass(store, [entry])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 23,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "creatinine",
            },
        )
    )

    assert connection.errors == []
    result = connection.results[0][1]
    assert result["unit"] == "mg/dL"
    assert result["value"] == 1.1


def test_req_hom_134_websocket_get_lab_value_falls_back_to_canonical_without_default():
    """Ohne `target_unit`, ohne Options-Default UND ohne Werks-Default (anders
    als `creatinine`, das einen Werks-Default `mg/dL` hat) bleibt die
    kanonische Einheit — `alkaline_phosphatase` ist nicht in
    `LAB_DEFAULT_UNITS`, besitzt aber `alt_units`."""
    store = _write_store()
    store.last_active_lab_reading.return_value = _lab_reading(
        value=60.0, unit="U/L", reported_value=60.0, reported_unit="U/L"
    )
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 24,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "alkaline_phosphatase",
            },
        )
    )

    assert connection.errors == []
    result = connection.results[0][1]
    assert result["unit"] == "U/L"
    assert result["value"] == 60.0


def test_req_hom_134_websocket_get_lab_value_no_reading_sends_error():
    """Kein aktiver Messwert für den Marker → `no_active_value`, kein Crash."""
    store = _write_store()
    store.last_active_lab_reading.return_value = None
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 25,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "creatinine",
            },
        )
    )

    assert connection.errors == [(25, "invalid_format", "no_active_value (marker=creatinine)")]
    assert connection.results == []


def test_req_hom_134_websocket_get_lab_value_unloaded_person_sends_not_found():
    store = _write_store()
    hass = _write_hass(store, [])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_get_lab_value(
            hass,
            connection,
            {
                "id": 26,
                "type": ws_api.COMMAND_GET_LAB_VALUE,
                "entry_id": "e1",
                "marker": "creatinine",
            },
        )
    )

    assert len(connection.errors) == 1
    assert connection.errors[0][1] == "not_found"
    assert connection.results == []


def test_req_hom_122_websocket_remove_last_lab_value_calls_store(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_remove_last_lab_value(
            hass,
            connection,
            {
                "id": 21,
                "type": ws_api.COMMAND_REMOVE_LAST_LAB_VALUE,
                "entry_id": "e1",
                "marker": "gpt",
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [(21, None)]
    store.remove_last_lab_reading.assert_awaited_once()
    assert store.remove_last_lab_reading.await_args.args == ("e1", "alt")
    assert coordinator.updated == [NOW.isoformat()]


def test_req_hom_122_websocket_remove_last_lab_value_unknown_marker_sends_error(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_remove_last_lab_value(
            hass,
            connection,
            {
                "id": 22,
                "type": ws_api.COMMAND_REMOVE_LAST_LAB_VALUE,
                "entry_id": "e1",
                "marker": "not_a_marker",
            },
        )
    )

    assert connection.errors == [(22, "invalid_format", "unknown_marker (marker=not_a_marker)")]
    store.remove_last_lab_reading.assert_not_awaited()


def test_req_hom_122_websocket_remove_last_lab_value_without_active_value(monkeypatch):
    """Kein aktiver Wert → `no_active_value` statt stillem Erfolg."""
    _now(monkeypatch)
    store = _write_store()
    store.remove_last_lab_reading.return_value = False
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_remove_last_lab_value(
            hass,
            connection,
            {
                "id": 23,
                "type": ws_api.COMMAND_REMOVE_LAST_LAB_VALUE,
                "entry_id": "e1",
                "marker": "alt",
            },
        )
    )

    assert connection.errors == [(23, "invalid_format", "no_active_value (marker=alt)")]
    assert connection.results == []


def test_req_hom_122_lab_commands_are_registered(monkeypatch):
    """Beide Kommandos werden neben `save_measurement` registriert."""
    registered: list[tuple] = []
    hass = FakeHass()
    monkeypatch.setattr(
        ws_api.websocket_api,
        "async_register_command",
        lambda *args: registered.append(args),
    )

    asyncio.run(ws_api.async_register_ws_api(hass))

    commands = {args[1] for args in registered}
    assert ws_api.COMMAND_ADD_LAB_VALUE in commands
    assert ws_api.COMMAND_REMOVE_LAST_LAB_VALUE in commands
    assert ws_api.COMMAND_SAVE_MEASUREMENT in commands

    schemas = {args[1]: args[3] for args in registered}
    add_schema = schemas[ws_api.COMMAND_ADD_LAB_VALUE]
    parsed = add_schema(
        {
            "id": 1,
            "type": ws_api.COMMAND_ADD_LAB_VALUE,
            "entry_id": "e1",
            "marker": "alt",
            "value": "32.5",
        }
    )
    assert parsed["value"] == 32.5
    with pytest.raises(vol.Invalid):
        add_schema({"id": 2, "type": ws_api.COMMAND_ADD_LAB_VALUE, "entry_id": "e1", "value": 32})
    with pytest.raises(vol.Invalid):
        schemas[ws_api.COMMAND_REMOVE_LAST_LAB_VALUE](
            {"id": 3, "type": ws_api.COMMAND_REMOVE_LAST_LAB_VALUE, "entry_id": "e1"}
        )


# --- REQ-HOM-123/128: WS-Batch ----------------------------------------------


def _now_cest(monkeypatch) -> None:
    """`_now` mit fester Berliner Sommerzeit (UTC+2).

    `parse_entry_ts` rechnet Offset-Zeitstempel in die Zone von `now` um. Mit
    einem naiven `NOW` wäre die Zone der *aktuelle* lokale Fixed-Offset und die
    `ts`-Erwartung würde mit der Jahreszeit wechseln; diese beiden Tests pinnen
    deshalb eine bewusst feste, zoneinfo-freie Referenz.
    """
    monkeypatch.setattr(
        ws_api.dt_util,
        "now",
        lambda: datetime(2026, 10, 15, 12, 0, tzinfo=timezone(timedelta(hours=2))),
    )


def test_req_hom_123_websocket_add_lab_report_returns_success_envelope(monkeypatch):
    _now_cest(monkeypatch)
    store = _write_store()
    store.add_lab_readings = AsyncMock(return_value=["r1", "r2"])
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_report(
            hass,
            connection,
            {
                "id": 21,
                "type": ws_api.COMMAND_ADD_LAB_REPORT,
                "entry_id": "e1",
                # Die gepinnte Referenz (2026-10-15) liegt nach `ts`.
                "ts": "2026-10-14T09:15:00+02:00",
                "report_ref": "  Labor 10/2026  ",
                "values": [
                    {"marker": "alt", "value": 32},
                    {"marker": "creatinine", "value": 1.1, "unit": "mg/dL"},
                    {},
                ],
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [
        (21, {"ok": True, "written": 2, "ts": "2026-10-14T09:15:00+02:00"})
    ]
    args, kwargs = store.add_lab_readings.call_args
    assert args[0] == "e1"
    assert args[1] == "2026-10-14T09:15:00+02:00"
    assert [row["marker_key"] for row in args[2]] == ["alt", "creatinine"]
    assert kwargs["report_ref"] == "Labor 10/2026"


def test_req_hom_123_websocket_add_lab_report_sends_structured_error(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_report(
            hass,
            connection,
            {
                "id": 22,
                "type": ws_api.COMMAND_ADD_LAB_REPORT,
                "entry_id": "e1",
                "values": [{"marker": "alt", "value": 32}, {"marker": "gptx", "value": 1}],
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [
        (
            22,
            {
                "ok": False,
                "error": {
                    "code": "unknown_marker",
                    "params": {"row": 2, "marker": "gptx"},
                    "message": "unknown_marker (row=2, marker=gptx)",
                },
            },
        )
    ]
    store.add_lab_readings.assert_not_awaited()


def test_req_hom_123_websocket_add_lab_report_invalid_ts_envelope(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_report(
            hass,
            connection,
            {
                "id": 23,
                "type": ws_api.COMMAND_ADD_LAB_REPORT,
                "entry_id": "e1",
                "ts": "kaputt",
                "values": [{"marker": "alt", "value": 32}],
            },
        )
    )

    assert connection.errors == []
    result = connection.results[0][1]
    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_ts"
    assert result["error"]["params"] == {"value": "kaputt"}
    assert result["error"]["message"] == "invalid_ts (value=kaputt)"
    store.add_lab_readings.assert_not_awaited()


def test_req_hom_123_websocket_add_lab_report_unknown_entry_stays_send_error(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_report(
            hass,
            connection,
            {
                "id": 24,
                "type": ws_api.COMMAND_ADD_LAB_REPORT,
                "entry_id": "unknown",
                "ts": "kaputt",
                "values": [{"marker": "alt", "value": 32}],
            },
        )
    )

    assert connection.results == []
    assert connection.errors[0][1] == ws_api.ERR_NOT_FOUND


def test_req_hom_128_websocket_remove_lab_report_success(monkeypatch):
    _now_cest(monkeypatch)
    store = _write_store()
    store.void_lab_report = AsyncMock(return_value=["r1", "r2"])
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_remove_lab_report(
            hass,
            connection,
            {
                "id": 25,
                "type": ws_api.COMMAND_REMOVE_LAB_REPORT,
                "entry_id": "e1",
                "ts": "2026-10-14T09:15:00+02:00",
                "report_ref": "Labor A",
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [(25, {"ok": True, "voided": 2})]
    args, kwargs = store.void_lab_report.call_args
    assert args == ("e1", "2026-10-14T09:15:00+02:00")
    assert kwargs["report_ref"] == "Labor A"


def test_req_hom_128_websocket_remove_lab_report_no_match_envelope(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    store.void_lab_report = AsyncMock(return_value=[])
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_remove_lab_report(
            hass,
            connection,
            {
                "id": 26,
                "type": ws_api.COMMAND_REMOVE_LAB_REPORT,
                "entry_id": "e1",
                "ts": "2026-10-14T09:15:00+02:00",
            },
        )
    )

    assert connection.results[0][1]["ok"] is False
    assert connection.results[0][1]["error"]["code"] == "no_active_report"


def test_req_hom_123_lab_report_commands_are_registered(monkeypatch):
    registered: list[tuple] = []
    hass = FakeHass()
    monkeypatch.setattr(
        ws_api.websocket_api,
        "async_register_command",
        lambda *args: registered.append(args),
    )

    asyncio.run(ws_api.async_register_ws_api(hass))

    schemas = {args[1]: args[3] for args in registered}
    add_schema = schemas[ws_api.COMMAND_ADD_LAB_REPORT]
    parsed = add_schema(
        {
            "id": 1,
            "type": ws_api.COMMAND_ADD_LAB_REPORT,
            "entry_id": "e1",
            "values": [{"marker": "alt", "value": "32.5"}, {}],
        }
    )
    assert parsed["values"][0]["value"] == "32.5"
    assert parsed["values"][1] == {}
    with pytest.raises(vol.Invalid):
        add_schema(
            {
                "id": 2,
                "type": ws_api.COMMAND_ADD_LAB_REPORT,
                "entry_id": "e1",
                "values": [{"marker": "alt", "value": 1, "bogus": 2}],
            }
        )
    with pytest.raises(vol.Invalid):
        add_schema({"id": 3, "type": ws_api.COMMAND_ADD_LAB_REPORT, "values": []})

    remove_schema = schemas[ws_api.COMMAND_REMOVE_LAB_REPORT]
    with pytest.raises(vol.Invalid):
        remove_schema({"id": 4, "type": ws_api.COMMAND_REMOVE_LAB_REPORT, "entry_id": "e1"})


def test_req_hom_123_websocket_add_lab_value_rejects_nan(monkeypatch):
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 27,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "alt",
                "value": float("nan"),
            },
        )
    )

    assert connection.results == []
    assert connection.errors == [(27, ws_api.ERR_INVALID_FORMAT, "invalid_value (marker=alt)")]
    store.add_lab_reading.assert_not_awaited()


# --- REQ-HOM-123/125: panel_data-Zusatzfelder -------------------------------


def test_req_hom_123_panel_data_labs_marker_exposes_alt_units(monkeypatch):
    entry = _entry(
        options={
            "lab_custom_markers": [
                {
                    "key": "vitamin_d",
                    "name": "Vitamin D",
                    "category": "other",
                    "unit": "ng/mL",
                    "alt_unit": {"unit": "nmol/L", "factor_to_canonical": 0.4},
                }
            ]
        }
    )
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    markers = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]

    assert markers["creatinine"]["alt_units"] == {"mg/dL": 88.4}
    assert markers["alt"]["alt_units"] == {}
    assert markers["vitamin_d"]["alt_units"] == {"nmol/L": 0.4}
    # REQ-HOM-133 (#73): Das Flag wird jetzt ausgeliefert, damit Karte/Panel
    # VOR dem Serverfehler warnen können (`unit_required`).
    assert markers["urine_protein_creatinine_ratio"]["require_explicit_unit"] is True
    assert markers["alt"]["require_explicit_unit"] is False


def test_req_hom_133_panel_data_exposes_require_explicit_unit_and_metabolism(monkeypatch):
    """[REQ-HOM-133] Flag für die UI-Vorwarnung + neue Kategorie/Marker."""
    hass, _store_mock = _lab_panel_hass(_entry(), monkeypatch)

    labs = ws_api.build_panel_data(hass, "e1", NOW)["labs"]

    assert [category["key"] for category in labs["categories"]][-2:] == [
        "metabolism",
        "other",
    ]
    assert labs["markers"]["hba1c"]["category"] == "metabolism"
    assert labs["markers"]["hba1c"]["require_explicit_unit"] is True
    assert labs["markers"]["mchc"]["require_explicit_unit"] is True
    assert labs["markers"]["mch"]["require_explicit_unit"] is False
    # Optional-Marker bleiben ohne Pflicht (Regression zum Bestand).
    assert labs["markers"]["alt"]["require_explicit_unit"] is False


def test_req_hom_123_panel_data_last_report_uses_latest_common_instant(monkeypatch):
    hass, store = _lab_panel_hass(_entry(), monkeypatch)
    store.active_lab_readings.return_value = [
        {"ts": "2026-10-01T09:00:00+01:00", "marker_key": "alt", "value": 32.0},
        {"ts": "2026-10-31T09:00:00+01:00", "marker_key": "alt", "value": 33.0},
        {
            "ts": "2026-10-31T08:00:00+00:00",
            "marker_key": "crp",
            "value": 4.8,
            "report_ref": "Labor A",
        },
        {"ts": "2026-10-01T09:00:00+01:00", "marker_key": "tsh", "value": 1.9},
    ]

    last = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["last_report"]

    assert last["ts"] == "2026-10-31T09:00:00+01:00"
    assert last["marker_keys"] == ["alt", "crp"]
    assert last["report_ref"] == "Labor A"


def test_req_hom_123_panel_data_last_report_empty_without_readings(monkeypatch):
    hass, _store_mock = _lab_panel_hass(_entry(), monkeypatch)

    assert ws_api.build_panel_data(hass, "e1", NOW)["labs"]["last_report"] == {
        "ts": None,
        "marker_keys": [],
        "report_ref": None,
    }


def test_req_hom_125_panel_data_carries_disclaimer_flag(monkeypatch):
    hass, _store_mock = _lab_panel_hass(_entry(), monkeypatch)
    assert ws_api.build_panel_data(hass, "e1", NOW)["lab_hide_panel_disclaimer"] is False

    ward = _entry("e1", options={"lab_hide_panel_disclaimer": True})
    hass2, _store2 = _lab_panel_hass(ward, monkeypatch)
    assert ws_api.build_panel_data(hass2, "e1", NOW)["lab_hide_panel_disclaimer"] is True


def test_req_hom_125_settings_accepts_and_returns_disclaimer_flag(monkeypatch):
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS, entry_id="e1", lab_hide_panel_disclaimer=True
            ),
        )
    )

    assert connection.errors == []
    assert hass.config_entries.updates[0]["options"]["lab_hide_panel_disclaimer"] is True
    assert connection.results[0][1]["lab_hide_panel_disclaimer"] is True


def test_req_hom_125_settings_rejects_non_boolean_disclaimer(monkeypatch):
    entry = _entry("e1", options={"daily_goal_ml": 2000})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS, entry_id="e1", lab_hide_panel_disclaimer="true"
            ),
        )
    )

    assert connection.errors, "ein String darf kein stiller Boolean sein"
    assert hass.config_entries.updates == []


def test_req_hom_129_settings_merge_keeps_lab_retention(monkeypatch):
    entry = _entry("e1", options={"daily_goal_ml": 2000, "lab_retention_months": 24})
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS, entry_id="e1", lab_hide_panel_disclaimer=True
            ),
        )
    )

    stored = hass.config_entries.updates[0]["options"]
    assert stored["lab_retention_months"] == 24


def test_req_hom_130_set_settings_keeps_key_for_previous_name():
    """[REQ-HOM-130] A keyless re-save inherits the stored marker key (A-2)."""
    previous = [{"key": "vitamin_d", "name": "Vitamin D", "unit": "ng/mL", "category": "other"}]
    updates, error = ws_api.parse_settings_message(
        {"lab_custom_markers": [{"name": "Vitamin D", "unit": "ng/mL", "category": "other"}]},
        previous_markers=previous,
    )
    assert error is None
    assert updates["lab_custom_markers"][0]["key"] == "vitamin_d"


def test_req_hom_130_set_settings_call_site_feeds_previous_markers():
    """[REQ-HOM-130] `websocket_set_settings` passes the stored markers (A-2).

    The call site — not only the pure parser — has to supply the previous
    markers, otherwise a keyless admin re-save would re-derive the key.
    """
    entry = _entry(
        "e1",
        options={
            "lab_custom_markers": [
                {"key": "vit_d3", "name": "Vitamin D", "category": "other", "unit": "ng/mL"}
            ]
        },
    )
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                lab_custom_markers=[{"name": "Vitamin D", "category": "other", "unit": "ng/mL"}],
            ),
        )
    )

    stored = hass.config_entries.updates[0]["options"]["lab_custom_markers"]
    assert [marker["key"] for marker in stored] == ["vit_d3"]


# --- #72: WS `health_o_mat/import_csv` --------------------------------------


def _importer_module():
    """Das bereits von `ws_api` geladene Import-Modul (kein zweiter Ladevorgang)."""
    return importlib.import_module(f"{_PKG}.importer")


def _import_msg(**extra):
    return {"id": 1, "type": ws_api.COMMAND_IMPORT_CSV, "entry_id": "e1", **extra}


def _import_hass():
    return _write_hass(_write_store(), [_entry("e1")])


def _import_result():
    return {"imported": 2, "skipped": 0, "rejected": 0, "errors": []}


def test_import_csv_ws_command_is_admin_only(monkeypatch):
    """[#72] Das Kommando steht in `ADMIN_ONLY_COMMANDS` (require_admin-Wrapper)."""
    assert ws_api.COMMAND_IMPORT_CSV in ws_api.ADMIN_ONLY_COMMANDS

    hass = FakeHass()
    registered: list[str] = []
    monkeypatch.setattr(
        ws_api.websocket_api,
        "async_register_command",
        lambda hass_, command, handler, schema: registered.append(command),
    )

    asyncio.run(ws_api.async_register_ws_api(hass))

    assert ws_api.COMMAND_IMPORT_CSV in registered


def test_import_csv_ws_rejects_non_admin(monkeypatch):
    """[#72] Nicht-Admin → `unauthorized`, kein Import."""
    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = FakeConnection(is_admin=False)

    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(filename="drinks.csv"))
    )

    assert connection.results == []
    assert connection.errors[0][1] == "unauthorized"
    called.assert_not_awaited()


def test_import_csv_ws_requires_exactly_one_source(monkeypatch):
    """[#72] Beides oder keines → `invalid_format` (Handler-Ebene)."""
    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()
    hass = _import_hass()

    asyncio.run(
        ws_api.websocket_import_csv(
            hass, connection, _import_msg(filename="drinks.csv", content="a;b")
        )
    )
    asyncio.run(ws_api.websocket_import_csv(hass, connection, _import_msg()))

    assert [error[1] for error in connection.errors] == ["invalid_format", "invalid_format"]
    called.assert_not_awaited()


def test_import_csv_ws_schema_requires_exactly_one_source():
    """[#72] Das Schema erzwingt bereits genau eine Quelle (vol.Exclusive)."""
    hass = FakeHass()
    schemas: dict = {}
    original = ws_api.websocket_api.async_register_command

    def _spy(hass_, command, handler, schema):
        schemas[command] = schema

    ws_api.websocket_api.async_register_command = _spy
    try:
        asyncio.run(ws_api.async_register_ws_api(hass))
    finally:
        ws_api.websocket_api.async_register_command = original

    schema = schemas[ws_api.COMMAND_IMPORT_CSV]
    with pytest.raises(vol.Invalid):
        schema({"id": 1, "type": ws_api.COMMAND_IMPORT_CSV, "entry_id": "e1"})
    with pytest.raises(vol.Invalid):
        schema(
            {
                "id": 1,
                "type": ws_api.COMMAND_IMPORT_CSV,
                "entry_id": "e1",
                "filename": "a.csv",
                "content": "x",
            }
        )
    assert (
        schema({"id": 1, "type": ws_api.COMMAND_IMPORT_CSV, "entry_id": "e1", "content": "x"})[
            "dataset"
        ]
        == "all"
    )


def test_import_csv_ws_rejects_content_above_two_mib_without_import(monkeypatch):
    """[#72] > 2 MiB → `content_too_large`, Längenprüfung vor dem Parsen."""
    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()
    content = "x" * (ws_api.MAX_IMPORT_CONTENT_BYTES + 1)

    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(content=content))
    )

    assert connection.results == []
    assert connection.errors[0][1] == "content_too_large"
    called.assert_not_awaited()


def test_import_csv_ws_accepts_content_at_cap(monkeypatch):
    """[#72] Exakt 2 MiB sind erlaubt (kein Off-by-one)."""
    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()
    content = "x" * ws_api.MAX_IMPORT_CONTENT_BYTES

    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(content=content))
    )

    assert connection.errors == []
    assert connection.results[0][1] == _import_result()
    kwargs = called.await_args.kwargs
    assert kwargs["content"] == content


def test_import_csv_ws_content_returns_import_contract(monkeypatch):
    """[#72] Rückgabe ist der `import_csv`-Response-Kontrakt (#71)."""
    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_import_csv(
            _import_hass(), connection, _import_msg(content="a;b", dataset="drinks")
        )
    )

    assert connection.results == [(1, _import_result())]
    args = called.await_args.args
    assert args[2] == "e1"  # entry_id als Positionsargument
    kwargs = called.await_args.kwargs
    assert kwargs["dataset"] == "drinks"
    assert kwargs["filename"] is None
    assert kwargs["content"] == "a;b"
    assert kwargs["actor"] == "user-1"


def test_import_csv_ws_filename_uses_empty_content(monkeypatch):
    """[#72] `filename` wird ohne `content` an den Importer gereicht."""
    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(filename="drinks.csv"))
    )

    assert connection.errors == []
    kwargs = called.await_args.kwargs
    assert kwargs["filename"] == "drinks.csv"
    assert kwargs["content"] is None
    assert kwargs["actor"] == "user-1"


def test_import_csv_ws_reports_import_errors_structured(monkeypatch):
    """[#72] Fachfehler (z. B. Whitelist) → `import_failed`, kein Crash."""
    called = AsyncMock(side_effect=ServiceValidationError("Pfad verlässt das Import-Verzeichnis"))
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(filename="../x.csv"))
    )

    assert connection.results == []
    assert connection.errors[0][1] == "import_failed"
    assert "Import-Verzeichnis" in connection.errors[0][2]


def test_e2e_admin_gate_catalog_matches_admin_only_commands():
    """Die E2E-Parametrisierung liest ADMIN_ONLY_COMMANDS per AST aus ws_api.py.

    Der E2E-Runner importiert die Integration nicht (kein HA-Paket im Image),
    sondern parst die Quellen (`tests_e2e/ws_api_catalog.py`). Dieser Test hält
    den Parser an das echte Modul gebunden — sonst könnte die Gate-Suite still
    eine leere oder veraltete Kommandoliste prüfen.
    """
    catalog_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "tests_e2e", "ws_api_catalog.py")
    )
    spec = importlib.util.spec_from_file_location("_hom_ws_api_catalog", catalog_path)
    catalog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(catalog)

    parsed = catalog.admin_only_commands()

    assert set(parsed.values()) == set(ws_api.ADMIN_ONLY_COMMANDS)
    assert len(parsed) == len(ws_api.ADMIN_ONLY_COMMANDS)
    for constant_name, command in parsed.items():
        assert getattr(ws_api, constant_name) == command


# --- REQ-HOM-127: WS-Fehlercodes + HA-Übersetzungsfelder --------------------
#
# Jede fachliche WS-Stelle sendet `code == translation_key` plus stringifizierte
# `translation_placeholders`; der Transportcode (`invalid_format`, `not_found`,
# …) bleibt unverändert. Der Batch-Envelope behält `{code, params, message}`.


def _assert_ws_error(connection, msg_id, translation_key, placeholders=None, ha_code=None):
    """Der letzte `send_error`-Aufruf trägt genau diese `translation_*`-Felder."""
    assert connection.error_kwargs[-1][0] == msg_id
    kwargs = connection.error_kwargs[-1][1]
    assert kwargs["translation_domain"] == "health_o_mat"
    assert kwargs["translation_key"] == translation_key
    if placeholders is not None:
        assert kwargs["translation_placeholders"] == placeholders
    if ha_code is not None:
        assert connection.errors[-1][1] == ha_code


def test_req_hom_127_book_drink_amount_error_carries_code(monkeypatch):
    """`book_drink` — ml: `amount_out_of_range` mit beiden Grenzen."""
    _now(monkeypatch)
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {
                "id": 30,
                "type": ws_api.COMMAND_BOOK_DRINK,
                "entry_id": "e1",
                "ml": 0,
            },
        )
    )

    assert connection.errors == [(30, "invalid_format", "amount_out_of_range (min=1, max=10000)")]
    assert connection.error_kwargs == [
        (
            30,
            {
                "translation_domain": "health_o_mat",
                "translation_key": "amount_out_of_range",
                "translation_placeholders": {"min": "1", "max": "10000"},
            },
        )
    ]
    store.add_drink.assert_not_awaited()


def test_req_hom_127_undo_errors_carry_code(monkeypatch):
    """`undo_last` — unbekannter kind bzw. nichts zu entfernen."""
    _now(monkeypatch)

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 31, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1", "kind": "tea"},
        )
    )
    _assert_ws_error(
        connection,
        31,
        "invalid_undo_kind",
        {
            "kind": "tea",
            "allowed": "blood_pressure, drink, drinks, symptom, symptoms, wellbeing",
        },
        ha_code="invalid_format",
    )

    store = _write_store()
    store.remove_last_drink = AsyncMock(return_value=False)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_undo_last(
            hass,
            connection,
            {"id": 32, "type": ws_api.COMMAND_UNDO_LAST, "entry_id": "e1", "kind": "drinks"},
        )
    )
    _assert_ws_error(
        connection, 32, "nothing_to_remove", {"kind": "drinks"}, ha_code=ws_api.ERR_NOT_FOUND
    )


@pytest.mark.parametrize(
    ("extra", "translation_key", "placeholders"),
    [
        (
            {"kind": "tea"},
            "invalid_history_kind",
            {"kind": "tea", "allowed": ", ".join(ws_api.logic.HISTORY_KINDS)},
        ),
        ({"limit": 0}, "limit_out_of_range", {"min": "1", "max": "1000"}),
        ({"offset": -1}, "offset_invalid", {}),
        ({"since": 42}, "invalid_since", {"expected": "ISO 8601 timestamp"}),
        ({"since": "kaputt"}, "invalid_since", {"expected": "ISO 8601 timestamp"}),
    ],
)
def test_req_hom_127_history_errors_code_matrix(extra, translation_key, placeholders):
    """`list_history` — kind/limit/offset/since liefern Code + Parameter."""
    connection = _run_list_history(_history_store({}), **extra)

    assert connection.results == []
    _assert_ws_error(connection, 10, translation_key, placeholders)


def test_req_hom_127_void_and_restore_errors_carry_code(monkeypatch):
    """`void_entry`/`restore_entry` — kind und kein Treffer."""
    _now(monkeypatch)

    store = _history_store({})
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            connection,
            {"id": 33, "type": ws_api.COMMAND_VOID_ENTRY, "entry_id": "e1", "kind": "tea"},
        )
    )
    _assert_ws_error(
        connection,
        33,
        "invalid_history_kind",
        {"kind": "tea", "allowed": ", ".join(ws_api.logic.HISTORY_KINDS)},
    )

    store = _history_store({})
    store.void_drink = AsyncMock(return_value=False)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_void_entry(
            hass,
            connection,
            {
                "id": 34,
                "type": ws_api.COMMAND_VOID_ENTRY,
                "entry_id": "e1",
                "kind": "drinks",
                "item_id": "d1",
            },
        )
    )
    _assert_ws_error(
        connection, 34, "entry_not_found", {"kind": "drinks"}, ha_code=ws_api.ERR_NOT_FOUND
    )


def test_req_hom_127_measurement_and_wellbeing_codes(monkeypatch):
    """`save_measurement`/`set_wellbeing` — Bereichs- und Zielcodes."""
    _now(monkeypatch)
    score_max = str(len(ws_api.WELLBEING_STATES))

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 35,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 300,
                "dia": 80,
            },
        )
    )
    _assert_ws_error(
        connection, 35, "bp_out_of_range", {"min": "40", "max": "260"}, ha_code="invalid_format"
    )

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_save_measurement(
            hass,
            connection,
            {
                "id": 36,
                "type": ws_api.COMMAND_SAVE_MEASUREMENT,
                "entry_id": "e1",
                "sys": 120,
                "dia": 80,
                "ts": "kaputt",
            },
        )
    )
    _assert_ws_error(connection, 36, "invalid_ts", {"value": "kaputt"})

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 37, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1"},
        )
    )
    _assert_ws_error(connection, 37, "wellbeing_target_missing", {"max": score_max})

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 38, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "score": 99},
        )
    )
    _assert_ws_error(connection, 38, "wellbeing_score_invalid", {"min": "1", "max": score_max})

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {"id": 39, "type": ws_api.COMMAND_SET_WELLBEING, "entry_id": "e1", "key": "bogus"},
        )
    )
    allowed = ", ".join(state["key"] for state in ws_api.WELLBEING_STATES)
    _assert_ws_error(connection, 39, "wellbeing_key_unknown", {"allowed": allowed})

    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_set_wellbeing(
            hass,
            connection,
            {
                "id": 40,
                "type": ws_api.COMMAND_SET_WELLBEING,
                "entry_id": "e1",
                "key": "good",
                "ts": "kaputt",
            },
        )
    )
    _assert_ws_error(connection, 40, "invalid_ts", {"value": "kaputt"})


@pytest.mark.parametrize(
    ("payload", "translation_key", "placeholders"),
    [
        (
            {"marker": "not_a_marker", "value": 1},
            "unknown_marker",
            {"marker": "not_a_marker"},
        ),
        (
            {"marker": "urine_protein_creatinine_ratio", "value": 10},
            "unit_required",
            {"marker": "urine_protein_creatinine_ratio"},
        ),
        (
            {"marker": "alt", "value": float("nan")},
            "invalid_value",
            {"marker": "alt"},
        ),
        (
            {"marker": "alt", "value": 32, "unit": "furlong"},
            "unsupported_unit",
            {"marker": "alt", "unit": "furlong"},
        ),
        (
            {"marker": "alt", "value": 32, "ts": "kaputt"},
            "invalid_ts",
            {"value": "kaputt"},
        ),
    ],
)
def test_req_hom_127_lab_value_ws_codes(payload, translation_key, placeholders):
    """`add_lab_value` — Marker/Einheit/Wert/Zeitpunkt als Code + Parameter."""
    connection = FakeConnection()
    store = _write_store()
    hass = _write_hass(store, [_entry("e1")])

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 41,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                **payload,
            },
        )
    )

    assert connection.results == []
    _assert_ws_error(connection, 41, translation_key, placeholders)
    store.add_lab_reading.assert_not_awaited()


def test_req_hom_127_lab_value_dedupe_carry_code(monkeypatch):
    """`add_lab_value` — Store-Dedupe → `duplicate_marker` mit Marker-Param."""
    _now(monkeypatch)
    store = _write_store()
    store.add_lab_reading.side_effect = ValueError("duplicate_marker")
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_lab_value(
            hass,
            connection,
            {
                "id": 42,
                "type": ws_api.COMMAND_ADD_LAB_VALUE,
                "entry_id": "e1",
                "marker": "gpt",
                "value": 32,
            },
        )
    )

    _assert_ws_error(connection, 42, "duplicate_marker", {"marker": "gpt"})


def test_req_hom_127_remove_last_lab_value_carries_code(monkeypatch):
    """`remove_last_lab_value` — kein aktiver Wert → `no_active_value`."""
    _now(monkeypatch)
    store = _write_store()
    store.remove_last_lab_reading = AsyncMock(return_value=False)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_remove_last_lab_value(
            hass,
            connection,
            {
                "id": 43,
                "type": ws_api.COMMAND_REMOVE_LAST_LAB_VALUE,
                "entry_id": "e1",
                "marker": "gpt",
            },
        )
    )

    _assert_ws_error(connection, 43, "no_active_value", {"marker": "gpt"})


def test_req_hom_127_admin_codes(monkeypatch):
    """Admin-Rand: Settings, Export, Flow-Start, Löschen, Import."""
    entry = _entry("e1", person="caro")
    hass = _settings_hass(entry)
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", audit_limit=-1),
        )
    )
    _assert_ws_error(connection, 1, "invalid_setting", {"field": "audit_limit"})
    assert hass.config_entries.updates == []

    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_export_csv(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1", dataset="pdf"),
        )
    )
    _assert_ws_error(
        connection,
        1,
        "unknown_dataset",
        {"allowed": ", ".join(ws_api.EXPORT_DATASETS)},
    )
    hass.services.async_call.assert_not_called()

    hass = _settings_hass(_entry("e1"))
    hass.config_entries = SimpleNamespace()
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_start_person_flow(
            hass, connection, _settings_msg(ws_api.COMMAND_START_PERSON_FLOW)
        )
    )
    _assert_ws_error(connection, 1, "config_flow_unavailable", {})

    hass = _settings_hass(_entry("e1"))
    connection = _admin_connection()

    async def _boom(domain, context=None):
        raise RuntimeError("flow backend down")

    hass.config_entries.async_init = _boom
    asyncio.run(
        ws_api.websocket_start_person_flow(
            hass, connection, _settings_msg(ws_api.COMMAND_START_PERSON_FLOW)
        )
    )
    _assert_ws_error(connection, 1, "config_flow_failed", {})
    # Die Roh-Exception bleibt im Log, nie im Draht-Format (§14).
    assert "flow backend down" not in connection.errors[-1][2]

    hass = _settings_hass(_entry("e1", person="caro"))
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_delete_person(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_DELETE_PERSON, entry_id="e1", confirm="falsch"),
        )
    )
    _assert_ws_error(connection, 1, "confirm_mismatch", {})

    called = AsyncMock(return_value=_import_result())
    monkeypatch.setattr(_importer_module(), "async_import_csv", called)
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_import_csv(
            _import_hass(), connection, _import_msg(filename="drinks.csv", content="a;b")
        )
    )
    _assert_ws_error(connection, 1, "invalid_import_source", {})

    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(content="\udcff"))
    )
    _assert_ws_error(connection, 1, "content_not_utf8", {})

    connection = _admin_connection()
    content = "x" * (ws_api.MAX_IMPORT_CONTENT_BYTES + 1)
    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(content=content))
    )
    _assert_ws_error(
        connection,
        1,
        "content_too_large",
        {"max": str(ws_api.MAX_IMPORT_CONTENT_BYTES)},
        ha_code=ws_api.ERR_CONTENT_TOO_LARGE,
    )
    called.assert_not_awaited()


def test_req_hom_127_transport_errors_unchanged():
    """Die vier Transport-/Berechtigungsstellen bleiben ohne `translation_*`."""
    hass = _write_hass(_write_store(), [])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_book_drink(
            hass,
            connection,
            {"id": 50, "type": ws_api.COMMAND_BOOK_DRINK, "entry_id": "nope", "ml": 250},
        )
    )
    assert connection.errors[-1][1] == "not_found"
    assert connection.error_kwargs == []

    hass = _write_hass(_write_store(), [])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_panel_data(
            hass, connection, {"id": 51, "type": ws_api.COMMAND_PANEL_DATA, "entry_id": "nope"}
        )
    )
    assert connection.errors[-1][1] == "not_found"
    assert connection.error_kwargs == []

    connection = FakeConnection(user_id=None)
    asyncio.run(ws_api.websocket_set_ui_settings(hass, connection, {"id": 52, "prefs": {}}))
    assert connection.errors[-1][1] == "unauthorized"
    assert connection.error_kwargs == []

    hass = _settings_hass(_entry("e1"))
    connection = FakeConnection(is_admin=False)
    asyncio.run(
        ws_api.websocket_export_csv(
            hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1")
        )
    )
    assert connection.errors[-1][1] == "unauthorized"
    assert connection.error_kwargs == []


def test_req_hom_127_relay_sites_forward_translation_fields(monkeypatch):
    """Die vier Relais reichen die `translation_*`-Felder der Exception durch."""
    boom = ServiceValidationError(
        "detail",
        translation_domain="health_o_mat",
        translation_key="content_too_large",
        translation_placeholders={"max": "2048"},
    )

    hass = _settings_hass(_entry("e1"))
    hass.services.async_call = AsyncMock(side_effect=boom)
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_export_csv(
            hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1")
        )
    )
    _assert_ws_error(
        connection, 1, "content_too_large", {"max": "2048"}, ha_code=ws_api.ERR_EXPORT_FAILED
    )

    hass = _settings_hass(_entry("e1"))
    hass.services.async_call = AsyncMock(side_effect=boom)
    connection = _admin_connection()
    asyncio.run(ws_api.websocket_backup(hass, connection, _settings_msg(ws_api.COMMAND_BACKUP)))
    _assert_ws_error(
        connection, 1, "content_too_large", {"max": "2048"}, ha_code=ws_api.ERR_BACKUP_FAILED
    )

    importer = _importer_module()
    monkeypatch.setattr(importer, "async_import_csv", AsyncMock(side_effect=boom))
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_import_csv(_import_hass(), connection, _import_msg(filename="x.csv"))
    )
    _assert_ws_error(
        connection, 1, "content_too_large", {"max": "2048"}, ha_code=ws_api.ERR_IMPORT_FAILED
    )

    restore = _restore_module()
    monkeypatch.setattr(restore, "async_restore_command", AsyncMock(side_effect=boom))
    connection = _admin_connection()
    asyncio.run(
        ws_api.websocket_restore_backup(
            _settings_hass(_entry("e1")),
            connection,
            _settings_msg(ws_api.COMMAND_RESTORE_BACKUP, filename="backup.json"),
        )
    )
    _assert_ws_error(
        connection, 1, "content_too_large", {"max": "2048"}, ha_code=ws_api.ERR_RESTORE_FAILED
    )


def test_req_hom_127_relay_plain_exception_uses_transport_only():
    """Ein Relais ohne `translation_*`-Felder sendet weiter den 3-Arg-Transport."""
    hass = _settings_hass(_entry("e1"))
    hass.services.async_call = AsyncMock(side_effect=HomeAssistantError("plain boom"))
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_export_csv(
            hass, connection, _settings_msg(ws_api.COMMAND_EXPORT_CSV, entry_id="e1")
        )
    )

    assert connection.errors == [(1, ws_api.ERR_EXPORT_FAILED, "plain boom")]
    assert connection.error_kwargs == []


def test_req_hom_127_batch_envelope_has_no_translation_keys(monkeypatch):
    """Batch bleibt `{ok, error: {code, params, message}}` — ohne `translation_*`."""
    _now(monkeypatch)

    store = _write_store()
    store.add_lab_readings.side_effect = ValueError("duplicate_marker")
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_add_lab_report(
            hass,
            connection,
            {
                "id": 60,
                "type": ws_api.COMMAND_ADD_LAB_REPORT,
                "entry_id": "e1",
                "values": [
                    {"marker": "alt", "value": 32},
                    {"marker": "creatinine", "value": 1.1, "unit": "mg/dL"},
                ],
            },
        )
    )
    assert connection.errors == []
    assert connection.error_kwargs == []
    payload = connection.results[-1][1]
    assert set(payload) == {"ok", "error"}
    assert set(payload["error"]) == {"code", "params", "message"}
    assert payload["error"]["code"] == "duplicate_marker"
    assert payload["error"]["params"] == {"marker": "alt"}
    assert payload["error"]["message"] == "duplicate_marker (marker=alt)"

    store = _write_store()
    store.void_lab_report = AsyncMock(return_value=[])
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()
    asyncio.run(
        ws_api.websocket_remove_lab_report(
            hass,
            connection,
            {
                "id": 61,
                "type": ws_api.COMMAND_REMOVE_LAB_REPORT,
                "entry_id": "e1",
                "ts": "2026-10-14T09:15:00",
            },
        )
    )
    assert connection.errors == []
    assert connection.error_kwargs == []
    payload = connection.results[-1][1]
    assert set(payload["error"]) == {"code", "params", "message"}
    assert payload["error"]["code"] == "no_active_report"
    assert set(payload["error"]["params"]) == {"ts"}


# --- REQ-HOM-134: Anzeige-Einheiten (Admin-Settings + panel_data) ------------


def test_req_hom_134_settings_keys_include_lab_default_units():
    """[REQ-HOM-134] `SETTINGS_KEYS` kennt den Anzeige-Einheiten-Schlüssel."""
    assert const.OPTION_LAB_DEFAULT_UNITS in ws_api.SETTINGS_KEYS


def test_req_hom_134_build_settings_exposes_display_unit_metadata():
    """[REQ-HOM-134] `build_settings` liefert normalisierte Overrides + Read-only-Keys."""
    entry = _entry(
        "e1",
        options={
            "lab_custom_markers": [
                {
                    "name": "Vitamin D",
                    "category": "other",
                    "unit": "ng/mL",
                    "alt_units": {"nmol/L": 0.4},
                }
            ],
            "lab_default_units": {"creatinine": "MG/DL", "vitamin_d": "NMOL/L"},
        },
    )

    settings = ws_api.build_settings(entry)

    assert settings["lab_default_units"] == {
        "creatinine": "mg/dL",
        "vitamin_d": "nmol/L",
    }
    assert settings["lab_default_units_factory"] == dict(const.LAB_DEFAULT_UNITS)
    assert settings["lab_allowed_units"]["creatinine"] == ["µmol/L", "mg/dL"]
    assert settings["lab_allowed_units"]["vitamin_d"] == ["ng/mL", "nmol/L"]
    assert settings["lab_units"] == list(const.LAB_UNITS)
    # `lab_catalog` bleibt die unveränderte `const.py`-Projektion.
    assert settings["lab_catalog"]["markers"] == const.LAB_MARKERS


def test_req_hom_134_parse_settings_message_normalizes_default_units():
    """[REQ-HOM-134] Normalisierung verwirft unbekannte Marker, Einheit -> Katalogform."""
    updates, error = ws_api.parse_settings_message(
        {"lab_default_units": {"creatinine": "MG/DL", "bogus": "mg/dL"}}
    )

    assert error is None
    assert updates == {"lab_default_units": {"creatinine": "mg/dL"}}


def test_req_hom_134_parse_settings_message_pops_before_schema_run():
    """[REQ-HOM-134/F7] Der Rohwert erreicht `SETTINGS_SCHEMA` nie.

    Ohne den Pop würde der Schema-Lauf die normalisierte Map mit `MG/DL`
    überschreiben; gespeichert/geantwortet wird aber die Katalogschreibweise.
    """
    updates, error = ws_api.parse_settings_message({"lab_default_units": {"creatinine": "MG/DL"}})

    assert error is None
    assert updates["lab_default_units"] == {"creatinine": "mg/dL"}


@pytest.mark.parametrize("raw", ["nope", [], 42, None])
def test_req_hom_134_parse_settings_message_rejects_non_object_defaults(raw):
    """[REQ-HOM-134] Kein Objekt -> strukturiertes `invalid_setting`."""
    updates, error = ws_api.parse_settings_message({"lab_default_units": raw})

    assert updates == {}
    assert error is not None
    assert error["code"] == "invalid_setting"
    assert error["params"]["field"] == const.OPTION_LAB_DEFAULT_UNITS


def test_req_hom_134_parse_settings_validates_defaults_against_new_marker_set():
    """[REQ-HOM-134] Marker + Defaults im SELBEN Payload gelten zusammen."""
    updates, error = ws_api.parse_settings_message(
        {
            "lab_custom_markers": [
                {
                    "name": "Vitamin D",
                    "category": "other",
                    "unit": "ng/mL",
                    "alt_units": {"nmol/L": 0.4},
                }
            ],
            "lab_default_units": {"vitamin_d": "nmol/L"},
        }
    )

    assert error is None
    assert updates["lab_custom_markers"][0]["key"] == "vitamin_d"
    assert updates["lab_default_units"] == {"vitamin_d": "nmol/L"}


def test_req_hom_134_set_get_roundtrip_for_default_units():
    """[REQ-HOM-134] set -> get liefert denselben normalisierten Override."""
    updates, error = ws_api.parse_settings_message(
        {"lab_default_units": {"creatinine": "MG/DL", "urea": "mg/dL"}}
    )
    assert error is None

    entry = _entry("e1", options=dict(updates))
    assert ws_api.build_settings(entry)["lab_default_units"] == {
        "creatinine": "mg/dL",
        "urea": "mg/dL",
    }


def test_req_hom_134_labs_block_resolves_catalog_default_unit(monkeypatch):
    """[REQ-HOM-134/§7.1] Katalog-Marker tragen `default_unit` + `allowed_units`."""
    hass, _store_mock = _lab_panel_hass(_entry(), monkeypatch)

    markers = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]

    assert markers["creatinine"]["unit"] == "µmol/L"
    assert markers["creatinine"]["default_unit"] == "mg/dL"
    assert markers["creatinine"]["allowed_units"][0] == "µmol/L"
    assert markers["creatinine"]["allowed_units"] == ["µmol/L", "mg/dL"]
    assert markers["urea"]["default_unit"] == "mmol/L"
    assert markers["hba1c"]["default_unit"] == "mmol/mol"
    assert markers["hba1c"]["allowed_units"] == ["mmol/mol"]


def test_req_hom_134_labs_block_resolves_custom_default_unit(monkeypatch):
    """[REQ-HOM-134/§7.1] Custom-Marker nutzen ihre `alt_units`-Map."""
    entry = _entry(
        options={
            "lab_custom_markers": [
                {
                    "name": "Vitamin D",
                    "category": "other",
                    "unit": "ng/mL",
                    "alt_units": {"nmol/L": 0.4},
                }
            ],
            "lab_default_units": {"vitamin_d": "NMOL/L"},
        }
    )
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    marker = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]["vitamin_d"]

    assert marker["unit"] == "ng/mL"
    assert marker["default_unit"] == "nmol/L"
    assert marker["allowed_units"] == ["ng/mL", "nmol/L"]


def test_req_hom_134_labs_block_invalid_override_pins_canonical(monkeypatch):
    """[REQ-HOM-134/D4] Ungültige, gespeicherte Override-Einheit pinnt kanonisch.

    `normalize_lab_default_units` macht daraus einen expliziten kanonischen
    Override → die Werkseinstellung greift nicht mehr (bewusste D4-Auslegung,
    §13). Es ist nie ein Fehler.
    """
    entry = _entry(options={"lab_default_units": {"creatinine": "furlong"}})
    hass, _store_mock = _lab_panel_hass(entry, monkeypatch)

    marker = ws_api.build_panel_data(hass, "e1", NOW)["labs"]["markers"]["creatinine"]

    assert marker["default_unit"] == "µmol/L"


def test_panel_data_aggregation_runs_in_executor(monkeypatch):
    """Die Store-Aggregation blockiert nicht den Event-Loop."""
    entry = _entry(options={"daily_goal_ml": 2000})
    hass = _panel_hass(_sample_store_data(), entry, _registry_entries(), monkeypatch)
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_panel_data(
            hass, connection, {"id": 1, "type": ws_api.COMMAND_PANEL_DATA, "entry_id": "e1"}
        )
    )

    hass.async_add_executor_job.assert_awaited_once()
    assert connection.errors == []
    assert connection.results[0][1]["entry_id"] == "e1"


# --- REQ-HOM-136: Symptome ---------------------------------------------------


def test_req_hom_136_add_symptom_websocket_stores_event_and_refreshes():
    """[REQ-HOM-136] `add_symptom` schreibt Symptom + Intensität und refresht."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    coordinator = FakeCoordinator()
    hass = _write_hass(store, [_entry("e1")], {"e1": coordinator})
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom(
            hass,
            connection,
            {
                "id": 41,
                "type": ws_api.COMMAND_ADD_SYMPTOM,
                "entry_id": "e1",
                "symptom": "Kopfschmerzen",
                "intensity": 7,
                "note": "links",
            },
        )
    )

    assert connection.errors == []
    assert connection.results == [(41, None)]
    store.add_symptom.assert_awaited_once()
    args, kwargs = store.add_symptom.call_args
    assert args[2] == "headache"
    assert args[3] == 7
    assert kwargs["note"] == "links"
    assert kwargs["src"] == "panel"
    assert coordinator.updated


def test_req_hom_136_add_symptom_websocket_rejects_unknown_symptom():
    """[REQ-HOM-136] Unbekanntes Symptom → Katalog-Fehlercode, kein Schreibzugriff."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom(
            hass,
            connection,
            {
                "id": 42,
                "type": ws_api.COMMAND_ADD_SYMPTOM,
                "entry_id": "e1",
                "symptom": "Quatsch",
                "intensity": 4,
            },
        )
    )

    _assert_ws_error(
        connection, 42, "unknown_symptom", {"symptom": "Quatsch"}, ha_code="invalid_format"
    )
    store.add_symptom.assert_not_awaited()


def test_req_hom_136_add_symptom_websocket_rejects_invalid_intensity():
    """[REQ-HOM-136] Intensität außerhalb 0–10 → `invalid_intensity`."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    hass = _write_hass(store, [_entry("e1")])

    for intensity in (11, -2, 2.5):
        connection = FakeConnection()
        asyncio.run(
            ws_api.websocket_add_symptom(
                hass,
                connection,
                {
                    "id": 43,
                    "type": ws_api.COMMAND_ADD_SYMPTOM,
                    "entry_id": "e1",
                    "symptom": "headache",
                    "intensity": intensity,
                },
            )
        )
        assert connection.error_kwargs[-1][1]["translation_key"] == "invalid_intensity"

    store.add_symptom.assert_not_awaited()


def test_req_hom_136_undo_symptom_websocket_delegates():
    """[REQ-HOM-136] `undo_symptom` voidet den letzten aktiven Eintrag."""
    store = _write_store()
    store.remove_last_symptom = AsyncMock(return_value=True)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_symptom(
            hass,
            connection,
            {"id": 44, "type": ws_api.COMMAND_UNDO_SYMPTOM, "entry_id": "e1"},
        )
    )

    assert connection.errors == []
    store.remove_last_symptom.assert_awaited_once()


def test_req_hom_136_undo_symptom_without_entry_reports_nothing_to_remove():
    """[REQ-HOM-136] Ohne Eintrag → `nothing_to_remove`."""
    store = _write_store()
    store.remove_last_symptom = AsyncMock(return_value=False)
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_undo_symptom(
            hass,
            connection,
            {"id": 45, "type": ws_api.COMMAND_UNDO_SYMPTOM, "entry_id": "e1"},
        )
    )

    _assert_ws_error(connection, 45, "nothing_to_remove", {"kind": "symptoms"}, ha_code="not_found")


def test_req_hom_136_panel_data_symptoms_block_contains_aggregates(monkeypatch):
    """[REQ-HOM-136] `panel_data.symptoms` trägt Katalog, Heute, Trend, Aktive."""
    data = {
        "e1": {
            "person": "Caro",
            "drinks": [],
            "readings": [],
            "wellbeing_entries": [],
            "lab_readings": [],
            "symptom_entries": [
                {"ts": "2026-10-15T08:00:00", "symptom_key": "headache", "intensity": 7},
                {"ts": "2026-10-15T09:00:00", "symptom_key": "nausea", "intensity": 3},
            ],
        }
    }
    entry = _entry("e1", options={"symptom_active_hours": 6})
    hass = _panel_hass(data, entry, [], monkeypatch)
    payload = ws_api.build_panel_data(hass, "e1", NOW)

    symptoms = payload["symptoms"]
    assert symptoms["scale_min"] == 0
    assert symptoms["scale_max"] == 10
    assert symptoms["active_window_hours"] == 6
    assert len(symptoms["catalog"]) == 16
    assert set(symptoms["today"]) == {"load", "episodes", "max_intensity", "by_symptom"}
    assert set(symptoms["frequency"].keys()) <= {"headache", "nausea"}
    assert isinstance(symptoms["history"], list)
    assert symptoms["hide_disclaimer"] is False


def test_req_hom_136_panel_data_symptoms_block_is_empty_when_area_disabled(monkeypatch):
    """[REQ-HOM-136] Deaktivierter Bereich → leerer Block, kein Sonderfall im UI."""
    entry = _entry("e1", options={"areas": {"symptoms": False}})
    hass = _panel_hass(_sample_store_data(), entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert payload["areas"]["symptoms"] is False
    assert payload["symptoms"]["catalog"] == []
    assert payload["symptoms"]["active"] == []
    assert payload["symptoms"]["today"]["load"] == 0


def test_req_hom_136_list_history_supports_symptoms_kind():
    """[REQ-HOM-136] `list_history` liefert Symptome über die bestehende API."""
    store = _history_store(
        {
            "symptom_entries": [
                {
                    "id": "s1",
                    "ts": "2026-10-14T08:00:00Z",
                    "symptom_key": "headache",
                    "intensity": 7,
                    "note": "links",
                    "src": "panel",
                },
                {
                    "id": "s2",
                    "ts": "2026-10-14T09:00:00Z",
                    "symptom_key": "nausea",
                    "intensity": 0,
                    "note": None,
                    "src": "freetext",
                },
            ]
        }
    )
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_list_history(
            hass,
            connection,
            {
                "id": 46,
                "type": ws_api.COMMAND_LIST_HISTORY,
                "entry_id": "e1",
                "kind": "symptoms",
            },
        )
    )

    entries = connection.results[0][1]["entries"]
    assert [item["id"] for item in entries] == ["s2", "s1"]
    assert entries[1]["symptom_key"] == "headache"
    assert entries[1]["intensity"] == 7
    assert entries[1]["note"] == "links"
    assert entries[1]["src"] == "panel"


def test_req_hom_136_void_and_restore_delegate_for_symptoms():
    """[REQ-HOM-136] Void/Restore nutzen die bestehenden Methoden-Maps."""
    store = _write_store()
    store.void_symptom = AsyncMock(return_value=True)
    store.restore_symptom = AsyncMock(return_value=True)
    hass = _write_hass(store, [_entry("e1")])
    coordinator = hass.data[DOMAIN]["e1"]["coordinator"]

    for handler in (ws_api.websocket_void_entry, ws_api.websocket_restore_entry):
        connection = FakeConnection()
        asyncio.run(
            handler(
                hass,
                connection,
                {
                    "id": 47,
                    "type": ws_api.COMMAND_VOID_ENTRY,
                    "entry_id": "e1",
                    "kind": "symptoms",
                    "item_id": "s1",
                },
            )
        )
        assert connection.errors == []
    store.void_symptom.assert_awaited_once()
    store.restore_symptom.assert_awaited_once()
    assert coordinator.updated


def test_req_hom_136_settings_normalize_custom_symptoms():
    """[REQ-HOM-136] `set_settings` normalisiert eigene Symptome (Slugs)."""
    updates, error = ws_api.parse_settings_message(
        {"symptom_custom": [{"name": "Tinnitus"}, {"name": "Kopfschmerz"}]},
        previous_symptoms=[{"key": "tinnitus", "name": "Tinnitus"}],
    )

    assert error is None
    assert [item["key"] for item in updates["symptom_custom"]] == [
        "tinnitus",
        "kopfschmerz",
    ]


def test_req_hom_136_settings_reject_bad_active_hours():
    """[REQ-HOM-136] 0/73/`"12"` als Aktivitätsfenster → `invalid_setting`."""
    for value in (0, 73, "12", True):
        updates, error = ws_api.parse_settings_message({"symptom_active_hours": value})
        assert updates == {}
        assert error is not None
        assert error["code"] == "invalid_setting"
        assert error["params"] == {"field": "symptom_active_hours"}


def test_req_hom_136_settings_accept_active_hours_and_disclaimer():
    """[REQ-HOM-136] Gültige Werte werden unverändert übernommen."""
    updates, error = ws_api.parse_settings_message(
        {"symptom_active_hours": 36, "symptom_hide_panel_disclaimer": True}
    )

    assert error is None
    assert updates == {
        "symptom_active_hours": 36,
        "symptom_hide_panel_disclaimer": True,
    }


def test_req_hom_136_add_symptom_websocket_reports_ambiguous_name():
    """[REQ-HOM-136] Mehrdeutiger Name → `symptom_ambiguous` über WS."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    entry = _entry(
        "e1",
        options={
            "symptom_custom": [
                {"key": "tinnitus_a", "name": "Ohrgeräusch"},
                {"key": "tinnitus_b", "name": "Ohrgeräusch"},
            ]
        },
    )
    hass = _write_hass(store, [entry])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom(
            hass,
            connection,
            {
                "id": 48,
                "type": ws_api.COMMAND_ADD_SYMPTOM,
                "entry_id": "e1",
                "symptom": "Ohrgeräusch",
                "intensity": 4,
            },
        )
    )

    _assert_ws_error(
        connection,
        48,
        "symptom_ambiguous",
        {"symptom": "Ohrgeräusch"},
        ha_code="invalid_format",
    )
    store.add_symptom.assert_not_awaited()


def test_req_hom_136_panel_data_symptom_history_sorts_by_instant(monkeypatch):
    """[REQ-HOM-136] `panel_data.symptoms.history` sortiert auf dem Instant."""
    data = {
        "e1": {
            "person": "Caro",
            "symptom_entries": [
                {"ts": "2026-12-05T11:00:00+02:00", "symptom_key": "headache", "intensity": 5},
                {"ts": "2026-12-05T10:30:00+00:00", "symptom_key": "nausea", "intensity": 6},
            ],
        }
    }
    entry = _entry("e1")
    hass = _panel_hass(data, entry, [], monkeypatch)

    payload = ws_api.build_panel_data(hass, "e1", NOW)

    assert [item["symptom_key"] for item in payload["symptoms"]["history"]] == [
        "nausea",
        "headache",
    ]


def test_req_hom_136_add_symptom_text_parses_server_side():
    """[REQ-HOM-136] Freitext wird serverseitig geparst und gebucht."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom_text(
            hass,
            connection,
            {
                "id": 49,
                "type": ws_api.COMMAND_ADD_SYMPTOM_TEXT,
                "entry_id": "e1",
                "text": "Übelkeit 4 nach dem Essen",
            },
        )
    )

    assert connection.errors == []
    assert connection.results[0][1] == {
        "symptom_key": "nausea",
        "intensity": 4,
        "note": "nach dem Essen",
    }
    args, kwargs = store.add_symptom.call_args
    assert args[2] == "nausea"
    assert args[3] == 4
    assert kwargs["note"] == "nach dem Essen"
    assert kwargs["src"] == "panel"


def test_req_hom_136_add_symptom_text_uses_default_intensity():
    """[REQ-HOM-136] Ohne Zahl gilt die Skalenmitte."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom_text(
            hass,
            connection,
            {
                "id": 50,
                "type": ws_api.COMMAND_ADD_SYMPTOM_TEXT,
                "entry_id": "e1",
                "text": "Schwindel",
            },
        )
    )

    args, _kwargs = store.add_symptom.call_args
    assert args[2] == "dizziness"
    assert args[3] == 5


def test_req_hom_136_add_symptom_text_error_writes_nothing():
    """[REQ-HOM-136] Unbekannter Freitext → Katalogcode, kein Schreibzugriff."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom_text(
            hass,
            connection,
            {
                "id": 51,
                "type": ws_api.COMMAND_ADD_SYMPTOM_TEXT,
                "entry_id": "e1",
                "text": "Kaffeetasse 3",
            },
        )
    )

    _assert_ws_error(
        connection,
        51,
        "unknown_symptom",
        {"symptom": "Kaffeetasse 3"},
        ha_code="invalid_format",
    )
    store.add_symptom.assert_not_awaited()


def test_req_hom_136_add_symptom_text_zero_ends_symptom():
    """[REQ-HOM-136] „kopfschmerz 0" ist der beendet-Eintrag."""
    store = _write_store()
    store.add_symptom = AsyncMock()
    hass = _write_hass(store, [_entry("e1")])
    connection = FakeConnection()

    asyncio.run(
        ws_api.websocket_add_symptom_text(
            hass,
            connection,
            {
                "id": 52,
                "type": ws_api.COMMAND_ADD_SYMPTOM_TEXT,
                "entry_id": "e1",
                "text": "kopfschmerz 0",
            },
        )
    )

    args, _kwargs = store.add_symptom.call_args
    assert args[2] == "headache"
    assert args[3] == 0


# --- REQ-HOM-136: Katalog-Kuration (Sichtbarkeit/Favoriten) -----------------


def test_req_hom_136_set_settings_persists_catalog_curation():
    """[REQ-HOM-136] Ausblenden/Favoriten werden normalisiert persistiert."""
    entry = _entry("e1")
    hass = _settings_hass(entry)

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            _admin_connection(),
            _settings_msg(
                ws_api.COMMAND_SET_SETTINGS,
                entry_id="e1",
                symptom_hidden=["nausea", "unbekannt"],
                symptom_favorites=["fever", "headache"],
            ),
        )
    )

    options = entry.options
    assert options["symptom_hidden"] == ["nausea"]
    assert options["symptom_favorites"] == ["fever", "headache"]


def test_req_hom_136_set_settings_rejects_non_list_curation():
    """[REQ-HOM-136] Falscher Typ → invalid_setting statt stillem Durchreichen."""
    entry = _entry("e1")
    hass = _settings_hass(entry)
    connection = _admin_connection()

    asyncio.run(
        ws_api.websocket_set_settings(
            hass,
            connection,
            _settings_msg(ws_api.COMMAND_SET_SETTINGS, entry_id="e1", symptom_hidden="nausea"),
        )
    )

    assert connection.errors
    assert "symptom_hidden" not in entry.options


def test_req_hom_136_panel_data_hides_from_picker_but_keeps_history_label():
    """[REQ-HOM-136] Ausblenden entfernt aus dem Picker, NICHT aus dem Verlauf.

    Das ist der Kern der Entscheidung "Anzeige-Regel, keine Auflösungs-Regel":
    ein vorhandener Eintrag behält seinen Namen, sonst sähe der Verlauf nach
    dem Ausblenden kaputt aus.
    """
    entry = _entry(
        "e1",
        options={
            "symptom_hidden": ["headache"],
            "symptom_favorites": ["fever"],
        },
    )
    data = {
        "symptom_entries": [
            {
                "id": "s1",
                "ts": "2026-12-05T08:00:00+01:00",
                "symptom_key": "headache",
                "intensity": 7,
            }
        ]
    }

    block = ws_api._symptoms_block(entry, data, NOW)

    assert "headache" not in block["picker"]
    assert block["picker"][0] == "fever"
    history = block["history"][0]
    assert history["symptom_label"], "ausgeblendetes Symptom muss seinen Namen behalten"

    hidden_entry = next(item for item in block["catalog"] if item["key"] == "headache")
    assert hidden_entry["hidden"] is True
    favorite_entry = next(item for item in block["catalog"] if item["key"] == "fever")
    assert favorite_entry["favorite"] is True
