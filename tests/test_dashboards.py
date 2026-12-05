"""Tests: Beispiel-Dashboards — Struktur, Entity-Referenzen und Karten-Keys.

Läuft ohne Home Assistant: parst alle examples/*.yaml und prüft, dass jede
Entity-Referenz dem englischen ID-Schema entspricht, ein bekanntes Suffix
nutzt und die mitgelieferten Karten nur unterstützte Konfigurationsschlüssel
tragen. So fallen Tippfehler (z. B. bp_warning statt blood_pressure_warning)
schon in CI auf, nicht erst auf der Instanz.
"""

import glob
import os
import re

import yaml

_PERSON_RE = re.compile(r"^[a-z0-9_-]+$")

# Bekannte ID-Suffixe (englisch, aus dem Anzeigenamen erzeugt)
KNOWN_SUFFIXES: dict[str, set[str]] = {
    "sensor": {
        "drinks_today",
        "daily_goal_progress",
        "drinks_history",
        "lifetime_total",
        "blood_pressure_systolic",
        "blood_pressure_diastolic",
        "pulse",
        "blood_pressure_history",
        "wellbeing_last_reported",
        "wellbeing_score",
        "goal_streak",
        "caffeine_today",
        "drinks_trend",
        "bp_trend",
        "blood_pressure_category",
        # REQ-HOM-136: Symptom-Aggregate (englisch gepinnte object_ids).
        "symptom_load_today",
        "active_symptoms",
        "symptom_trend",
        "symptom_frequency",
        "last_symptom",
    },
    "binary_sensor": {"daily_goal_reached", "blood_pressure_warning"},
    "button": {
        "book_custom_amount",
        "undo_last_drink",
        "save_measurement",
        "report_very_bad",
        "report_awful",
        "report_bad",
        "report_poor",
        "report_okay",
        "report_mixed",
        "report_good",
        "report_very_good",
        "report_great",
        "report_excellent",
        "log_symptom",
        "symptom_ended",
        "quick_drink_1",
        "quick_drink_2",
        "quick_drink_3",
        "quick_drink_4",
    },
    "number": {
        "daily_goal",
        "custom_drink_amount",
        "systolic_warning_threshold",
        "diastolic_warning_threshold",
        "new_reading_systolic",
        "new_reading_diastolic",
        "new_reading_pulse",
        "symptom_intensity",
    },
    "select": {"wellbeing", "symptom"},
    "text": {"log_drink_free_text", "log_symptom_free_text"},
}


def check_entity_id(entity_id: str) -> str | None:
    """Prüfe eine Entity-ID gegen das Schema; None = ok, sonst Fehlermeldung."""
    platform, _, rest = entity_id.partition(".")
    if platform not in KNOWN_SUFFIXES:
        return f"unbekannte Plattform {platform!r}"
    if not rest.startswith("health_o_mat_"):
        return f"Device-Prefix 'health_o_mat_' fehlt: {rest!r}"
    for suffix in KNOWN_SUFFIXES[platform]:
        if rest.endswith("_" + suffix):
            person = rest[len("health_o_mat_") : -(len(suffix) + 1)]
            if person and _PERSON_RE.fullmatch(person):
                return None
            return f"Person-Slug ungültig: {person!r}"
    return "unbekanntes Suffix — falsch geschrieben oder KNOWN_SUFFIXES ergänzen"


def extract_entity_refs(node, out):
    """Sammle alle Entity-Strings aus einem YAML-Baum."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("entity", "entities", "entity_id"):
                if isinstance(value, str):
                    out.append(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, str):
                            out.append(item)
                        elif isinstance(item, dict) and isinstance(item.get("entity"), str):
                            out.append(item["entity"])
            extract_entity_refs(value, out)
    elif isinstance(node, list):
        for item in node:
            extract_entity_refs(item, out)


# Konfiguration der mitgelieferten Karte. Spiegel des Schemas in
# `www/health-o-mat-card.js` / README „Karten-Konfiguration" — ein neuer
# Schlüssel dort muss hier ergänzt werden (und umgekehrt).
CARD_TYPE = "custom:health-o-mat-card"
CARD_KEYS = {
    "type",
    "entry_id",
    "person",
    "show_person",
    "show_hydration",
    "show_blood_pressure",
    "show_blood_pressure_history",
    "show_wellbeing",
    "show_drinks",
    "show_manual_amounts",
    "show_blood_pressure_input",
    "show_wellbeing_input",
    "show_wellbeing_numeric",
    "show_symptoms",
    "show_symptom_input",
    "show_undo",
    "symptoms",
    "person_mode",
    "person_filter",
    "default_person",
    "drinks",
    "manual_amounts",
    "allow_custom_amount",
    "quick_drinks",
}

# Laborwerte-Karte (REQ-HOM-122/126): eigener Typ + Schlüsselsatz.
# Spiegel von `normalizeCardConfig` in `www/health-o-mat-labs-card.js`.
LABS_CARD_TYPE = "custom:health-o-mat-labs-card"
LABS_CARD_KEYS = {
    "type",
    "entry_id",
    "person_mode",
    "person_filter",
    "default_person",
    "show_categories",
    "show_trend",
    "allow_manual_entry",
    "show_disclaimer",
}


def extract_card_configs(node, out):
    """Sammle alle Konfigurationen der mitgelieferten Karten."""
    if isinstance(node, dict):
        if node.get("type") in (CARD_TYPE, LABS_CARD_TYPE):
            out.append(node)
        for value in node.values():
            extract_card_configs(value, out)
    elif isinstance(node, list):
        for item in node:
            extract_card_configs(item, out)


def test_dashboards_valid_yaml_and_known_entity_ids():
    """Alle Beispiel-Dashboards parsen und nur bekannte englische IDs referenzieren."""
    examples = sorted(
        glob.glob(os.path.join(os.path.dirname(__file__), "..", "examples", "*.yaml"))
    )
    assert len(examples) >= 3, f"zu wenige Beispiele gefunden: {examples}"

    for path in examples:
        with open(path) as fh:
            data = yaml.safe_load(fh)
        assert isinstance(data, dict), f"{path}: kein YAML-Dict"

        refs: list[str] = []
        extract_entity_refs(data, refs)
        card_configs: list[dict] = []
        extract_card_configs(data, card_configs)
        assert refs or card_configs, (
            f"{path}: weder Entity-Referenzen noch Karten-Konfiguration gefunden"
        )

        for card in card_configs:
            allowed = LABS_CARD_KEYS if card.get("type") == LABS_CARD_TYPE else CARD_KEYS
            unknown = set(card) - allowed
            assert not unknown, f"{path}: unbekannte Karten-Keys {sorted(unknown)}"

        for entity_id in refs:
            problem = check_entity_id(entity_id)
            assert problem is None, f"{path}: {entity_id!r} — {problem}"


def test_req_hom_126_labs_card_example_exists_and_uses_only_labs_keys():
    """[REQ-HOM-126] Das Labs-Card-Beispiel parst und nutzt nur erlaubte Keys."""
    path = os.path.join(os.path.dirname(__file__), "..", "examples", "dashboard-labs-card.yaml")
    assert os.path.exists(path), "examples/dashboard-labs-card.yaml fehlt"
    with open(path) as fh:
        data = yaml.safe_load(fh)

    assert isinstance(data, dict)
    configs: list[dict] = []
    extract_card_configs(data, configs)
    assert len(configs) == 2, "das Beispiel zeigt zwei Ansichten der Labs-Card"
    for card in configs:
        assert card["type"] == LABS_CARD_TYPE
        assert set(card) <= LABS_CARD_KEYS
