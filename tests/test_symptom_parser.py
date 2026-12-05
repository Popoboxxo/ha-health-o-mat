"""Tests: Symptom-Freitext-Parser (HA-frei, REQ-HOM-136)."""

from __future__ import annotations

import importlib.util
import os
import sys
import types

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

_PKG = "_hom_symptom_parser_test_pkg"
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


symptom_parser = _load("symptom_parser")


def test_req_hom_136_parse_symptom_with_intensity():
    """[REQ-HOM-136] „Kopfschmerzen 7" → Katalog-Key + Intensität."""
    result = symptom_parser.parse_symptom("Kopfschmerzen 7")

    assert result.ok is True
    assert result.symptom_key == "headache"
    assert result.intensity == 7
    assert result.note is None


def test_req_hom_136_parse_symptom_without_number_uses_default():
    """[REQ-HOM-136] Ohne Zahl gilt die Skalenmitte (Default 5)."""
    result = symptom_parser.parse_symptom("Schwindel")

    assert result.ok is True
    assert result.symptom_key == "dizziness"
    assert result.intensity == 5


def test_req_hom_136_parse_symptom_keeps_trailing_note():
    """[REQ-HOM-136] Text hinter der Zahl wird zur Notiz."""
    result = symptom_parser.parse_symptom("Übelkeit 4 nach dem Essen")

    assert result.ok is True
    assert result.symptom_key == "nausea"
    assert result.intensity == 4
    assert result.note == "nach dem Essen"


def test_req_hom_136_parse_symptom_zero_is_explicit_end():
    """[REQ-HOM-136] Intensität 0 ist der „beendet"-Eintrag."""
    result = symptom_parser.parse_symptom("kopfschmerz 0")

    assert result.ok is True
    assert result.symptom_key == "headache"
    assert result.intensity == 0


def test_req_hom_136_parse_symptom_rejects_out_of_scale_numbers():
    """[REQ-HOM-136] Zahl außerhalb 0–10 → `invalid_intensity`, kein Klemmen."""
    for raw in ("Kopfschmerz 11", "Kopfschmerz -1", "Kopfschmerz 3.5"):
        result = symptom_parser.parse_symptom(raw)
        assert result.ok is False
        assert result.error == "invalid_intensity"
        assert result.symptom_key is None
        assert result.intensity is None


def test_req_hom_136_parse_symptom_unknown_and_empty():
    """[REQ-HOM-136] Unbekannt/leer → `unknown_symptom`, nie Teil-Ergebnisse."""
    for raw in ("", "   ", "Kaffeetasse 3"):
        result = symptom_parser.parse_symptom(raw)
        assert result.ok is False
        assert result.error == "unknown_symptom"
        assert result.symptom_key is None


def test_req_hom_136_parse_symptom_is_umlaut_and_case_tolerant():
    """[REQ-HOM-136] Umlaute/Mehrfach-Whitespace/Case werden normalisiert."""
    result = symptom_parser.parse_symptom("  UEBELKEIT   6  ")

    assert result.ok is True
    assert result.symptom_key == "nausea"
    assert result.intensity == 6


def test_req_hom_136_parse_symptom_uses_custom_symptoms():
    """[REQ-HOM-136] Eigene Symptome sind genauso eingebbar."""
    custom = [{"name": "Tinnitus", "icon": "mdi:ear-hearing"}]

    result = symptom_parser.parse_symptom("Tinnitus 3", symptoms=custom)

    assert result.ok is True
    assert result.symptom_key == "tinnitus"
    assert result.intensity == 3


def test_req_hom_136_parse_symptom_reports_ambiguity_without_result():
    """[REQ-HOM-136] Zwei gleiche Namen → `symptom_ambiguous`, nichts geschrieben."""
    # Ein Custom-Symptom mit demselben Anzeigenamen wie ein Katalog-Eintrag
    # wird vom Normalizer umbenannt; ein Name, der auf zwei Custom-Einträge
    # zeigt, entsteht normalerweise nicht. Der Parser muss trotzdem defensiv
    # ablehnen, wenn der Katalog mehrdeutig ist.
    symptoms = {
        "a": {"key": "a", "name_de": "Doppelt", "name_en": "Twice", "name": "Doppelt"},
        "b": {"key": "b", "name_de": "Doppelt", "name_en": "Twice", "name": "Doppelt"},
    }

    result = symptom_parser.parse_symptom("Doppelt 4", symptoms=symptoms)

    assert result.ok is False
    assert result.error == "symptom_ambiguous"
    assert result.symptom_key is None


def test_req_hom_136_parse_symptom_truncates_long_note():
    """[REQ-HOM-136] Notiz wird auf SYMPTOM_NOTE_MAX_LEN gekürzt."""
    from custom_components.health_o_mat.const import SYMPTOM_NOTE_MAX_LEN  # noqa: PLC0415

    result = symptom_parser.parse_symptom(f"Pain 5 {'x' * 400}")

    assert result.ok is True
    assert result.note is not None
    assert len(result.note) == SYMPTOM_NOTE_MAX_LEN
