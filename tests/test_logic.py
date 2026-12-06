"""Tests: Tagesfenster, Summen und CSV (reine Logik)."""

import importlib.util
import os
import re
import sys
import types
from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

# Fake-Paket (wie in test_parser.py), damit relative Imports funktionieren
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


logic = _load("logic")
const = _load("const")

_BERLIN = ZoneInfo("Europe/Berlin")


def test_day_start_midnight():
    now = datetime(2026, 8, 22, 15, 30)
    assert logic.day_start(now) == datetime(2026, 8, 22, 0, 0)


def test_day_start_before_boundary():
    # 01:00 nachts mit 22:00-Grenze → Tag begann gestern 22:00
    now = datetime(2026, 8, 22, 1, 0)
    start = logic.day_start(now, hour=22)
    assert start == datetime(2026, 8, 21, 22, 0)


def test_day_start_4am():
    now = datetime(2026, 8, 22, 3, 59)
    assert logic.day_start(now, hour=4) == datetime(2026, 8, 21, 4, 0)


DRINKS = [
    {"ts": "2026-08-22T07:41:00", "ml": 250, "type": "Kaffee"},
    {"ts": "2026-08-22T12:10:00", "ml": 500, "type": "Wasser"},
    {"ts": "2026-08-21T20:00:00", "ml": 200, "type": "Wasser"},
    {"ts": "kaputt", "ml": 999},
]


def test_window_sums_today():
    sums = logic.window_sums(DRINKS, datetime(2026, 8, 22, 0, 0), datetime(2026, 8, 22, 23, 59))
    assert sums["total_ml"] == 750
    assert sums["count"] == 2
    assert sums["breakdown"] == {"Kaffee": 250, "Wasser": 500}
    assert sums["last_ts"] == "2026-08-22T12:10:00"


def test_window_sums_yesterday_only():
    sums = logic.window_sums(DRINKS, datetime(2026, 8, 21, 0, 0), datetime(2026, 8, 22, 0, 0))
    assert sums["total_ml"] == 200


def test_csv_rows():
    rows = logic.drinks_csv_rows(DRINKS[:2], "Caro")
    assert rows[0] == ["datum", "uhrzeit", "person", "getraenk", "menge_ml", "quelle"]
    assert rows[1][2] == "Caro" and rows[1][4] == "250"
    csv_text = logic.rows_to_csv_string(rows)
    assert ";" in csv_text


def test_filename():
    name = logic.csv_filename("drinks", "Caro", datetime(2026, 8, 22, 18, 5))
    assert name == "health_o_mat_drinks_Caro_20260822-1805.csv"


def test_today_sums_matches_window_sums():
    now = datetime(2026, 8, 22, 23, 0)
    expected = logic.window_sums(DRINKS, logic.day_start(now), now)
    assert logic.today_sums(DRINKS, now) == expected
    assert logic.today_sums(DRINKS, now)["total_ml"] == 750


def test_yesterday_window():
    now = datetime(2026, 8, 22, 23, 0)
    s, e = logic.yesterday_window(now)
    assert s == datetime(2026, 8, 21, 0, 0) and e == datetime(2026, 8, 22, 0, 0)


# --- Konfigurierbare Reset-Uhrzeit (daily_reset_hour) ---


def test_today_sums_with_custom_hour_shifts_window():
    # 05:00-Buchung zählt bei hour=6 noch zum Vortag (Fenster beginnt erst 06:00).
    drinks = [{"ts": "2026-08-22T05:00:00", "ml": 300, "type": "Kaffee"}]
    now = datetime(2026, 8, 22, 8, 0)
    assert logic.today_sums(drinks, now, hour=6)["total_ml"] == 0
    assert logic.today_sums(drinks, now, hour=0)["total_ml"] == 300


def test_yesterday_window_with_custom_hour_matches_today_sums_boundary():
    # yesterday_window(now, hour=h) und today_sums(..., hour=h) müssen dieselbe
    # Tagesgrenze verwenden — sonst wird ein Getränk doppelt oder gar nicht gezählt.
    now = datetime(2026, 8, 22, 8, 0)
    hour = 6
    y_start, y_end = logic.yesterday_window(now, hour=hour)
    assert y_end == logic.day_start(now, hour=hour)
    drinks = [{"ts": "2026-08-22T05:00:00", "ml": 300, "type": "Kaffee"}]
    yesterday_sums = logic.window_sums(drinks, y_start, y_end)
    today_sums = logic.today_sums(drinks, now, hour=hour)
    assert yesterday_sums["total_ml"] == 300
    assert today_sums["total_ml"] == 0


READINGS = [
    {"ts": "2026-08-22T08:00:00", "sys": 120, "dia": 80, "pulse": 70},
    {
        "ts": "2026-08-16T08:00:00",
        "sys": 130,
        "dia": 85,
        "pulse": 72,
    },  # exactly 7 days before "today"
    {
        "ts": "2026-08-10T08:00:00",
        "sys": 999,
        "dia": 999,
        "pulse": 999,
    },  # outside window, must be excluded
    {
        "ts": "2026-08-20T08:00:00",
        "sys": 110,
        "dia": None,
        "pulse": None,
    },  # None value for dia/pulse
    {"ts": "kaputt", "sys": 500, "dia": 500, "pulse": 500},  # invalid ts, must be excluded
]


def test_avg_over_window_basic():
    now = datetime(2026, 8, 23, 8, 0)
    avg = logic.avg_over_window(READINGS, "sys", now)
    # within [now-7d, now]: 120 (22.), 130 (16., exactly at boundary), 110 (20.)
    assert avg == (120 + 130 + 110) / 3


def test_avg_over_window_excludes_outside_range():
    now = datetime(2026, 8, 23, 8, 0)
    avg = logic.avg_over_window(READINGS, "sys", now)
    assert avg != 999
    # sanity: the outlier reading from 08-10 is more than 7 days before "now"
    assert (now - datetime(2026, 8, 10, 8, 0)).days > 7


def test_avg_over_window_skips_none_values():
    now = datetime(2026, 8, 23, 8, 0)
    avg = logic.avg_over_window(READINGS, "dia", now)
    # only 2026-08-22 (80) and 2026-08-16 (85) have a non-None dia in window
    assert avg == (80 + 85) / 2


def test_avg_over_window_empty_when_no_readings_in_range():
    now = datetime(2026, 8, 23, 8, 0)
    assert logic.avg_over_window([], "sys", now) is None
    only_old = [{"ts": "2020-01-01T00:00:00", "sys": 120}]
    assert logic.avg_over_window(only_old, "sys", now) is None


def test_avg_over_window_custom_days():
    now = datetime(2026, 8, 23, 8, 0)
    # with days=1, only the 08-22 reading qualifies
    avg = logic.avg_over_window(READINGS, "sys", now, days=1)
    assert avg == 120


# --- Retention/Archiv (REQ-HOM-109, Finding N-2) ---


def test_months_ago_calendar_exact():
    """[REQ-HOM-109] X Kalendermonate zurück — kein 30-Tage-Approx."""
    assert logic.months_ago(datetime(2026, 10, 14), 6) == datetime(2026, 4, 14)
    assert logic.months_ago(datetime(2026, 10, 14), 1) == datetime(2026, 9, 14)


def test_months_ago_clamps_to_shorter_target_month():
    """[REQ-HOM-109] 31.03. minus 1 Monat → 28.02. (Tag wird geklemmt)."""
    assert logic.months_ago(datetime(2026, 3, 31), 1) == datetime(2026, 2, 28)
    # Schaltjahr: 31.03.2028 minus 1 Monat → 29.02.2028
    assert logic.months_ago(datetime(2028, 3, 31), 1) == datetime(2028, 2, 29)


def test_months_ago_year_rollover():
    """[REQ-HOM-109] Monatsarithmetik rollt korrekt über Jahresgrenzen."""
    assert logic.months_ago(datetime(2026, 1, 15), 1) == datetime(2025, 12, 15)
    assert logic.months_ago(datetime(2026, 1, 15), 13) == datetime(2024, 12, 15)


def test_months_ago_preserves_timezone():
    """[REQ-HOM-109] tz-aware `now` behält Zeitzone (DST-festes Fenster)."""
    tz = timezone(timedelta(hours=2))
    now = datetime(2026, 10, 14, 12, 30, tzinfo=tz)
    cutoff = logic.months_ago(now, 2)
    assert cutoff == datetime(2026, 8, 14, 12, 30, tzinfo=tz)
    assert cutoff.tzinfo is tz


def test_partition_by_cutoff_splits_old_and_recent():
    """[REQ-HOM-109] Einträge vor dem Stichtag ins Archiv, ab Stichtag bleiben."""
    cutoff = datetime(2026, 4, 14)
    items = [
        {"ts": "2026-04-13T23:59:59", "ml": 1},
        {"ts": "2026-04-14T00:00:00", "ml": 2},  # exakt Stichtag → bleibt
        {"ts": "2026-05-01T00:00:00", "ml": 3},
    ]
    recent, archived = logic.partition_by_cutoff(items, cutoff)
    assert [i["ml"] for i in archived] == [1]
    assert [i["ml"] for i in recent] == [2, 3]


def test_partition_by_cutoff_keeps_invalid_and_missing_ts():
    """[REQ-HOM-109] Unbekannte Daten werden NIE stillschweigend archiviert."""
    cutoff = datetime(2026, 4, 14)
    items = [{"ts": "kaputt"}, {"ml": 5}, {"ts": None}]
    recent, archived = logic.partition_by_cutoff(items, cutoff)
    assert archived == []
    assert recent == items


def test_partition_by_cutoff_mixes_naive_and_aware_without_typeerror():
    """[REQ-HOM-109] Alt-Bestand (naive ts) + new (aware) brechen nicht ab."""
    cutoff = datetime(2026, 4, 14, tzinfo=UTC)
    old = {"ts": "2026-01-01T00:00:00"}  # naive, älter → Archiv
    new = {"ts": "2026-10-14T00:00:00+00:00"}  # aware, neuer → bleibt
    recent, archived = logic.partition_by_cutoff([old, new], cutoff)
    assert archived == [old]
    assert recent == [new]


# --- WHO-Blutdruck-Klassifikation (REQ-HOM-001) ---


@pytest.mark.parametrize(
    ("sys", "dia", "expected"),
    [
        # Optimal / normal / hoch-normal an den exakten Grenzen
        (119, 79, "optimal"),
        (120, 79, "normal"),  # systolische Achse treibt
        (119, 80, "normal"),  # diastolische Achse treibt
        (129, 84, "normal"),
        (130, 84, "high_normal"),
        (129, 85, "high_normal"),
        (139, 89, "high_normal"),
        # Grad 1
        (140, 89, "grade_1"),
        (139, 90, "grade_1"),
        (159, 99, "grade_1"),
        # Grad 2
        (160, 99, "grade_2"),
        (159, 100, "grade_2"),
        (179, 109, "grade_2"),
        # Grad 3
        (180, 90, "grade_3"),  # isoliert systolisch
        (170, 110, "grade_3"),  # isoliert diastolisch
        (200, 90, "grade_3"),  # isoliert systolisch, KEINE Krise
        (170, 125, "grade_3"),  # diastolisch hoch, systolisch nicht >180
        # Hypertensive Krise nur wenn BEIDE streng überschritten
        (181, 121, "crisis"),
        (250, 130, "crisis"),
    ],
)
def test_bp_category_boundaries(sys: int, dia: int, expected: str) -> None:
    """[REQ-HOM-001] WHO-Kategorie inkl. Grenzwerte und "höherer Wert zählt"."""
    assert logic.bp_category(sys, dia) == expected


def test_bp_category_higher_axis_wins():
    """[REQ-HOM-001] Die höhere der beiden Achsen-Kategorien zählt."""
    assert logic.bp_category(110, 95) == "grade_1"  # sys optimal, dia Grad 1
    assert logic.bp_category(165, 70) == "grade_2"  # sys Grad 2, dia optimal
    assert logic.bp_category(130, 88) == "high_normal"


def test_bp_category_missing_values_return_none():
    """[REQ-HOM-001] Fehlender Wert → None (Sensor: unknown)."""
    assert logic.bp_category(None, 80) is None
    assert logic.bp_category(120, None) is None
    assert logic.bp_category(None, None) is None


def test_bp_category_pulse_independent_of_classification():
    """[REQ-HOM-001] Puls beeinflusst die Kategorie nicht."""
    assert logic.bp_category(120, 80) == "normal"


# --- Trend-Metriken (REQ-HOM-002) ---


def _daily_drinks(now: datetime, days_back: int, ml: int) -> list[dict]:
    """Drei Buchungen pro Tag für `days_back` volle Tage vor dem heutigen Start."""
    out: list[dict] = []
    start = logic.day_start(now)
    for day in range(1, days_back + 1):
        base = start - timedelta(days=day)
        for hour in (8, 12, 18):
            out.append(
                {"ts": (base + timedelta(hours=hour)).isoformat(), "ml": ml // 3, "type": "Wasser"}
            )
    return out


def test_drinks_trend_none_when_prev_week_average_zero():
    """[REQ-HOM-002] Vorwochen-Ø = 0 ⇒ keine sinnvolle Prozentänderung → None."""
    now = datetime(2026, 8, 8, 12, 0)
    today = [{"ts": "2026-08-08T09:00:00", "ml": 500, "type": "Wasser"}]
    assert logic.drinks_trend(today, now) is None
    assert logic.drinks_trend([], now) is None


def test_drinks_trend_positive_percent():
    """[REQ-HOM-002] Heute über dem Vorwochen-Ø ⇒ positives Prozent."""
    now = datetime(2026, 8, 8, 12, 0)
    drinks = _daily_drinks(now, 7, 1200)  # Ø 1200 ml/Tag
    drinks.append({"ts": "2026-08-08T09:00:00", "ml": 1800, "type": "Wasser"})
    trend = logic.drinks_trend(drinks, now)
    assert trend is not None
    assert trend["percent"] == 50.0
    assert trend["today_ml"] == 1800
    assert trend["prev_week_avg_ml"] == 1200.0


def test_drinks_trend_negative_percent():
    """[REQ-HOM-002] Heute unter dem Vorwochen-Ø ⇒ negatives Prozent."""
    now = datetime(2026, 8, 8, 12, 0)
    drinks = _daily_drinks(now, 7, 900)  # Ø 900 ml/Tag (900/3 ganzzahlig)
    drinks.append({"ts": "2026-08-08T09:00:00", "ml": 450, "type": "Wasser"})
    trend = logic.drinks_trend(drinks, now)
    assert trend is not None
    assert trend["percent"] == -50.0
    assert trend["today_ml"] == 450


def test_drinks_trend_day_without_drinks_counts_as_zero():
    """[REQ-HOM-002] Das Ø teilt immer durch 7 — Leertage zählen als 0."""
    now = datetime(2026, 8, 8, 12, 0)
    # nur 1 der 7 Vorwochentage hat 700 ml → Ø 100 ml/Tag
    drinks = [{"ts": "2026-08-07T09:00:00", "ml": 700, "type": "Wasser"}]
    drinks.append({"ts": "2026-08-08T09:00:00", "ml": 200, "type": "Wasser"})
    trend = logic.drinks_trend(drinks, now)
    assert trend is not None
    assert trend["prev_week_avg_ml"] == 100.0
    assert trend["percent"] == 100.0


def test_drinks_trend_excludes_older_than_previous_week():
    """[REQ-HOM-002] Buchungen älter als 7 Tage fließen nicht in den Ø ein."""
    now = datetime(2026, 8, 8, 12, 0)
    drinks = [{"ts": "2026-07-01T09:00:00", "ml": 9999, "type": "Wasser"}]
    drinks.append({"ts": "2026-08-07T09:00:00", "ml": 700, "type": "Wasser"})
    drinks.append({"ts": "2026-08-08T09:00:00", "ml": 700, "type": "Wasser"})
    trend = logic.drinks_trend(drinks, now)
    assert trend is not None
    assert trend["prev_week_avg_ml"] == 100.0


def test_drinks_trend_respects_daily_reset_hour():
    """[REQ-HOM-002] Tagesgrenze via daily_reset_hour verschiebt das Fenster."""
    now = datetime(2026, 8, 8, 8, 0)
    drinks = [{"ts": "2026-08-08T05:00:00", "ml": 300, "type": "Kaffee"}]
    trend6 = logic.drinks_trend(drinks, now, hour=6)
    # hour=6: die 05:00-Buchung gehört noch zum Vortag → heute 0, Ø 300/7
    # → -100.0 %.
    assert trend6 is not None
    assert trend6["today_ml"] == 0
    assert trend6["percent"] == -100.0


BP_TREND_READINGS = [
    # Vorwoche: niedrige Werte
    {"ts": "2026-08-01T08:00:00", "sys": 130, "dia": 80, "pulse": 70},
    {"ts": "2026-08-02T08:00:00", "sys": 130, "dia": 80, "pulse": 70},
    {"ts": "2026-08-03T08:00:00", "sys": 130, "dia": 80, "pulse": 70},
    # letzte 7 Tage: höhere Werte
    {"ts": "2026-08-10T08:00:00", "sys": 150, "dia": 90, "pulse": 70},
    {"ts": "2026-08-11T08:00:00", "sys": 150, "dia": 90, "pulse": 70},
    {"ts": "2026-08-12T08:00:00", "sys": 150, "dia": 90, "pulse": 70},
]


def test_bp_trend_requires_min_three_readings():
    """[REQ-HOM-002] < 3 gültige Messungen ⇒ None (Sensor: unknown)."""
    now = datetime(2026, 8, 13, 8, 0)
    assert logic.bp_trend(BP_TREND_READINGS[:2], now) is None
    assert logic.bp_trend([], now) is None
    # Genau 3 Messungen (2 Vorwoche + 1 letzte Woche) reichen → Ergebnis.
    three = [
        {"ts": "2026-08-01T08:00:00", "sys": 130, "dia": 80},
        {"ts": "2026-08-02T08:00:00", "sys": 130, "dia": 80},
        {"ts": "2026-08-10T08:00:00", "sys": 150, "dia": 90},
    ]
    assert logic.bp_trend(three, now) is not None


def test_bp_trend_rising():
    """[REQ-HOM-002] Höheres 7-Tage-Mittel ⇒ rising mit sys/dia-Delta."""
    now = datetime(2026, 8, 13, 8, 0)
    trend = logic.bp_trend(BP_TREND_READINGS, now)
    assert trend is not None
    assert trend["direction"] == "rising"
    assert trend["sys_delta"] == 20.0
    assert trend["dia_delta"] == 10.0
    assert trend["sys_avg_recent"] == 150.0
    assert trend["sys_avg_previous"] == 130.0


def test_bp_trend_falling():
    """[REQ-HOM-002] Niedrigeres 7-Tage-Mittel ⇒ falling."""
    now = datetime(2026, 8, 13, 8, 0)
    flipped = [{**r, "sys": 270 - r["sys"], "dia": 170 - r["dia"]} for r in BP_TREND_READINGS]
    trend = logic.bp_trend(flipped, now)
    assert trend is not None
    assert trend["direction"] == "falling"
    assert trend["sys_delta"] == -20.0


def test_bp_trend_stable_within_threshold():
    """[REQ-HOM-002] |sys-Delta| < 2 mmHg ⇒ stable."""
    now = datetime(2026, 8, 13, 8, 0)
    readings = [
        {"ts": "2026-08-01T08:00:00", "sys": 139, "dia": 82},
        {"ts": "2026-08-02T08:00:00", "sys": 139, "dia": 82},
        {"ts": "2026-08-10T08:00:00", "sys": 140, "dia": 82},
        {"ts": "2026-08-11T08:00:00", "sys": 140, "dia": 82},
    ]
    trend = logic.bp_trend(readings, now)
    assert trend is not None
    assert trend["direction"] == "stable"
    assert trend["sys_delta"] == 1.0


def test_bp_trend_none_without_previous_week_data():
    """[REQ-HOM-002] Ohne Messungen im Vorfenster kein Delta ⇒ None."""
    now = datetime(2026, 8, 13, 8, 0)
    recent_only = [r for r in BP_TREND_READINGS if r["ts"] >= "2026-08-10"]
    assert logic.bp_trend(recent_only, now) is None


def test_bp_trend_dia_delta_none_when_diastolic_missing():
    """[REQ-HOM-002] Fehlende dia-Werte ⇒ dia_delta None, sys-Trend bleibt."""
    now = datetime(2026, 8, 13, 8, 0)
    readings = [
        {"ts": "2026-08-01T08:00:00", "sys": 130, "dia": None},
        {"ts": "2026-08-02T08:00:00", "sys": 130, "dia": None},
        {"ts": "2026-08-10T08:00:00", "sys": 150, "dia": 90},
        {"ts": "2026-08-11T08:00:00", "sys": 150, "dia": 90},
        {"ts": "2026-08-12T08:00:00", "sys": 150, "dia": 90},
    ]
    trend = logic.bp_trend(readings, now)
    assert trend is not None
    assert trend["direction"] == "rising"
    assert trend["dia_delta"] is None


# --- Streak-Sensor (REQ-HOM-003) ---


def _morning(day: datetime, ml: int, dtype: str = "Wasser") -> dict:
    """Eine Morgen-Buchung am gegebenen Tag."""
    return {"ts": (day.replace(hour=9, minute=0)).isoformat(), "ml": ml, "type": dtype}


def test_goal_streak_empty_history_is_zero():
    """[REQ-HOM-003] Leere Historie ⇒ 0/0."""
    now = datetime(2026, 8, 22, 12, 0)
    assert logic.goal_streak([], 2000, now) == {"current_streak": 0, "best_streak": 0}


def test_goal_streak_counts_consecutive_goal_days():
    """[REQ-HOM-003] Drei Tage in Folge mit erreichtem Ziel (heute erreicht)."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        _morning(datetime(2026, 8, 22), 1000),
        _morning(datetime(2026, 8, 21), 1500),
        _morning(datetime(2026, 8, 20), 1000),
        _morning(datetime(2026, 8, 18), 2000),  # Lücke am 19.
    ]
    assert logic.goal_streak(drinks, 1000, now) == {"current_streak": 3, "best_streak": 3}


def test_goal_streak_today_not_reached_runs_to_yesterday():
    """[REQ-HOM-003] Heute noch nicht erreicht ⇒ Serie endet gestern."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        _morning(datetime(2026, 8, 22), 500),  # 500 < 1000
        _morning(datetime(2026, 8, 21), 1000),
        _morning(datetime(2026, 8, 20), 1000),
        _morning(datetime(2026, 8, 19), 1000),
        _morning(datetime(2026, 8, 18), 400),
    ]
    assert logic.goal_streak(drinks, 1000, now) == {"current_streak": 3, "best_streak": 3}


def test_goal_streak_gap_breaks_series_and_best_can_exceed_current():
    """[REQ-HOM-003] Lücke bricht die laufende Serie; best_streak > current."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        _morning(datetime(2026, 8, 22), 1000),  # 2er-Serie bis heute
        _morning(datetime(2026, 8, 21), 1000),
        _morning(datetime(2026, 8, 20), 100),  # Lücke
        _morning(datetime(2026, 8, 19), 1000),  # 3er-Serie
        _morning(datetime(2026, 8, 18), 1000),
        _morning(datetime(2026, 8, 17), 1000),
    ]
    assert logic.goal_streak(drinks, 1000, now) == {"current_streak": 2, "best_streak": 3}


def test_goal_streak_exact_goal_counts_but_one_ml_less_does_not():
    """[REQ-HOM-003] Ziel exakt erreicht zählt; 1 ml darunter bricht."""
    now = datetime(2026, 8, 22, 12, 0)
    reached = [_morning(datetime(2026, 8, 22), 1000)]
    missed = [_morning(datetime(2026, 8, 22), 999)]
    assert logic.goal_streak(reached, 1000, now) == {"current_streak": 1, "best_streak": 1}
    assert logic.goal_streak(missed, 1000, now) == {"current_streak": 0, "best_streak": 0}


def test_goal_streak_multiple_bookings_on_same_day_sum_up():
    """[REQ-HOM-003] Mehrere Buchungen desselben Tages werden summiert."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        {"ts": "2026-08-22T09:00:00", "ml": 600, "type": "Wasser"},
        {"ts": "2026-08-22T15:00:00", "ml": 400, "type": "Wasser"},
    ]
    assert logic.goal_streak(drinks, 1000, now) == {"current_streak": 1, "best_streak": 1}


def test_goal_streak_respects_daily_reset_hour():
    """[REQ-HOM-003] Tagesgrenze via daily_reset_hour verschiebt die Tagesschlüssel."""
    now = datetime(2026, 8, 22, 8, 0)
    drinks = [
        {"ts": "2026-08-22T05:00:00", "ml": 1000, "type": "Wasser"},  # vor 06:00
        {"ts": "2026-08-22T07:00:00", "ml": 1000, "type": "Wasser"},  # nach 06:00
    ]
    # hour=6: 05:00 gehört zum 21., 07:00 zum 22. → zwei erreichte Tage
    assert logic.goal_streak(drinks, 1000, now, hour=6) == {
        "current_streak": 2,
        "best_streak": 2,
    }
    # hour=0: beide am 22. → nur ein erreichtes Tag
    assert logic.goal_streak(drinks, 1000, now, hour=0) == {
        "current_streak": 1,
        "best_streak": 1,
    }


def test_goal_streak_before_reset_boundary_belongs_to_previous_day():
    """[REQ-HOM-003] Buchung kurz vor der Grenze zählt zum Vortag — Serie bleibt."""
    now = datetime(2026, 8, 22, 8, 0)
    drinks = [
        {"ts": "2026-08-22T05:59:00", "ml": 1000, "type": "Wasser"},
        {"ts": "2026-08-21T05:30:00", "ml": 1000, "type": "Wasser"},
    ]
    # hour=6: 22.05:59 → 21., 21.05:30 → 20. → Serie über 21.+20., heute (22.) offen
    assert logic.goal_streak(drinks, 1000, now, hour=6) == {
        "current_streak": 2,
        "best_streak": 2,
    }


def test_goal_streak_non_positive_goal_is_zero():
    """[REQ-HOM-003] Ziel <= 0 ist undefiniert ⇒ 0/0 (kein „immer erreicht")."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [_morning(datetime(2026, 8, 22), 1000)]
    assert logic.goal_streak(drinks, 0, now) == {"current_streak": 0, "best_streak": 0}


def test_goal_streak_skips_invalid_timestamps():
    """[REQ-HOM-003] Ungültiger/fehlender ts bricht die Ableitung nicht ab."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        {"ts": "kaputt", "ml": 5000, "type": "Wasser"},
        {"ml": 5000, "type": "Wasser"},
        _morning(datetime(2026, 8, 22), 1000),
    ]
    assert logic.goal_streak(drinks, 1000, now) == {"current_streak": 1, "best_streak": 1}


# --- Koffein-Tagessensor (REQ-HOM-004) ---


def test_caffeine_today_no_drinks_is_zero():
    """[REQ-HOM-004] Keine Getränke ⇒ 0 mg, leerer Breakdown."""
    now = datetime(2026, 8, 22, 12, 0)
    assert logic.caffeine_today([], now) == {"total_mg": 0.0, "breakdown": {}}


def test_caffeine_today_scales_with_ml():
    """[REQ-HOM-004] mg skalieren linear mit der Menge (mg je 100 ml)."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [{"ts": "2026-08-22T09:00:00", "ml": 250, "type": "Kaffee"}]
    result = logic.caffeine_today(drinks, now)
    # 250 ml * 40 mg/100 ml = 100 mg
    assert result["total_mg"] == 100.0
    assert result["breakdown"] == {"Kaffee": 100.0}


def test_caffeine_today_sums_multiple_types():
    """[REQ-HOM-004] Mehrere Typen werden je Typ und in Summe erfasst."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        {"ts": "2026-08-22T08:00:00", "ml": 250, "type": "Kaffee"},  # 100 mg
        {"ts": "2026-08-22T10:00:00", "ml": 40, "type": "Espresso"},  # 80 mg
        {"ts": "2026-08-22T11:00:00", "ml": 330, "type": "Cola"},  # 33 mg
    ]
    result = logic.caffeine_today(drinks, now)
    assert result["breakdown"] == {"Kaffee": 100.0, "Espresso": 80.0, "Cola": 33.0}
    assert result["total_mg"] == 213.0


def test_caffeine_today_unknown_and_eigen_types_are_zero():
    """[REQ-HOM-004] Unbekannter Typ und „Eigen" ⇒ 0 mg, nicht im Breakdown."""
    now = datetime(2026, 8, 22, 12, 0)
    drinks = [
        {"ts": "2026-08-22T09:00:00", "ml": 500, "type": "Eigen"},
        {"ts": "2026-08-22T10:00:00", "ml": 500, "type": "Unbekannt"},
        {"ts": "2026-08-22T11:00:00", "ml": 300, "type": "Wasser"},  # koffeinfrei
    ]
    result = logic.caffeine_today(drinks, now)
    assert result["total_mg"] == 0.0
    assert result["breakdown"] == {}


def test_caffeine_today_respects_daily_reset_hour_and_other_days():
    """[REQ-HOM-004] Nur das heutige Fenster zählt; daily_reset_hour verschiebt es."""
    now = datetime(2026, 8, 22, 8, 0)
    drinks = [
        {"ts": "2026-08-21T20:00:00", "ml": 250, "type": "Kaffee"},  # Vortag
        {"ts": "2026-08-22T05:00:00", "ml": 250, "type": "Kaffee"},  # vor 06:00-Grenze
        {"ts": "2026-08-22T07:00:00", "ml": 250, "type": "Kaffee"},  # heute
    ]
    # hour=6: nur die 07:00-Buchung liegt im heutigen Fenster → 100 mg
    assert logic.caffeine_today(drinks, now, hour=6)["total_mg"] == 100.0
    # hour=0: 05:00 + 07:00 gehören heute (Vortag 20:00 nicht) → 200 mg
    assert logic.caffeine_today(drinks, now, hour=0)["total_mg"] == 200.0


def test_caffeine_table_covers_every_canonical_lexicon_type():
    """[REQ-HOM-004] Schätztabelle kennt jeden kanonischen DRINK_LEXICON-Typ."""
    canonical = {canonical_name for canonical_name, _default_ml in const.DRINK_LEXICON.values()}
    assert canonical <= set(const.CAFFEINE_MG_PER_100ML)


# --- Zeitzonen-Robustheit: Alt-Bestand (naive ts) + aware Fenster ---
#
# Regression: `window_sums`/`avg_over_window` parsten `ts` im try, verglichen
# aber AUSSERHALB — ein naiver Alt-Zeitstempel gegen ein tz-aware Fenster
# (`dt_util.now()`) warf `TypeError: can't compare offset-naive and offset-aware
# datetimes` und riss den Sensor-Read ab. Zentrale Normalisierung `_normalize_ts`
# weist naiven Werten die Zeitzone der Referenz zu; `_in_window` fängt Restfälle.

_TZ = timezone(timedelta(hours=2))


def test_normalize_ts_assigns_reference_tz_to_naive():
    """[TZ] Naiver ts übernimmt die Zeitzone der Referenz."""
    ref = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    ts = logic._normalize_ts("2026-08-22T09:00:00", ref)
    assert ts is not None and ts.tzinfo is not None and ts.utcoffset() == timedelta(hours=2)
    assert ts.hour == 9  # Wanduhrzeit bleibt, nur die tz wird ergänzt


def test_normalize_ts_leaves_aware_value_unchanged():
    """[TZ] Ein tz-aware ts bleibt UNVERÄNDERT (eigene Zone wird nicht ersetzt)."""
    ref = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    aware = datetime(2026, 8, 22, 9, 0, tzinfo=timezone(timedelta(hours=5)))
    assert logic._normalize_ts(aware.isoformat(), ref) == aware


def test_normalize_ts_invalid_or_missing_returns_none():
    """[TZ] Ungültige/fehlende Werte → None (werden übersprungen, kein Crash)."""
    ref = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    assert logic._normalize_ts("kaputt", ref) is None
    assert logic._normalize_ts(None, ref) is None
    assert logic._normalize_ts(12345, ref) is None


def test_in_window_defensive_on_tz_mismatch():
    """[TZ] `_in_window` fängt unerwarteten TypeError defensiv ab (→ False)."""
    naive = datetime(2026, 8, 22, 9, 0)
    aware_start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    aware_end = datetime(2026, 8, 22, 23, 0, tzinfo=_TZ)
    assert logic._in_window(naive, aware_start, aware_end) is False


def test_window_sums_naive_ts_with_aware_window_no_crash():
    """[TZ] Naiver Alt-ts gegen aware Fenster → kein Crash, korrekte Summe."""
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "2026-08-22T09:00:00", "ml": 250, "type": "Kaffee"}]
    sums = logic.window_sums(drinks, start, end)
    assert sums["total_ml"] == 250
    assert sums["count"] == 1
    assert sums["breakdown"] == {"Kaffee": 250}


def test_window_sums_naive_ts_interpreted_as_local_tz_not_utc():
    """[TZ] Naive Wanduhrzeit = lokale Zeitzone, NICHT UTC.

    11:00 als lokal (+02:00) liegt vor dem 12:00-Ende; als UTC (13:00 lokal)
    läge es dahinter. Das Getränk MUSS also zählen.
    """
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "2026-08-22T11:00:00", "ml": 300, "type": "Wasser"}]
    assert logic.window_sums(drinks, start, end)["total_ml"] == 300


def test_window_sums_mixed_naive_and_aware_ts():
    """[TZ] Gemischte naive + aware Einträge: keine Crash, korrekte Summen."""
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [
        {"ts": "2026-08-22T09:00:00", "ml": 250, "type": "Kaffee"},  # naive
        {"ts": "2026-08-22T10:00:00+02:00", "ml": 500, "type": "Wasser"},  # aware
        {"ts": "2026-08-21T20:00:00", "ml": 999, "type": "Wasser"},  # Vortag
        {"ts": "kaputt", "ml": 999},
    ]
    sums = logic.window_sums(drinks, start, end)
    assert sums["total_ml"] == 750
    assert sums["count"] == 2
    assert sums["breakdown"] == {"Kaffee": 250, "Wasser": 500}


def test_window_sums_empty_list():
    """[TZ] Leere Liste → Null-Summe, kein Crash."""
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    assert logic.window_sums([], start, end) == {
        "total_ml": 0,
        "count": 0,
        "breakdown": {},
        "last_ts": None,
    }


def test_window_sums_only_naive_ts():
    """[TZ] Ausschließlich naive Zeitstempel gegen aware Fenster."""
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "2026-08-22T08:00:00", "ml": 100, "type": "Wasser"}]
    assert logic.window_sums(drinks, start, end)["total_ml"] == 100


def test_window_sums_only_aware_ts():
    """[TZ] Ausschließlich aware Zeitstempel (Regression, unverändert)."""
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "2026-08-22T08:00:00+02:00", "ml": 100, "type": "Wasser"}]
    assert logic.window_sums(drinks, start, end)["total_ml"] == 100


def test_window_sums_all_invalid_or_missing_ts_skipped():
    """[TZ] Nur ungültige/fehlende ts → alles übersprungen, keine Summe."""
    start = datetime(2026, 8, 22, 0, 0, tzinfo=_TZ)
    end = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "kaputt", "ml": 500}, {"ml": 500}, {"ts": None, "ml": 500}]
    sums = logic.window_sums(drinks, start, end)
    assert sums["total_ml"] == 0 and sums["count"] == 0


def test_today_sums_naive_ts_with_aware_now_no_crash():
    """[TZ] `today_sums` (delegiert an window_sums) mit aware `now`."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [
        {"ts": "2026-08-22T09:00:00", "ml": 250, "type": "Kaffee"},  # naive
        {"ts": "2026-08-22T10:00:00+02:00", "ml": 500, "type": "Wasser"},  # aware
        {"ts": "2026-08-21T09:00:00", "ml": 999, "type": "Wasser"},  # Vortag
    ]
    sums = logic.today_sums(drinks, now)
    assert sums["total_ml"] == 750
    assert sums["count"] == 2


def test_today_sums_naive_after_now_on_same_day_still_bound():
    """[TZ] Naive Buchung 13:00 mit aware now 12:00 → liegt (lokal) in der Zukunft."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "2026-08-22T13:00:00", "ml": 500, "type": "Wasser"}]
    assert logic.today_sums(drinks, now)["total_ml"] == 0


def test_avg_over_window_naive_ts_with_aware_now_no_crash():
    """[TZ] `avg_over_window` mit naive Alt-Messungen + aware `now`."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    readings = [
        {"ts": "2026-08-22T09:00:00", "sys": 120},  # naive, im Fenster
        {"ts": "2026-08-21T09:00:00+02:00", "sys": 140},  # aware, im Fenster
        {"ts": "kaputt", "sys": 999},
    ]
    assert logic.avg_over_window(readings, "sys", now) == (120 + 140) / 2


def test_avg_over_window_mixed_tz_boundary_excluded():
    """[TZ] Gemischte Einträge außerhalb des Fensters werden korrekt ausgeschlossen."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    readings = [
        {"ts": "2026-08-10T09:00:00", "sys": 100},  # naive, > 7 Tage alt
        {"ts": "2026-08-22T09:00:00+02:00", "sys": 200},  # aware, heute
    ]
    assert logic.avg_over_window(readings, "sys", now) == 200


def test_avg_over_window_only_naive_and_only_aware():
    """[TZ] Nur naive bzw. nur aware Einträge liefern denselben Schnitt."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    naive = [{"ts": "2026-08-22T09:00:00", "sys": 120}]
    aware = [{"ts": "2026-08-22T09:00:00+02:00", "sys": 120}]
    assert logic.avg_over_window(naive, "sys", now) == 120
    assert logic.avg_over_window(aware, "sys", now) == 120


def test_avg_over_window_empty_and_all_invalid_with_aware_now():
    """[TZ] Leere Liste und ausschließlich ungültige ts → None (kein Crash)."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    assert logic.avg_over_window([], "sys", now) is None
    assert logic.avg_over_window([{"ts": "kaputt", "sys": 1}, {"sys": 2}], "sys", now) is None


def test_bp_trend_mixed_naive_and_aware_no_crash():
    """[TZ] `bp_trend` (`_count_valid_bp`/`_avg_in_range`) mit gemischten ts."""
    now = datetime(2026, 8, 13, 8, 0, tzinfo=_TZ)
    readings = [
        # Vorwoche: naive Zeitstempel
        {"ts": "2026-08-01T08:00:00", "sys": 130, "dia": 80},
        {"ts": "2026-08-02T08:00:00", "sys": 130, "dia": 80},
        {"ts": "2026-08-03T08:00:00", "sys": 130, "dia": 80},
        # letzte 7 Tage: aware Zeitstempel
        {"ts": "2026-08-10T08:00:00+02:00", "sys": 150, "dia": 90},
        {"ts": "2026-08-11T08:00:00+02:00", "sys": 150, "dia": 90},
        {"ts": "2026-08-12T08:00:00+02:00", "sys": 150, "dia": 90},
    ]
    trend = logic.bp_trend(readings, now)
    assert trend is not None
    assert trend["direction"] == "rising"
    assert trend["sys_delta"] == 20.0


def test_goal_streak_mixed_naive_and_aware_no_crash():
    """[TZ] `goal_streak` (`_daily_totals_by_day`) mit gemischten ts."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [
        {"ts": "2026-08-22T09:00:00", "ml": 1500, "type": "Wasser"},  # naive
        {"ts": "2026-08-21T09:00:00+02:00", "ml": 1500, "type": "Wasser"},  # aware
        {"ts": "kaputt", "ml": 5000, "type": "Wasser"},
    ]
    assert logic.goal_streak(drinks, 1000, now) == {"current_streak": 2, "best_streak": 2}


def test_drinks_trend_mixed_naive_and_aware_no_crash():
    """[TZ] `drinks_trend` mit aware `now` und gemischten ts."""
    now = datetime(2026, 8, 8, 12, 0, tzinfo=_TZ)
    drinks = [
        {"ts": "2026-08-07T09:00:00", "ml": 700, "type": "Wasser"},  # naive, Vorwoche
        {"ts": "2026-08-06T09:00:00+02:00", "ml": 700, "type": "Wasser"},  # aware, Vorwoche
        {"ts": "2026-08-08T09:00:00", "ml": 100, "type": "Wasser"},  # naive, heute
    ]
    trend = logic.drinks_trend(drinks, now)
    assert trend is not None
    assert trend["today_ml"] == 100
    assert trend["prev_week_avg_ml"] == 200.0
    assert trend["percent"] == -50.0


def test_caffeine_today_naive_ts_with_aware_now_no_crash():
    """[TZ] `caffeine_today` mit naive Alt-Buchungen + aware `now`."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [{"ts": "2026-08-22T09:00:00", "ml": 250, "type": "Kaffee"}]
    assert logic.caffeine_today(drinks, now)["total_mg"] == 100.0


# --- Hydration-Pace (Konzept docs/CONCEPT-UI.md §6.3) ---
#
# Halbzeit-Anker: NOW = 12:00 bei Tagesgrenze 00:00 ⇒ Anteil 0.5,
# Soll = goal * 0.5, Toleranz = 10 % des Ziels (2000 → 200 ml).

_PACE_NOW = datetime(2026, 8, 22, 12, 0)


def _pace_drink(ml: int, ts: str = "2026-08-22T09:00:00") -> dict:
    return {"ts": ts, "ml": ml, "type": "Wasser"}


def test_hydration_pace_ahead_and_forecast_may_exceed_goal():
    """[PACE] Deutlich über dem linearen Soll ⇒ ahead; Forecast darf > Ziel sein."""
    pace = logic.hydration_pace([_pace_drink(1300)], _PACE_NOW, 2000)
    assert pace == {
        "status": "ahead",
        "actual_ml": 1300,
        "expected_ml": 1000.0,
        "delta_ml": 300.0,
        "forecast_ml": 2600.0,
        "percent": 65.0,
    }


def test_hydration_pace_on_track():
    """[PACE] Genau auf dem linearen Soll ⇒ on_track, delta 0."""
    pace = logic.hydration_pace([_pace_drink(1000)], _PACE_NOW, 2000)
    assert pace["status"] == "on_track"
    assert pace["delta_ml"] == 0.0
    assert pace["forecast_ml"] == 2000.0
    assert pace["percent"] == 50.0


def test_hydration_pace_behind():
    """[PACE] Deutlich unter dem linearen Soll ⇒ behind."""
    pace = logic.hydration_pace([_pace_drink(600)], _PACE_NOW, 2000)
    assert pace["status"] == "behind"
    assert pace["delta_ml"] == -400.0
    assert pace["forecast_ml"] == 1200.0
    assert pace["percent"] == 30.0


def test_hydration_pace_tolerance_boundary_is_on_track():
    """[PACE] |delta| exakt auf der Toleranz (200 ml) ⇒ noch on_track."""
    assert logic.hydration_pace([_pace_drink(1200)], _PACE_NOW, 2000)["status"] == "on_track"
    assert logic.hydration_pace([_pace_drink(800)], _PACE_NOW, 2000)["status"] == "on_track"


def test_hydration_pace_never_returns_goal_reached():
    """[PACE] `goal_reached` vergibt die UI-Schicht — logic liefert nur 3 Werte."""
    pace = logic.hydration_pace([_pace_drink(3000)], _PACE_NOW, 2000)
    assert pace["status"] == "ahead"


def test_hydration_pace_empty_drinks_is_zero_actual():
    """[PACE] Keine Buchungen ⇒ actual 0 (bei Halbzeit ⇒ behind)."""
    pace = logic.hydration_pace([], _PACE_NOW, 2000)
    assert pace["actual_ml"] == 0
    assert pace["status"] == "behind"
    assert pace["percent"] == 0.0


def test_hydration_pace_non_positive_goal_is_undefined():
    """[PACE] goal <= 0 ⇒ kein Soll-Verlauf; Ist-Stand bleibt erhalten."""
    drinks = [_pace_drink(1500)]
    for goal in (0, -500):
        pace = logic.hydration_pace(drinks, _PACE_NOW, goal)
        assert pace["status"] is None
        assert pace["actual_ml"] == 1500
        assert pace["expected_ml"] is None
        assert pace["delta_ml"] is None
        assert pace["forecast_ml"] is None
        assert pace["percent"] == 0.0


def test_hydration_pace_invalid_goal_is_robust():
    """[PACE] Ungültiges Ziel (None/Text) ⇒ kein Crash, wie goal <= 0 behandelt."""
    for goal in (None, "kein-ziel"):
        pace = logic.hydration_pace([], _PACE_NOW, goal)
        assert pace["status"] is None
        assert pace["percent"] == 0.0


def test_hydration_pace_at_day_start_no_division_by_zero():
    """[PACE] Exakt am Tagesbeginn (Anteil 0): forecast None, kein ZeroDivisionError."""
    at_start = datetime(2026, 8, 22, 0, 0)
    pace = logic.hydration_pace([], at_start, 2000)
    assert pace["expected_ml"] == 0.0
    assert pace["delta_ml"] == 0.0
    assert pace["status"] == "on_track"
    assert pace["forecast_ml"] is None
    assert pace["percent"] == 0.0


def test_hydration_pace_at_day_start_with_intake_is_ahead():
    """[PACE] Erste Buchung direkt am Tagesbeginn ⇒ Soll 0, also ahead."""
    at_start = datetime(2026, 8, 22, 0, 30)
    pace = logic.hydration_pace([_pace_drink(500, "2026-08-22T00:15:00")], at_start, 2000)
    assert pace["actual_ml"] == 500
    assert pace["expected_ml"] == 41.7  # 2000 * 0.5 h / 24 h
    assert pace["status"] == "ahead"


def test_hydration_pace_shortly_before_day_end():
    """[PACE] Anteil ~1 kurz vor Tagesende: Forecast knapp über dem Ist-Stand."""
    now = datetime(2026, 8, 22, 23, 30)
    pace = logic.hydration_pace([_pace_drink(1900)], now, 2000)
    assert pace["status"] == "on_track"  # Soll 1958.3, Toleranz 200
    assert pace["expected_ml"] == pytest.approx(1958.3, abs=0.1)
    assert pace["forecast_ml"] == pytest.approx(1940.4, abs=0.1)


def test_hydration_pace_respects_reset_hour_boundary():
    """[PACE] Tagesgrenze 04:00: 03:00-Buchung zählt zum Vortag, Fenster = 8 h."""
    drinks = [
        _pace_drink(500, "2026-08-22T03:00:00"),  # vor 04:00 → Vortag
        _pace_drink(300, "2026-08-22T09:00:00"),  # heute
    ]
    pace = logic.hydration_pace(drinks, _PACE_NOW, 2000, hour=4)
    assert pace["actual_ml"] == 300
    assert pace["expected_ml"] == 666.7  # 2000 * 8 h / 24 h
    assert pace["status"] == "behind"


def test_hydration_pace_respects_reset_minute_boundary():
    """[PACE] Grenze mit Minute != 0 (06:30): Fenster = 5,5 h."""
    drinks = [_pace_drink(500, "2026-08-22T06:00:00")]  # vor 06:30 → Vortag
    pace = logic.hydration_pace(drinks, _PACE_NOW, 2000, hour=6, minute=30)
    assert pace["actual_ml"] == 0
    assert pace["expected_ml"] == pytest.approx(2000 * 5.5 / 24, abs=0.1)
    assert pace["status"] == "behind"


def test_hydration_pace_mixed_naive_and_aware_ts_no_crash():
    """[TZ] Gemischte naive/aware ts + ungültiger ts ⇒ kein Crash, korrekter Ist-Stand."""
    now = datetime(2026, 8, 22, 12, 0, tzinfo=_TZ)
    drinks = [
        {"ts": "2026-08-22T09:00:00", "ml": 600, "type": "Wasser"},  # naive
        {"ts": "2026-08-22T10:00:00+02:00", "ml": 600, "type": "Wasser"},  # aware
        {"ts": "2026-08-21T20:00:00", "ml": 999, "type": "Wasser"},  # Vortag
        {"ts": "kaputt", "ml": 999, "type": "Wasser"},
    ]
    pace = logic.hydration_pace(drinks, now, 2000)
    assert pace["actual_ml"] == 1200
    assert pace["status"] == "on_track"  # delta +200 == Toleranz
    assert pace["percent"] == 60.0


def test_hydration_pace_is_consistent_with_today_sums():
    """[PACE] `actual_ml` ist exakt die heutige Summe (`today_sums`)."""
    now = datetime(2026, 8, 22, 15, 0)
    drinks = [
        _pace_drink(250, "2026-08-22T08:00:00"),
        _pace_drink(500, "2026-08-22T13:00:00"),
        _pace_drink(999, "2026-08-21T20:00:00"),  # Vortag
    ]
    pace = logic.hydration_pace(drinks, now, 2000, hour=4)
    assert pace["actual_ml"] == logic.today_sums(drinks, now, hour=4)["total_ml"] == 750


# --- REQ-HOM-112: Wohlbefinden-Score (rein abgeleitet, HA-frei) -------------

# Erwartete Skala der aktuellen Zustände: Index + 1 (1 = schlechtester).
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

# Synthetische Zustandsliste mit EINER zusätzlichen Stufe (Skala 1…11).
_SYNTHETIC_WELLBEING_STATES = [
    {"key": "very_bad", "label": "Sehr schlecht"},
    {"key": "awful", "label": "Elend"},
    {"key": "bad", "label": "Schlecht"},
    {"key": "poor", "label": "Mäßig"},
    {"key": "okay", "label": "Okay"},
    {"key": "mixed", "label": "Durchwachsen"},
    {"key": "good", "label": "Gut"},
    {"key": "very_good", "label": "Sehr gut"},
    {"key": "great", "label": "Großartig"},
    {"key": "excellent", "label": "Ausgezeichnet"},
    {"key": "superb", "label": "Hervorragend"},
]


def test_req_hom_112_wellbeing_score_maps_every_state_to_index_plus_one():
    """[REQ-HOM-112] Jeder Zustand aus WELLBEING_STATES ⇒ Index + 1."""
    scores = {state["key"]: logic.wellbeing_score(state["key"]) for state in logic.WELLBEING_STATES}

    assert scores == _EXPECTED_WELLBEING_SCORES
    # Die Reihenfolge der Zustandsliste ist die aufsteigende Qualität —
    # der Score folgt ihr (Index + 1), er ist nicht hartkodiert.
    assert [state["key"] for state in logic.WELLBEING_STATES] == list(_EXPECTED_WELLBEING_SCORES)


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("very_bad", 1),
        ("awful", 2),
        ("bad", 3),
        ("poor", 4),
        ("okay", 5),
        ("mixed", 6),
        ("good", 7),
        ("very_good", 8),
        ("great", 9),
        ("excellent", 10),
    ],
)
def test_req_hom_112_wellbeing_score_explicit_scale_values(key, expected):
    """[REQ-HOM-112] Feste Skala: very_bad=1 … excellent=10."""
    assert logic.wellbeing_score(key) == expected


@pytest.mark.parametrize("key", ["super_good", "bogus", "superb", "VERY_BAD", "Good"])
def test_req_hom_112_wellbeing_score_unknown_key_returns_none(key):
    """[REQ-HOM-112] Unbekannter Key ⇒ None (nie 0, nie geraten)."""
    assert logic.wellbeing_score(key) is None


def test_req_hom_112_wellbeing_score_missing_key_returns_none():
    """[REQ-HOM-112] Fehlender Wert (None) ⇒ None (HA-State `unknown`)."""
    assert logic.wellbeing_score(None) is None


def test_req_hom_112_wellbeing_score_empty_string_returns_none():
    """[REQ-HOM-112] Leerer String ⇒ None (kein Treffer auf einer leeren Stufe)."""
    assert logic.wellbeing_score("") is None


@pytest.mark.parametrize("value", [3, 3.5, [], {}, (), True])
def test_req_hom_112_wellbeing_score_non_string_input_returns_none(value):
    """[REQ-HOM-112] Nicht-String-Eingaben ⇒ None (defensiv, kein Absturz)."""
    assert logic.wellbeing_score(value) is None


def test_req_hom_112_wellbeing_score_scale_follows_wellbeing_states(monkeypatch):
    """[REQ-HOM-112] Skala folgt `WELLBEING_STATES` — keine Hartcodierung.

    Kern-Beweis: wird die Zustandsliste um eine sechste Stufe erweitert, so
    bekommt diese den Score 6, während die bisherigen Stufen 1…5 unverändert
    bleiben. Eine hartcodierte Skala (z. B. `if key == "good": return 4`)
    würde hier scheitern.
    """
    monkeypatch.setattr(logic, "WELLBEING_STATES", _SYNTHETIC_WELLBEING_STATES)

    # (a) Die neue Stufe bekommt den Score 11 …
    assert logic.wellbeing_score("superb") == 11
    # (b) … die bisherigen Stufen bleiben unverändert (alte Keys auf
    #     ungeraden Stufen).
    assert logic.wellbeing_score("very_bad") == 1
    assert logic.wellbeing_score("bad") == 3
    assert logic.wellbeing_score("okay") == 5
    assert logic.wellbeing_score("good") == 7
    assert logic.wellbeing_score("great") == 9
    # Höchstwert = Anzahl der Zustände.
    assert max(logic.wellbeing_score(state["key"]) for state in logic.WELLBEING_STATES) == len(
        logic.WELLBEING_STATES
    )


def test_req_hom_112_wellbeing_score_never_returns_zero():
    """[REQ-HOM-112] Nie 0: der schlechteste bekannte Key liefert 1.

    0 würde als schlechtester Wert den Verlauf verfälschen — deshalb muss
    der Score für bekannte Stufen immer >= 1 sein.
    """
    scores = [logic.wellbeing_score(state["key"]) for state in logic.WELLBEING_STATES]

    assert scores == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert min(scores) == 1
    assert 0 not in scores
    assert logic.wellbeing_score("very_bad") == 1
    assert logic.wellbeing_score("very_bad") != 0


# --- REQ-HOM-112: Frontend-Spiegel der Wohlbefinden-Skala --------------------
#
# Serverseitig waechst die Skala automatisch mit: `logic.wellbeing_score`
# liest `const.WELLBEING_STATES` zur AUFrufZEIT (Index + 1). Die Frontends
# haben dagegen EIGENE Spiegel dieser Zustandsliste:
#
#   * Panel: `WELLBEING_STATES` in `health-o-mat-panel-base.js`
#   * Karte: `WELLBEING_SCALE`  in `health-o-mat-card.js`
#
# Ein still veralteter Spiegel liefert stille Falschwerte: Score-Maximum,
# Y-Achse, Emoji-/Label-Zuordnung und die clientseitige Ableitung aus dem
# Key. Deshalb werden die Spiegel hier an die Server-Skala gepinnt — ohne
# JS-Runner, nur Quelltext-Analyse der Array-Literale.

_WWW_DIR = os.path.join(_COMPONENT_DIR, "www")
_PANEL_BASE_JS = os.path.join(_WWW_DIR, "health-o-mat-panel-base.js")
_CARD_JS = os.path.join(_WWW_DIR, "health-o-mat-card.js")


def _js_array_keys(path: str, name: str) -> list[str]:
    """Die `key`-Werte des JS-Array-Literals `name` — in Deklarationsreihenfolge.

    Ermittelt wird der Array-Inhalt per Klammerzaehlung (robust gegen
    Formatierung) und daraus die `key`-Eigenschaften per Regex gelesen.
    """
    with open(path, encoding="utf-8") as handle:
        text = handle.read()

    match = re.search(rf"\b{re.escape(name)}\s*=\s*\[", text)
    assert match is not None, f"{name} fehlt in {os.path.basename(path)}"

    depth = 1
    index = match.end()
    while index < len(text) and depth:
        if text[index] == "[":
            depth += 1
        elif text[index] == "]":
            depth -= 1
        index += 1
    assert depth == 0, f"das Array-Literal {name} in {os.path.basename(path)} ist nicht geschlossen"

    block = text[match.end() : index - 1]
    return re.findall(r'\bkey\s*:\s*"([^"]+)"', block)


def _server_scale_keys() -> list[str]:
    """Die kanonische Server-Skala (Reihenfolge = aufsteigende Qualitaet)."""
    return [state["key"] for state in const.WELLBEING_STATES]


def _assert_mirror_matches(mirror_keys: list[str], expected: list[str], label: str) -> None:
    """Prueft einen Frontend-Spiegel gegen die Server-Skala (Keys + Reihenfolge)."""
    assert len(mirror_keys) == len(expected), (
        f"{label}: der Spiegel hat {len(mirror_keys)} Stufen, die Server-Skala {len(expected)} "
        "— das Score-Maximum der Frontends waere falsch"
    )
    assert mirror_keys == expected, (
        f"{label}: der Spiegel weicht von der Server-Skala ab — "
        f"Spiegel {mirror_keys} != Server {expected}"
    )


def test_req_hom_112_frontend_wellbeing_mirrors_match_server_scale():
    """[REQ-HOM-112] Beide Frontend-Spiegel == `const.WELLBEING_STATES`.

    Geprueft werden Schluesselliste UND Reihenfolge (die Reihenfolge definiert
    den Score: Index + 1) sowie die Laenge (Score-Maximum der Frontends ==
    Laenge der Server-Skala). Eine zusaetzliche oder fehlende Stufe im Spiegel
    waere ein stiller Fehler — der Score waere dann an der falschen Stelle.
    """
    expected = _server_scale_keys()

    _assert_mirror_matches(
        _js_array_keys(_PANEL_BASE_JS, "WELLBEING_STATES"), expected, "Panel (WELLBEING_STATES)"
    )
    _assert_mirror_matches(
        _js_array_keys(_CARD_JS, "WELLBEING_SCALE"), expected, "Karte (WELLBEING_SCALE)"
    )


def test_req_hom_112_frontend_wellbeing_mirror_check_detects_deviation():
    """[REQ-HOM-112] Gegenbeweis: der Spiegel-Check weist Abweichungen nach.

    Ohne diesen Gegenbeweis waere der Pinning-Test ein "always green"-Test:
    ein Spiegel mit zusaetzlicher Stufe, fehlender Stufe, vertauschter
    Reihenfolge oder ersetztem Key muesste den Check fehlschlagen lassen.
    """
    expected = _server_scale_keys()

    # Kontrollfall: der unveränderte Spiegel besteht den Check.
    _assert_mirror_matches(list(expected), expected, "Karte")

    # (a) eine zusaetzliche Stufe (Skala waechst, der Spiegel nicht)
    with pytest.raises(AssertionError):
        _assert_mirror_matches([*expected, "excellent"], expected, "Karte")
    # (b) eine fehlende Stufe
    with pytest.raises(AssertionError):
        _assert_mirror_matches(expected[:-1], expected, "Karte")
    # (c) vertauschte Reihenfolge (aendert die Score-Zuordnung)
    with pytest.raises(AssertionError):
        _assert_mirror_matches(list(reversed(expected)), expected, "Karte")
    # (d) gleich lange Liste mit einem anderen Key
    with pytest.raises(AssertionError):
        _assert_mirror_matches([*expected[:-1], "unknown_key"], expected, "Karte")


# --- Wellbeing-Ausbau: Numerik + eigene Bilder ------------------------------


@pytest.mark.parametrize(
    ("score", "expected"),
    [(1, "very_bad"), (2, "awful"), (5, "okay"), (7, "good"), (9, "great"), (10, "excellent")],
)
def test_wellbeing_key_for_score_maps_numbers_to_keys(score, expected):
    """Score 1..10 wird auf den kanonischen Key abgebildet."""
    assert logic.wellbeing_key_for_score(score) == expected


@pytest.mark.parametrize("score", [0, 11, -1, None, "x", 3.9])
def test_wellbeing_key_for_score_rejects_invalid(score):
    """Ungültige Scores liefern None (3.9 wird bewusst nicht geraten)."""
    assert logic.wellbeing_key_for_score(score) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("stufe1.png", "/local/stufe1.png"),
        ("local/stufe1.png", "/local/stufe1.png"),
        ("/local/wellbeing/stufe2.jpg", "/local/wellbeing/stufe2.jpg"),
        ("https://example.org/a.webp", "https://example.org/a.webp"),
        ("data:image/png;base64,AAAA", "data:image/png;base64,AAAA"),
        ("", None),
        ("stufe1.html", None),
        ("javascript:alert(1).png", None),
        ("/local/../secret.png", None),
        ("https://example.org/a.exe", None),
    ],
)
def test_normalize_wellbeing_image(raw, expected):
    """Bild-Referenzen werden defensiv normalisiert (nur PNG/JPG/WebP)."""
    assert logic.normalize_wellbeing_image(raw) == expected


def test_wellbeing_scale_includes_images_and_scores():
    """Die Skala trägt je Eintrag Key, Emoji, Score und optionales Bild."""
    scale = logic.wellbeing_scale({"good": "/local/good.png", "bogus": "x.png"})

    assert [entry["score"] for entry in scale] == list(range(1, 11))
    good = next(entry for entry in scale if entry["key"] == "good")
    assert good["image"] == "/local/good.png"
    assert all(entry["key"] != "bogus" for entry in scale)
    # Frische Kopien: Änderungen am Ergebnis dürfen const nicht verändern.
    scale[0]["label"] = "x"
    assert logic.WELLBEING_STATES[0]["label"] != "x"


# --- M2b: Audit-Cap aus Options + Kind-Normalisierung -----------------------


def test_audit_limit_from_options_defaults_and_bounds():
    """[M2b] Default 1000, 0 = unbegrenzt, Negative/Unsinn → Default, Max-Cap."""
    assert logic.audit_limit_from_options(None) == 1000
    assert logic.audit_limit_from_options({}) == 1000
    assert logic.audit_limit_from_options({"other": 1}) == 1000
    assert logic.audit_limit_from_options({"audit_limit": 0}) == 0
    assert logic.audit_limit_from_options({"audit_limit": 250}) == 250
    assert logic.audit_limit_from_options({"audit_limit": -5}) == 1000
    assert logic.audit_limit_from_options({"audit_limit": "viele"}) == 1000
    assert logic.audit_limit_from_options({"audit_limit": True}) == 1000
    assert logic.audit_limit_from_options({"audit_limit": 10_000_000}) == 1_000_000
    # Nicht-Mapping (z. B. Mock) → Default, kein Crash.
    assert logic.audit_limit_from_options(object()) == 1000


def test_normalize_history_kind_aliases_and_unknown():
    """[M2b] `kind`-Aliase: readings → blood_pressure, leer/unbekannt → None."""
    assert logic.normalize_history_kind("drinks") == "drinks"
    assert logic.normalize_history_kind("drink") == "drinks"
    assert logic.normalize_history_kind("blood_pressure") == "blood_pressure"
    assert logic.normalize_history_kind("readings") == "blood_pressure"
    assert logic.normalize_history_kind("Wellbeing") == "wellbeing"
    assert logic.normalize_history_kind("") is None
    assert logic.normalize_history_kind(None) is None
    assert logic.normalize_history_kind("tea") is None

    # [Issue #70] Laborwerte sind ein eigenes Verlaufsziel — alle drei Schreibweisen
    # lösen über dasselbe kanonische Ziel auf (WS `list_history`/`void_entry`).
    assert logic.normalize_history_kind("lab_values") == "lab_values"
    assert logic.normalize_history_kind("lab_value") == "lab_values"
    assert logic.normalize_history_kind("lab_readings") == "lab_values"
    assert logic.normalize_history_kind("Lab_Values") == "lab_values"

    assert set(logic.HISTORY_KINDS) == set(logic.HISTORY_LIST_BY_KIND)
    assert set(logic.HISTORY_KINDS) == set(logic.VOID_METHOD_BY_KIND)
    assert set(logic.HISTORY_KINDS) == set(logic.RESTORE_METHOD_BY_KIND)
    # Bewusste Ausnahme: Labor-Undo ist marker-spezifisch
    # (`remove_last_lab_reading`) und hat kein globales "letzter Eintrag".
    assert set(logic.HISTORY_KINDS) - {"lab_values"} == set(logic.REMOVE_LAST_METHOD_BY_KIND)
    assert logic.HISTORY_KIND_LAB not in logic.REMOVE_LAST_METHOD_BY_KIND


# --- REQ-HOM-120: Rückdatierung — Zeitstempel-Helfer ------------------------


def test_req_hom_120_parse_entry_timestamp_accepts_z_and_offsets():
    """[REQ-HOM-120] ISO mit `Z` und mit Offset werden korrekt gelesen."""
    now = datetime(2026, 10, 25, 12, 0, tzinfo=UTC)

    with_z = logic.parse_entry_timestamp("2026-10-25T10:00:00Z", now=now)
    assert with_z == datetime(2026, 10, 25, 10, 0, tzinfo=UTC)
    assert with_z.utcoffset() == timedelta(0)

    with_offset = logic.parse_entry_timestamp("2026-10-25T12:00:00+02:00", now=now)
    assert with_offset == datetime(2026, 10, 25, 10, 0, tzinfo=UTC)

    # Offset-Wert wird in die Referenzzone umgerechnet (nicht nur verglichen).
    local = logic.parse_entry_timestamp("2026-10-25T10:00:00+00:00", now=now, tz=_BERLIN)
    assert local is not None
    assert local.utcoffset() == timedelta(hours=1)  # Winterzeit (Ende Oktober)
    assert (local.hour, local.minute) == (11, 0)


def test_req_hom_120_parse_entry_timestamp_naive_is_local_time():
    """[REQ-HOM-120] Naive Werte gelten als lokale Zeit (Sommer +2, Winter +1)."""
    summer_now = datetime(2026, 7, 1, 13, 0, tzinfo=_BERLIN)
    summer = logic.parse_entry_timestamp("2026-07-01T12:00:00", now=summer_now, tz=_BERLIN)
    assert summer is not None
    assert summer.utcoffset() == timedelta(hours=2)
    assert (summer.hour, summer.minute) == (12, 0)

    winter_now = datetime(2026, 1, 15, 13, 0, tzinfo=_BERLIN)
    winter = logic.parse_entry_timestamp("2026-01-15T12:00:00", now=winter_now, tz=_BERLIN)
    assert winter is not None
    assert winter.utcoffset() == timedelta(hours=1)

    # DST-Fenster rechnet denselben UTC-Wert in die jeweilige Lokalzeit um.
    assert summer.astimezone(UTC) == datetime(2026, 7, 1, 10, 0, tzinfo=UTC)
    assert winter.astimezone(UTC) == datetime(2026, 1, 15, 11, 0, tzinfo=UTC)


def test_req_hom_120_parse_entry_timestamp_rejects_future_with_tolerance():
    """[REQ-HOM-120] Zukunft: bis 5 Minuten Toleranz, darüber None."""
    now = datetime(2026, 10, 25, 12, 0, tzinfo=UTC)

    assert (
        logic.parse_entry_timestamp((now + timedelta(minutes=5)).isoformat(), now=now) is not None
    )
    assert (
        logic.parse_entry_timestamp((now + timedelta(minutes=5, seconds=1)).isoformat(), now=now)
        is None
    )
    assert logic.parse_entry_timestamp("2026-10-26T12:00:00Z", now=now) is None


def test_req_hom_120_parse_entry_timestamp_rejects_too_old_values():
    """[REQ-HOM-120] Vor 1900 ist kein plausibler Erfassungszeitpunkt."""
    now = datetime(2026, 10, 25, 12, 0, tzinfo=UTC)

    assert logic.parse_entry_timestamp("1899-12-31T23:59:59Z", now=now) is None
    accepted = logic.parse_entry_timestamp("1900-01-01T00:00:00Z", now=now)
    assert accepted == datetime(1900, 1, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    "value",
    ["", "   ", "kaputt", "2026-13-01T00:00:00", "2026-10-25T25:00:00", None, 42, [], {}],
)
def test_req_hom_120_parse_entry_timestamp_rejects_garbage(value):
    """[REQ-HOM-120] Ungültige Werte liefern None statt einer Ausnahme."""
    now = datetime(2026, 10, 25, 12, 0, tzinfo=UTC)
    assert logic.parse_entry_timestamp(value, now=now) is None


def test_req_hom_120_parse_entry_timestamp_defaults_to_local_reference():
    """[REQ-HOM-120] Ohne `tz`/`now`: lokale Systemzone, kein Naivitätsfehler."""
    parsed = logic.parse_entry_timestamp("2026-10-25T10:00:00")
    assert parsed is not None
    assert parsed.tzinfo is not None

    # Naives `now` (z. B. monkeypatchter Test-Stub) wird ebenfalls toleriert.
    parsed_naive_now = logic.parse_entry_timestamp(
        "2026-10-25T10:00:00", now=datetime(2026, 10, 25, 12, 0)
    )
    assert parsed_naive_now is not None and parsed_naive_now.tzinfo is not None


# --- REQ-HOM-122: Laborwerte — Marker-Auflösung + Einheiten-Konvertierung ---


def test_req_hom_122_resolve_lab_marker_catalog_key():
    from custom_components.health_o_mat import logic

    resolved = logic.resolve_lab_marker("alt", [])
    assert resolved is not None
    key, marker = resolved
    assert key == "alt"
    assert marker["canonical_unit"] == "U/L"
    assert marker["is_custom"] is False


def test_req_hom_122_resolve_lab_marker_resolves_german_alias():
    from custom_components.health_o_mat import logic

    key, marker = logic.resolve_lab_marker("gpt", [])
    assert key == "alt"
    assert marker["canonical_unit"] == "U/L"


def test_req_hom_122_resolve_lab_marker_alias_is_case_insensitive():
    from custom_components.health_o_mat import logic

    key, _marker = logic.resolve_lab_marker("GPT", [])
    assert key == "alt"


def test_req_hom_122_resolve_lab_marker_unknown_returns_none():
    from custom_components.health_o_mat import logic

    assert logic.resolve_lab_marker("not_a_marker", []) is None


def test_req_hom_122_resolve_lab_marker_custom_key():
    from custom_components.health_o_mat import logic

    custom = [{"key": "vitamin_d", "name": "Vitamin D", "category": "other", "unit": "ng/mL"}]
    key, marker = logic.resolve_lab_marker("vitamin_d", custom)
    assert key == "vitamin_d"
    assert marker["is_custom"] is True
    assert marker["canonical_unit"] == "ng/mL"


def test_req_hom_122_convert_lab_value_same_unit_passes_through():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["alt"]
    value, unit = logic.convert_lab_value(marker, 32.0, "U/L")
    assert value == 32.0
    assert unit == "U/L"


def test_req_hom_122_convert_lab_value_defaults_to_canonical_when_unit_missing():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["alt"]
    value, unit = logic.convert_lab_value(marker, 32.0, None)
    assert value == 32.0
    assert unit == "U/L"


def test_req_hom_122_convert_lab_value_converts_alt_unit_bidirectionally():
    """Creatinine: 1.1 mg/dL and 97.24 µmol/L round-trip to the same canonical value."""
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["creatinine"]
    from_mgdl, unit1 = logic.convert_lab_value(marker, 1.1, "mg/dL")
    from_canonical, unit2 = logic.convert_lab_value(marker, from_mgdl, "µmol/L")
    assert unit1 == unit2 == "µmol/L"
    assert from_canonical == from_mgdl  # same unit in -> no change
    assert round(from_mgdl, 2) == 97.24


def test_req_hom_122_convert_lab_value_unit_match_is_case_and_space_insensitive():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["creatinine"]
    value, unit = logic.convert_lab_value(marker, 1.1, "  MG/DL  ")
    assert unit == "µmol/L"
    assert round(value, 2) == 97.24


def test_req_hom_122_convert_lab_value_accepts_greek_mu_variant():
    """[REQ-HOM-122/N-5] ``μmol/L`` (U+03BC) ist dieselbe Einheit wie ``µmol/L`` (U+00B5).

    Fremd-CSVs liefern das griechische My statt des Mikro-Zeichens; die
    NFKC-Normalisierung des Vergleichs faltet beide Formen. Die gespeicherte
    Anzeige-Einheit bleibt unverändert die kanonische Schreibweise.
    """
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["creatinine"]
    assert marker["canonical_unit"] == "µmol/L"  # U+00B5, unverändert gespeichert

    value, unit = logic.convert_lab_value(marker, 97.24, "\u03bcmol/L")

    assert unit == "µmol/L"
    assert value == 97.24


def test_req_hom_122_convert_lab_value_alt_unit_matches_across_mu_variants():
    """[REQ-HOM-122/N-5] Alt-Einheit mit Mikro-Zeichen trifft Eingabe mit My."""
    from custom_components.health_o_mat import logic

    marker = {
        "canonical_unit": "U/L",
        "alt_units": {"µmol/L": 2.0},  # U+00B5 im Katalog
    }

    value, unit = logic.convert_lab_value(marker, 10.0, "\u03bcmol/L")  # U+03BC

    assert unit == "U/L"
    assert value == 20.0


def test_req_hom_122_convert_lab_value_unsupported_unit_raises():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["alt"]
    import pytest

    with pytest.raises(ValueError, match="unsupported_unit"):
        logic.convert_lab_value(marker, 32.0, "mg/dL")


def test_req_hom_122_convert_lab_value_custom_marker_alt_unit():
    from custom_components.health_o_mat import logic

    custom = [
        {
            "key": "vitamin_d",
            "name": "Vitamin D",
            "category": "other",
            "unit": "ng/mL",
            "alt_unit": {"unit": "nmol/L", "factor_to_canonical": 0.4},
        }
    ]
    _key, marker = logic.resolve_lab_marker("vitamin_d", custom)
    value, unit = logic.convert_lab_value(marker, 100.0, "nmol/L")
    assert unit == "ng/mL"
    assert value == 40.0


def test_req_hom_122_normalize_lab_custom_markers_generates_key_from_name():
    from custom_components.health_o_mat import logic

    result = logic.normalize_lab_custom_markers(
        [{"name": "Vitamin D", "category": "other", "unit": "ng/mL"}]
    )
    assert result[0]["key"] == "vitamin_d"


def test_req_hom_122_normalize_lab_custom_markers_dedupes_key_collisions():
    from custom_components.health_o_mat import logic

    result = logic.normalize_lab_custom_markers(
        [
            {"name": "Vitamin D", "category": "other", "unit": "ng/mL"},
            {"name": "Vitamin D", "category": "other", "unit": "nmol/L"},
        ]
    )
    keys = [item["key"] for item in result]
    assert keys == ["vitamin_d", "vitamin_d_2"]


def test_req_hom_122_normalize_lab_custom_markers_rejects_catalog_key_collision():
    from custom_components.health_o_mat import logic

    # "alt" is a catalog key — a custom marker with that generated key must
    # not shadow it; it gets suffixed instead.
    result = logic.normalize_lab_custom_markers(
        [{"name": "ALT", "category": "other", "unit": "U/L"}]
    )
    assert result[0]["key"] == "alt_2"


# --- REQ-HOM-122: Laborwerte — Referenzbereich + In-Range-Prüfung ---


def test_req_hom_122_resolve_lab_reference_uses_catalog_default():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["alt"]
    ref_min, ref_max = logic.resolve_lab_reference("alt", marker, {})
    assert (ref_min, ref_max) == (10, 50)


def test_req_hom_122_resolve_lab_reference_applies_override():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["alt"]
    overrides = {"alt": {"ref_min": 5, "ref_max": 45}}
    ref_min, ref_max = logic.resolve_lab_reference("alt", marker, overrides)
    assert (ref_min, ref_max) == (5, 45)


def test_req_hom_122_resolve_lab_reference_partial_override_keeps_other_bound():
    from custom_components.health_o_mat import logic

    marker = logic.LAB_MARKERS["alt"]
    overrides = {"alt": {"ref_min": 5}}
    ref_min, ref_max = logic.resolve_lab_reference("alt", marker, overrides)
    assert (ref_min, ref_max) == (5, 50)


def test_req_hom_122_lab_marker_in_range_within_bounds():
    from custom_components.health_o_mat import logic

    assert logic.lab_marker_in_range(30, 10, 50) is True


def test_req_hom_122_lab_marker_in_range_below_min():
    from custom_components.health_o_mat import logic

    assert logic.lab_marker_in_range(5, 10, 50) is False


def test_req_hom_122_lab_marker_in_range_above_max():
    from custom_components.health_o_mat import logic

    assert logic.lab_marker_in_range(60, 10, 50) is False


def test_req_hom_122_lab_marker_in_range_one_sided_bound():
    from custom_components.health_o_mat import logic

    assert logic.lab_marker_in_range(100, 90, None) is True
    assert logic.lab_marker_in_range(80, 90, None) is False


def test_req_hom_122_lab_marker_in_range_no_reference_is_none():
    from custom_components.health_o_mat import logic

    assert logic.lab_marker_in_range(30, None, None) is None


def test_req_hom_122_lab_marker_in_range_no_value_is_none():
    from custom_components.health_o_mat import logic

    assert logic.lab_marker_in_range(None, 10, 50) is None


def test_req_hom_122_normalize_lab_ref_overrides_drops_unknown_markers():
    from custom_components.health_o_mat import logic

    result = logic.normalize_lab_ref_overrides(
        {"alt": {"ref_min": 5}, "not_a_marker": {"ref_min": 1}}
    )
    assert result == {"alt": {"ref_min": 5}}


def test_req_hom_122_normalize_lab_hidden_categories_drops_unknown_keys():
    from custom_components.health_o_mat import logic

    result = logic.normalize_lab_hidden_categories(["thyroid", "not_a_category"])
    assert result == ["thyroid"]


def test_req_hom_122_normalize_lab_hidden_categories_non_list_is_empty():
    from custom_components.health_o_mat import logic

    assert logic.normalize_lab_hidden_categories(None) == []


# --- REQ-HOM-123/129: Laborbericht-Batch (HA-frei) --------------------------


def test_req_hom_123_coerce_lab_number_rejects_bool_nan_inf_and_non_numbers():
    from custom_components.health_o_mat import logic

    assert logic.coerce_lab_number(32) == 32.0
    assert logic.coerce_lab_number("32.5") == 32.5
    assert logic.coerce_lab_number(0) == 0.0
    for rejected in (True, False, float("nan"), float("inf"), float("-inf"), "abc", None):
        assert logic.coerce_lab_number(rejected) is None, rejected


def test_req_hom_123_lab_report_error_builds_the_contract_shape():
    from custom_components.health_o_mat import logic

    row_error = logic.lab_report_error("unknown_marker", {"row": 3, "marker": "kreatinin"})
    assert row_error == {
        "code": "unknown_marker",
        "params": {"row": 3, "marker": "kreatinin"},
        "message": "unknown_marker (row=3, marker=kreatinin)",
    }

    duplicate = logic.lab_report_error(
        "duplicate_marker", {"row": 2, "marker": "gpt", "first_row": 1}
    )
    assert duplicate["message"] == "duplicate_marker (row=2, marker=gpt, first_row=1)"

    too_many = logic.lab_report_error("too_many_rows", {"count": 201, "limit": 200})
    assert too_many["message"] == "too_many_rows (count=201, limit=200)"

    invalid_ts = logic.lab_report_error("invalid_ts", {"value": "kaputt"})
    assert invalid_ts["message"] == "invalid_ts (value=kaputt)"

    assert (
        logic.lab_report_error("no_active_report", {"ts": "2026-11-01T09:15:00+01:00"})["message"]
        == "no_active_report (ts=2026-11-01T09:15:00+01:00)"
    )


def test_req_hom_123_validate_rows_converts_and_keeps_reported_values():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [
            {"marker": "creatinine", "value": 1.1, "unit": "mg/dL"},
            {"marker": "tsh", "value": "1.9"},
        ]
    )

    assert error is None
    assert [row["marker_key"] for row in rows] == ["creatinine", "tsh"]
    assert rows[0]["unit"] == "µmol/L"
    assert round(rows[0]["value"], 2) == 97.24
    assert rows[0]["reported_value"] == 1.1
    assert rows[0]["reported_unit"] == "mg/dL"
    assert rows[1]["reported_unit"] == "mIU/L"


def test_req_hom_123_validate_rows_resolves_alias_and_custom_marker():
    from custom_components.health_o_mat import logic

    custom = [{"key": "vitamin_d", "name": "Vitamin D", "category": "other", "unit": "ng/mL"}]
    rows, error = logic.validate_lab_report_rows(
        [{"marker": "gpt", "value": 32}, {"marker": "vitamin_d", "value": 42}], custom
    )

    assert error is None
    assert [row["marker_key"] for row in rows] == ["alt", "vitamin_d"]
    assert rows[1]["unit"] == "ng/mL"


def test_req_hom_123_validate_rows_ignores_empty_rows():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [
            {},
            {"marker": "", "value": "", "unit": ""},
            {"marker": "alt", "value": 32},
            {"marker": "  ", "value": "  ", "unit": ""},
        ]
    )

    assert error is None
    assert [row["marker_key"] for row in rows] == ["alt"]


def test_req_hom_123_validate_rows_rejects_empty_report():
    from custom_components.health_o_mat import logic

    for empty in ([{}, {"marker": " ", "value": " "}], None, []):
        rows, error = logic.validate_lab_report_rows(empty)
        assert rows == []
        assert error == {"code": "empty_report", "params": {}, "message": "empty_report"}


def test_req_hom_123_validate_rows_rejects_more_than_200_filled_rows():
    from custom_components.health_o_mat import logic

    values = [{"marker": "alt", "value": index} for index in range(201)]

    rows, error = logic.validate_lab_report_rows(values)

    assert rows == []
    assert error == {
        "code": "too_many_rows",
        "params": {"count": 201, "limit": 200},
        "message": "too_many_rows (count=201, limit=200)",
    }


def test_req_hom_123_validate_rows_accepts_200_filled_rows():
    from custom_components.health_o_mat import logic

    custom = [
        {"key": f"m{index}", "name": f"M{index}", "category": "other", "unit": "U/L"}
        for index in range(200)
    ]
    values = [{"marker": f"m{index}", "value": index} for index in range(200)]

    rows, error = logic.validate_lab_report_rows(values, custom)

    assert error is None
    assert len(rows) == 200


def test_req_hom_123_validate_rows_does_not_count_empty_rows_for_the_cap():
    from custom_components.health_o_mat import logic

    values = [{"marker": "alt", "value": 32}] + [{} for _ in range(250)]

    rows, error = logic.validate_lab_report_rows(values)

    assert error is None
    assert len(rows) == 1


def test_req_hom_123_validate_rows_row_numbers_count_original_positions():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [{}, {"marker": "alt", "value": 32}, {"marker": "gptx", "value": 1}]
    )

    assert rows == []
    assert error["code"] == "unknown_marker"
    assert error["params"] == {"row": 3, "marker": "gptx"}
    assert error["message"] == "unknown_marker (row=3, marker=gptx)"


def test_req_hom_123_validate_rows_renders_missing_marker_as_dash():
    from custom_components.health_o_mat import logic

    # §2.5: ein fehlender Marker ist ZUERST `unknown_marker` (vor
    # `invalid_value`); der leere Rohwert erscheint im Text als `-` (§2.4).
    rows, error = logic.validate_lab_report_rows([{"value": "abc"}])

    assert rows == []
    assert error == {
        "code": "unknown_marker",
        "params": {"row": 1, "marker": ""},
        "message": "unknown_marker (row=1, marker=-)",
    }


def test_req_hom_123_validate_rows_requires_explicit_unit():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [{"marker": "urine_protein_creatinine_ratio", "value": 10}]
    )

    assert rows == []
    assert error == {
        "code": "unit_required",
        "params": {"row": 1, "marker": "urine_protein_creatinine_ratio"},
        "message": "unit_required (row=1, marker=urine_protein_creatinine_ratio)",
    }


def test_req_hom_123_validate_rows_reports_invalid_value_before_unsupported_unit():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [{"marker": "alt", "value": "abc", "unit": "mg/dL"}]
    )

    assert rows == []
    assert error["code"] == "invalid_value"
    assert error["params"] == {"row": 1, "marker": "alt", "value": "abc"}


def test_req_hom_123_validate_rows_rejects_bool_and_nan_values():
    from custom_components.health_o_mat import logic

    for bad in (True, float("nan"), float("inf")):
        rows, error = logic.validate_lab_report_rows([{"marker": "alt", "value": bad}])
        assert rows == []
        assert error["code"] == "invalid_value"


def test_req_hom_123_validate_rows_reports_unsupported_unit():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows([{"marker": "alt", "value": 32, "unit": "mg/dL"}])

    assert rows == []
    assert error == {
        "code": "unsupported_unit",
        "params": {"row": 1, "marker": "alt", "unit": "mg/dL"},
        "message": "unsupported_unit (row=1, marker=alt, unit=mg/dL)",
    }


def test_req_hom_123_validate_rows_reports_alias_duplicate_with_first_row():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [{"marker": "alt", "value": 32}, {"marker": "gpt", "value": 30}]
    )

    assert rows == []
    assert error == {
        "code": "duplicate_marker",
        "params": {"row": 2, "marker": "gpt", "first_row": 1},
        "message": "duplicate_marker (row=2, marker=gpt, first_row=1)",
    }


def test_req_hom_123_validate_rows_row_error_wins_over_earlier_duplicate():
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [
            {"marker": "alt", "value": 32},
            {"marker": "gpt", "value": 30},
            {"marker": "gptx", "value": 1},
        ]
    )

    assert rows == []
    assert error["code"] == "unknown_marker"
    assert error["params"]["row"] == 3


# --- REQ-HOM-128: Berichts-Matcher (HA-frei) --------------------------------


def _reading(ts: str, report_ref: str | None = None) -> dict:
    return {"ts": ts, "marker_key": "alt", "value": 32.0, "report_ref": report_ref}


def test_req_hom_128_lab_report_matches_compares_instants_not_offsets():
    from datetime import datetime

    from custom_components.health_o_mat import logic

    target = datetime.fromisoformat("2026-11-01T08:15:00+00:00")

    assert logic.lab_report_matches(_reading("2026-11-01T09:15:00+01:00"), target) is True
    assert logic.lab_report_matches(_reading("2026-11-01T09:15:00+02:00"), target) is False


def test_req_hom_128_lab_report_matches_filters_by_report_ref():
    from datetime import datetime

    from custom_components.health_o_mat import logic

    target = datetime.fromisoformat("2026-11-01T09:15:00+01:00")

    assert logic.lab_report_matches(_reading("2026-11-01T09:15:00+01:00", "Labor A"), target)
    assert not logic.lab_report_matches(
        _reading("2026-11-01T09:15:00+01:00", "Labor A"), target, "Labor B"
    )
    # Ein gesetzter Filter trifft einen Eintrag ohne Tag NICHT.
    assert not logic.lab_report_matches(
        _reading("2026-11-01T09:15:00+01:00", None), target, "Labor A"
    )
    # Ohne Filter zählt jeder Eintrag dieses Zeitpunkts.
    assert logic.lab_report_matches(_reading("2026-11-01T09:15:00+01:00", None), target)


def test_req_hom_128_lab_report_matches_tolerates_broken_or_missing_ts():
    from datetime import datetime

    from custom_components.health_o_mat import logic

    target = datetime.fromisoformat("2026-11-01T09:15:00+01:00")

    assert logic.lab_report_matches({"ts": "kaputt"}, target) is False
    assert logic.lab_report_matches({}, target) is False
    assert logic.lab_report_matches("kein-dict", target) is False


# --- REQ-HOM-130: custom marker hardening (A-1/A-2) -----------------------


def test_req_hom_130_normalize_rejects_unknown_category():
    from custom_components.health_o_mat import logic

    normalized = logic.normalize_lab_custom_markers(
        [
            {"name": "Vitamin D", "unit": "ng/mL", "category": "vitamins"},
            {"name": "CRP", "unit": "mg/L", "category": "inflammation"},
            {"name": "Ferritin", "unit": "µg/L", "category": ""},
            {"name": "Hämoglobin", "unit": "g/dL", "category": "Blood_Count"},
        ]
    )
    assert [item["category"] for item in normalized] == [
        "other",
        "inflammation",
        "other",
        "blood_count",
    ]


def test_req_hom_130_normalize_keeps_key_for_previous_name():
    from custom_components.health_o_mat import logic

    previous = [{"key": "vitamin_d", "name": "Vitamin D", "unit": "ng/mL"}]
    normalized = logic.normalize_lab_custom_markers(
        [{"name": "Vitamin D", "unit": "ng/mL", "category": "other"}], previous
    )
    assert normalized[0]["key"] == "vitamin_d"


def test_req_hom_130_normalize_explicit_key_wins():
    from custom_components.health_o_mat import logic

    previous = [{"key": "vitamin_d", "name": "Vitamin D", "unit": "ng/mL"}]
    normalized = logic.normalize_lab_custom_markers(
        [{"name": "Vitamin D", "unit": "ng/mL", "key": "vit_d3"}], previous
    )
    assert normalized[0]["key"] == "vit_d3"


def test_req_hom_130_normalize_new_name_gets_new_key():
    from custom_components.health_o_mat import logic

    previous = [{"key": "vitamin_d", "name": "Vitamin D", "unit": "ng/mL"}]
    normalized = logic.normalize_lab_custom_markers(
        [{"name": "Ferritin gesamt", "unit": "µg/L"}], previous
    )
    assert normalized[0]["key"] == "ferritin_gesamt"


def test_req_hom_130_normalize_without_previous_unchanged():
    from custom_components.health_o_mat import logic

    raw = [{"name": "Vitamin D", "unit": "ng/mL", "category": "vitamins"}]
    assert logic.normalize_lab_custom_markers(raw) == [
        {"key": "vitamin_d", "name": "Vitamin D", "category": "other", "unit": "ng/mL"}
    ]


# --- REQ-HOM-133 (#73): Katalog-Erweiterung, Einheiten-Härtung, B3 --------

#: Die 29 Marker, die vor #73 existierten — sie dürfen sich nicht verändern.
_REQ_HOM_133_EXISTING_MARKER_KEYS = {
    "alt",
    "ast",
    "ggt",
    "bilirubin_total",
    "total_protein",
    "creatinine",
    "egfr",
    "urea",
    "urine_protein_creatinine_ratio",
    "sodium",
    "potassium",
    "calcium",
    "magnesium",
    "chloride",
    "cholesterol_total",
    "ldl",
    "hdl",
    "triglycerides",
    "tsh",
    "ft4",
    "ft3",
    "hemoglobin",
    "leukocytes",
    "platelets",
    "crp",
    "esr",
    "lipase",
    "amylase",
    "tacrolimus",
}

_REQ_HOM_133_NEW_MARKER_KEYS = {
    "mch",
    "erythrocytes",
    "hematocrit",
    "mchc",
    "albumin",
    "phosphate",
    "mcv",
    "uric_acid",
    "alkaline_phosphatase",
    "ciclosporin",
    "everolimus",
    "hba1c",
}


def test_req_hom_133_catalog_has_41_markers_and_metabolism_before_other():
    """[REQ-HOM-133] 29 Bestands-Keys + 12 neue = 41; `metabolism` vor `other`."""
    from custom_components.health_o_mat import const

    keys = set(const.LAB_MARKERS)
    assert keys == _REQ_HOM_133_EXISTING_MARKER_KEYS | _REQ_HOM_133_NEW_MARKER_KEYS
    assert len(const.LAB_MARKERS) == 41

    category_keys = [category["key"] for category in const.LAB_CATEGORIES]
    assert category_keys[-2:] == ["metabolism", "other"]
    metabolism = const.LAB_CATEGORIES[-2]
    assert metabolism["name_de"] == "Stoffwechsel"
    assert metabolism["name_en"] == "Metabolism"


def test_req_hom_133_new_marker_definitions_match_the_issue_table():
    """[REQ-HOM-133] Kanonische Einheit, Referenz, Kategorie, Pflicht-Flag."""
    from custom_components.health_o_mat import const

    expected = {
        "mch": ("pg", 27.0, 33.5, "blood_count", False),
        "erythrocytes": ("10^12/L", 3.9, 5.2, "blood_count", False),
        "hematocrit": ("L/L", 0.355, 0.455, "blood_count", True),
        "mchc": ("g/dL", 31.5, 36.0, "blood_count", True),
        "albumin": ("g/L", 35, 52, "liver", True),
        "phosphate": ("mmol/L", 0.87, 1.45, "electrolytes", True),
        "mcv": ("fl", 80.0, 99.0, "blood_count", False),
        "uric_acid": ("mg/dL", 2.3, 6.1, "kidney", True),
        "alkaline_phosphatase": ("U/L", 35, 105, "liver", True),
        "ciclosporin": ("ng/mL", None, None, "drug_levels", False),
        "everolimus": ("ng/mL", None, None, "drug_levels", False),
        "hba1c": ("mmol/mol", 29, 42, "metabolism", True),
    }
    for key, (unit, ref_min, ref_max, category, required) in expected.items():
        marker = const.LAB_MARKERS[key]
        assert marker["canonical_unit"] == unit, key
        assert (marker["ref_min"], marker["ref_max"]) == (ref_min, ref_max), key
        assert marker["category"] == category, key
        assert marker["require_explicit_unit"] is required, key
        assert marker["name_de"] and marker["name_en"], key


def test_req_hom_133_alt_units_use_reported_to_canonical_factor():
    """[REQ-HOM-133] `alt_units` hält den Faktor gemeldet → kanonisch."""
    from custom_components.health_o_mat import const

    alt_units = {key: const.LAB_MARKERS[key]["alt_units"] for key in _REQ_HOM_133_NEW_MARKER_KEYS}
    assert alt_units["hematocrit"] == {"%": 0.01}
    assert alt_units["albumin"] == {"g/dL": 10}
    assert alt_units["phosphate"] == {"mg/dL": 0.3229}
    assert alt_units["uric_acid"] == {"µmol/L": 0.01681}
    assert alt_units["alkaline_phosphatase"] == {"µkat/L": 60}
    # 1:1-Aliase derselben Größe.
    assert alt_units["erythrocytes"] == {"10⁶/µL": 1}
    assert alt_units["mcv"] == {"µm³": 1}
    assert alt_units["ciclosporin"] == {"µg/L": 1}
    assert alt_units["everolimus"] == {"µg/L": 1}
    # Keine Alt-Einheit: Wert liegt bereits kanonisch vor.
    assert alt_units["mch"] == {}
    assert alt_units["mchc"] == {}
    assert alt_units["hba1c"] == {}


def test_req_hom_133_norm_unit_folds_ascii_micro_and_superscripts():
    """[REQ-HOM-133] `umol/L` ≡ `µmol/L` ≡ `μmol/L`; `10¹²/L` ≡ `10^12/L`."""
    from custom_components.health_o_mat import logic

    assert logic._norm_unit("umol/L") == logic._norm_unit("µmol/L")
    assert logic._norm_unit("µmol/L") == logic._norm_unit("μmol/L")
    assert logic._norm_unit("10¹²/L") == logic._norm_unit("10^12/L")
    assert logic._norm_unit("10⁶/µL") == logic._norm_unit("10^6/µL")
    assert logic._norm_unit("×10⁹/L") == logic._norm_unit("10^9/L")
    assert logic._norm_unit("Prozent") == logic._norm_unit("%")
    assert logic._norm_unit("  PROZENT ") == "%"


def test_req_hom_133_norm_unit_keeps_enzyme_unit_distinct_from_micro():
    """[REQ-HOM-133] `U/l` ist Enzymeinheit und wird NIE zu `µ/l`."""
    from custom_components.health_o_mat import logic

    assert logic._norm_unit("U/l") != logic._norm_unit("µ/l")
    assert logic._norm_unit("U/L") == logic._norm_unit("u/l")
    # Auch "IU/L" bleibt unangetastet (kein Mikro-Präfix).
    assert logic._norm_unit("IU/L") != logic._norm_unit("Iµ/L")


@pytest.mark.parametrize(
    ("marker_key", "reported", "reported_unit", "expected"),
    [
        ("hematocrit", 42, "%", 0.42),
        ("albumin", 4.5, "g/dL", 45.0),
        ("phosphate", 3.5, "mg/dL", 1.13015),
        ("uric_acid", 350, "µmol/L", 5.8835),
        ("alkaline_phosphatase", 1.2, "µkat/L", 72.0),
        ("erythrocytes", 4.5, "10⁶/µL", 4.5),
        ("erythrocytes", 4.5, "10^6/µL", 4.5),
        ("mcv", 90, "µm³", 90.0),
        ("ciclosporin", 100, "µg/L", 100.0),
        ("everolimus", 100, "ug/L", 100.0),
    ],
)
def test_req_hom_133_convert_lab_value_alt_units(marker_key, reported, reported_unit, expected):
    """[REQ-HOM-133] Jede neue Alt-Einheit rechnet in die kanonische Einheit."""
    from custom_components.health_o_mat import logic

    value, unit = logic.convert_lab_value(logic.LAB_MARKERS[marker_key], reported, reported_unit)

    assert value == pytest.approx(expected, abs=1e-6)
    assert unit == logic.LAB_MARKERS[marker_key]["canonical_unit"]


def test_req_hom_133_hba1c_percent_is_rejected():
    """[REQ-HOM-133/D3] HbA1c in `%` (DCCT) ist nichtlinear → `unsupported_unit`."""
    from custom_components.health_o_mat import logic

    with pytest.raises(ValueError, match="unsupported_unit"):
        logic.convert_lab_value(logic.LAB_MARKERS["hba1c"], 6.5, "%")


@pytest.mark.parametrize(
    "marker_key",
    ["mchc", "hematocrit", "albumin", "alkaline_phosphatase", "phosphate", "uric_acid", "hba1c"],
)
def test_req_hom_133_batch_requires_explicit_unit(marker_key):
    """[REQ-HOM-133] Leere Einheit bei den sieben Pflicht-Markern → `unit_required`."""
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows(
        [{"marker": marker_key, "value": 1, "unit": "   "}]
    )

    assert rows == []
    assert error["code"] == "unit_required"
    assert error["params"]["row"] == 1


def test_req_hom_133_batch_optional_marker_without_unit_uses_canonical():
    """[REQ-HOM-133] Ohne Pflicht bleibt die leere Einheit `keine Angabe`."""
    from custom_components.health_o_mat import logic

    rows, error = logic.validate_lab_report_rows([{"marker": "mch", "value": 30}])

    assert error is None
    assert rows[0]["unit"] == "pg"
    assert rows[0]["reported_unit"] == "pg"
    assert rows[0]["value"] == pytest.approx(30.0, abs=1e-6)


def test_req_hom_133_custom_marker_may_require_explicit_unit():
    """[REQ-HOM-133/B3] Custom-Marker dürfen das Flag setzen (Default False)."""
    from custom_components.health_o_mat import logic

    required = [
        {
            "key": "ferritin",
            "name": "Ferritin",
            "category": "blood_count",
            "unit": "ng/mL",
            "require_explicit_unit": True,
        }
    ]
    key, marker = logic.resolve_lab_marker("ferritin", required)
    assert key == "ferritin"
    assert marker["require_explicit_unit"] is True

    rows, error = logic.validate_lab_report_rows(
        [{"marker": "ferritin", "value": 42, "unit": ""}], required
    )
    assert rows == []
    assert error["code"] == "unit_required"

    default = logic.normalize_lab_custom_markers([{"name": "Vitamin D", "unit": "ng/mL"}])
    assert "require_explicit_unit" not in default[0]
    assert logic.effective_lab_markers(default)["vitamin_d"]["require_explicit_unit"] is False


# --- REQ-HOM-134: Anzeige-Einheiten (Werkseinstellungen + Personen-Override) ---


def test_req_hom_134_lab_default_units_are_allowed_catalog_units():
    """[REQ-HOM-134] Jeder Werksdefault ist kanonisch oder ein `alt_units`-Key."""
    for marker_key, unit in const.LAB_DEFAULT_UNITS.items():
        assert marker_key in const.LAB_MARKERS, f"unbekannter Marker: {marker_key}"
        allowed = logic.lab_allowed_units(const.LAB_MARKERS[marker_key])
        assert any(
            logic._norm_unit(candidate) == logic._norm_unit(unit) for candidate in allowed
        ), f"{marker_key}: Default {unit!r} ist keine erlaubte Einheit {allowed!r}"


def test_req_hom_134_lab_default_units_urea_stays_canonical():
    """[REQ-HOM-134/F12] `urea` bleibt kanonisch `mmol/L` (BUN-Faktor 0.357)."""
    assert const.LAB_DEFAULT_UNITS["urea"] == "mmol/L"
    assert const.LAB_MARKERS["urea"]["canonical_unit"] == "mmol/L"
    # Der Katalogfaktor bleibt unverändert — nur die Anzeige ist kanonisch.
    assert const.LAB_MARKERS["urea"]["alt_units"] == {"mg/dL": 0.357}


def test_req_hom_134_lab_units_cover_every_catalog_spelling():
    """[REQ-HOM-134] `LAB_UNITS` ≡ Katalogschreibweisen (über `_norm_unit`)."""
    catalog_units: set[str] = set()
    for marker in const.LAB_MARKERS.values():
        catalog_units.add(marker["canonical_unit"])
        catalog_units.update(marker.get("alt_units") or {})

    assert {logic._norm_unit(unit) for unit in const.LAB_UNITS} == {
        logic._norm_unit(unit) for unit in catalog_units
    }
    assert len(const.LAB_UNITS) == len(set(const.LAB_UNITS))


def test_req_hom_134_lab_allowed_units_canonical_first_and_deduped():
    """[REQ-HOM-134] Kanonisch zuerst, Alt-Einheiten in Einfügereihenfolge, dedupliziert."""
    marker = {
        "canonical_unit": "µmol/L",
        "alt_units": {"mg/dL": 88.4, "UMOL/L": 1, "\u03bcmol/L": 1},
    }

    assert logic.lab_allowed_units(marker) == ["µmol/L", "mg/dL"]
    # Custom-Marker: Map-Keys werden genauso angehängt.
    custom = {"canonical_unit": "ng/mL", "alt_units": {"nmol/L": 0.4, "µg/L": 0.001}}
    assert logic.lab_allowed_units(custom) == ["ng/mL", "nmol/L", "µg/L"]
    # Leere/fehlende kanonische Einheit -> keine erlaubten Einheiten.
    assert logic.lab_allowed_units({"canonical_unit": "   "}) == []
    assert logic.lab_allowed_units({}) == []


def test_req_hom_134_resolve_lab_display_unit_precedence():
    """[REQ-HOM-134] Override > Werkseinstellung > kanonisch, defensiv."""
    creatinine = const.LAB_MARKERS["creatinine"]
    hba1c = const.LAB_MARKERS["hba1c"]

    assert (
        logic.resolve_lab_display_unit("creatinine", creatinine, {"creatinine": "MG/DL"}) == "mg/dL"
    )
    assert logic.resolve_lab_display_unit("creatinine", creatinine, {}) == "mg/dL"
    # Kein Eintrag in `LAB_DEFAULT_UNITS` -> kanonisch.
    assert logic.resolve_lab_display_unit("hba1c", hba1c, {}) == "mmol/mol"


def test_req_hom_134_resolve_lab_display_unit_is_defensive():
    """[REQ-HOM-134] Ungültige/rohe Defaults werfen nie und fallen zurück."""
    creatinine = const.LAB_MARKERS["creatinine"]

    # Falsche Schreibweise wird auf die Katalogschreibweise abgebildet.
    assert (
        logic.resolve_lab_display_unit("creatinine", creatinine, {"creatinine": "mg/dl"}) == "mg/dL"
    )
    # Ungültige Override-Einheit -> nächste Präzedenzstufe (Werkseinstellung).
    assert (
        logic.resolve_lab_display_unit("creatinine", creatinine, {"creatinine": "furlong"})
        == "mg/dL"
    )
    # Marker ohne Werkseintrag fällt auf kanonisch zurück.
    assert (
        logic.resolve_lab_display_unit("alt", const.LAB_MARKERS["alt"], {"alt": "mg/dL"}) == "U/L"
    )
    # `defaults` darf fehlen/roh sein.
    assert logic.resolve_lab_display_unit("creatinine", creatinine, None) == "mg/dL"
    assert logic.resolve_lab_display_unit("creatinine", creatinine, "kaputt") == "mg/dL"
    # Kein kanonischer Wert -> leerer String, keine Ausnahme.
    assert logic.resolve_lab_display_unit("x", {}, {}) == ""


def test_req_hom_134_normalize_lab_default_units_alias_and_catalog_spelling():
    """[REQ-HOM-134] Alias-Key + tolerant geschriebene Einheit -> Katalogform."""
    result = logic.normalize_lab_default_units(
        {"GPT": "u/l", "creatinine": "umol/l", "bogus_marker": "mg/dL"}
    )

    assert result == {"alt": "U/L", "creatinine": "µmol/L"}
    assert list(result) == ["alt", "creatinine"], "Eingabereihenfolge bleibt stabil"


def test_req_hom_134_normalize_lab_default_units_invalid_unit_falls_back_to_canonical():
    """[REQ-HOM-134/D4] Unbekannte Einheit -> kanonisch, nie ein Fehler."""
    result = logic.normalize_lab_default_units(
        {"alt": "nonsense", "hba1c": "nonsense", "creatinine": "mg/dL"}
    )

    assert result["alt"] == "U/L"
    assert result["hba1c"] == "mmol/mol"
    assert result["creatinine"] == "mg/dL"


def test_req_hom_134_normalize_lab_default_units_non_object_is_empty():
    """[REQ-HOM-134] Kein Objekt -> `{}` (kein Fehler)."""
    for raw in (None, "x", [], 42):
        assert logic.normalize_lab_default_units(raw) == {}


def test_req_hom_134_normalize_lab_default_units_is_idempotent_and_custom_aware():
    """[REQ-HOM-134] Idempotent; Custom-Marker-Keys und -Einheiten bleiben gültig."""
    custom = [
        {
            "key": "vitamin_d",
            "name": "Vitamin D",
            "category": "other",
            "unit": "ng/mL",
            "alt_units": {"nmol/L": 0.4},
        }
    ]
    raw = {"creatinine": "MG/DL", "vitamin_d": "NMOL/L", "unknown": "mg/dL"}

    once = logic.normalize_lab_default_units(raw, custom)
    twice = logic.normalize_lab_default_units(once, custom)

    assert once == {"creatinine": "mg/dL", "vitamin_d": "nmol/L"}
    assert twice == once


def test_req_hom_134_convert_lab_display_value_all_factory_defaults():
    """[REQ-HOM-134] Jeder Werksdefault konvertiert mit dem Katalogfaktor."""
    for marker_key, display_unit in const.LAB_DEFAULT_UNITS.items():
        marker = const.LAB_MARKERS[marker_key]
        canonical_value = 100.0
        factor = marker["alt_units"].get(display_unit, 1)
        expected = round(canonical_value / factor, 6)

        converted = logic.convert_lab_display_value(marker, canonical_value, display_unit)

        assert converted is not None
        value, _unit = converted
        assert value == pytest.approx(expected, abs=1e-6), marker_key


def test_req_hom_134_convert_lab_display_value_all_41_markers_self_and_alt_units():
    """[REQ-HOM-134] Alle 41 Katalog-Marker: Selbstkonvertierung + jede `alt_units`-Paarung.

    Ergänzt (ersetzt nicht) `..._all_factory_defaults` oben, das nur die 12
    `LAB_DEFAULT_UNITS`-Marker abdeckt. Deckt zusätzlich die 29 Marker ohne
    `alt_units` per Faktor-1-Selbstkonvertierung ab (Beschluss Q4).
    """
    assert len(const.LAB_MARKERS) == 41
    canonical_value = 100.0
    for marker_key, marker in const.LAB_MARKERS.items():
        # Selbstkonvertierung (kanonisch -> kanonisch) ist Faktor 1 (Identität),
        # auch für die 29 Marker mit leerem `alt_units`.
        converted = logic.convert_lab_display_value(
            marker, canonical_value, marker["canonical_unit"]
        )
        assert converted is not None, marker_key
        value, unit = converted
        assert value == pytest.approx(canonical_value, abs=1e-6), marker_key
        assert unit == marker["canonical_unit"], marker_key

        for display_unit, factor in marker["alt_units"].items():
            expected = round(canonical_value / factor, 6)

            converted = logic.convert_lab_display_value(marker, canonical_value, display_unit)

            assert converted is not None, f"{marker_key}:{display_unit}"
            value, unit = converted
            assert value == pytest.approx(expected, abs=1e-6), f"{marker_key}:{display_unit}"
            assert unit == display_unit, f"{marker_key}:{display_unit}"


def test_req_hom_134_convert_lab_display_value_returns_display_unit():
    """[REQ-HOM-134] Der zweite Rückgabewert ist die Anzeige-Einheit (Katalogform).

    `convert_lab_display_value` liefert `(anzeige, anzeige_einheit)`; nur so
    kann der Oracle-Round-Trip den Anzeigewert wieder in die kanonische Zahl
    zurückrechnen. Eingabe in anderer Schreibweise -> Katalogschreibweise.
    """
    creatinine = const.LAB_MARKERS["creatinine"]

    assert logic.convert_lab_display_value(creatinine, 79.6, "mg/dL") == (
        pytest.approx(0.900452, abs=1e-6),
        "mg/dL",
    )
    assert logic.convert_lab_display_value(creatinine, 79.6, "MG/DL")[1] == "mg/dL"
    # Kanonische Einheit bleibt kanonisch.
    assert logic.convert_lab_display_value(creatinine, 79.6, "µmol/L")[1] == "µmol/L"


def test_req_hom_134_convert_lab_display_value_unknown_unit_and_bad_value():
    """[REQ-HOM-134] Unbekannte Einheit -> kanonisch; nicht-numerisch -> `None`."""
    creatinine = const.LAB_MARKERS["creatinine"]

    assert logic.convert_lab_display_value(creatinine, 97.24, "furlong") == (
        97.24,
        "µmol/L",
    )
    assert logic.convert_lab_display_value(creatinine, "kaputt", "mg/dL") is None
    assert logic.convert_lab_display_value(creatinine, None, "mg/dL") is None


def test_req_hom_134_convert_lab_display_value_custom_marker_map():
    """[REQ-HOM-134/D2] Custom-Marker nutzen die `alt_units`-Map."""
    marker = {"canonical_unit": "ng/mL", "alt_units": {"nmol/L": 0.4, "µg/L": 0.001}}

    value, unit = logic.convert_lab_display_value(marker, 40.0, "nmol/L")

    assert value == pytest.approx(100.0, abs=1e-6)
    assert unit == "nmol/L"


def test_req_hom_134_convert_lab_display_value_roundtrip_reported_value():
    """[REQ-HOM-134] `convert_lab_value` -> `convert_lab_display_value` ≈ Eingabe."""
    for marker_key, display_unit in const.LAB_DEFAULT_UNITS.items():
        marker = const.LAB_MARKERS[marker_key]
        reported_value = 1.25

        canonical, _canonical_unit = logic.convert_lab_value(marker, reported_value, display_unit)
        display_value, display_value_unit = logic.convert_lab_display_value(
            marker, canonical, display_unit
        )

        assert display_value == pytest.approx(reported_value, abs=1e-6), marker_key
        assert display_value_unit == display_unit, marker_key


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.09, 3),
        (0.9, 3),
        (1, 3),
        (9.9, 3),
        (10, 2),
        (99, 2),
        (100, 1),
        (999, 1),
    ],
)
def test_req_hom_134_lab_display_decimals_boundaries_and_cap(value, expected):
    """[REQ-HOM-134/N2/N4] `base_d`-Grenzen 1/10/100 und Cap `min(base_d+1,3)`."""
    assert logic.lab_display_decimals(value) == expected
    assert logic.lab_display_decimals(-value) == expected


def test_req_hom_134_lab_display_decimals_defensive():
    """[REQ-HOM-134] Nicht-numerischer Wert -> maximal präzise (3)."""
    assert logic.lab_display_decimals("kaputt") == 3
    assert logic.lab_display_decimals(None) == 3


def test_req_hom_134_normalize_custom_marker_legacy_alt_unit_to_map():
    """[REQ-HOM-134/D2] Legacy `alt_unit` wird in die Map überführt."""
    result = logic.normalize_lab_custom_markers(
        [
            {
                "name": "Vitamin D",
                "category": "other",
                "unit": "ng/mL",
                "alt_unit": {"unit": "nmol/L", "factor_to_canonical": 0.4},
            }
        ]
    )

    assert result[0]["alt_units"] == {"nmol/L": 0.4}
    assert "alt_unit" not in result[0]
    assert logic.effective_lab_markers(result)["vitamin_d"]["alt_units"] == {"nmol/L": 0.4}


def test_req_hom_134_normalize_custom_marker_map_wins_over_legacy():
    """[REQ-HOM-134/D2] Map gewinnt pro Einheit; Legacy füllt nur fehlende Keys."""
    result = logic.normalize_lab_custom_markers(
        [
            {
                "name": "Vitamin D",
                "category": "other",
                "unit": "ng/mL",
                "alt_units": {"nmol/L": 0.4},
                "alt_unit": {"unit": "nmol/L", "factor_to_canonical": 2.5},
            }
        ]
    )
    assert result[0]["alt_units"] == {"nmol/L": 0.4}

    filled = logic.normalize_lab_custom_markers(
        [
            {
                "name": "Ferritin",
                "category": "other",
                "unit": "ng/mL",
                "alt_units": {"nmol/L": 0.4},
                "alt_unit": {"unit": "µg/L", "factor_to_canonical": 0.001},
            }
        ]
    )
    assert filled[0]["alt_units"] == {"nmol/L": 0.4, "µg/L": 0.001}


def test_req_hom_134_normalize_custom_marker_drops_invalid_pairs_individually():
    """[REQ-HOM-134/§5.4] Ungültige Paare fallen einzeln weg, kein Abbruch."""
    result = logic.normalize_lab_custom_markers(
        [
            {
                "name": "Vitamin D",
                "category": "other",
                "unit": "ng/mL",
                "alt_units": {
                    "nmol/L": 0.4,
                    "zero/L": 0,
                    "negative/L": -1,
                    "text/L": "kaputt",
                    "infinite/L": float("inf"),
                    "": 2,
                    "NG/ML": 1,  # Selbstumrechnung auf kanonisch
                    "NMOL/L": 9,  # Duplikat nach `_norm_unit` -> erster Key gewinnt
                },
            }
        ]
    )

    assert result[0]["alt_units"] == {"nmol/L": 0.4}


def test_req_hom_134_normalize_custom_marker_is_idempotent():
    """[REQ-HOM-134/§5.4] Wiederholtes Normalisieren ändert nothing."""
    once = logic.normalize_lab_custom_markers(
        [
            {
                "name": "Vitamin D",
                "category": "other",
                "unit": "ng/mL",
                "alt_unit": {"unit": "nmol/L", "factor_to_canonical": 0.4},
            }
        ]
    )
    twice = logic.normalize_lab_custom_markers(once)

    assert twice == once


def test_req_hom_134_effective_lab_markers_carry_alt_units_map():
    """[REQ-HOM-134/§6] `effective_lab_markers` liefert die Custom-Map."""
    markers = logic.effective_lab_markers(
        [
            {
                "name": "Ferritin",
                "category": "other",
                "unit": "ng/mL",
                "alt_units": {"µg/L": 0.001, "pmol/L": 0.0001},
            }
        ]
    )

    assert markers["ferritin"]["alt_units"] == {"µg/L": 0.001, "pmol/L": 0.0001}
    assert markers["ferritin"]["canonical_unit"] == "ng/mL"
    assert logic.lab_allowed_units(markers["ferritin"]) == [
        "ng/mL",
        "µg/L",
        "pmol/L",
    ]


# --- REQ-HOM-136: Symptome ---------------------------------------------------

_SYMPTOMS_CUSTOM = [
    {"name": "Tinnitus", "icon": "mdi:ear-hearing"},
    {"name": "Kopfschmerz", "icon": "mdi:head"},
]


def test_req_hom_136_symptom_catalog_keys_are_stable_slugs():
    """[REQ-HOM-136] Katalog: 16 stabile Snake-Case-Keys ohne Duplikate."""
    keys = [entry["key"] for entry in const.SYMPTOMS]
    assert len(keys) == 16
    assert len(set(keys)) == 16
    assert all(re.fullmatch(r"[a-z0-9_]+", key) for key in keys)
    assert all(entry["name_de"] and entry["name_en"] for entry in const.SYMPTOMS)


def test_req_hom_136_symptom_intensity_bounds_match_scale():
    """[REQ-HOM-136] Intensitätsskala 0–10, Default in der Skalenmitte."""
    assert const.SYMPTOM_INTENSITY_MIN == 0
    assert const.SYMPTOM_INTENSITY_MAX == 10
    assert const.SYMPTOM_DEFAULT_INTENSITY == 5
    assert const.MIN_SYMPTOM_ACTIVE_HOURS == 1
    assert const.MAX_SYMPTOM_ACTIVE_HOURS == 72


def test_req_hom_136_normalize_symptom_custom_slug_and_collisions():
    """[REQ-HOM-136] Slugs, Kollisionen (auch gegen Katalog) und `previous`."""
    normalized = logic.normalize_symptom_custom(_SYMPTOMS_CUSTOM, previous=None)

    assert [item["key"] for item in normalized] == ["tinnitus", "kopfschmerz"]
    assert normalized[0]["icon"] == "mdi:ear-hearing"
    # Ein Katalog-Key darf nie von einem Custom-Symptom überschrieben werden.
    effective = logic.effective_symptoms([{"name": "Pain"}])
    assert effective["pain"]["is_custom"] is False
    assert effective["pain_2"]["is_custom"] is True


def test_req_hom_136_normalize_symptom_custom_inherits_stored_key():
    """[REQ-HOM-136] Ohne `key` erbt ein Eintrag seinen gespeicherten Key."""
    previous = [{"key": "tinnitus", "name": "Tinnitus", "icon": "mdi:ear-hearing"}]
    normalized = logic.normalize_symptom_custom([{"name": "Tinnitus"}], previous=previous)

    assert normalized[0]["key"] == "tinnitus"


def test_req_hom_136_normalize_symptom_custom_skips_broken_entries():
    """[REQ-HOM-136] Kaputte Einträge fallen weg, kein Crash."""
    normalized = logic.normalize_symptom_custom(
        [{"name": ""}, "x", {"icon": "mdi:x"}, {"name": "  "}]
    )
    assert normalized == []


def test_req_hom_136_resolve_symptom_accepts_key_name_and_alias():
    """[REQ-HOM-136] Auflösung über Key, deutschen Namen, Plural-Alias, Englisch."""
    assert logic.resolve_symptom("headache")[0] == "headache"
    assert logic.resolve_symptom("Kopfschmerz")[0] == "headache"
    assert logic.resolve_symptom("Kopfschmerzen")[0] == "headache"
    assert logic.resolve_symptom("Headache")[0] == "headache"
    assert logic.resolve_symptom("tinnitus", _SYMPTOMS_CUSTOM)[0] == "tinnitus"
    assert logic.resolve_symptom("gibt es nicht", _SYMPTOMS_CUSTOM) is None


def test_req_hom_136_symptom_day_load_counts_only_positive_intensity():
    """[REQ-HOM-136] Tagesbelastung: Summe der Intensitäten, 0 zählt nicht."""
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": now.replace(hour=8).isoformat(), "symptom_key": "headache", "intensity": 7},
        {"ts": now.replace(hour=9).isoformat(), "symptom_key": "nausea", "intensity": 3},
        # explizites "beendet": weder Episode noch Belastung
        {"ts": now.replace(hour=10).isoformat(), "symptom_key": "headache", "intensity": 0},
        # Vortag zählt nicht
        {"ts": (now - timedelta(days=1)).isoformat(), "symptom_key": "pain", "intensity": 9},
    ]

    load = logic.symptom_day_load(entries, now)

    assert load["load"] == 10
    assert load["episodes"] == 2
    assert load["max_intensity"] == 7
    assert load["by_symptom"] == {"headache": 7, "nausea": 3}


def test_req_hom_136_symptom_day_load_respects_reset_hour():
    """[REQ-HOM-136] Die Tagesgrenze (`daily_reset_hour`) gilt auch für Symptome."""
    now = datetime(2026, 12, 5, 5, 0, tzinfo=_BERLIN)
    entries = [{"ts": "2026-12-05T01:00:00+01:00", "symptom_key": "pain", "intensity": 6}]

    assert logic.symptom_day_load(entries, now, hour=0)["load"] == 6
    # Tagesgrenze 04:00: der 01:00-Eintrag gehört zum Vortag.
    assert logic.symptom_day_load(entries, now, hour=4)["load"] == 0


def test_req_hom_136_symptom_trend_requires_minimum_days():
    """[REQ-HOM-136] Ohne genug belastete Vergleichstage gibt es keinen Trend."""
    now = datetime(2026, 12, 20, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": (now - timedelta(days=10)).isoformat(), "symptom_key": "pain", "intensity": 8}
    ]

    assert logic.symptom_trend(entries, now) is None


def test_req_hom_136_symptom_trend_percent_between_windows():
    """[REQ-HOM-136] Trend vergleicht zwei 7-Tage-Fenster."""
    now = datetime(2026, 12, 20, 12, 0, tzinfo=_BERLIN)
    entries = [
        # Vorwoche: 21 Punkte an 3 Tagen (Tag 8, 9, 10)
        {"ts": (now - timedelta(days=8)).isoformat(), "symptom_key": "pain", "intensity": 7},
        {"ts": (now - timedelta(days=9)).isoformat(), "symptom_key": "pain", "intensity": 7},
        {"ts": (now - timedelta(days=10)).isoformat(), "symptom_key": "pain", "intensity": 7},
        # Letzte Woche: 7 Punkte an einem Tag
        {"ts": (now - timedelta(days=1)).isoformat(), "symptom_key": "pain", "intensity": 7},
    ]

    trend = logic.symptom_trend(entries, now)

    assert trend is not None
    assert trend["avg_previous"] == 3.0
    assert trend["avg_recent"] == 1.0
    assert trend["percent"] == -66.7


def test_req_hom_136_symptom_active_explicit_end_wins():
    """[REQ-HOM-136] Ein Eintrag mit Intensität 0 beendet sofort."""
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": now.replace(hour=9).isoformat(), "symptom_key": "headache", "intensity": 7},
        {"ts": now.replace(hour=11).isoformat(), "symptom_key": "headache", "intensity": 0},
    ]

    assert logic.symptom_active(entries, now) == []


def test_req_hom_136_symptom_active_expires_after_window():
    """[REQ-HOM-136] Automatisches Auslaufen exakt an `ts + window_hours`."""
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    ts = now.replace(hour=10)
    entries = [{"ts": ts.isoformat(), "symptom_key": "headache", "intensity": 6}]

    just_inside = ts + timedelta(hours=2)
    assert len(logic.symptom_active(entries, just_inside, window_hours=2)) == 1

    just_outside = ts + timedelta(hours=2, seconds=1)
    assert logic.symptom_active(entries, just_outside, window_hours=2) == []


def test_req_hom_136_symptom_active_returns_expiry_and_sorts_by_intensity():
    """[REQ-HOM-136] `expires_at` ist gesetzt; Sortierung nach Intensität."""
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": now.replace(hour=9).isoformat(), "symptom_key": "nausea", "intensity": 3},
        {"ts": now.replace(hour=10).isoformat(), "symptom_key": "pain", "intensity": 9},
    ]

    active = logic.symptom_active(entries, now, window_hours=12)

    assert [item["key"] for item in active] == ["pain", "nausea"]
    assert active[0]["expires_at"] == (now.replace(hour=10) + timedelta(hours=12)).isoformat()


def test_req_hom_136_symptom_active_hours_from_options_clamps():
    """[REQ-HOM-136] Option defensiv: Default 12, Grenzen 1…72, Booleans ungültig."""
    assert logic.symptom_active_hours_from_options(None) == 12
    assert logic.symptom_active_hours_from_options({}) == 12
    assert logic.symptom_active_hours_from_options({"symptom_active_hours": 0}) == 1
    assert logic.symptom_active_hours_from_options({"symptom_active_hours": 999}) == 72
    assert logic.symptom_active_hours_from_options({"symptom_active_hours": True}) == 12
    assert logic.symptom_active_hours_from_options({"symptom_active_hours": "6"}) == 6


def test_req_hom_136_symptom_frequency_counts_episodes_and_days():
    """[REQ-HOM-136] Häufigkeit: Episoden und betroffene Kalendertage."""
    now = datetime(2026, 12, 5, 20, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": "2026-12-05T08:00:00+01:00", "symptom_key": "pain", "intensity": 5},
        {"ts": "2026-12-05T18:00:00+01:00", "symptom_key": "pain", "intensity": 4},
        {"ts": "2026-12-04T09:00:00+01:00", "symptom_key": "pain", "intensity": 3},
        {"ts": "2026-12-05T10:00:00+01:00", "symptom_key": "pain", "intensity": 0},
        # außerhalb des 30-Tage-Fensters
        {"ts": "2026-01-01T09:00:00+01:00", "symptom_key": "pain", "intensity": 9},
    ]

    frequency = logic.symptom_frequency(entries, now, 30)

    assert frequency["pain"] == {"episodes": 3, "days": 2}
    assert logic.symptom_days_affected(entries, now, 30) == 2


def test_req_hom_136_symptom_picker_key_falls_back_to_first_catalog_entry():
    """[REQ-HOM-136] Picker: gespeicherter Key oder erstes Katalog-Symptom."""
    symptoms = logic.effective_symptoms()
    assert logic.symptom_picker_key({"symptom_picker": "nausea"}, symptoms) == "nausea"
    assert logic.symptom_picker_key({"symptom_picker": "weg"}, symptoms) == "headache"
    assert logic.symptom_picker_key(None, symptoms) == "headache"


def test_req_hom_136_history_maps_include_symptoms():
    """[REQ-HOM-136] Symptome sind ein vollwertiges Korrekturziel."""
    assert "symptoms" in logic.HISTORY_KINDS
    assert logic.HISTORY_LIST_BY_KIND["symptoms"] == "symptom_entries"
    assert logic.VOID_METHOD_BY_KIND["symptoms"] == "void_symptom"
    assert logic.RESTORE_METHOD_BY_KIND["symptoms"] == "restore_symptom"
    assert logic.REMOVE_LAST_METHOD_BY_KIND["symptoms"] == "remove_last_symptom"
    assert logic.normalize_history_kind("symptom") == "symptoms"
    assert logic.normalize_history_kind("symptom_entries") == "symptoms"


def test_req_hom_136_symptom_active_sorts_across_different_offsets():
    """[REQ-HOM-136] `since`-Sortierung vergleicht Zeitpunkte, nicht Strings.

    Regression: die Liste wurde nach dem ROH-String sortiert. Zwei ISO-Strings
    mit unterschiedlichem Offset ("+01:00" vs "Z") ordnen lexikographisch nicht
    nach Zeitpunkt, ein neuerer Eintrag landete also hinter einem älteren.
    """
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        # 10:00 Berlin == 09:00 UTC -> der ÄLTERE Eintrag, aber "…Z" > "+01:00"
        {"ts": "2026-12-05T09:00:00Z", "symptom_key": "pain", "intensity": 5},
        # 11:00 Berlin == 10:00 UTC -> der NEUERE Eintrag
        {"ts": "2026-12-05T11:00:00+01:00", "symptom_key": "nausea", "intensity": 5},
    ]

    active = logic.symptom_active(entries, now, window_hours=12)

    assert [item["key"] for item in active] == ["nausea", "pain"]


def test_req_hom_136_symptom_trend_rejects_non_positive_days():
    """[REQ-HOM-136] `days <= 0` liefert None statt ZeroDivisionError.

    Beide Aufrufer nutzen den Default 7; der Guard schützt trotzdem davor, dass
    ein künftiger Aufrufer die Sensor-Auswertung mit einer Division durch Null
    zum Absturz bringt.
    """
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": (now - timedelta(days=1)).isoformat(), "symptom_key": "pain", "intensity": 5},
    ]

    assert logic.symptom_trend(entries, now, days=0) is None
    assert logic.symptom_trend(entries, now, days=-3) is None


def test_req_hom_136_symptom_frequency_groups_days_in_reader_timezone():
    """[REQ-HOM-136] Betroffene Tage zählen nach der LOKALEN Kalenderzeit.

    Regression: die Gruppierung nutzte `ts.date()`, also die Zeitzone, mit der
    der Eintrag GESCHRIEBEN wurde. Derselbe lokale Tag wurde dadurch doppelt
    gezählt, sobald ein Eintrag als "…Z" und ein anderer als "…+01:00"
    gespeichert war (23:30Z und 00:30+01:00 sind beide 00:30 lokal).
    """
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": "2026-12-04T23:30:00Z", "symptom_key": "pain", "intensity": 5},
        {"ts": "2026-12-05T00:30:00+01:00", "symptom_key": "pain", "intensity": 6},
    ]

    frequency = logic.symptom_frequency(entries, now, days=30)

    assert frequency["pain"]["episodes"] == 2
    assert frequency["pain"]["days"] == 1, "derselbe lokale Tag darf nur einmal zählen"


def test_req_hom_136_symptom_active_ignores_future_timestamps():
    """[REQ-HOM-136] Ein Zukunfts-Zeitstempel gilt nicht als "aktiv seit".

    Die Schreibpfade weisen >5 min Zukunft ab (ENTRY_TS_FUTURE_TOLERANCE), ein
    importiertes/wiederhergestelltes Backup umgeht sie aber. Ohne Guard wäre
    `now - ts` negativ, der Auslauf-Test bestünde und das Symptom zählte als
    aktiv, BEVOR es eingetragen wurde.
    """
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": "2026-12-06T00:00:00+01:00", "symptom_key": "pain", "intensity": 5},
    ]

    assert logic.symptom_active(entries, now) == []


def test_req_hom_136_symptom_active_tolerates_small_clock_drift():
    """[REQ-HOM-136] Die Schreib-Toleranz (5 min) gilt auch hier."""
    now = datetime(2026, 12, 5, 12, 0, tzinfo=_BERLIN)
    entries = [
        {"ts": (now + timedelta(minutes=2)).isoformat(), "symptom_key": "pain", "intensity": 5},
    ]

    assert [item["key"] for item in logic.symptom_active(entries, now)] == ["pain"]


# --- REQ-HOM-136: Katalog-Kuration je Person --------------------------------


def test_req_hom_136_normalize_symptom_hidden_keeps_known_keys_in_catalog_order():
    """[REQ-HOM-136] Unbekannte/entfernte Keys fallen weg, Reihenfolge ist stabil."""
    hidden = logic.normalize_symptom_hidden(["pain", "gibtsnicht", "headache", "pain"])

    # Katalog-Reihenfolge, nicht Eingabe-Reihenfolge; Duplikate und Unbekanntes raus.
    assert hidden == ["headache", "pain"]


def test_req_hom_136_normalize_symptom_hidden_accepts_custom_symptoms():
    """[REQ-HOM-136] Eigene Symptome sind ausblendbar wie Katalog-Einträge."""
    custom = [{"name": "Tinnitus"}]

    hidden = logic.normalize_symptom_hidden(["tinnitus"], custom)

    assert hidden == ["tinnitus"]


def test_req_hom_136_normalize_symptom_hidden_rejects_non_list():
    """[REQ-HOM-136] Defensiv: alles außer einer Liste ergibt "nichts ausgeblendet"."""
    assert logic.normalize_symptom_hidden(None) == []
    assert logic.normalize_symptom_hidden("pain") == []
    assert logic.normalize_symptom_hidden({"pain": True}) == []


def test_req_hom_136_normalize_symptom_favorites_keeps_user_order():
    """[REQ-HOM-136] Favoriten sind eine Priorisierung, keine Menge."""
    favorites = logic.normalize_symptom_favorites(["fever", "headache", "fever", "nope"])

    assert favorites == ["fever", "headache"]


def test_req_hom_136_picker_options_puts_favorites_first_and_drops_hidden():
    """[REQ-HOM-136] Auswahl-Sicht: Favoriten oben, Ausgeblendete raus."""
    options = logic.symptom_picker_options(
        hidden=["nausea"],
        favorites=["fever"],
    )

    assert options[0] == "fever"
    assert "nausea" not in options
    assert "headache" in options
    # Der Katalog bleibt vollständig abzüglich des einen ausgeblendeten Keys.
    assert len(options) == len(logic.effective_symptoms()) - 1


def test_req_hom_136_picker_options_ignores_hidden_favorite():
    """[REQ-HOM-136] Ein ausgeblendeter Favorit taucht NICHT oben auf."""
    options = logic.symptom_picker_options(hidden=["fever"], favorites=["fever"])

    assert "fever" not in options
    assert options[0] != "fever"


def test_req_hom_136_hiding_does_not_break_resolution():
    """[REQ-HOM-136] Ausblenden ist eine ANZEIGE-Regel, keine Auflösungs-Regel.

    Ein ausgeblendetes Symptom muss weiter auflösbar bleiben: sonst verlören
    vorhandene Verlaufs-Einträge ihren Namen und `add_symptom` aus einer
    bestehenden Automatisierung würde brechen.
    """
    assert logic.resolve_symptom("headache") is not None
    # `effective_symptoms` ignoriert die Kurations-Optionen bewusst.
    assert "headache" in logic.effective_symptoms()


def test_req_hom_136_symptom_catalog_icons_are_unique():
    """[REQ-HOM-136] Jedes Symptom hat ein eigenes Icon.

    Zwei Einträge mit demselben Icon sind in Auswahl und Karte kaum zu
    unterscheiden (beobachtet: sore_throat/cough und rash/itching).
    """
    icons = [definition["icon"] for definition in logic.effective_symptoms().values()]

    duplicates = {icon for icon in icons if icons.count(icon) > 1}
    assert not duplicates, f"doppelte Icons: {sorted(duplicates)}"
