"""Tests: add_symptom / remove_last_symptom service handlers (REQ-HOM-136).

Muster identisch zu `tests/test_lab_services.py`: `__init__.py` wird über ein
Fake-Paket geladen, damit die relativen Importe ohne installiertes
HA-Integrationspaket aufgelöst werden.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import types
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import ServiceValidationError

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

_PKG = "_hom_symptom_services_pkg"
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


def _load_init():
    for name in ("store", "entity", "const", "parser", "logic", "exporter", "areas"):
        _load(name)
    spec = importlib.util.spec_from_file_location(
        f"{_PKG}.init", os.path.join(_COMPONENT_DIR, "__init__.py")
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"{_PKG}.init"] = module
    spec.loader.exec_module(module)
    return module


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def _make_call(data):
    call = MagicMock()
    call.data = data
    call.context = MagicMock()
    call.context.user_id = None
    return call


def _wire(hass, store, entry_id="e1", options=None):
    hass.data = {
        hass_init.DOMAIN: {
            "shared": {"store": store},
            entry_id: {"coordinator": MagicMock(), "store": store, "data": MagicMock()},
        }
    }
    entry = MagicMock()
    entry.entry_id = entry_id
    entry.data = {"person": "caro"}
    entry.options = options or {}
    hass.config_entries = MagicMock()
    hass.config_entries.async_entries.return_value = [entry]
    hass.config_entries.async_get_entry.return_value = entry
    registered = {}
    schemas = {}

    def _register(domain, name, schema=None, service_func=None, supports_response=None):
        registered[name] = service_func
        schemas[name] = schema

    hass.services = MagicMock()
    hass.services.has_service.return_value = False
    hass.services.async_register.side_effect = _register
    hass_init._register_services(hass)
    return registered, schemas


hass_init = _load_init()


@pytest.fixture(autouse=True)
def _frozen_clock(monkeypatch):
    """Fixierte Uhr: `__init__` / `logic` rechnen mit echten Zeitstempeln."""
    from datetime import UTC, datetime

    fixed = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(hass_init.dt_util, "now", lambda: fixed)
    return fixed


# ---------------------------------------------------------------------------
# add_symptom
# ---------------------------------------------------------------------------


def test_req_hom_136_add_symptom_stores_catalog_key_and_note():
    """[REQ-HOM-136] Katalog-Name wird aufgelöst, Notiz/Source landen im Store."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    _run(
        registered["add_symptom"](
            _make_call(
                {
                    "symptom": "Kopfschmerzen",
                    "intensity": 7,
                    "note": "  links  ",
                    "source": "automation",
                }
            )
        )
    )

    store.add_symptom.assert_awaited_once()
    args, kwargs = store.add_symptom.call_args
    assert args[2] == "headache"
    assert args[3] == 7
    assert kwargs["note"] == "links"
    assert kwargs["src"] == "automation"


def test_req_hom_136_add_symptom_zero_is_explicit_end():
    """[REQ-HOM-136] Intensität 0 wird unverändert gespeichert (beendet)."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    _run(registered["add_symptom"](_make_call({"symptom": "nausea", "intensity": 0})))

    args, _kwargs = store.add_symptom.call_args
    assert args[3] == 0


def test_req_hom_136_add_symptom_resolves_custom_symptom():
    """[REQ-HOM-136] Eigene Symptome werden über den Namen aufgelöst."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store, options={"symptom_custom": [{"name": "Tinnitus"}]})

    _run(registered["add_symptom"](_make_call({"symptom": "Tinnitus", "intensity": 3})))

    args, _kwargs = store.add_symptom.call_args
    assert args[2] == "tinnitus"


def test_req_hom_136_add_symptom_unknown_symptom_raises():
    """[REQ-HOM-136] Unbekanntes Symptom → `unknown_symptom`, nichts geschrieben."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    with pytest.raises(ServiceValidationError) as exc:
        _run(registered["add_symptom"](_make_call({"symptom": "Nix", "intensity": 3})))

    assert exc.value.translation_key == "unknown_symptom"
    store.add_symptom.assert_not_awaited()


@pytest.mark.parametrize("intensity", [11, -1, 3.5])
def test_req_hom_136_add_symptom_invalid_intensity_raises(intensity):
    """[REQ-HOM-136] Intensität außerhalb 0–10 / nicht ganzzahlig → Fehler."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    with pytest.raises(ServiceValidationError) as exc:
        _run(registered["add_symptom"](_make_call({"symptom": "headache", "intensity": intensity})))

    assert exc.value.translation_key == "invalid_intensity"
    store.add_symptom.assert_not_awaited()


def test_req_hom_136_add_symptom_invalid_ts_raises():
    """[REQ-HOM-136] Zukunfts-/Kaputt-Zeitstempel → `invalid_ts`."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    with pytest.raises(ServiceValidationError) as exc:
        _run(
            registered["add_symptom"](
                _make_call({"symptom": "headache", "intensity": 4, "ts": "2999-01-01T00:00"})
            )
        )

    assert exc.value.translation_key == "invalid_ts"
    store.add_symptom.assert_not_awaited()


def test_req_hom_136_add_symptom_truncates_note():
    """[REQ-HOM-136] Notiz wird serverseitig auf 255 Zeichen gekürzt."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    _run(
        registered["add_symptom"](
            _make_call({"symptom": "pain", "intensity": 5, "note": "x" * 400})
        )
    )

    _args, kwargs = store.add_symptom.call_args
    assert len(kwargs["note"]) == 255


# ---------------------------------------------------------------------------
# remove_last_symptom
# ---------------------------------------------------------------------------


def test_req_hom_136_remove_last_symptom_delegates_and_refreshes():
    """[REQ-HOM-136] Undo ruft die Store-Methode und refresht den Coordinator."""
    store = MagicMock()
    store.remove_last_symptom = AsyncMock(return_value=True)
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    _run(registered["remove_last_symptom"](_make_call({})))

    store.remove_last_symptom.assert_awaited_once()
    hass.data[hass_init.DOMAIN]["e1"]["coordinator"].async_set_updated_data.assert_called()


def test_req_hom_136_remove_last_symptom_without_entry_raises():
    """[REQ-HOM-136] Ohne Eintrag → `nothing_to_remove`."""
    store = MagicMock()
    store.remove_last_symptom = AsyncMock(return_value=False)
    hass = MagicMock()
    registered, _schemas = _wire(hass, store)

    with pytest.raises(ServiceValidationError) as exc:
        _run(registered["remove_last_symptom"](_make_call({})))

    assert exc.value.translation_key == "nothing_to_remove"


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------


def test_req_hom_136_add_symptom_schema_requires_symptom_and_intensity():
    """[REQ-HOM-136] Das registrierte Schema verlangt Symptom + Intensität."""
    store = MagicMock()
    hass = MagicMock()
    _registered, schemas = _wire(hass, store)
    schema = schemas["add_symptom"]

    validated = schema({"symptom": "headache", "intensity": "7"})
    assert validated["symptom"] == "headache"
    assert validated["intensity"] == 7.0

    import voluptuous as vol

    with pytest.raises(vol.Invalid):
        schema({"intensity": 7})
    with pytest.raises(vol.Invalid):
        schema({"symptom": "headache"})


def test_req_hom_136_add_symptom_ambiguous_name_raises_ambiguous_code():
    """[REQ-HOM-136] Mehrdeutiger Name → `symptom_ambiguous` (nicht `unknown`)."""
    store = MagicMock()
    store.add_symptom = AsyncMock()
    hass = MagicMock()
    registered, _schemas = _wire(
        hass,
        store,
        options={
            "symptom_custom": [
                {"key": "tinnitus_a", "name": "Ohrgeräusch"},
                {"key": "tinnitus_b", "name": "Ohrgeräusch"},
            ]
        },
    )

    with pytest.raises(ServiceValidationError) as exc:
        _run(registered["add_symptom"](_make_call({"symptom": "Ohrgeräusch", "intensity": 4})))

    assert exc.value.translation_key == "symptom_ambiguous"
    store.add_symptom.assert_not_awaited()
