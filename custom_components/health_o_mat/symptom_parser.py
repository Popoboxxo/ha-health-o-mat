"""Freitext-Parser für Symptom-Eingaben — reine Logik, unit-testbar.

Grammatik (DE, Zahl frei um das Symptom): ``<symptom>? <intensität>? <notiz>?``
Beispiele: „Kopfschmerzen 7", „Übelkeit 4 nach dem Essen", „Schwindel",
„kopfschmerz 0" (beendet).

HA-frei: kein ``homeassistant``-Import (HACS-Regel: Logik ohne HA testen).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .const import SYMPTOM_DEFAULT_INTENSITY, SYMPTOM_INTENSITY_MAX, SYMPTOM_NOTE_MAX_LEN
from .logic import effective_symptoms, match_symptom_candidates

_NUMBER_TOKEN_RE = re.compile(r"(?<!\S)(-?\d+(?:[.,]\d+)?)(?!\S)")
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(slots=True)
class SymptomParse:
    """Ergebnis eines Symptom-Parser-Durchlaufs.

    `ok=False` liefert **keine** Teil-Ergebnisse (kein `symptom_key`, keine
    Intensität) — der Aufrufer schreibt im Fehlerfall nichts.
    """

    ok: bool
    symptom_key: str | None = None
    intensity: int | None = None
    note: str | None = None
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "symptom_key": self.symptom_key,
            "intensity": self.intensity,
            "note": self.note,
            "error": self.error,
        }


def _resolve_prefix(text: str, symptoms: dict[str, dict]) -> tuple[list[str], str]:
    """Längsten Präfix auflösen, der ein Symptom trifft.

    Rückgabe: (Kandidaten, Rest-Text). Der Rest wird zur Notiz. So wird aus
    „übelkeit nach dem essen" das Symptom `nausea` und die Notiz
    „nach dem essen". Findet kein Präfix ein Symptom, sind die Kandidaten leer
    und der Rest ist der ganze Text.
    """
    tokens = text.split()
    for end in range(len(tokens), 0, -1):
        candidate = " ".join(tokens[:end])
        matches = match_symptom_candidates(candidate, symptoms)
        if matches:
            return matches, " ".join(tokens[end:])
    return [], text


def _clean(value: str) -> str:
    return _WHITESPACE_RE.sub(" ", value).strip()


def parse_symptom(
    text: str,
    symptoms: Any = None,
    default_intensity: int = SYMPTOM_DEFAULT_INTENSITY,
) -> SymptomParse:
    """Symptom-Freitext parsen (HA-frei, defensiv).

    Regeln:
    - Ein einzelnes Zahlen-Token (0–10) ist die Intensität; fehlt es, gilt
      `default_intensity` (Default 5).
    - Zahl außerhalb 0…10 → `invalid_intensity` (kein stilles Klemmen).
    - Kein Symptom erkannt → `unknown_symptom`.
    - Mehr als ein Symptom passt → `symptom_ambiguous`.
    - Der Text um das Symptom herum (ohne die Zahl) wird zur Notiz, gekürzt auf
      `SYMPTOM_NOTE_MAX_LEN`.
    """
    raw = _clean(str(text or ""))
    if not raw:
        return SymptomParse(ok=False, error="unknown_symptom")

    catalog = symptoms if isinstance(symptoms, dict) else effective_symptoms(symptoms)

    match = _NUMBER_TOKEN_RE.search(raw)
    if match is None:
        candidates, note = _resolve_prefix(raw, catalog)
        intensity = default_intensity
    else:
        token = match.group(1).replace(",", ".")
        try:
            parsed = float(token)
        except ValueError:
            return SymptomParse(ok=False, error="invalid_intensity")
        if parsed < 0 or parsed != int(parsed) or int(parsed) > SYMPTOM_INTENSITY_MAX:
            return SymptomParse(ok=False, error="invalid_intensity")
        intensity = int(parsed)
        before = _clean(raw[: match.start()])
        after = _clean(raw[match.end() :])
        candidates, rest = _resolve_prefix(before, catalog)
        if candidates:
            note = _clean(f"{rest} {after}") or None
        else:
            candidates, rest = _resolve_prefix(after, catalog)
            if candidates:
                note = _clean(f"{before} {rest}") or None
            else:
                # Zahl mitten im Text ohne erkennbares Symptom davor/danach:
                # den ganzen Text ohne die Zahl versuchen.
                candidates, rest = _resolve_prefix(_clean(f"{before} {after}"), catalog)
                note = rest or None

    if not candidates:
        return SymptomParse(ok=False, error="unknown_symptom")
    if len(candidates) > 1:
        return SymptomParse(ok=False, error="symptom_ambiguous")

    if note is not None:
        note = note[:SYMPTOM_NOTE_MAX_LEN] or None

    return SymptomParse(
        ok=True,
        symptom_key=candidates[0],
        intensity=intensity,
        note=note,
    )
