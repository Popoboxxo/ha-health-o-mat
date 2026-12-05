"""Tests: DailyGoalNumber — Persistierung via entry.options (Audit C-2).

Audit-Punkt 7b (C-2): DailyGoalNumber.async_set_native_value() must persist to
entry.options["daily_goal_ml"] via hass.config_entries.async_update_entry().
"""

import asyncio
import importlib.util
import os
import sys
import types
from unittest.mock import AsyncMock, MagicMock

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

# Fake-Paket für relative Imports
_PKG = "_hom_test_pkg"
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


number_module = _load("number")


def _async_test(coro):
    """Helper to run async functions in sync test context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _make_daily_goal_number_fixture():
    """Create a DailyGoalNumber with properly mocked dependencies."""
    # Create entry with options and runtime_data
    entry = MagicMock()
    entry.entry_id = "test-entry-1"
    entry.options = {}  # Will be updated by async_set_native_value
    entry.runtime_data = MagicMock()
    entry.runtime_data.daily_goal_ml = 2000

    # Create coordinator
    coordinator = MagicMock()

    # Create hass with async_update_entry mocked
    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_update_entry = MagicMock()

    # Create the entity
    entity = number_module.DailyGoalNumber(coordinator, entry)
    entity.hass = hass

    return entity, entry, hass


def test_daily_goal_number_native_value_from_options():
    """[AUDIT-7b-C-2] native_value reads from entry.options first (source of truth)."""
    entity, entry, _ = _make_daily_goal_number_fixture()

    entry.options["daily_goal_ml"] = 2500

    assert entity.native_value == 2500


def test_daily_goal_number_native_value_fallback_to_runtime():
    """[AUDIT-7b-C-2] native_value falls back to runtime_data if options not set."""
    entity, entry, _ = _make_daily_goal_number_fixture()

    entry.options = {}
    entry.runtime_data.daily_goal_ml = 3000

    assert entity.native_value == 3000


def test_daily_goal_number_async_set_native_value_updates_entry():
    """[AUDIT-7b-C-2] async_set_native_value calls async_update_entry with new options."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    _async_test(entity.async_set_native_value(2500))

    # Verify async_update_entry was called with correct options
    hass.config_entries.async_update_entry.assert_called_once()
    call_args = hass.config_entries.async_update_entry.call_args
    assert call_args[1]["options"]["daily_goal_ml"] == 2500


def test_daily_goal_number_async_set_native_value_preserves_other_options():
    """[AUDIT-7b-C-2] async_set_native_value preserves existing options."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    entry.options["some_other_key"] = "some_value"

    _async_test(entity.async_set_native_value(2500))

    call_args = hass.config_entries.async_update_entry.call_args
    updated_options = call_args[1]["options"]
    assert updated_options["daily_goal_ml"] == 2500
    assert updated_options["some_other_key"] == "some_value"


def test_daily_goal_number_async_set_native_value_converts_to_int():
    """[AUDIT-7b-C-2] async_set_native_value converts value to int for storage."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    _async_test(entity.async_set_native_value(2500.7))

    call_args = hass.config_entries.async_update_entry.call_args
    assert call_args[1]["options"]["daily_goal_ml"] == 2500
    assert isinstance(call_args[1]["options"]["daily_goal_ml"], int)


def test_daily_goal_number_async_set_native_value_passes_entry():
    """[AUDIT-7b-C-2] async_set_native_value passes correct entry to async_update_entry."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    _async_test(entity.async_set_native_value(2500))

    call_args = hass.config_entries.async_update_entry.call_args
    assert call_args[0][0] == entry


def test_daily_goal_number_attributes():
    """[AUDIT-7b-C-2] DailyGoalNumber has correct min/max/step attributes."""
    entity, _, _ = _make_daily_goal_number_fixture()

    assert entity._attr_native_min_value == 500
    assert entity._attr_native_max_value == 10000
    assert entity._attr_native_step_value == 50
    # HA-kanonische Volumen-Schreibweise ("mL", nicht "ml") — Konsistenz zu den
    # Volumen-Sensoren. Numbers haben keine device_class, HA validiert ihre
    # Einheit also nicht; sie laufen zudem nicht in die Statistics-Engine.
    assert entity._attr_native_unit_of_measurement == "mL"


def test_custom_amount_number_uses_canonical_volume_unit():
    """CustomAmountNumber meldet dieselbe kanonische Einheit wie DailyGoalNumber."""
    coordinator = MagicMock()
    entry = MagicMock()
    entry.entry_id = "test-entry-1"
    entry.runtime_data = MagicMock()
    entry.runtime_data.custom_amount_ml = 250

    entity = number_module.CustomAmountNumber(coordinator, entry)

    assert entity._attr_native_unit_of_measurement == "mL"


def test_daily_goal_number_translation_key():
    """[AUDIT-7b-C-2] DailyGoalNumber has correct translation key."""
    entity, _, _ = _make_daily_goal_number_fixture()

    assert entity._attr_translation_key == "daily_goal"


def test_daily_goal_number_icon():
    """[AUDIT-7b-C-2] DailyGoalNumber has target icon."""
    entity, _, _ = _make_daily_goal_number_fixture()

    assert entity._attr_icon == "mdi:target"


def test_daily_goal_number_multiple_updates_sequence():
    """[AUDIT-7b-C-2] Multiple sequential updates each call async_update_entry."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    _async_test(entity.async_set_native_value(2000))
    _async_test(entity.async_set_native_value(2500))
    _async_test(entity.async_set_native_value(3000))

    assert hass.config_entries.async_update_entry.call_count == 3

    # Check last call has final value
    last_call_args = hass.config_entries.async_update_entry.call_args
    assert last_call_args[1]["options"]["daily_goal_ml"] == 3000


def test_daily_goal_number_empty_initial_options():
    """[AUDIT-7b-C-2] Works correctly with initially empty options dict."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    entry.options = {}

    _async_test(entity.async_set_native_value(1500))

    call_args = hass.config_entries.async_update_entry.call_args
    assert call_args[1]["options"]["daily_goal_ml"] == 1500


def test_daily_goal_number_boundary_values():
    """[AUDIT-7b-C-2] Accepts min/max boundary values."""
    entity, entry, hass = _make_daily_goal_number_fixture()

    # Min value
    _async_test(entity.async_set_native_value(500))
    min_call = hass.config_entries.async_update_entry.call_args
    assert min_call[1]["options"]["daily_goal_ml"] == 500

    # Max value
    _async_test(entity.async_set_native_value(10000))
    max_call = hass.config_entries.async_update_entry.call_args
    assert max_call[1]["options"]["daily_goal_ml"] == 10000


# --- REQ-HOM-009: pro-Person Bereichs-Toggles filtern das Number-Setup ---

_ENTRY_ID = "test-entry-1"
_DRINK_NUMBER_KEYS = {"number_daily_goal", "number_custom_amount"}
_BP_NUMBER_KEYS = {
    "number_threshold_sys",
    "number_threshold_dia",
    "number_input_sys",
    "number_input_dia",
    "number_input_pulse",
}
_WELLBEING_NUMBER_KEYS = {"number_wellbeing_input"}
# REQ-HOM-136: Intensitäts-Entwurf der Symptom-Schnell-Eingabe.
_SYMPTOM_NUMBER_KEYS = {"number_symptom_intensity"}


def _number_setup(options: dict) -> set[str]:
    added: list = []

    hass = MagicMock()
    entry = MagicMock()
    entry.entry_id = _ENTRY_ID
    entry.options = options
    entry.data = {"person": "Max"}
    coord = MagicMock()
    store = MagicMock()
    hass.data = {
        "health_o_mat": {
            _ENTRY_ID: {"coordinator": coord},
            "shared": {"store": store},
        }
    }

    asyncio.new_event_loop().run_until_complete(
        number_module.async_setup_entry(hass, entry, lambda ents: added.extend(ents))
    )
    return {e._attr_unique_id for e in added}


def _ids(keys: set[str]) -> set[str]:
    return {f"{_ENTRY_ID}_{key}" for key in keys}


def test_number_setup_old_entry_without_options_has_all_areas():
    """[REQ-HOM-009] Alt-Entry ohne areas-Option = alle Bereiche aktiv."""
    keys = _number_setup({})
    assert keys == _ids(
        _DRINK_NUMBER_KEYS | _BP_NUMBER_KEYS | _WELLBEING_NUMBER_KEYS | _SYMPTOM_NUMBER_KEYS
    )


def test_number_setup_drink_disabled_keeps_bp_and_wellbeing():
    """[REQ-HOM-009] drink AUS → keine Drink-Numbers; BP und Wellbeing bleiben."""
    keys = _number_setup({"areas": {"drink": False}})
    assert keys == _ids(_BP_NUMBER_KEYS | _WELLBEING_NUMBER_KEYS | _SYMPTOM_NUMBER_KEYS)
    assert keys.isdisjoint(_ids(_DRINK_NUMBER_KEYS))


def test_number_setup_only_drink_when_bp_disabled():
    """[REQ-HOM-009] bp AUS → Drink- und Wellbeing-Numbers bleiben."""
    keys = _number_setup({"areas": {"bp": False}})
    assert keys == _ids(_DRINK_NUMBER_KEYS | _WELLBEING_NUMBER_KEYS | _SYMPTOM_NUMBER_KEYS)


def test_number_setup_wellbeing_disabled_creates_no_wellbeing_number():
    """[REQ-HOM-009] wellbeing AUS → keine Wellbeing-Eingabe."""
    keys = _number_setup({"areas": {"wellbeing": False}})
    assert keys == _ids(_DRINK_NUMBER_KEYS | _BP_NUMBER_KEYS | _SYMPTOM_NUMBER_KEYS)
    assert keys.isdisjoint(_ids(_WELLBEING_NUMBER_KEYS))


def test_number_unique_ids_stable_across_area_toggle():
    """[REQ-HOM-009] De-/Reaktivieren erzeugt dieselben unique_ids."""
    on_keys = _number_setup({})
    off_keys = _number_setup({"areas": {"drink": False}})
    on_again_keys = _number_setup({"areas": {"drink": True}})

    drink_ids = _ids(_DRINK_NUMBER_KEYS)
    assert drink_ids <= on_keys
    assert drink_ids.isdisjoint(off_keys)
    assert on_again_keys == on_keys


# --- Wellbeing-Eingabe (number.*_wellbeing_input) ---------------------------

_WELLBEING_ENTRY_ID = "test-entry-wellbeing"


def _make_wellbeing_input_number(status: str | None = "good"):
    entry = MagicMock()
    entry.entry_id = _WELLBEING_ENTRY_ID
    entry.options = {}
    entry.runtime_data = MagicMock()

    store = MagicMock()
    store.active_entry.return_value = {"wellbeing": {"status": status}}
    store.set_wellbeing = AsyncMock()

    entity = number_module.WellbeingInputNumber(MagicMock(), entry, store)
    entity.hass = MagicMock()
    entity.hass.data = {}
    return entity, entry, store


def test_wellbeing_input_native_value_maps_status_to_score():
    entity, _, _ = _make_wellbeing_input_number("good")

    assert entity.native_value == 7


def test_wellbeing_input_native_value_is_none_without_status():
    entity, _, _ = _make_wellbeing_input_number(None)

    assert entity.native_value is None


def test_wellbeing_input_apply_maps_score_to_status_and_reports():
    entity, entry, store = _make_wellbeing_input_number()

    _async_test(entity._apply(10))

    store.set_wellbeing.assert_awaited_once()
    args = store.set_wellbeing.call_args.args
    assert args[0] == _WELLBEING_ENTRY_ID
    assert args[1] == "excellent"
    assert store.set_wellbeing.call_args.kwargs["audit_limit"] is not None


def test_wellbeing_input_apply_ignores_invalid_score():
    entity, _, store = _make_wellbeing_input_number()

    _async_test(entity._apply(11))

    store.set_wellbeing.assert_not_awaited()


def test_wellbeing_input_attributes_and_translation_key():
    entity, _, _ = _make_wellbeing_input_number("very_bad")

    assert entity._attr_translation_key == "wellbeing_input"
    assert entity._attr_icon == "mdi:emoticon-outline"
    assert entity._attr_native_min_value == 1
    assert entity._attr_native_max_value == 10
    assert entity._attr_native_step_value == 1
    assert entity.native_value == 1


# --- REQ-HOM-136: Symptom-Intensität ----------------------------------------


def _symptom_number(options: dict, inputs: dict | None = None):
    coord = MagicMock()
    entry = MagicMock()
    entry.entry_id = "test-entry-1"
    entry.options = options
    store = MagicMock()
    store.inputs.return_value = inputs or {}
    store.set_inputs = AsyncMock()
    return number_module.SymptomIntensityNumber(coord, entry, store), store


def test_req_hom_136_symptom_intensity_defaults_to_five():
    """[REQ-HOM-136] Ohne Entwurf gilt die Skalenmitte."""
    entity, _store = _symptom_number({})

    assert entity.native_value == 5
    assert entity._attr_native_min_value == 0
    assert entity._attr_native_max_value == 10


def test_req_hom_136_symptom_intensity_reads_stored_draft():
    """[REQ-HOM-136] Der Entwurf kommt aus `store.inputs` (neustart-fest)."""
    entity, _store = _symptom_number({}, inputs={"symptom_intensity": 8})

    assert entity.native_value == 8


def test_req_hom_136_symptom_intensity_clamps_stored_value():
    """[REQ-HOM-136] Ein kaputter/übergroßer gespeicherter Wert wird geklemmt."""
    entity, _store = _symptom_number({}, inputs={"symptom_intensity": 99})
    assert entity.native_value == 10

    entity, _store = _symptom_number({}, inputs={"symptom_intensity": "kaputt"})
    assert entity.native_value == 5


def test_req_hom_136_symptom_intensity_writes_draft_without_event():
    """[REQ-HOM-136] Verstellen schreibt nur den Entwurf, kein Symptom-Ereignis."""
    entity, store = _symptom_number({})
    entity.hass = MagicMock()

    asyncio.new_event_loop().run_until_complete(entity.async_set_native_value(7))

    store.set_inputs.assert_awaited_once_with("test-entry-1", "symptom_intensity", 7)
    assert not hasattr(store, "add_symptom") or not store.add_symptom.called
