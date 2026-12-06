"""Reine Logik ohne Home-Assistant-Imports — unit-testbar.

Enthält Tagesfenster-Berechnung, Summenbildung und CSV-Zeilenerzeugung.
"""

from __future__ import annotations

import calendar
import csv
import io
import math
import re
import unicodedata
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, timedelta, tzinfo
from typing import Any

from .const import (
    AUDIT_LIMIT_OPTION,
    CAFFEINE_MG_PER_100ML,
    DEFAULT_AUDIT_LIMIT,
    DEFAULT_SYMPTOM_ACTIVE_HOURS,
    LAB_CATEGORIES,
    LAB_CATEGORY_OTHER,
    LAB_DEFAULT_UNITS,
    LAB_MARKER_ALIASES,
    LAB_MARKERS,
    LAB_REPORT_MAX_ROWS,
    MAX_AUDIT_LIMIT,
    MAX_SYMPTOM_ACTIVE_HOURS,
    MIN_SYMPTOM_ACTIVE_HOURS,
    OPTION_SYMPTOM_ACTIVE_HOURS,
    SYMPTOM_INTENSITY_MAX,
    SYMPTOMS,
    WELLBEING_STATES,
)


def day_start(now: datetime, hour: int = 0, minute: int = 0) -> datetime:
    """Beginn des laufenden Tracking-Tags im Zeitzonen-Kontext von *now*.

    Bewusst on-read berechnet (kein Reset-Job): neustart- und DST-fest.
    """
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if now < candidate:
        candidate -= timedelta(days=1)
    return candidate


def window_sums(
    drinks: Iterable[dict[str, Any]],
    start: datetime,
    end: datetime,
) -> dict[str, Any]:
    """Summen über Getränke im Zeitfenster [start, end).

    Rückgabe: total_ml, count, breakdown ({Typ: ml}), last_ts.
    Erwartete Einträge: {"ts": ISO-String, "ml": int, "type": str}.
    """
    total = 0
    count = 0
    breakdown: dict[str, int] = {}
    last_ts: str | None = None
    for d in drinks:
        ts = _normalize_ts(d.get("ts"), start)
        if ts is None:
            continue
        if _in_window(ts, start, end):
            ml = int(d.get("ml", 0))
            total += ml
            count += 1
            dtype = str(d.get("type") or "Eigen")
            breakdown[dtype] = breakdown.get(dtype, 0) + ml
            if last_ts is None or ts.isoformat() > last_ts:
                last_ts = ts.isoformat()
    return {
        "total_ml": total,
        "count": count,
        "breakdown": breakdown,
        "last_ts": last_ts,
    }


def today_sums(
    drinks: Iterable[dict[str, Any]],
    now: datetime,
    hour: int = 0,
    minute: int = 0,
) -> dict[str, Any]:
    """Summen über Getränke im laufenden Tracking-Tag [day_start(now), now).

    Zentrale Aggregations-Funktion für alle Plattformen (sensor, binary_sensor, …) —
    vermeidet duplizierte `window_sums(drinks, day_start(now), now)`-Aufrufe.
    Rückgabe wie `window_sums`: total_ml, count, breakdown, last_ts.
    """
    return window_sums(drinks, day_start(now, hour, minute), now)


def avg_over_window(
    readings: Iterable[dict[str, Any]],
    key: str,
    now: datetime,
    days: int = 7,
) -> float | None:
    """Durchschnitt von `key` über Messungen im Zeitfenster [now - days, now].

    Bewusst on-read berechnet (kein Reset-Job): neustart- und DST-fest, analog
    zu `today_sums`/`window_sums`. Werte mit fehlendem/None `key` und Einträge
    mit ungültigem/fehlendem `ts` werden übersprungen.
    Rückgabe: None, falls kein gültiger Wert im Fenster liegt (statt 0, um
    "keine Daten" von "Durchschnitt 0" zu unterscheiden).
    """
    start = now - timedelta(days=days)
    values: list[float] = []
    for r in readings:
        ts = _normalize_ts(r.get("ts"), now)
        if ts is None:
            continue
        if _in_window(ts, start, now, inclusive_end=True):
            val = r.get(key)
            if val is not None:
                values.append(val)
    if not values:
        return None
    return sum(values) / len(values)


def yesterday_window(now: datetime, hour: int = 0, minute: int = 0) -> tuple[datetime, datetime]:
    """Fenster des Vortags [Start(Vortag), Start(heute))."""
    this_start = day_start(now, hour, minute)
    return this_start - timedelta(days=1), this_start


def months_ago(now: datetime, months: int) -> datetime:
    """Zeitpunkt `months` Kalendermonate vor *now*.

    Kalendergenau (kein 30-Tage-Approx): der Tag wird auf die Länge des
    Zielmonats geklemmt (31.03. minus 1 Monat → 28./29.02.). Ein tz-aware
    `now` behält seine Zeitzone — das Fenster bleibt damit DST-fest.
    """
    total = now.month - 1 - int(months)
    year = now.year + total // 12
    month = total % 12 + 1
    day = min(now.day, calendar.monthrange(year, month)[1])
    return now.replace(year=year, month=month, day=day)


def _parse_ts(value: Any) -> datetime | None:
    """ISO-Zeitstempel robust parsen (ungültige/fehlende → None)."""
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


# --- Rückdatierung (REQ-HOM-120) -------------------------------------------

# Zukunfts-Toleranz: Uhren zwischen Browser und Server driften leicht; bis
# 5 Minuten "Zukunft" gilt als "jetzt" statt als Fehler.
ENTRY_TS_FUTURE_TOLERANCE = timedelta(minutes=5)

# Untergrenze: ältere Werte sind keine plausiblen Erfassungen (und würden in
# Zeitfenster-/Trend-Berechnungen nur Rauschen erzeugen).
ENTRY_TS_MIN = datetime(1900, 1, 1, tzinfo=UTC)

# Fehlertexte für einen ungültigen Zeitpunkt kommen ausschließlich aus dem
# Katalog (`build_error("invalid_ts", …)` + `exceptions.invalid_ts`) — eine
# zweite Prosa-Konstante hier wäre eine widersprüchliche Quelle (REQ-HOM-127).


def parse_entry_timestamp(
    value: Any,
    *,
    now: datetime | None = None,
    tz: tzinfo | None = None,
) -> datetime | None:
    """Nutzer-Zeitstempel (ISO 8601) validieren und lokalisieren.

    HA-frei: naive Werte werden in der übergebenen Zeitzone interpretiert
    (``tz``), sonst in der Zone von ``now`` bzw. der lokalen Systemzone. Ein
    tz-aware Wert wird in dieselbe Zone umgerechnet, damit der Rückgabewert
    einheitlich lokal (mit Offset) ist.

    Rückgabe ``None`` bei: fehlendem/nicht-String-Wert, kaputtem ISO-String,
    Zeitpunkten mehr als ``ENTRY_TS_FUTURE_TOLERANCE`` in der Zukunft und
    Werten vor ``ENTRY_TS_MIN`` (1900-01-01).
    """
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    # `fromisoformat` akzeptiert "Z" erst ab Python 3.11; defensiv normalisieren.
    if raw[-1:] in ("Z", "z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None

    reference = now if now is not None else datetime.now().astimezone()
    zone = tz or reference.tzinfo
    if zone is None:
        zone = datetime.now().astimezone().tzinfo

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=zone)
    else:
        parsed = parsed.astimezone(zone)

    # Grenzprüfung im UTC-Raum: DST-unabhängig und ohne naive/aware-Mischung.
    ts_utc = parsed.astimezone(UTC)
    ref_aware = reference if reference.tzinfo is not None else reference.replace(tzinfo=zone)
    now_utc = ref_aware.astimezone(UTC)
    if ts_utc > now_utc + ENTRY_TS_FUTURE_TOLERANCE:
        return None
    if ts_utc < ENTRY_TS_MIN:
        return None
    return parsed


def _align_tz(ts: datetime, reference: datetime) -> datetime:
    """Naive und tz-aware Zeitstempel vergleichbar machen.

    Alt-Bestände (< M-3) schrieben naive Zeitstempel, neue tz-aware. Ohne
    Angleichung würde der Vergleich `datetime` mit/ohne tzinfo einen TypeError
    werfen. Die Referenz-Zeitzone (bzw. Naivität) wird auf den Wert übertragen.
    """
    if ts.tzinfo is None and reference.tzinfo is not None:
        return ts.replace(tzinfo=reference.tzinfo)
    if ts.tzinfo is not None and reference.tzinfo is None:
        return ts.replace(tzinfo=None)
    return ts


def _normalize_ts(value: Any, reference: datetime) -> datetime | None:
    """Zentraler, HA-freier Zeitstempel-Normalisierer.

    Parst `value` defensiv (ungültige/fehlende Werte → None, werden vom
    Aufrufer übersprungen) und gleicht die Zeitzone an `reference` an:
    ein naiver Wert übernimmt die Zeitzone des übergebenen Fenster-/`now`-Werts
    (`reference.tzinfo`), ein tz-aware Wert bleibt UNVERÄNDERT. Damit ist der
    Vergleich mit einem tz-aware Fenster (z. B. aus `dt_util.now()`) auch für
    Alt-Bestand mit naiven Zeitstempeln (< M-3) ohne TypeError möglich.
    """
    ts = _parse_ts(value)
    if ts is None:
        return None
    return _align_tz(ts, reference)


def _in_window(
    ts: datetime, start: datetime, end: datetime, *, inclusive_end: bool = False
) -> bool:
    """Defensiver Fenstervergleich; unerwarteter TypeError → False.

    Prüft `start <= ts < end` (bzw. `start <= ts <= end` mit
    `inclusive_end=True`). `_normalize_ts` sollte gemischte Naivität bereits
    ausgeschlossen haben — der Try/Except ist die zweite Verteidigungslinie,
    damit ein unerwarteter Typkonflikt einen Sensor-Read nicht zum Absturz
    bringt (sondern den Eintrag still übergeht).
    """
    try:
        if inclusive_end:
            return start <= ts <= end
        return start <= ts < end
    except TypeError:
        return False


def _is_before(ts: datetime, reference: datetime) -> bool:
    """Defensiver `<`-Vergleich; unerwarteter TypeError → False."""
    try:
        return ts < reference
    except TypeError:
        return False


def partition_by_cutoff(
    items: Iterable[dict[str, Any]],
    cutoff: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Teilt Einträge in (recent, archived) anhand eines Stichtags.

    Einträge mit `ts < cutoff` wandern ins Archiv; alles ab `cutoff`
    (inklusive) sowie Einträge ohne gültigen Zeitstempel bleiben erhalten —
    unbekannte/fremde Daten werden nie stillschweigend archiviert.
    Bewusst on-read als reine Funktion (kein Reset-Job, REQ-HOM-109).
    """
    recent: list[dict[str, Any]] = []
    archived: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            recent.append(item)  # type: ignore[arg-type]
            continue
        ts = _normalize_ts(item.get("ts"), cutoff)
        if ts is None:
            recent.append(item)
            continue
        (archived if _is_before(ts, cutoff) else recent).append(item)
    return recent, archived


def drinks_csv_rows(drinks: Iterable[dict[str, Any]], person: str) -> list[list[str]]:
    """CSV-Zeilen für Getränke (Semikolon, Excel-DE-tauglich)."""
    rows = [["datum", "uhrzeit", "person", "getraenk", "menge_ml", "quelle"]]
    for d in sorted(drinks, key=lambda x: x.get("ts", "")):
        try:
            ts = datetime.fromisoformat(d["ts"])
            date_part = ts.strftime("%Y-%m-%d")
            time_part = ts.strftime("%H:%M:%S")
        except (TypeError, ValueError):
            date_part, time_part = "?", "?"
        rows.append(
            [
                date_part,
                time_part,
                person,
                str(d.get("type") or "Eigen"),
                str(int(d.get("ml", 0))),
                str(d.get("src") or ""),
            ]
        )
    return rows


def rows_to_csv_string(rows: list[list[str]]) -> str:
    """Zeilen → CSV-String mit Semikolon-Trenner."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    writer.writerows(rows)
    return buf.getvalue()


def csv_filename(kind: str, person: str, now: datetime) -> str:
    """Dateiname nach Konzept: health_o_mat_<kind>_<PERSON>_<YYYYMMDD-HHMM>.csv."""
    stamp = now.strftime("%Y%m%d-%H%M")
    safe_person = "".join(c if c.isalnum() else "_" for c in person).strip("_") or "alle"
    return f"health_o_mat_{kind}_{safe_person}_{stamp}.csv"


# --- WHO-Blutdruck-Klassifikation (REQ-HOM-001) ---
#
# Schwellen in mmHg. Beide Achsen werden separat eingestuft; die Gesamt-
# kategorie ist die HÖHERE der beiden (Vorgabe REQ-HOM-001). Grenzen sind
# inklusive Untergrenze, exklusive Obergrenze:
#     optimal     sys <120  / dia <80
#     normal      sys 120–129 / dia 80–84
#     high_normal sys 130–139 / dia 85–89
#     grade_1     sys 140–159 / dia 90–99
#     grade_2     sys 160–179 / dia 100–109
#     grade_3     sys >=180  / dia >=110
# "Hypertensive Krise" überlagert Grad 3 nur, wenn BEIDE Werte die strengen
# Grenzen überschreiten (sys >180 UND dia >120). Die AHA-Definition lautet
# sys >180 und/oder dia >120; hier bewusst konservativer, damit eine isolierte
# systolische Erhöhung (z. B. 200/90) als Grad 3 und nicht als Krise gilt.
BP_CATEGORY_OPTIMAL = "optimal"
BP_CATEGORY_NORMAL = "normal"
BP_CATEGORY_HIGH_NORMAL = "high_normal"
BP_CATEGORY_GRADE_1 = "grade_1"
BP_CATEGORY_GRADE_2 = "grade_2"
BP_CATEGORY_GRADE_3 = "grade_3"
BP_CATEGORY_CRISIS = "crisis"

# Rangfolge: höherer Rang = schwerere Kategorie ("höherer Wert zählt").
BP_CATEGORY_RANK: dict[str, int] = {
    BP_CATEGORY_OPTIMAL: 0,
    BP_CATEGORY_NORMAL: 1,
    BP_CATEGORY_HIGH_NORMAL: 2,
    BP_CATEGORY_GRADE_1: 3,
    BP_CATEGORY_GRADE_2: 4,
    BP_CATEGORY_GRADE_3: 5,
    BP_CATEGORY_CRISIS: 6,
}


def _systolic_category(value: Any) -> str | None:
    """WHO-Kategorie der systolischen Achse (None → None)."""
    if value is None:
        return None
    value = int(value)
    if value < 120:
        return BP_CATEGORY_OPTIMAL
    if value < 130:
        return BP_CATEGORY_NORMAL
    if value < 140:
        return BP_CATEGORY_HIGH_NORMAL
    if value < 160:
        return BP_CATEGORY_GRADE_1
    if value < 180:
        return BP_CATEGORY_GRADE_2
    return BP_CATEGORY_GRADE_3


def _diastolic_category(value: Any) -> str | None:
    """WHO-Kategorie der diastolischen Achse (None → None)."""
    if value is None:
        return None
    value = int(value)
    if value < 80:
        return BP_CATEGORY_OPTIMAL
    if value < 85:
        return BP_CATEGORY_NORMAL
    if value < 90:
        return BP_CATEGORY_HIGH_NORMAL
    if value < 100:
        return BP_CATEGORY_GRADE_1
    if value < 110:
        return BP_CATEGORY_GRADE_2
    return BP_CATEGORY_GRADE_3


def bp_category(systolic: Any, diastolic: Any) -> str | None:
    """WHO-Kategorie einer Blutdruckmessung (REQ-HOM-001).

    Liefert den Kategorie-Key (optimal/normal/high_normal/grade_1/grade_2/
    grade_3/crisis) oder None, wenn ein Wert fehlt — der Sensor übersetzt
    None bzw. das Fehlen jeder Messung zu `unknown`. Es zählt die höhere der
    beiden Achsen-Kategorien. `systolic`/`diastolic` dürfen int/float/str sein.
    """
    if systolic is None or diastolic is None:
        return None
    sys_val = int(systolic)
    dia_val = int(diastolic)
    if sys_val > 180 and dia_val > 120:
        return BP_CATEGORY_CRISIS
    sys_cat = _systolic_category(sys_val)
    dia_cat = _diastolic_category(dia_val)
    return max((sys_cat, dia_cat), key=lambda cat: BP_CATEGORY_RANK[cat])


# --- Trend-Metriken (REQ-HOM-002) ---

# Ab diesem Betrag (mmHg) gilt ein 7-Tage-Mittelwert-Delta als "stabil".
# Kleinere Änderungen liegen im Rauschen einzelner Messungen.
BP_TREND_STABLE_DELTA_MMHG = 2.0


def _avg_in_range(
    readings: Iterable[dict[str, Any]], key: str, start: datetime, end: datetime
) -> float | None:
    """Mittelwert von `key` in [start, end) — half-open, tz-tolerant.

    None, falls kein gültiger Wert im Fenster liegt (unterscheidet "keine
    Daten" von "Durchschnitt 0"). Alt-Bestand mit naiven Zeitstempeln wird
    an die Referenz-Zeitzone angeglichen (`_align_tz`).
    """
    values: list[float] = []
    for r in readings:
        ts = _normalize_ts(r.get("ts"), start)
        if ts is None:
            continue
        if _in_window(ts, start, end):
            val = r.get(key)
            if val is not None:
                values.append(val)
    if not values:
        return None
    return sum(values) / len(values)


def _count_valid_bp(readings: Iterable[dict[str, Any]], start: datetime, end: datetime) -> int:
    """Anzahl Messungen mit sys UND dia im Fenster [start, end)."""
    count = 0
    for r in readings:
        ts = _normalize_ts(r.get("ts"), start)
        if ts is None:
            continue
        has_both = r.get("sys") is not None and r.get("dia") is not None
        if has_both and _in_window(ts, start, end):
            count += 1
    return count


def drinks_trend(
    drinks: Iterable[dict[str, Any]],
    now: datetime,
    hour: int = 0,
    minute: int = 0,
) -> dict[str, Any] | None:
    """Trink-Trend: heutige Menge vs. Tages-Ø der Vorwoche in Prozent (on-read).

    "Vorwoche" = die sieben vollständigen Tracking-Tage unmittelbar vor dem
    laufenden Tag (gleitendes Fenster, Tagesgrenze via `daily_reset_hour`).
    Das Ø wird immer durch 7 geteilt — Tage ohne Buchung zählen als 0.
    Rückgabe: {"percent", "today_ml", "prev_week_avg_ml"} oder None, wenn der
    Vorwochen-Schnitt 0 ist (Prozentänderung gegenüber 0 ist undefiniert).
    """
    drinks = list(drinks)
    today = today_sums(drinks, now, hour, minute)
    today_start = day_start(now, hour, minute)
    window_start = today_start - timedelta(days=7)
    prev_week = window_sums(drinks, window_start, today_start)
    avg = prev_week["total_ml"] / 7
    if avg <= 0:
        return None
    percent = (today["total_ml"] - avg) / avg * 100
    return {
        "percent": round(percent, 1),
        "today_ml": today["total_ml"],
        "prev_week_avg_ml": round(avg, 1),
    }


def bp_trend(
    readings: Iterable[dict[str, Any]],
    now: datetime,
    days: int = 7,
    min_readings: int = 3,
) -> dict[str, Any] | None:
    """Blutdruck-Trend über zwei aneinandergrenzende 7-Tage-Mittelwerte.

    Vergleicht das Mittel der letzten `days` Tage mit dem der unmittelbar
    davorliegenden `days` Tage. Richtung primär aus dem systolischen Delta
    (|delta| < BP_TREND_STABLE_DELTA_MMHG → "stable"); dia-Delta ist Attribut.
    Mindestdatenschutz (REQ-HOM-002): < `min_readings` gültige Messungen
    (sys UND dia) im betrachteten Zeitraum → None (Sensor: `unknown`).
    """
    readings = list(readings)
    current_start = now - timedelta(days=days)
    previous_start = current_start - timedelta(days=days)
    if _count_valid_bp(readings, previous_start, now) < min_readings:
        return None

    sys_recent = _avg_in_range(readings, "sys", current_start, now)
    sys_previous = _avg_in_range(readings, "sys", previous_start, current_start)
    if sys_recent is None or sys_previous is None:
        return None

    dia_recent = _avg_in_range(readings, "dia", current_start, now)
    dia_previous = _avg_in_range(readings, "dia", previous_start, current_start)
    dia_delta = (
        dia_recent - dia_previous if dia_recent is not None and dia_previous is not None else None
    )

    sys_delta = sys_recent - sys_previous
    if abs(sys_delta) < BP_TREND_STABLE_DELTA_MMHG:
        direction = "stable"
    elif sys_delta > 0:
        direction = "rising"
    else:
        direction = "falling"

    return {
        "direction": direction,
        "sys_delta": round(sys_delta, 1),
        "dia_delta": round(dia_delta, 1) if dia_delta is not None else None,
        "sys_avg_recent": round(sys_recent, 1),
        "sys_avg_previous": round(sys_previous, 1),
    }


# --- Streak (REQ-HOM-003) ---


def _daily_totals_by_day(
    drinks: Iterable[dict[str, Any]], hour: int, minute: int
) -> dict[date, int]:
    """Summierte Trinkmenge je Tracking-Tag, geschlüsselt nach Kalendertag.

    Der Schlüssel ist das DATUM des Tagesbeginns (`day_start`) — bewusst ein
    reines `date` statt eines tz-aware `datetime`: über eine DST-Umstellung
    hinweg ändert sich der UTC-Offset, sodass ein schrittweises
    `+ timedelta(days=1)` auf einem aware-Wert andere Zeitpunkte träfe als die
    aus Buchungen abgeleiteten Tagesschlüssel (stiller Serienbruch). Kalender-
    tage sind davon unabhängig.
    """
    totals: dict[date, int] = {}
    for d in drinks:
        ts = _parse_ts(d.get("ts"))
        if ts is None:
            continue
        key = day_start(ts, hour, minute).date()
        totals[key] = totals.get(key, 0) + int(d.get("ml", 0) or 0)
    return totals


def goal_streak(
    drinks: Iterable[dict[str, Any]],
    daily_goal_ml: int,
    now: datetime,
    hour: int = 0,
    minute: int = 0,
) -> dict[str, int]:
    """Serie von Tagen mit erreichtem Tagesziel (REQ-HOM-003), on-read.

    `current_streak`: Anzahl aufeinanderfolgender Tracking-Tage bis heute, an
    denen das Tagesziel erreicht wurde. Der heutige, noch laufende Tag zählt nur
    mit, wenn das Ziel BEREITS erreicht ist — sonst endet die Serie gestern
    (andernfalls würde jede Serie jeden Morgen „abreißen").
    `best_streak`: längste Serie über die gesamte vorhandene Historie, ebenfalls
    on-read. Tage ohne Buchung (Lücke) brechen die Serie.

    Tagesgrenze via `day_start(now, hour, minute)` (`daily_reset_hour`) — kein
    Reset-Job, neustart- und DST-fest. Leere Historie oder Ziel <= 0 → 0/0.
    """
    goal = int(daily_goal_ml)
    if goal <= 0:
        return {"current_streak": 0, "best_streak": 0}
    totals = _daily_totals_by_day(drinks, hour, minute)
    if not totals:
        return {"current_streak": 0, "best_streak": 0}

    today = day_start(now, hour, minute).date()
    earliest = min(totals)

    # Laufende Serie: ab heute (falls Ziel erreicht) bzw. ab gestern rückwärts.
    current = 0
    cursor = today if totals.get(today, 0) >= goal else today - timedelta(days=1)
    while cursor >= earliest and totals.get(cursor, 0) >= goal:
        current += 1
        cursor -= timedelta(days=1)

    # Längste Serie über die gesamte Historie [earliest, today].
    best = 0
    run = 0
    day = earliest
    while day <= today:
        if totals.get(day, 0) >= goal:
            run += 1
            best = max(best, run)
        else:
            run = 0
        day += timedelta(days=1)

    return {"current_streak": current, "best_streak": best}


# --- Koffein (REQ-HOM-004) ---


def caffeine_today(
    drinks: Iterable[dict[str, Any]],
    now: datetime,
    hour: int = 0,
    minute: int = 0,
) -> dict[str, Any]:
    """Geschätzte Koffeinzufuhr des laufenden Tracking-Tags in mg (REQ-HOM-004).

    Nutzt das heutige Tagesfenster (`today_sums`, Tagesgrenze via
    `daily_reset_hour`) und die grobe Schätztabelle `CAFFEINE_MG_PER_100ML`
    (mg pro 100 ml). Unbekannte Typen und „Eigen" liefern 0 mg.
    Rückgabe: {"total_mg": float, "breakdown": {Typ: mg}} — der Breakdown
    enthält nur Typen mit > 0 mg (koffeinfreie Getränke bleiben außen vor).
    Bewusst on-read (kein Reset-Job), neustart- und DST-fest.
    """
    sums = today_sums(drinks, now, hour, minute)
    total_mg = 0.0
    breakdown: dict[str, float] = {}
    for drink_type, ml in sums["breakdown"].items():
        per_100 = CAFFEINE_MG_PER_100ML.get(drink_type, 0.0)
        mg = round(int(ml) * per_100 / 100.0, 1)
        if mg > 0:
            breakdown[drink_type] = mg
            total_mg += mg
    return {"total_mg": round(total_mg, 1), "breakdown": breakdown}


# --- Hydration-Pace (Konzept docs/CONCEPT-UI.md §6.3) ---

# Toleranzband um den linearen Soll-Stand, als Anteil des Tagesziels.
# |delta_ml| <= goal * PACE_TOLERANCE_RATIO gilt als "on_track".
PACE_TOLERANCE_RATIO = 0.1

# Nominale Dauer eines Tracking-Tags in Sekunden. Die Tagesgrenze
# (`daily_reset_hour`/`daily_reset_minute`) verschiebt nur den START des
# Fensters, nicht seine Länge — der Anteil ist daher verstrichene Sekunden
# geteilt durch 24 h (lineare Näherung, DST-tolerant wie `day_start`).
PACE_DAY_SECONDS = 86400.0


def hydration_pace(
    drinks: Iterable[dict[str, Any]],
    now: datetime,
    goal_ml: Any,
    hour: int = 0,
    minute: int = 0,
) -> dict[str, Any]:
    """Trink-Pace des laufenden Tracking-Tags: Ist-Stand vs. linearer Soll-Verlauf.

    HA-frei und on-read (kein Reset-Job), konsistent mit `today_sums`/
    `day_start` — neustart- und DST-fest.

    Fenster = laufender Tracking-Tag [`day_start(now, hour, minute)`, `now`).
    `expected_ml` ist der lineare Soll-Stand "gleichmäßig über den Tag"
    (`goal * Anteil des Tages`, Anteil auf [0, 1] geklemmt), `delta_ml` die
    Abweichung Ist − Soll, `forecast_ml` die Hochrechnung auf das Tagesende
    (`actual / Anteil`; darf das Ziel überschreiten).

    Rückgabe (alle Werte robust, keine Exception):
        status: "ahead" | "on_track" | "behind" | None
            None nur, wenn kein positives Ziel gesetzt ist. `goal_reached`
            ist bewusst NICHT Teil dieser Funktion — die UI-Schicht vergibt es
            aus `actual_ml >= goal_ml`.
        actual_ml: heutige Summe (`today_sums`), auch ohne Ziel berechnet.
        expected_ml: Soll-Stand, gerundet auf 1 Nachkommastelle; None ohne Ziel.
        delta_ml: actual − expected, 1 Nachkommastelle; None ohne Ziel.
        forecast_ml: Hochrechnung auf Tagesende, 1 Nachkommastelle; None ohne
            Ziel ODER exakt am Tagesbeginn (Anteil 0 → keine Division durch 0).
        percent: actual / goal * 100, 1 Nachkommastelle; 0.0 ohne Ziel.

    `goal_ml <= 0`/ungültig ⇒ kein Soll-Verlauf: status/expected/delta/forecast
    None, percent 0.0 (der Ist-Stand bleibt trotzdem erhalten).
    """
    try:
        goal = int(goal_ml)
    except (TypeError, ValueError):
        goal = 0

    actual_ml = int(today_sums(drinks, now, hour, minute)["total_ml"])

    if goal <= 0:
        return {
            "status": None,
            "actual_ml": actual_ml,
            "expected_ml": None,
            "delta_ml": None,
            "forecast_ml": None,
            "percent": 0.0,
        }

    elapsed = (now - day_start(now, hour, minute)).total_seconds()
    fraction = min(max(elapsed / PACE_DAY_SECONDS, 0.0), 1.0)
    expected = goal * fraction
    delta = actual_ml - expected
    tolerance = goal * PACE_TOLERANCE_RATIO
    if delta > tolerance:
        status = "ahead"
    elif delta < -tolerance:
        status = "behind"
    else:
        status = "on_track"

    return {
        "status": status,
        "actual_ml": actual_ml,
        "expected_ml": round(expected, 1),
        "delta_ml": round(delta, 1),
        "forecast_ml": None if fraction <= 0.0 else round(actual_ml / fraction, 1),
        "percent": round(actual_ml / goal * 100, 1),
    }


# --- Wohlbefinden-Score (REQ-HOM-112) ---


def wellbeing_score(key: Any) -> int | None:
    """Numerischer Wohlbefinden-Score (1 = schlechtester … N = bester Wert).

    Der Score ist rein abgeleitet (on-read, keine eigene Persistenz): er
    ergibt sich reihenfolgetreu aus `WELLBEING_STATES` (aufsteigende
    Qualität very_bad … great) — der 0-basierte Index + 1 ist der Score.

    Die Skala ist bewusst NICHT hartkodiert, sondern folgt der Länge der
    Zustandsliste: eine neue Stufe in `const.WELLBEING_STATES` schlägt
    automatisch durch (neuer Score = Index + 1). Die Liste wird deshalb zur
    AUFrufZEIT aus dem Modul-Global gelesen (kein Default-Argument), damit
    Tests sie monkeypatchen können.

    Unbekannter Key, fehlender Wert oder ein Nicht-String → None (HA zeigt
    `unknown`). NIEMALS 0: 0 würde den schlechtesten Wert bedeuten und den
    Verlauf verfälschen.

    Import-Richtung: `logic` → `const`; `const` importiert NICHTS aus dem
    Paket — daher keine Zirkularität. HA-frei (kein homeassistant-Import).
    """
    if not isinstance(key, str) or not key:
        return None
    for index, state in enumerate(WELLBEING_STATES):
        if state.get("key") == key:
            return index + 1
    return None


def wellbeing_key_for_score(score: Any) -> str | None:
    """Wellbeing-Key zu einem numerischen Score (1 … N).

    Der Score wird auf eine Ganzzahl gerundet; Werte außerhalb 1..N und
    nicht-numerische Eingaben liefern None. Die Skala folgt derselben
    Reihenfolge wie `wellbeing_score` (Index + 1).
    """
    if isinstance(score, bool):
        return None
    if isinstance(score, float) and not score.is_integer():
        return None
    try:
        value = int(score)
    except (TypeError, ValueError):
        return None
    if value < 1 or value > len(WELLBEING_STATES):
        return None
    return WELLBEING_STATES[value - 1].get("key")


# Erlaubte Bildtypen für eigene Wellbeing-Bilder. Bewusst klein gehalten:
# die URL landet als <img src> im Frontend, also nur harmlose Bildformate.
_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
_IMAGE_DATA_PREFIXES = (
    "data:image/png;base64,",
    "data:image/jpeg;base64,",
    "data:image/jpg;base64,",
    "data:image/webp;base64,",
)


def normalize_wellbeing_image(value: Any) -> str | None:
    """Bild-Referenz defensiv normalisieren (None = keine/ungültige Angabe).

    Akzeptiert:
    - absolute HTTP(S)-URLs,
    - absolute Pfade wie ``/local/wellbeing/1.png``,
    - relative Dateinamen; diese werden zu ``/local/<name>`` (HA-www).
    - Base64-Data-URIs für PNG/JPEG/WebP.

    Abgelehnt werden leere Werte, ``javascript:``/``file:``/``data:``-URIs mit
    fremdem MIME-Typ sowie Pfade ohne erlaubte Bild-Endung.
    """
    if not isinstance(value, str):
        return None
    ref = value.strip()
    if not ref:
        return None
    lowered = ref.lower()
    if lowered.startswith("data:"):
        return ref if lowered.startswith(_IMAGE_DATA_PREFIXES) else None
    if lowered.startswith(("javascript:", "vbscript:", "file:")):
        return None
    if lowered.startswith("//"):
        return None
    if lowered.startswith(("http://", "https://")):
        base = lowered.split("?", 1)[0].split("#", 1)[0]
        return ref if base.endswith(_IMAGE_EXTENSIONS) else None
    if ".." in ref.replace("\\", "/").split("/"):
        return None
    if not lowered.startswith("/"):
        if lowered.startswith("local/"):
            ref = f"/{ref}"
        else:
            ref = f"/local/{ref.lstrip('/')}"
        lowered = ref.lower()
    base = lowered.split("?", 1)[0].split("#", 1)[0]
    if not base.endswith(_IMAGE_EXTENSIONS):
        return None
    return ref


def normalize_wellbeing_images(value: Any) -> dict[str, str]:
    """Options-Mapping ``{key: bild}`` auf gültige Keys + Bild-Refs reduzieren."""
    if not isinstance(value, dict):
        return {}
    valid_keys = {state.get("key") for state in WELLBEING_STATES}
    out: dict[str, str] = {}
    for key, raw in value.items():
        if key not in valid_keys:
            continue
        image = normalize_wellbeing_image(raw)
        if image:
            out[key] = image
    return out


def wellbeing_scale(images: Any = None) -> list[dict[str, Any]]:
    """Kanonische Wellbeing-Skala inkl. optionaler eigener Bilder.

    Liefert frische Dicts (keine geteilten Referenzen auf ``const``), damit
    Aufrufer die Liste gefahrlos an das Frontend weitergeben können.
    ``image`` ist ``None``, wenn für den Key kein (gültiges) Bild konfiguriert
    ist — das Frontend fällt dann auf das Emoji zurück.
    """
    normalized = normalize_wellbeing_images(images)
    return [
        {
            "key": state["key"],
            "label": state["label"],
            "emoji": state["emoji"],
            "icon": state["icon"],
            "image": normalized.get(state["key"]),
            "score": index + 1,
        }
        for index, state in enumerate(WELLBEING_STATES)
    ]


# --- Korrigierbarkeit / Audit (REQ-HOM-115) --------------------------------


def audit_limit_from_options(options: Any) -> int:
    """Audit-Cap aus den Entry-Options (HA-frei, defensiv).

    Vertrag:
    - fehlend/``None``/nicht-numerisch/negativ → ``DEFAULT_AUDIT_LIMIT``
    - ``0`` = unbegrenzt (bewusst KEIN Default-Ersatz)
    - Werte über ``MAX_AUDIT_LIMIT`` werden auf das Maximum begrenzt
    - Booleans gelten als ungültig (``True`` ist keine Zahl 1)

    ``options`` darf ``None`` oder ein beliebiger Nicht-Mapping-Wert sein
    (z. B. ein Mock/Fake in Tests) — dann greift der Default.
    """
    if not isinstance(options, Mapping):
        return DEFAULT_AUDIT_LIMIT
    raw = options.get(AUDIT_LIMIT_OPTION)
    if raw is None or isinstance(raw, bool):
        return DEFAULT_AUDIT_LIMIT
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_AUDIT_LIMIT
    if value < 0:
        return DEFAULT_AUDIT_LIMIT
    return min(value, MAX_AUDIT_LIMIT)


# --- Symptome (REQ-HOM-136) -------------------------------------------------

# Kanonisches Verlaufsziel der Symptome (Store-Liste `symptom_entries`).
HISTORY_KIND_SYMPTOMS: str = "symptoms"

# Lookup der Katalog-Symptome: stabil, unveränderlich, wird nie mutiert.
_SYMPTOM_CATALOG: dict[str, dict] = {entry["key"]: entry for entry in SYMPTOMS}


def symptom_active_hours_from_options(options: Any) -> int:
    """Aktivitätsfenster (Stunden) aus den Entry-Options (HA-frei, defensiv).

    Vertrag: fehlend/``None``/nicht-numerisch/Boolean → Default (12); Werte
    außerhalb 1…72 werden auf die Grenzen geklemmt (nie ein Fehler — die Option
    ist reine Anzeige-/Ableitungslogik). ``options`` darf ``None`` sein.
    """
    if not isinstance(options, Mapping):
        return DEFAULT_SYMPTOM_ACTIVE_HOURS
    raw = options.get(OPTION_SYMPTOM_ACTIVE_HOURS)
    if raw is None or isinstance(raw, bool):
        return DEFAULT_SYMPTOM_ACTIVE_HOURS
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_SYMPTOM_ACTIVE_HOURS
    return max(MIN_SYMPTOM_ACTIVE_HOURS, min(value, MAX_SYMPTOM_ACTIVE_HOURS))


def _slugify_symptom_name(name: str) -> str:
    """Freitext-Symptom-Name -> stabiler Slug (ASCII, `[a-z0-9_]`).

    Bewusst einfach (YAGNI): der Slug landet in Store-Daten/History/CSV, aber
    **nicht** in `unique_id`s (es gibt keine Entity pro Symptom).
    """
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return slug or "symptom"


# Umlaut-/Sonderzeichen-Normalisierung für den Freitext-Vergleich. Wird auch
# vom Freitext-Parser benutzt (eine Quelle, keine zweite Variante).
_UMLAUT_MAP = str.maketrans(
    {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "ß": "ss",
        "Ä": "ae",
        "Ö": "oe",
        "Ü": "ue",
    }
)


def normalize_symptom_text(value: Any) -> str:
    """Such-Normalform: lowercase, Umlaute aufgelöst, Nicht-Alnum → Leerzeichen."""
    text = str(value or "").translate(_UMLAUT_MAP).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _previous_symptom_keys(previous: Any) -> dict[str, str]:
    """``stripped name -> key`` aus bereits gespeicherten Custom-Symptomen."""
    keys: dict[str, str] = {}
    if not isinstance(previous, list):
        return keys
    for item in previous:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        key = str(item.get("key") or "").strip().lower()
        if name and key:
            keys.setdefault(name, key)
    return keys


def normalize_symptom_custom(raw: Any, previous: Any = None) -> list[dict]:
    """`entry.options["symptom_custom"]` normalisieren (HA-frei).

    Jeder Eintrag erhält einen stabilen `key` (Slug aus `name`; Kollision mit
    einem Katalog-Key ODER einem bereits vergebenen Custom-Key dieses Aufrufs
    wird mit `_2`/`_3`/… suffixiert — Reihenfolge bleibt stabil). `previous`
    schützt den `key` gegen Fremd-Client-Drift (ein Eintrag ohne `key`, dessen
    `name` exakt einem gespeicherten Symptom entspricht, erbt dessen `key`);
    ein explizit gesendeter `key` gewinnt immer. Unbrauchbare Einträge (kein
    `name`) werden übersprungen — kein Absturz bei Teil-Murks aus Alt-Options.
    """
    if not isinstance(raw, list):
        return []
    inherited = _previous_symptom_keys(previous)
    used_keys: set[str] = set(_SYMPTOM_CATALOG)
    result: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        explicit_key = str(item.get("key") or "").strip().lower()
        base_key = explicit_key or inherited.get(name) or _slugify_symptom_name(name)
        key = base_key
        suffix = 2
        while key in used_keys:
            key = f"{base_key}_{suffix}"
            suffix += 1
        used_keys.add(key)
        icon = str(item.get("icon") or "").strip() or "mdi:circle-outline"
        result.append({"key": key, "name": name, "icon": icon})
    return result


def effective_symptoms(custom: Any = None) -> dict[str, dict]:
    """Katalog- + Custom-Symptome zu EINER Lookup-Struktur mergen.

    Jeder Wert trägt `is_custom`; Custom-Symptome können Katalog-Keys nie
    überschreiben (`normalize_symptom_custom` garantiert das bereits).
    """
    symptoms: dict[str, dict] = {
        key: {**definition, "is_custom": False} for key, definition in _SYMPTOM_CATALOG.items()
    }
    for custom_entry in normalize_symptom_custom(custom):
        symptoms[custom_entry["key"]] = {
            "key": custom_entry["key"],
            "name_de": custom_entry["name"],
            "name_en": custom_entry["name"],
            "name": custom_entry["name"],
            "icon": custom_entry["icon"],
            "is_custom": True,
        }
    return symptoms


def normalize_symptom_hidden(raw: Any, custom: Any = None) -> list[str]:
    """`entry.options["symptom_hidden"]` normalisieren (HA-frei).

    Nur Keys, die im effektiven Katalog (Katalog + Custom) existieren, in
    stabiler Katalog-Reihenfolge und ohne Duplikate. Unbekannte/entfernte Keys
    fallen still weg — das Muster von `normalize_lab_hidden_categories`.
    """
    if not isinstance(raw, list):
        return []
    symptoms = effective_symptoms(custom)
    wanted = {str(item).strip() for item in raw if str(item).strip()}
    return [key for key in symptoms if key in wanted]


def normalize_symptom_favorites(raw: Any, custom: Any = None) -> list[str]:
    """`entry.options["symptom_favorites"]` normalisieren (HA-frei).

    Wie `normalize_symptom_hidden`, aber die REIHENFOLGE bleibt erhalten: die
    Liste ist eine Priorisierung des Nutzers, kein Set. Duplikate fallen raus.
    """
    if not isinstance(raw, list):
        return []
    symptoms = effective_symptoms(custom)
    favorites: list[str] = []
    for item in raw:
        key = str(item).strip()
        if key in symptoms and key not in favorites:
            favorites.append(key)
    return favorites


def symptom_picker_options(
    custom: Any = None,
    hidden: Any = None,
    favorites: Any = None,
) -> list[str]:
    """Keys, die der Picker anbietet: Favoriten zuerst, Hidden raus.

    Das ist eine **Anzeige**-Sicht, keine Auflösungs-Sicht: `hidden` filtert
    nur die Auswahl. `resolve_symptom*` und `effective_symptoms` ignorieren
    beide Optionen bewusst, damit vorhandene Historien-Einträge ihren Namen
    behalten und Automationen mit `add_symptom` weiter funktionieren.
    """
    symptoms = effective_symptoms(custom)
    hidden_set = set(normalize_symptom_hidden(hidden, custom))
    visible = [key for key in symptoms if key not in hidden_set]
    pinned = [
        key for key in normalize_symptom_favorites(favorites, custom) if key not in hidden_set
    ]
    ordered = pinned + [key for key in visible if key not in pinned]
    # Hiding EVERY symptom must not produce an empty select: Home Assistant
    # rejects a `current_option` that is not in `options`, and a select without
    # options is not operable at all. In that degenerate case the picker falls
    # back to the full catalog (still ordered), so the entity stays valid.
    return ordered or list(symptoms)


def _symptom_names(key: str, definition: Mapping[str, Any]) -> set[str]:
    """Alle Such-Normalformen eines Symptoms (Key, Namen, Aliase)."""
    names = {
        normalize_symptom_text(key),
        normalize_symptom_text(definition.get("name_de")),
        normalize_symptom_text(definition.get("name_en")),
        normalize_symptom_text(definition.get("name")),
    }
    aliases = definition.get("aliases")
    if isinstance(aliases, (list, tuple)):
        names.update(normalize_symptom_text(alias) for alias in aliases)
    names.discard("")
    return names


def match_symptom_candidates(text: Any, symptoms: Mapping[str, dict]) -> list[str]:
    """Alle Symptom-Keys, deren Key/Name/Alias zur Such-Normalform passt.

    Mehr als ein Treffer = mehrdeutig (z. B. zwei Custom-Symptome mit gleichem
    Namen). Der Aufrufer meldet dann `symptom_ambiguous` statt willkürlich zu
    wählen. HA-frei und die einzige Matching-Regel (auch der Freitext-Parser
    nutzt sie — keine zweite Variante).
    """
    wanted = normalize_symptom_text(text)
    if not wanted:
        return []
    return [
        key for key, definition in symptoms.items() if wanted in _symptom_names(key, definition)
    ]


def resolve_symptom_candidates(raw_key: Any, custom: Any = None) -> list[str]:
    """Alle Kandidaten zu `raw_key` (leer = kein Treffer).

    Trennt "unbekannt" (leere Liste) von "mehrdeutig" (>1), damit die
    Aufrufer den korrekten Katalog-Code melden können.
    """
    if raw_key is None:
        return []
    symptoms = effective_symptoms(custom)
    text = str(raw_key).strip()
    if not text:
        return []
    if text.lower() in symptoms:
        return [text.lower()]
    return match_symptom_candidates(text, symptoms)


def resolve_symptom(raw_key: Any, custom: Any = None) -> tuple[str, dict] | None:
    """Symptom-Schlüssel auflösen: Key -> Katalog/Custom-Name/Alias -> Slug.

    `None` = kein Treffer. Es wird **nie** automatisch ein Custom-Symptom
    angelegt (gleiche Regel wie `resolve_lab_marker`). Bei Mehrdeutigkeit
    gewinnt der explizite Key; ein mehrdeutiger Name liefert `None` (der
    Aufrufer meldet dann `symptom_ambiguous` statt willkürlich zu wählen).
    """
    if raw_key is None:
        return None
    symptoms = effective_symptoms(custom)
    text = str(raw_key).strip()
    if not text:
        return None
    direct = text.lower()
    if direct in symptoms:
        return direct, symptoms[direct]
    candidates = match_symptom_candidates(text, symptoms)
    if len(candidates) == 1:
        return candidates[0], symptoms[candidates[0]]
    return None


def symptom_days_affected(
    entries: Iterable[dict[str, Any]],
    now: datetime,
    days: int = 30,
) -> int:
    """Anzahl unterschiedlicher Kalendertage mit mindestens einer Episode."""
    start = now - timedelta(days=days)
    affected: set[date] = set()
    for item in _symptom_events(entries):
        ts = _normalize_ts(item.get("ts"), now)
        if ts is None or not (start <= ts <= now):
            continue
        if _intensity(item) <= 0:
            continue
        affected.add(ts.date())
    return len(affected)


def symptom_picker_key(inputs: Any, symptoms: Mapping[str, dict]) -> str:
    """Aktuell gewähltes Symptom aus `store.inputs["symptom_picker"]`.

    Fällt auf das erste Katalog-Symptom zurück, wenn nichts (mehr) gültig
    gewählt ist — die Entity bleibt damit immer bedienbar.
    """
    if isinstance(inputs, Mapping):
        raw = str(inputs.get("symptom_picker") or "")
        if raw in symptoms:
            return raw
    return next(iter(symptoms), "")


def _intensity(item: Mapping[str, Any]) -> int:
    """Defensive Intensitäts-Lesung: fehlend/kaputt/Boolean → 0, geklemmt."""
    raw = item.get("intensity")
    if raw is None or isinstance(raw, bool):
        return 0
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return 0
    return max(0, min(value, SYMPTOM_INTENSITY_MAX))


def _symptom_events(entries: Any) -> list[dict]:
    """Nur Dict-Ereignisse aus einer Symptom-Liste (defensiv)."""
    if not isinstance(entries, (list, tuple)):
        return []
    return [item for item in entries if isinstance(item, dict)]


def _symptom_day_points(
    entries: Iterable[dict[str, Any]], start: datetime, end: datetime
) -> dict[str, Any]:
    """Belastungspunkte im Fenster [start, end): Summe der Intensitäten."""
    load = 0
    episodes = 0
    max_intensity = 0
    by_symptom: dict[str, int] = {}
    for item in entries:
        ts = _normalize_ts(item.get("ts"), start)
        if ts is None or not _in_window(ts, start, end):
            continue
        intensity = _intensity(item)
        if intensity <= 0:
            # Explizites "beendet": weder Episode noch Belastung.
            continue
        key = str(item.get("symptom_key") or "")
        load += intensity
        episodes += 1
        max_intensity = max(max_intensity, intensity)
        if key:
            by_symptom[key] = by_symptom.get(key, 0) + intensity
    return {
        "load": load,
        "episodes": episodes,
        "max_intensity": max_intensity,
        "by_symptom": by_symptom,
    }


def symptom_day_load(
    entries: Iterable[dict[str, Any]],
    now: datetime,
    hour: int = 0,
    minute: int = 0,
) -> dict[str, Any]:
    """Tagesbelastung im laufenden Tracking-Tag [day_start(now), now).

    `load` = Summe der Intensitäten (Belastungspunkte, ohne Einheit) —
    bewusst KEINE Schein-Präzision wie "Intensität × Minuten", weil D2 keine
    Dauer erfasst. `intensity == 0` zählt weder als Episode noch als Last.
    """
    return _symptom_day_points(entries, day_start(now, hour, minute), now)


def symptom_trend(
    entries: Iterable[dict[str, Any]],
    now: datetime,
    days: int = 7,
    min_active_days: int = 3,
) -> dict[str, Any] | None:
    """Trend der Tagesbelastung: letzte `days` Tage vs. die `days` davor.

    Mindestdaten-Schutz (Muster `bp_trend`): weniger als `min_active_days`
    belastete Tage im **Vergleichs**zeitraum → `None` (Sensor `unknown`), damit
    ein einzelner Eintrag keine Prozentaussage erzeugt. Ist die Ø-Belastung des
    Vorzeitraums 0, ist die Prozentänderung undefiniert → ebenfalls `None`
    (gleiche Regel wie `drinks_trend`).
    """
    events = _symptom_events(entries)
    # Guard: `days` divides the sums below. Both callers use the default 7, but
    # a zero/negative value would raise ZeroDivisionError inside a sensor read.
    if not isinstance(days, int) or days <= 0:
        return None
    recent_start = now - timedelta(days=days)
    previous_start = recent_start - timedelta(days=days)

    previous_days: set[date] = set()
    previous_load = 0
    for item in events:
        ts = _normalize_ts(item.get("ts"), now)
        if ts is None:
            continue
        if previous_start <= ts < recent_start:
            intensity = _intensity(item)
            if intensity > 0:
                previous_load += intensity
                previous_days.add(ts.date())
    if len(previous_days) < min_active_days:
        return None

    recent_load = 0
    for item in events:
        ts = _normalize_ts(item.get("ts"), now)
        if ts is None:
            continue
        if recent_start <= ts <= now:
            intensity = _intensity(item)
            if intensity > 0:
                recent_load += intensity

    avg_recent = recent_load / days
    avg_previous = previous_load / days
    if avg_previous <= 0:
        return None
    percent = (avg_recent - avg_previous) / avg_previous * 100
    return {
        "percent": round(percent, 1),
        "avg_recent": round(avg_recent, 2),
        "avg_previous": round(avg_previous, 2),
    }


def symptom_active(
    entries: Iterable[dict[str, Any]],
    now: datetime,
    window_hours: int = DEFAULT_SYMPTOM_ACTIVE_HOURS,
) -> list[dict[str, Any]]:
    """Gerade aktive Symptome (D7: explizites Ende ODER automatisches Auslaufen).

    Je `symptom_key` zählt der **letzte** Eintrag: `intensity == 0` beendet das
    Symptom sofort; sonst ist es aktiv, solange `now - ts <= window_hours`.
    Das Auslaufen ist eine reine Leseregel — es wird nichts geschrieben.
    Rückgabe nach Intensität absteigend, dann `since` absteigend.

    `expires_at` = `ts + window_hours` macht die Regel in der UI erklärbar.
    """
    try:
        hours = int(window_hours)
    except (TypeError, ValueError):
        hours = DEFAULT_SYMPTOM_ACTIVE_HOURS
    hours = max(MIN_SYMPTOM_ACTIVE_HOURS, min(hours, MAX_SYMPTOM_ACTIVE_HOURS))
    window = timedelta(hours=hours)

    latest: dict[str, tuple[datetime, dict[str, Any]]] = {}
    for item in _symptom_events(entries):
        ts = _normalize_ts(item.get("ts"), now)
        if ts is None:
            continue
        key = str(item.get("symptom_key") or "")
        if not key:
            continue
        current = latest.get(key)
        if current is None or ts >= current[0]:
            latest[key] = (ts, item)

    active: list[dict[str, Any]] = []
    for key, (ts, item) in latest.items():
        intensity = _intensity(item)
        if intensity <= 0:
            continue
        # A timestamp beyond "now + tolerance" is not "active since", it is a
        # data error: `now - ts` is negative, so the expiry test below would
        # pass and the symptom would count as active BEFORE it happened. The
        # write paths reject such values (ENTRY_TS_FUTURE_TOLERANCE), but an
        # imported/restored backup bypasses them.
        if ts > now + ENTRY_TS_FUTURE_TOLERANCE:
            continue
        if now - ts > window:
            continue
        active.append(
            {
                "key": key,
                "intensity": intensity,
                "since": item.get("ts"),
                "note": item.get("note"),
                "expires_at": (ts + window).isoformat(),
            }
        )
    # Sort on the PARSED timestamp, never on the raw string: ISO strings with
    # different offsets ("…+01:00" vs "…Z") do not order lexicographically by
    # instant, so a string sort would rank a newer entry below an older one.
    active.sort(key=lambda entry: _parse_ts(entry["since"]) or now, reverse=True)
    active.sort(key=lambda entry: entry["intensity"], reverse=True)
    return active


def symptom_frequency(
    entries: Iterable[dict[str, Any]],
    now: datetime,
    days: int = 30,
) -> dict[str, dict[str, int]]:
    """Häufigkeit je Symptom: Episoden und betroffene Kalendertage.

    `episodes` = Einträge mit `intensity > 0` im Fenster `[now - days, now]`,
    `days` = Anzahl unterschiedlicher Kalendertage mit mindestens einer Episode.
    """
    start = now - timedelta(days=days)
    result: dict[str, dict[str, Any]] = {}
    for item in _symptom_events(entries):
        ts = _normalize_ts(item.get("ts"), now)
        if ts is None or not (start <= ts <= now):
            continue
        intensity = _intensity(item)
        if intensity <= 0:
            continue
        key = str(item.get("symptom_key") or "")
        if not key:
            continue
        bucket = result.setdefault(key, {"episodes": 0, "days": set()})
        bucket["episodes"] += 1
        # Group by the LOCAL calendar day of the reader, not by `ts.date()`:
        # `ts.date()` keeps the offset the entry was WRITTEN with, so the same
        # local day counted twice when one entry used "…Z" and another
        # "…+01:00" (e.g. 23:30Z and 00:30+01:00 are both 00:30 local). Two
        # episodes on one day would be reported as two distinct days.
        local_ts = ts.astimezone(now.tzinfo) if now.tzinfo is not None else ts
        bucket["days"].add(local_ts.date())
    return {
        key: {"episodes": bucket["episodes"], "days": len(bucket["days"])}
        for key, bucket in result.items()
    }


# Laborwerte als eigenes Verlaufsziel (REQ-HOM-122). Bewusst NICHT in
# `REMOVE_LAST_METHOD_BY_KIND`: ein globales "letzter Laborwert" wäre
# mehrdeutig — das Undo ist marker-spezifisch (`remove_last_lab_reading`).
HISTORY_KIND_LAB: str = "lab_values"

# Kanonische Korrektur-Ziele (Store-Listen + Methoden je Ziel).
HISTORY_KINDS: tuple[str, ...] = (
    "drinks",
    "blood_pressure",
    "wellbeing",
    HISTORY_KIND_SYMPTOMS,
    HISTORY_KIND_LAB,
)

# Kanonisches Ziel → Store-Listenname (Rohlisten, inkl. voided Einträge).
HISTORY_LIST_BY_KIND: dict[str, str] = {
    "drinks": "drinks",
    "blood_pressure": "readings",
    "wellbeing": "wellbeing_entries",
    HISTORY_KIND_SYMPTOMS: "symptom_entries",
    HISTORY_KIND_LAB: "lab_readings",
}

# Kanonisches Ziel → Store-Methoden (ein Name, kein Zweitweg in der API).
VOID_METHOD_BY_KIND: dict[str, str] = {
    "drinks": "void_drink",
    "blood_pressure": "void_reading",
    "wellbeing": "void_wellbeing",
    HISTORY_KIND_SYMPTOMS: "void_symptom",
    HISTORY_KIND_LAB: "void_lab_reading",
}
RESTORE_METHOD_BY_KIND: dict[str, str] = {
    "drinks": "restore_drink",
    "blood_pressure": "restore_reading",
    "wellbeing": "restore_wellbeing",
    HISTORY_KIND_SYMPTOMS: "restore_symptom",
    HISTORY_KIND_LAB: "restore_lab_reading",
}
REMOVE_LAST_METHOD_BY_KIND: dict[str, str] = {
    "drinks": "remove_last_drink",
    "blood_pressure": "remove_last_reading",
    "wellbeing": "remove_last_wellbeing",
    HISTORY_KIND_SYMPTOMS: "remove_last_symptom",
}

_KIND_ALIASES: dict[str, str] = {
    "drink": "drinks",
    "drinks": "drinks",
    "blood_pressure": "blood_pressure",
    # Toleranter Alias: der Store führt Messungen intern als `readings`.
    "reading": "blood_pressure",
    "readings": "blood_pressure",
    "wellbeing": "wellbeing",
    "wellbeing_entries": "wellbeing",
    # Symptome (REQ-HOM-136): kanonisch `symptoms`, Store-Liste `symptom_entries`.
    "symptom": HISTORY_KIND_SYMPTOMS,
    "symptoms": HISTORY_KIND_SYMPTOMS,
    "symptom_entries": HISTORY_KIND_SYMPTOMS,
    # Laborwerte (REQ-HOM-122): `normalize_history_kind` löst ausschließlich
    # über dieses Dict auf — ohne die Aliase bliebe `kind=lab_values` unbekannt.
    "lab_value": HISTORY_KIND_LAB,
    "lab_values": HISTORY_KIND_LAB,
    "lab_readings": HISTORY_KIND_LAB,
}


def normalize_history_kind(kind: Any) -> str | None:
    """Freies ``kind`` → kanonisches Korrektur-Ziel (``None`` = unbekannt).

    Anders als ``ws_api.normalize_undo_kind`` gibt es hier KEINEN
    Leer-Default: ``void_entry``/``restore_entry``/``list_history`` brauchen
    ein explizites Ziel, sonst wäre eine Löschung mehrdeutig.
    """
    if not isinstance(kind, str):
        return None
    return _KIND_ALIASES.get(kind.strip().lower())


# --- Laborwerte: Marker-Auflösung + Einheiten-Konvertierung (REQ-HOM-122) ---


def _slugify_lab_marker_name(name: str) -> str:
    """Freitext-Marker-Name -> slug (ASCII, Kleinbuchstaben, Unterstriche).

    Einfache, bewusst nicht-internationalisierte Normalisierung (YAGNI) —
    ausreichend für die Admin-Eingabe eines Custom-Marker-Namens.
    """
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return slug or "marker"


#: Superscript-Ziffern -> ASCII (Exponenten in Einheiten wie ``10¹²/L``).
_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")

#: ``10¹²``/``×10⁹`` -> ``10^12``/``10^9`` (VOR ``NFKC``, siehe ``_norm_unit``).
_SUPERSCRIPT_EXPONENT_RE = re.compile(r"[×xX]?\s*10([⁰¹²³⁴⁵⁶⁷⁸⁹]+)")

#: ASCII ``u`` als Mikro-Präfix — nur vor einer bekannten Mikro-Einheit.
_MICRO_PREFIX_RE = re.compile(r"(?<![a-z])u(?=(?:mol|kat|g|l)\b)")


def _norm_unit(value: Any) -> str:
    """Einheiten-Vergleich case-/whitespace-/kompatibilitäts-insensitiv (HA-frei).

    ``NFKC`` faltet typografische Varianten derselben Einheit auf dieselbe Form —
    insbesondere ``µ`` (U+00B5, Mikro-Zeichen) auf ``μ`` (U+03BC, griechisches My),
    wie es Labor-CSVs aus Fremdsystemen liefern. Betrifft ausschließlich den
    VERGLEICH; gespeichert/angezeigt wird weiterhin die kanonische Einheit.

    REQ-HOM-133 (#73): Zusätzlich toleriert der Vergleich

    * ASCII ``u`` als Mikro-Präfix (``umol/L`` ≡ ``µmol/L`` ≡ ``μmol/L``) —
      aber NUR vor einer bekannten Mikro-Einheit, damit ``U/l`` (Enzym-Einheit)
      nicht zu ``µ/l`` wird;
    * Superscript-Exponenten (``10¹²/L`` ≡ ``10^12/L``, ``×10⁹/L`` ≡
      ``10^9/L``); die Umformung läuft VOR ``NFKC``, weil NFKC die
      Superscript-Ziffern zu nackten Ziffern faltet (``10¹²`` → ``1012``);
    * ``Prozent`` als Schreibweise von ``%``.
    """
    text = str(value if value is not None else "").strip()
    text = _SUPERSCRIPT_EXPONENT_RE.sub(
        lambda match: "10^" + match.group(1).translate(_SUPERSCRIPT_DIGITS), text
    )
    text = unicodedata.normalize("NFKC", text).strip().lower()
    text = _MICRO_PREFIX_RE.sub("μ", text)
    return text.replace("prozent", "%")


def _previous_marker_keys(previous: Any) -> dict[str, str]:
    """``stripped name -> key`` from already persisted markers (first hit wins)."""
    keys: dict[str, str] = {}
    if not isinstance(previous, list):
        return keys
    for item in previous:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        key = str(item.get("key") or "").strip().lower()
        if name and key:
            keys.setdefault(name, key)
    return keys


def _collect_alt_unit(
    target: dict[str, float],
    seen: set[str],
    canonical_unit: str,
    raw_unit: Any,
    raw_factor: Any,
) -> None:
    """Ein (Einheit, Faktor)-Paar prüfen und ggf. in *target* aufnehmen (§5.4).

    Ungültige Paare fallen einzeln weg (kein Abbruch): leere Einheit,
    Selbstumrechnung auf die kanonische Einheit, Duplikat nach `_norm_unit`
    (erster Key gewinnt) oder ein Faktor, der nicht positiv/endlich ist.
    """
    unit_text = str(raw_unit if raw_unit is not None else "").strip()
    if not unit_text:
        return
    normalized = _norm_unit(unit_text)
    # Selbstumrechnung mit Faktor 1 ist kein Alt-Paar.
    if not normalized or normalized == _norm_unit(canonical_unit):
        return
    # Duplikate nach Normalisierung kollabieren auf den ERSTEN Key.
    if normalized in seen:
        return
    try:
        factor = float(raw_factor)
    except (TypeError, ValueError):
        return
    if not math.isfinite(factor) or factor <= 0:
        return
    seen.add(normalized)
    target[unit_text] = factor


def normalize_lab_custom_markers(raw: Any, previous: Any = None) -> list[dict]:
    """`entry.options["lab_custom_markers"]` normalisieren (HA-frei, §2.2).

    Jeder Eintrag erhält einen stabilen `key` (slugify aus `name`, bei
    Kollision mit einem Katalog-Key ODER einem bereits vergebenen Custom-Key
    dieses Aufrufs mit `_2`/`_3`/... suffixiert — Reihenfolge bleibt stabil).
    Unbrauchbare Einträge (kein `name`/`unit`) werden übersprungen, kein
    Absturz bei Teil-Murks aus altem Options-Bestand.

    REQ-HOM-130: `previous` schützt den `key` gegen Fremd-Client-Drift (A-2) —
    ein Eintrag ohne `key`, dessen `name` exakt einem gespeicherten Marker
    entspricht, erbt dessen `key` statt neu geslugt zu werden (der `key` ist
    Teil der `unique_id`). Ein explizit gesendeter `key` gewinnt immer.
    A-1: eine `category` außerhalb von `LAB_CATEGORIES` fällt auf `other`.
    """
    if not isinstance(raw, list):
        return []
    inherited = _previous_marker_keys(previous)
    known_categories = {category["key"] for category in LAB_CATEGORIES}
    used_keys: set[str] = set(LAB_MARKERS.keys())
    result: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        unit = str(item.get("unit") or "").strip()
        if not name or not unit:
            continue
        explicit_key = str(item.get("key") or "").strip().lower()
        if explicit_key:
            base_key = explicit_key
        else:
            base_key = inherited.get(name) or _slugify_lab_marker_name(name)
        key = base_key
        suffix = 2
        while key in used_keys:
            key = f"{base_key}_{suffix}"
            suffix += 1
        used_keys.add(key)

        category = str(item.get("category") or "").strip().lower()
        if category not in known_categories:
            category = LAB_CATEGORY_OTHER
        entry: dict[str, Any] = {"key": key, "name": name, "category": category, "unit": unit}
        for bound in ("ref_min", "ref_max"):
            if item.get(bound) is not None:
                try:
                    entry[bound] = float(item[bound])
                except (TypeError, ValueError):
                    pass
        alt_units: dict[str, float] = {}
        seen_alt_units: set[str] = set()

        # Neu: `alt_units`-Map (gewinnt pro Einheit).
        raw_alt_units = item.get("alt_units")
        if isinstance(raw_alt_units, Mapping):
            for raw_unit, raw_factor in raw_alt_units.items():
                _collect_alt_unit(alt_units, seen_alt_units, unit, raw_unit, raw_factor)
        # Legacy `alt_unit` bleibt lesbar und füllt nur fehlende Keys.
        legacy_alt_unit = item.get("alt_unit")
        if isinstance(legacy_alt_unit, Mapping):
            _collect_alt_unit(
                alt_units,
                seen_alt_units,
                unit,
                legacy_alt_unit.get("unit"),
                legacy_alt_unit.get("factor_to_canonical"),
            )
        # Gespeichert wird ausschließlich die Map — `alt_unit` wird nie mehr
        # geschrieben (§5.4 Nr. 4); bestehende Einträge formen sich idempotent um.
        if alt_units:
            entry["alt_units"] = alt_units
        # REQ-HOM-133/B3: Custom-Marker dürfen die Einheiten-Pflicht selbst
        # setzen. Default False — bestehende Marker bleiben unverändert (der
        # Key wird nur bei `True` geschrieben, damit der Bestands-Shape stabil
        # bleibt).
        if item.get("require_explicit_unit") is True:
            entry["require_explicit_unit"] = True
        result.append(entry)
    return result


def effective_lab_markers(custom_markers: Any = None) -> dict[str, dict]:
    """Katalog- + Custom-Marker zu EINER einheitlichen Lookup-Struktur mergen.

    Jeder Wert trägt `is_custom` — das entscheidet in sensor.py/ws_api.py, ob
    `translation_key` (Katalog) oder der nutzervergebene `name` (Custom)
    verwendet wird (§4 der Spec). Custom-Marker können nie einen Katalog-Key
    überschreiben (normalize_lab_custom_markers garantiert das bereits).
    """
    markers: dict[str, dict] = {
        key: {**definition, "is_custom": False} for key, definition in LAB_MARKERS.items()
    }
    for custom in normalize_lab_custom_markers(custom_markers):
        markers[custom["key"]] = {
            "category": custom["category"],
            "name_de": custom["name"],
            "name_en": custom["name"],
            "name": custom["name"],
            "canonical_unit": custom["unit"],
            "ref_min": custom.get("ref_min"),
            "ref_max": custom.get("ref_max"),
            # Custom-Marker tragen die Map (nicht mehr das Einzelpaar) — damit
            # arbeiten `lab_allowed_units`/`resolve_lab_display_unit` für
            # Katalog und Custom identisch (§6).
            "alt_units": dict(custom.get("alt_units") or {}),
            "require_explicit_unit": bool(custom.get("require_explicit_unit")),
            "is_custom": True,
        }
    return markers


def resolve_lab_marker(raw_key: Any, custom_markers: Any = None) -> tuple[str, dict] | None:
    """Marker-Schlüssel auflösen: Alias -> Katalog -> Custom (§2.1a/§5.1).

    `None` = kein Treffer in allen drei Schritten (Aufrufer meldet
    `unknown_marker`, legt NIE automatisch einen Custom-Marker an).
    """
    normalized = str(raw_key if raw_key is not None else "").strip().lower()
    key = LAB_MARKER_ALIASES.get(normalized, normalized)
    markers = effective_lab_markers(custom_markers)
    marker = markers.get(key)
    if marker is None:
        return None
    return key, marker


def convert_lab_value(marker_def: dict, value: float, unit: str | None) -> tuple[float, str]:
    """Rohwert + Ursprungseinheit -> (kanonischer Wert, kanonische Einheit).

    Bidirektional (§3 der Spec): `unit` darf die Haupt-Einheit ODER eine
    bekannte Alt-Einheit sein, beide gelten als gültige Eingabe. Fehlende
    `unit` fällt auf die kanonische Einheit zurück (Aufrufer prüft vorher
    `require_explicit_unit`, falls das für diesen Marker verboten ist).
    Unbekannte Einheit -> `ValueError("unsupported_unit")`, NIE stillschweigend
    falsch rechnen.
    """
    canonical_unit = marker_def["canonical_unit"]
    if unit is None or _norm_unit(unit) == _norm_unit(canonical_unit):
        return float(value), canonical_unit
    alt_units = marker_def.get("alt_units") or {}
    for alt_unit, factor in alt_units.items():
        if _norm_unit(alt_unit) == _norm_unit(unit):
            return round(float(value) * float(factor), 6), canonical_unit
    raise ValueError("unsupported_unit")


def _match_allowed_unit(value: Any, allowed: Iterable[str]) -> str | None:
    """Nutzereingabe gegen die erlaubten Einheiten auflösen -> Katalogschreibweise."""
    normalized = _norm_unit(value)
    if not normalized:
        return None
    for unit in allowed:
        if _norm_unit(unit) == normalized:
            return unit
    return None


def lab_allowed_units(marker_def: dict) -> list[str]:
    """Alle zulässigen Einheiten eines Markers — kanonisch zuerst (§6).

    `[canonical_unit]` + `alt_units`-Keys, dedupliziert über `_norm_unit`.
    Leere/fehlende `canonical_unit` -> `[]`. Enthält damit jeden gültigen
    Anzeige-Default.
    """
    if not isinstance(marker_def, Mapping):
        return []
    canonical_unit = str(marker_def.get("canonical_unit") or "").strip()
    if not canonical_unit:
        return []
    allowed: list[str] = [canonical_unit]
    seen = {_norm_unit(canonical_unit)}
    alt_units = marker_def.get("alt_units")
    if isinstance(alt_units, Mapping):
        for raw_unit in alt_units:
            unit_text = str(raw_unit if raw_unit is not None else "").strip()
            if not unit_text:
                continue
            normalized = _norm_unit(unit_text)
            if normalized in seen:
                continue
            seen.add(normalized)
            allowed.append(unit_text)
    return allowed


def resolve_lab_display_unit(marker_key: str, marker_def: dict, defaults: Any) -> str:
    """Aufgelöste Anzeige-Einheit eines Markers nach Präzedenz §5.3.

    Stufe 1: `defaults` (Personen-Overrides, normalisiert) — in
    Katalogschreibweise. Stufe 2: `LAB_DEFAULT_UNITS` (Werkseinstellung).
    Stufe 3: kanonische Einheit. Defensiv, wirft nie.
    """
    allowed = lab_allowed_units(marker_def)
    if not allowed:
        return ""
    canonical_unit = allowed[0]
    if isinstance(defaults, Mapping):
        matched = _match_allowed_unit(defaults.get(marker_key), allowed)
        if matched is not None:
            return matched
    factory_unit = LAB_DEFAULT_UNITS.get(str(marker_key))
    if factory_unit is not None:
        matched = _match_allowed_unit(factory_unit, allowed)
        if matched is not None:
            return matched
    return canonical_unit


def normalize_lab_default_units(raw: Any, custom_markers: Any = None) -> dict[str, str]:
    """`entry.options["lab_default_units"]` normalisieren (HA-frei, §6).

    Kein Objekt -> `{}` (kein Fehler). Marker-Key über Alias/Alias-Auflösung
    gegen die effektiven Marker; unbekannte Marker fallen weg. Einheit wird
    gegen `lab_allowed_units` aufgelöst und in Katalogschreibweise gespeichert;
    nicht auflösbar -> kanonische Einheit (D4, nie ein Fehler). Key-Reihenfolge
    bleibt die Eingabereihenfolge.
    """
    if not isinstance(raw, Mapping):
        return {}
    markers = effective_lab_markers(custom_markers)
    normalized_defaults: dict[str, str] = {}
    for raw_key, raw_unit in raw.items():
        key_text = str(raw_key if raw_key is not None else "").strip().lower()
        if not key_text:
            continue
        marker_key = LAB_MARKER_ALIASES.get(key_text, key_text)
        marker_def = markers.get(marker_key)
        if marker_def is None:
            continue
        allowed = lab_allowed_units(marker_def)
        if not allowed:
            continue
        matched = _match_allowed_unit(raw_unit, allowed)
        if matched is None:
            matched = allowed[0]
        normalized_defaults[marker_key] = matched
    return normalized_defaults


def convert_lab_display_value(
    marker_def: dict, value: Any, unit: str | None
) -> tuple[float, str] | None:
    """Kanonischer Wert -> (Anzeigewert, Anzeige-Einheit) (Referenz-Oracle, §8.1).

    `factor = alt_units[unit]` (bzw. 1 bei kanonisch/`None`); Anzeige =
    kanonischer Wert / Faktor, gerundet auf 6 Stellen. Die zurückgegebene
    Einheit ist die aufgelöste Anzeige-Einheit in Katalogschreibweise (§6),
    nicht die kanonische Einheit. Nicht-numerischer Wert -> `None`.
    Unbekannte/fehlende Einheit -> `(value, canonical_unit)` (Faktor 1,
    defensiv). Ursprünglich "kein Produktionsaufrufer" (D1, REQ-HOM-134) —
    seit dem Multi-Unit-Lese-Pfad (`ws_api.websocket_get_lab_value`,
    `health_o_mat/get_lab_value`) ist das für diesen EINEN, bewusst
    gescopten Aufrufer widerrufen: Labor-Readings bleiben kanonisch
    gespeichert, nur der neue Lese-Pfad rechnet produktiv auf eine
    Ziel-Einheit um. Weiterhin auch Referenz-Oracle für die zwei
    JS-Implementierungen und die Tests (§12).
    """
    if not isinstance(marker_def, Mapping):
        return None
    try:
        canonical_value = float(value)
    except (TypeError, ValueError):
        return None
    canonical_unit = str(marker_def.get("canonical_unit") or "")
    # Zweites Rückgabeelement ist die aufgelöste ANZEIGE-Einheit in
    # Katalogschreibweise (§6) — nicht die kanonische Einheit.
    display_unit = _match_allowed_unit(unit, lab_allowed_units(marker_def))
    if display_unit is None:
        display_unit = canonical_unit
    factor = 1.0
    if unit is not None and _norm_unit(unit) != _norm_unit(canonical_unit):
        alt_units = marker_def.get("alt_units")
        if isinstance(alt_units, Mapping):
            for alt_unit, alt_factor in alt_units.items():
                if _norm_unit(alt_unit) != _norm_unit(unit):
                    continue
                try:
                    candidate = float(alt_factor)
                except (TypeError, ValueError):
                    candidate = 0.0
                if candidate > 0:
                    factor = candidate
                break
    display_value = round(canonical_value / factor, 6)
    return display_value, display_unit


def lab_display_decimals(value: float) -> int:
    """Formatierungs-Dezimalstellen nach Betrag des Anzeigewerts (§8.2, N2/N4).

    `base_d`: >=100 -> 0, >=10 -> 1, >=1 -> 2, sonst 3; final
    `d = min(base_d + 1, 3)`. Obergrenze für `maximumFractionDigits`, keine
    feste Stellenzahl. Referenz-Oracle für Tests/JS-Spiegel; seit
    `ws_api.websocket_get_lab_value` zusätzlich produktiv genutzt (gleiche
    Ausnahme wie bei `convert_lab_display_value`, s. dort).
    """
    try:
        magnitude = abs(float(value))
    except (TypeError, ValueError):
        return 3
    if magnitude >= 100:
        base_d = 0
    elif magnitude >= 10:
        base_d = 1
    elif magnitude >= 1:
        base_d = 2
    else:
        base_d = 3
    return min(base_d + 1, 3)


# --- Fehlerkatalog (REQ-HOM-127) --------------------------------------------

# Einzige Quelle für Fehlercodes, erlaubte Params und den neutralen
# ``message``-Fallback (§5.1/§6 des Fehler-Vertrags). Die Templates sind
# bewusst ASCII und sprachneutral — lokalisierte Texte liegen in
# ``strings.json``/``translations/*.json`` unter ``exceptions.<code>.message``.
#
# ``params``-Konvention: Pflicht-Params zuerst, optionale (nur im Batch- oder
# nur im Einzelpfad vorhanden) danach. ``row_template`` wird nur genutzt, wenn
# ``row`` tatsächlich übergeben wurde — der Service-Pfad hat keinen Zeilenbezug.
ERROR_SPECS: dict[str, dict[str, Any]] = {
    "no_person_configured": {
        "params": (),
        "template": "no_person_configured",
        "row_template": None,
    },
    "person_ambiguous": {
        "params": ("count",),
        "template": "person_ambiguous (count={count})",
        "row_template": None,
    },
    "person_not_found": {
        "params": (),
        "template": "person_not_found",
        "row_template": None,
    },
    "invalid_ts": {
        "params": ("value",),
        "template": "invalid_ts (value={value})",
        "row_template": None,
    },
    "invalid_history_kind": {
        "params": ("kind", "allowed"),
        "template": "invalid_history_kind (kind={kind}, allowed={allowed})",
        "row_template": None,
    },
    "missing_item_id": {
        "params": (),
        "template": "missing_item_id",
        "row_template": None,
    },
    "entry_not_found": {
        "params": ("kind",),
        "template": "entry_not_found (kind={kind})",
        "row_template": None,
    },
    "invalid_undo_kind": {
        "params": ("kind", "allowed"),
        "template": "invalid_undo_kind (kind={kind}, allowed={allowed})",
        "row_template": None,
    },
    "undo_not_supported": {
        "params": ("kind", "allowed"),
        "template": "undo_not_supported (kind={kind}, allowed={allowed})",
        "row_template": None,
    },
    "nothing_to_remove": {
        "params": ("kind",),
        "template": "nothing_to_remove (kind={kind})",
        "row_template": None,
    },
    "limit_out_of_range": {
        "params": ("min", "max"),
        "template": "limit_out_of_range (min={min}, max={max})",
        "row_template": None,
    },
    "offset_invalid": {
        "params": (),
        "template": "offset_invalid",
        "row_template": None,
    },
    "invalid_since": {
        "params": ("expected",),
        "template": "invalid_since (expected={expected})",
        "row_template": None,
    },
    "amount_out_of_range": {
        "params": ("min", "max"),
        "template": "amount_out_of_range (min={min}, max={max})",
        "row_template": None,
    },
    "bp_out_of_range": {
        "params": ("min", "max"),
        "template": "bp_out_of_range (min={min}, max={max})",
        "row_template": None,
    },
    "wellbeing_target_missing": {
        "params": ("max",),
        "template": "wellbeing_target_missing (max={max})",
        "row_template": None,
    },
    "wellbeing_score_invalid": {
        "params": ("min", "max"),
        "template": "wellbeing_score_invalid (min={min}, max={max})",
        "row_template": None,
    },
    "wellbeing_key_unknown": {
        "params": ("allowed",),
        "template": "wellbeing_key_unknown (allowed={allowed})",
        "row_template": None,
    },
    "unknown_marker": {
        "params": ("row", "marker"),
        "template": "unknown_marker (marker={marker})",
        "row_template": "unknown_marker (row={row}, marker={marker})",
    },
    "unit_required": {
        "params": ("row", "marker"),
        "template": "unit_required (marker={marker})",
        "row_template": "unit_required (row={row}, marker={marker})",
    },
    "invalid_value": {
        "params": ("row", "marker", "value"),
        "template": "invalid_value (marker={marker})",
        "row_template": "invalid_value (row={row}, marker={marker})",
    },
    "unsupported_unit": {
        "params": ("row", "marker", "unit"),
        "template": "unsupported_unit (marker={marker}, unit={unit})",
        "row_template": "unsupported_unit (row={row}, marker={marker}, unit={unit})",
    },
    "duplicate_marker": {
        "params": ("row", "marker", "first_row"),
        "template": "duplicate_marker (marker={marker})",
        "row_template": "duplicate_marker (row={row}, marker={marker}, first_row={first_row})",
    },
    "empty_report": {
        "params": (),
        "template": "empty_report",
        "row_template": None,
    },
    "too_many_rows": {
        "params": ("count", "limit"),
        "template": "too_many_rows (count={count}, limit={limit})",
        "row_template": None,
    },
    "no_active_report": {
        "params": ("ts",),
        "template": "no_active_report (ts={ts})",
        "row_template": None,
    },
    "no_active_value": {
        "params": ("marker",),
        "template": "no_active_value (marker={marker})",
        "row_template": None,
    },
    "invalid_setting": {
        "params": ("field",),
        "template": "invalid_setting (field={field})",
        "row_template": None,
    },
    "unknown_dataset": {
        "params": ("allowed",),
        "template": "unknown_dataset (allowed={allowed})",
        "row_template": None,
    },
    "confirm_mismatch": {
        "params": (),
        "template": "confirm_mismatch",
        "row_template": None,
    },
    "invalid_import_source": {
        "params": (),
        "template": "invalid_import_source",
        "row_template": None,
    },
    "content_not_utf8": {
        "params": (),
        "template": "content_not_utf8",
        "row_template": None,
    },
    "content_too_large": {
        "params": ("max",),
        "template": "content_too_large (max={max})",
        "row_template": None,
    },
    "config_flow_unavailable": {
        "params": (),
        "template": "config_flow_unavailable",
        "row_template": None,
    },
    "config_flow_failed": {
        "params": (),
        "template": "config_flow_failed",
        "row_template": None,
    },
    # Symptome (REQ-HOM-136): Auflösung, Intensität, Mehrdeutigkeit.
    "unknown_symptom": {
        "params": ("symptom",),
        "template": "unknown_symptom (symptom={symptom})",
        "row_template": None,
    },
    "invalid_intensity": {
        # `value` ist ein Roh-Echo (RAW_ECHO_CODES) und erscheint bewusst NICHT
        # im Text (§5.1: `{value}` ist nur für `invalid_ts` erlaubt).
        "params": ("value",),
        "template": "invalid_intensity",
        "row_template": None,
    },
    "symptom_ambiguous": {
        "params": ("symptom",),
        "template": "symptom_ambiguous (symptom={symptom})",
        "row_template": None,
    },
}

# Codes, deren ``value``-Param ein Roh-Echo des Aufrufers ist (§5.1). Nur
# ``invalid_ts`` rendert es im Text; ``invalid_value`` trägt es ausschließlich
# als Maschinen-Feld. Alle Roh-Echos werden auf 64 Zeichen gekürzt.
RAW_ECHO_CODES: frozenset[str] = frozenset({"invalid_ts", "invalid_value", "invalid_intensity"})

_RAW_ECHO_PARAM = "value"
_RAW_ECHO_MAX_CHARS = 64
_MISSING_PARAM_FALLBACK = "-"


def _raw_echo_value(value: Any) -> Any:
    """Normalisieren und kürzen — Roh-Echos sind nie länger als 64 Zeichen."""
    if value is None:
        return None
    text = value if isinstance(value, str) else str(value)
    return text[:_RAW_ECHO_MAX_CHARS]


def _render_param(value: Any) -> Any:
    """Fehlende/leere Params als ``-`` rendern (nur optionale können fehlen)."""
    return _MISSING_PARAM_FALLBACK if value is None or value == "" else value


def build_error(code: str, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Kanonisches Fehlerobjekt aus dem Katalog bauen (§5.1).

    Rückgabe: ``{"code": str, "params": dict, "message": str}``. ``params`` ist
    auf die pro Code deklarierten Schlüssel beschränkt (Whitelist), Roh-Echos
    werden gekürzt. ``message`` entsteht ausschließlich aus dem per-Code-Template
    und ist damit sprachneutral; ein unbekannter Code fällt auf sich selbst
    zurück (``message == code``), niemals auf einen leeren String.
    """
    spec = ERROR_SPECS.get(code)
    if spec is None:
        return {"code": code, "params": {}, "message": code}

    declared: tuple[str, ...] = spec["params"]
    values: dict[str, Any] = {}
    for key, value in dict(params or {}).items():
        if key not in declared:
            continue
        if key == _RAW_ECHO_PARAM:
            if code not in RAW_ECHO_CODES:
                continue
            value = _raw_echo_value(value)
        values[key] = value

    row_template: str | None = spec["row_template"]
    template = row_template if row_template is not None and "row" in values else spec["template"]
    render = {name: _render_param(values.get(name, _MISSING_PARAM_FALLBACK)) for name in declared}
    return {"code": code, "params": values, "message": template.format(**render)}


def lab_report_error(code: str, params: Mapping[str, Any] | None = None) -> dict:
    """Fehlerobjekt im Batch-Vertrag bauen (§2.4, REQ-HOM-123).

    Rückgabe: ``{"code": str, "params": dict, "message": str}``. Der Service
    transportiert nur ``message``; die WS-Batch-Kommandos liefern das ganze
    Objekt. Delegiert an :func:`build_error`, damit es genau eine Quelle gibt.
    """
    return build_error(code, params)


def coerce_lab_number(value: Any) -> float | None:
    """Messwert zu ``float`` — ``None`` bei bool, Nicht-Zahl, NaN/±inf (§2.5).

    ``bool`` ist in Python eine ``int``-Unterklasse (``True == 1``), aber kein
    Messwert. Nicht-endliche Werte würden sonst in Konvertierung, Anzeige und
    Referenzvergleich als scheinbar gültige Zahl durchrutschen.
    """
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _lab_row_is_empty(row: Mapping[str, Any]) -> bool:
    """Leerzeile (§2.3): Marker, Wert und Einheit fehlen/whitespace."""
    marker = str(row.get("marker") or "").strip()
    raw_value = row.get("value")
    value = "" if raw_value is None else str(raw_value).strip()
    unit = str(row.get("unit") or "").strip()
    return not (marker or value or unit)


def validate_lab_report_rows(
    values: Any, custom_markers: Any = None
) -> tuple[list[dict], dict | None]:
    """Leerzeilen filtern, Zeilen validieren, in kanonische Einheiten konvertieren.

    Rückgabe: (konvertierte Zeilen, Fehlerobjekt oder None). Das Fehlerobjekt
    ist ``{"code", "params", "message"}`` (§2.4). Die Zeilennummer ist der
    ORIGINALindex der Eingabeliste (1-basiert, inklusive Leerzeilen), damit der
    Nutzer die Zeile in seinem Eingabefeld wiederfindet.
    """
    if isinstance(values, Mapping):
        values = [values]
    if not isinstance(values, list):
        return [], lab_report_error("empty_report")

    filled = [
        (index, row)
        for index, row in enumerate(values, start=1)
        if isinstance(row, Mapping) and not _lab_row_is_empty(row)
    ]
    if not filled:
        return [], lab_report_error("empty_report")
    if len(filled) > LAB_REPORT_MAX_ROWS:
        return [], lab_report_error(
            "too_many_rows", {"count": len(filled), "limit": LAB_REPORT_MAX_ROWS}
        )

    converted: list[dict] = []
    resolved_keys: list[tuple[int, str, str]] = []
    for index, row in filled:
        raw_marker = str(row.get("marker") or "").strip()
        resolved = resolve_lab_marker(raw_marker, custom_markers) if raw_marker else None
        if resolved is None:
            return [], lab_report_error("unknown_marker", {"row": index, "marker": raw_marker})
        marker_key, marker_def = resolved
        raw_unit = row.get("unit")
        unit = str(raw_unit).strip() if raw_unit is not None else ""
        if not unit and marker_def.get("require_explicit_unit"):
            return [], lab_report_error("unit_required", {"row": index, "marker": raw_marker})
        # Zahlenprüfung VOR der Einheitenprüfung: `convert_lab_value` beginnt mit
        # `float(value)` und würde "abc" sonst als `unsupported_unit` melden.
        raw_value = row.get("value")
        reported_value = coerce_lab_number(raw_value)
        if reported_value is None:
            return [], lab_report_error(
                "invalid_value",
                {"row": index, "marker": raw_marker, "value": raw_value},
            )
        try:
            canonical_value, canonical_unit = convert_lab_value(
                marker_def, reported_value, unit or None
            )
        except ValueError:
            return [], lab_report_error(
                "unsupported_unit",
                {"row": index, "marker": raw_marker, "unit": unit},
            )
        converted.append(
            {
                "marker_key": marker_key,
                "value": canonical_value,
                "unit": canonical_unit,
                "reported_value": reported_value,
                "reported_unit": unit or canonical_unit,
            }
        )
        resolved_keys.append((index, marker_key, raw_marker))

    # Duplikate erst nach der Zeilenvalidierung (§2.5: Schritt 4 vor Schritt 5).
    first_row: dict[str, int] = {}
    for index, marker_key, raw_marker in resolved_keys:
        if marker_key in first_row:
            return [], lab_report_error(
                "duplicate_marker",
                {"row": index, "marker": raw_marker, "first_row": first_row[marker_key]},
            )
        first_row[marker_key] = index
    return converted, None


def lab_report_matches(
    reading: Any,
    ts: datetime,
    report_ref: str | None = None,
) -> bool:
    """True, wenn eine Lesung zum Bericht gehört (Instant + optionaler Tag).

    Zeitvergleich als **Instant**: Offset-Schreibweisen derselben Zeit treffen
    sich (kein String-Vergleich). ``report_ref is None`` = kein Tag-Filter; ein
    gesetzter Filter trifft nur Einträge mit exakt diesem Tag (``None`` im
    Eintrag zählt nicht als Treffer).
    """
    if not isinstance(reading, Mapping):
        return False
    parsed = _parse_ts(reading.get("ts"))
    if parsed is None:
        return False
    left = _align_tz(parsed, ts)
    if left.tzinfo is None or ts.tzinfo is None:
        if left.replace(tzinfo=None) != ts.replace(tzinfo=None):
            return False
    elif left.astimezone(UTC) != ts.astimezone(UTC):
        return False
    if report_ref is None:
        return True
    return (reading.get("report_ref") or None) == report_ref


# --- Laborwerte: Referenzbereich + In-Range-Prüfung (REQ-HOM-122) ---


def resolve_lab_reference(
    marker_key: str, marker_def: dict, ref_overrides: Any
) -> tuple[float | None, float | None]:
    """Referenzbereich auflösen: Override (nur Katalog) > Katalog-Default (§2.3).

    Custom-Marker haben keinen Override-Layer (sie sind schon
    personenspezifisch) — ein Override-Dict ohne passenden `marker_key` wirkt
    für sie ohnehin nicht, diese Funktion braucht also keinen Sonderfall.
    """
    override = ref_overrides.get(marker_key) if isinstance(ref_overrides, Mapping) else None
    if isinstance(override, Mapping):
        return (
            override.get("ref_min", marker_def.get("ref_min")),
            override.get("ref_max", marker_def.get("ref_max")),
        )
    return marker_def.get("ref_min"), marker_def.get("ref_max")


def lab_marker_in_range(
    value: float | None, ref_min: float | None, ref_max: float | None
) -> bool | None:
    """`True`/`False`/`None` (kein Wert ODER kein Referenzbereich hinterlegt).

    Die Integration klassifiziert nicht medizinisch (Vision §4.2) — dies ist
    eine reine Bereichsprüfung, keine Diagnose.
    """
    if value is None or (ref_min is None and ref_max is None):
        return None
    if ref_min is not None and value < ref_min:
        return False
    if ref_max is not None and value > ref_max:
        return False
    return True


def normalize_lab_ref_overrides(raw: Any) -> dict[str, dict]:
    """`entry.options["lab_ref_overrides"]` normalisieren (§2.3, HA-frei).

    Nur bekannte Katalog-Marker-Keys bleiben erhalten (ein gelöschter/
    umbenannter Marker würde sonst einen verwaisten Override-Eintrag
    hinterlassen); nur `ref_min`/`ref_max` werden übernommen.
    """
    if not isinstance(raw, dict):
        return {}
    result: dict[str, dict] = {}
    for marker_key, bounds in raw.items():
        if marker_key not in LAB_MARKERS or not isinstance(bounds, dict):
            continue
        entry: dict[str, float] = {}
        for bound in ("ref_min", "ref_max"):
            if bounds.get(bound) is not None:
                try:
                    entry[bound] = float(bounds[bound])
                except (TypeError, ValueError):
                    continue
        if entry:
            result[str(marker_key)] = entry
    return result


def normalize_lab_hidden_categories(raw: Any) -> list[str]:
    """`entry.options["lab_hidden_categories"]` normalisieren (§2.5, HA-frei)."""
    if not isinstance(raw, list):
        return []
    known = {category["key"] for category in LAB_CATEGORIES}
    return [str(item) for item in raw if str(item) in known]
