"""Tests: select.py — pro-Person Bereichs-Filter im Setup (REQ-HOM-009).

select.py ist wellbeing-only; dieser Test sichert den bedingten Aufbau ab.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import sys
import types
from unittest.mock import AsyncMock, MagicMock

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

# Fake-Paket für relative Imports
_PKG = "_hom_select_test_pkg"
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


select_module = _load("select")

_ENTRY_ID = "test-entry-1"
_SELECT_ID = "test-entry-1_select_wellbeing_state"
# REQ-HOM-136: Symptom-Picker (immer aktiv, solange der Bereich aktiv ist).
_SYMPTOM_SELECT_ID = "test-entry-1_select_symptom_picker"


def _select_setup(options: dict) -> set[str]:
    added: list = []

    hass = MagicMock()
    entry = MagicMock()
    entry.entry_id = _ENTRY_ID
    entry.options = options
    coord = MagicMock()
    store = MagicMock()
    hass.data = {
        "health_o_mat": {
            _ENTRY_ID: {"coordinator": coord},
            "shared": {"store": store},
        }
    }

    asyncio.new_event_loop().run_until_complete(
        select_module.async_setup_entry(hass, entry, lambda ents: added.extend(ents))
    )
    return {e._attr_unique_id for e in added}


def test_select_setup_old_entry_without_options_has_wellbeing():
    """[REQ-HOM-009] Alt-Entry ohne areas-Option = Wellbeing aktiv."""
    assert _select_setup({}) == {_SELECT_ID, _SYMPTOM_SELECT_ID}


def test_select_setup_wellbeing_disabled_creates_no_entity():
    """[REQ-HOM-009] wellbeing AUS → kein Select-Entity."""
    assert _select_setup({"areas": {"wellbeing": False}}) == {_SYMPTOM_SELECT_ID}


def test_select_setup_other_areas_do_not_affect_select():
    """[REQ-HOM-009] drink/bp AUS lassen das Wellbeing-Select unberührt."""
    assert _select_setup({"areas": {"drink": False, "bp": False}}) == {
        _SELECT_ID,
        _SYMPTOM_SELECT_ID,
    }


def test_select_unique_id_stable_across_area_toggle():
    """[REQ-HOM-009] De-/Reaktivieren erzeugt dieselbe unique_id."""
    on_ids = _select_setup({})
    off_ids = _select_setup({"areas": {"wellbeing": False}})
    on_again_ids = _select_setup({"areas": {"wellbeing": True}})

    # Der Symptom-Picker bleibt unabhängig vom Wohlbefinden-Toggle aktiv.
    assert on_ids == {_SELECT_ID, _SYMPTOM_SELECT_ID}
    assert off_ids == {_SYMPTOM_SELECT_ID}
    assert on_again_ids == on_ids


# ============================================================================
# M2a: voided Wohlbefinden-Meldungen steuern den Select-Zustand nicht
# ============================================================================


def _load_store_module():
    name = f"{_PKG}.store"
    if name in sys.modules:
        return sys.modules[name]
    return _load("store")


def _real_store():
    store = _load_store_module().HealthOMatStore(MagicMock())
    store._store = MagicMock()
    store._store.async_load = AsyncMock(return_value=None)
    store._store.async_save = AsyncMock(return_value=None)
    asyncio.run(store.async_load())
    return store


def _select_entity(store):
    entry = MagicMock()
    entry.entry_id = _ENTRY_ID
    entry.options = {}
    return select_module.WellbeingSelect(MagicMock(), entry, store)


def test_m2a_voided_wellbeing_falls_back_to_previous_active():
    """[M2a] Select zeigt nach Void den letzten aktiven Status (nicht den voided)."""
    store = _real_store()
    asyncio.run(store.set_wellbeing(_ENTRY_ID, "good", "2026-10-15T08:00:00"))
    asyncio.run(store.set_wellbeing(_ENTRY_ID, "great", "2026-10-15T09:00:00"))
    asyncio.run(
        store.void_wellbeing(_ENTRY_ID, store.entry(_ENTRY_ID)["wellbeing_entries"][-1]["id"])
    )

    entity = _select_entity(store)

    assert entity.current_option == "good"
    attrs = entity.extra_state_attributes
    assert attrs["reported_at"] == "2026-10-15T08:00:00"
    assert json.loads(attrs["history_json"]) == []


def test_m2a_all_wellbeing_voided_yields_no_current_option():
    """[M2a] Alle Meldungen voided → kein aktueller Status, leere Historie."""
    store = _real_store()
    asyncio.run(store.set_wellbeing(_ENTRY_ID, "good", "2026-10-15T08:00:00"))
    asyncio.run(
        store.void_wellbeing(_ENTRY_ID, store.entry(_ENTRY_ID)["wellbeing_entries"][0]["id"])
    )

    entity = _select_entity(store)

    assert entity.current_option is None
    attrs = entity.extra_state_attributes
    assert attrs["reported_at"] is None
    assert attrs["score"] is None
    assert json.loads(attrs["history_json"]) == []


# --- REQ-HOM-136: Symptom-Picker --------------------------------------------


def _symptom_select(options: dict, inputs: dict | None = None):
    coord = MagicMock()
    entry = MagicMock()
    entry.entry_id = _ENTRY_ID
    entry.options = options
    store = MagicMock()
    store.inputs.return_value = inputs or {}
    store.set_inputs = AsyncMock()
    return select_module.SymptomPickerSelect(coord, entry, store), store


def test_req_hom_136_symptom_picker_lists_catalog_keys():
    """[REQ-HOM-136] Options = alle effektiven Symptome (Katalog + Custom)."""
    entity, _store = _symptom_select({"symptom_custom": [{"name": "Tinnitus"}]})

    assert "headache" in entity.options
    assert "tinnitus" in entity.options
    assert len(entity.options) == 17


def test_req_hom_136_symptom_picker_defaults_to_first_catalog_entry():
    """[REQ-HOM-136] Ohne gespeicherte Auswahl gilt das erste Symptom."""
    entity, _store = _symptom_select({}, inputs={})

    assert entity.current_option == "headache"


def test_req_hom_136_symptom_picker_reads_and_writes_store_inputs():
    """[REQ-HOM-136] Die Auswahl liegt in `store.inputs` (neustart-fest)."""
    entity, store = _symptom_select({}, inputs={"symptom_picker": "nausea"})
    entity.hass = MagicMock()
    assert entity.current_option == "nausea"

    asyncio.new_event_loop().run_until_complete(entity.async_select_option("pain"))

    store.set_inputs.assert_awaited_once_with(_ENTRY_ID, "symptom_picker", "pain")


def test_req_hom_136_symptom_picker_rejects_unknown_option():
    """[REQ-HOM-136] Unbekanntes Symptom wird nicht übernommen."""
    import pytest
    from homeassistant.exceptions import HomeAssistantError

    entity, store = _symptom_select({})

    with pytest.raises(HomeAssistantError):
        asyncio.new_event_loop().run_until_complete(entity.async_select_option("nope"))
    store.set_inputs.assert_not_awaited()


def test_req_hom_136_picker_respects_hidden_and_favorites():
    """[REQ-HOM-136] Die Select-Entity bietet die kuratierte Sicht an."""
    entity, _store = _symptom_select({"symptom_hidden": ["nausea"], "symptom_favorites": ["fever"]})

    options = entity.options
    assert options[0] == "fever", "Favorit steht oben"
    assert "nausea" not in options, "ausgeblendetes Symptom wird nicht angeboten"
    assert "headache" in options


def test_req_hom_136_picker_rejects_selecting_a_hidden_symptom():
    """[REQ-HOM-136] Ein ausgeblendetes Symptom ist keine gültige Auswahl."""
    import pytest
    from homeassistant.exceptions import HomeAssistantError

    entity, store = _symptom_select({"symptom_hidden": ["nausea"]})
    entity.hass = MagicMock()

    with pytest.raises(HomeAssistantError):
        asyncio.new_event_loop().run_until_complete(entity.async_select_option("nausea"))

    store.set_inputs.assert_not_awaited()


def test_req_hom_136_current_option_is_always_one_of_the_offered_options():
    """[REQ-HOM-136] `current_option` MUSS in `options` liegen.

    Home Assistant validiert genau das. Vorher löste `current_option` gegen den
    VOLLEN Katalog auf: sobald ein gespeichertes Symptom ausgeblendet wurde,
    meldete die Entity einen Wert, den sie gar nicht anbot.
    """
    entity, _store = _symptom_select(
        {"symptom_hidden": ["nausea"]}, inputs={"symptom_picker": "nausea"}
    )

    assert entity.current_option in entity.options
    assert entity.current_option != "nausea"


def test_req_hom_136_hiding_every_symptom_falls_back_to_the_full_catalog():
    """[REQ-HOM-136] Ein Select ohne Optionen ist nicht bedienbar.

    Werden alle Symptome ausgeblendet, liefert der Picker wieder den vollen
    Katalog (in Katalog-Reihenfolge) statt einer leeren Auswahl.
    """
    everything = list(select_module.logic.effective_symptoms())
    entity, _store = _symptom_select({"symptom_hidden": everything})

    assert entity.options == everything
    assert entity.current_option in entity.options
