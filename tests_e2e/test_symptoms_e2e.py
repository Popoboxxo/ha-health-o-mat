"""E2E: Symptom-Tracking (REQ-HOM-136) gegen die echte HA-Instanz.

Deckt die Verträge ab, die nur zur Laufzeit existieren: Service-Schreibpfad
(inkl. Ablehnung ohne Schreibzugriff), explizites Beenden, automatisches
Auslaufen, History/Undo, CSV-Export und den Bereichs-Toggle.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
import requests
from e2e_helpers import call_service, ws_command
from test_card_config_e2e import _panel_data

pytestmark = pytest.mark.e2e


def _symptoms(entry_id: str, base_url: str, token: str) -> dict:
    return (_panel_data(base_url, token, entry_id) or {}).get("symptoms") or {}


def _history_ids(entry_id: str, base_url: str, token: str) -> set[str]:
    result = ws_command(
        base_url,
        token,
        {
            "type": "health_o_mat/list_history",
            "entry_id": entry_id,
            "kind": "symptoms",
            "include_voided": True,
        },
    )
    return {entry["id"] for entry in (result or {}).get("entries") or []}


def _service_response(base_url: str, token: str, service: str, data: dict) -> dict:
    """Call a `health_o_mat` service that declares a response contract.

    `call_service` deliberately posts WITHOUT `?return_response` (its job is the
    write window retry), so a response-bearing service returns HA's rendered
    list instead of `service_response`. Mirror the existing lab suite here.
    """
    response = requests.post(
        f"{base_url}/api/services/health_o_mat/{service}?return_response",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=data,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["service_response"]


def test_req_hom_136_service_writes_symptom_and_updates_aggregates(
    hass_base_url, hass_bearer_token, tab_person
):
    """[REQ-HOM-136] Der Service schreibt ein Ereignis und die Last steigt."""
    entry_id = tab_person["entry_id"]
    before = _symptoms(entry_id, hass_base_url, hass_bearer_token)
    before_load = int((before.get("today") or {}).get("load") or 0)
    before_ids = _history_ids(entry_id, hass_base_url, hass_bearer_token)

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "Kopfschmerz", "intensity": 6, "person": tab_person["slug"]},
        entry_id=entry_id,
    )

    after = _symptoms(entry_id, hass_base_url, hass_bearer_token)
    assert int((after.get("today") or {}).get("load") or 0) == before_load + 6
    assert any(
        item.get("key") == "headache" and item.get("intensity") == 6
        for item in after.get("active") or []
    )

    new_ids = _history_ids(entry_id, hass_base_url, hass_bearer_token) - before_ids
    assert len(new_ids) == 1


def test_req_hom_136_explicit_end_clears_active_symptom(
    hass_base_url, hass_bearer_token, tab_person
):
    """[REQ-HOM-136] Intensität 0 beendet das Symptom sofort."""
    entry_id = tab_person["entry_id"]

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "Übelkeit", "intensity": 5, "person": tab_person["slug"]},
        entry_id=entry_id,
    )
    active = _symptoms(entry_id, hass_base_url, hass_bearer_token)["active"]
    assert any(item["key"] == "nausea" for item in active)

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "Übelkeit", "intensity": 0, "person": tab_person["slug"]},
        entry_id=entry_id,
    )

    active_after = _symptoms(entry_id, hass_base_url, hass_bearer_token)["active"]
    assert not any(item["key"] == "nausea" for item in active_after)


def test_req_hom_136_expired_entry_is_not_active_anymore(
    hass_base_url, hass_bearer_token, tab_person
):
    """[REQ-HOM-136] Rückdatierter Eintrag jenseits des Fensters ist nicht aktiv."""
    entry_id = tab_person["entry_id"]
    # `datetime.UTC` needs Python >= 3.11, but the E2E runner image
    # (Dockerfile.e2e, Playwright jammy) ships 3.10 — keep `timezone.utc`.
    old = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()  # noqa: UP017

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {
            "symptom": "Schmerz",
            "intensity": 8,
            "person": tab_person["slug"],
            "ts": old,
        },
        entry_id=entry_id,
    )

    active = _symptoms(entry_id, hass_base_url, hass_bearer_token)["active"]
    assert not any(item["key"] == "pain" for item in active), (
        "ein 30 h alter Eintrag gilt bei 12 h Fenster nicht mehr als aktiv"
    )


def test_req_hom_136_invalid_symptom_is_rejected_without_writing(
    hass_base_url, hass_bearer_token, tab_person
):
    """[REQ-HOM-136] Unbekanntes Symptom → Fehler, kein neuer Eintrag."""
    entry_id = tab_person["entry_id"]
    before_ids = _history_ids(entry_id, hass_base_url, hass_bearer_token)

    response = requests.post(
        f"{hass_base_url}/api/services/health_o_mat/add_symptom",
        headers={
            "Authorization": f"Bearer {hass_bearer_token}",
            "Content-Type": "application/json",
        },
        json={
            "symptom": "gibt es nicht",
            "intensity": 4,
            "person": tab_person["slug"],
        },
        timeout=30,
    )

    # HA maps ServiceValidationError over REST to HTTP 500 (see the note in
    # e2e_helpers: the same happens for "Person nicht gefunden"). Assert the
    # behaviour that matters: the call fails AND nothing was written.
    assert response.status_code == 500, response.text
    assert _history_ids(entry_id, hass_base_url, hass_bearer_token) == before_ids


def test_req_hom_136_undo_removes_last_symptom(hass_base_url, hass_bearer_token, tab_person):
    """[REQ-HOM-136] `remove_last_symptom` voidet den letzten Eintrag."""
    entry_id = tab_person["entry_id"]

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "Husten", "intensity": 3, "person": tab_person["slug"]},
        entry_id=entry_id,
    )
    before = ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/list_history",
            "entry_id": entry_id,
            "kind": "symptoms",
            "include_voided": True,
        },
    )
    newest_id = (before or {}).get("entries", [])[0]["id"]

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "remove_last_symptom",
        {"person": tab_person["slug"]},
        entry_id=entry_id,
    )

    after = ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/list_history",
            "entry_id": entry_id,
            "kind": "symptoms",
            "include_voided": True,
        },
    )
    entry = next(item for item in after["entries"] if item["id"] == newest_id)
    assert entry["voided_at"]


def test_req_hom_136_export_contains_symptoms_dataset(hass_base_url, hass_bearer_token, tab_person):
    """[REQ-HOM-136] Der CSV-Export kennt das Symptom-Dataset."""
    entry_id = tab_person["entry_id"]

    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "Fieber", "intensity": 4, "person": tab_person["slug"]},
        entry_id=entry_id,
    )

    result = _service_response(
        hass_base_url,
        hass_bearer_token,
        "export_csv",
        {"dataset": "symptoms", "person": tab_person["slug"]},
    )

    assert result["dataset"] == "symptoms"
    assert result["rows"] >= 1
    assert any("symptoms" in name for name in result["filenames"])


def test_req_hom_136_symptoms_area_toggle_hides_and_restores_block(
    hass_base_url, hass_bearer_token, tab_person
):
    """[REQ-HOM-136] Bereich AUS leert den Block, AN bringt denselben Katalog zurück."""
    entry_id = tab_person["entry_id"]

    before = _symptoms(entry_id, hass_base_url, hass_bearer_token)
    before_keys = [item["key"] for item in before["catalog"]]

    ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/set_settings",
            "entry_id": entry_id,
            "areas": {"symptoms": False},
        },
    )

    disabled = _panel_data(hass_base_url, hass_bearer_token, entry_id)
    assert disabled["areas"]["symptoms"] is False
    assert disabled["symptoms"]["catalog"] == []

    ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/set_settings",
            "entry_id": entry_id,
            "areas": {"symptoms": True},
        },
    )

    enabled = _panel_data(hass_base_url, hass_bearer_token, entry_id)
    assert enabled["areas"]["symptoms"] is True
    assert [item["key"] for item in enabled["symptoms"]["catalog"]] == before_keys


def test_req_hom_136_backup_and_restore_round_trip(hass_base_url, hass_bearer_token, tab_person):
    """[REQ-HOM-136] Backup → Restore bringt Symptome und Custom-Symptome zurück."""
    entry_id = tab_person["entry_id"]

    # Own marker so the assertions never depend on whatever else is stored.
    ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/set_settings",
            "entry_id": entry_id,
            "symptom_custom": [{"name": "E2E Restsymptom"}],
        },
    )
    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "E2E Restsymptom", "intensity": 6, "person": tab_person["slug"]},
        entry_id=entry_id,
    )

    backup = _service_response(hass_base_url, hass_bearer_token, "backup", {})
    assert "symptoms" in backup["datasets"], (
        f"Backup meldet den Symptom-Datensatz nicht: {backup['datasets']}"
    )
    assert backup["rows"] >= 1

    # Restore from that backup in merge mode over the same person: nothing may
    # be lost and the custom symptom must survive.
    plan = ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/restore_backup",
            "filename": backup["filename"],
            "mode": "merge",
            "datasets": ["symptoms"],
            # Scope to the fixture person: the shared instance accumulates
            # other persons over runs, and a backup of ALL of them cannot be
            # merged back without a person_map.
            "persons": [tab_person["slug"]],
            "dry_run": True,
        },
    )
    assert plan["dry_run"] is True
    assert plan["plan"]["errors"] == []

    applied = ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/restore_backup",
            "filename": backup["filename"],
            "mode": "merge",
            "datasets": ["symptoms"],
            "persons": [tab_person["slug"]],
            "dry_run": False,
        },
    )
    assert applied["applied"] is True

    after = _symptoms(entry_id, hass_base_url, hass_bearer_token)
    keys = [item["key"] for item in after["catalog"]]
    assert any("e2e_restsymptom" in key for key in keys), keys
    assert any(
        entry.get("symptom_key", "").startswith("e2e_restsymptom") for entry in after["history"]
    ), after["history"][:3]


def test_req_hom_136_panel_symptom_tab_renders_and_reports(
    logged_in_page, hass_base_url, hass_bearer_token, panel_person
):
    """[REQ-HOM-136] Panel-Tab rendert (Gesamtleiste) und „Melden" schreibt."""
    from test_panel_deeplink_e2e import open_panel, wait_for_detail

    entry_id = panel_person["entry_id"]
    before_ids = _history_ids(entry_id, hass_base_url, hass_bearer_token)

    panel = open_panel(logged_in_page, hass_base_url, person=panel_person["slug"])
    wait_for_detail(panel)
    panel.locator(".tab[data-action='tab'][data-tab='symptoms']").click()

    # Aggregate bar (Gesamtleiste) is present.
    panel.locator(".kpi-row").wait_for(state="visible", timeout=30000)
    assert panel.locator(".kpi").count() >= 4, "Gesamtleiste unvollständig"

    # Structured quick input writes an entry.
    panel.locator("[data-field='symptom-intensity']").fill("6")
    panel.locator("[data-form='symptom'] button[type='submit']").click()

    def _new_entry(url: str, token: str) -> set[str]:
        return _history_ids(entry_id, url, token) - before_ids

    from e2e_helpers import wait_for

    new_ids = wait_for(
        lambda: _new_entry(hass_base_url, hass_bearer_token),
        bool,
        "panel symptom entry to be written",
        timeout=30,
    )
    assert len(new_ids) == 1


def test_req_hom_136_catalog_curation_hides_from_picker_but_keeps_history(
    hass_base_url, hass_bearer_token, tab_person
):
    """[REQ-HOM-136] Ausblenden ist eine Anzeige-Regel, keine Auflösungs-Regel.

    Der Live-Beweis für die Entscheidung: ein ausgeblendetes Symptom verschwindet
    aus dem Picker, sein Verlaufs-Eintrag behält aber den Namen und
    `add_symptom` bleibt für bestehende Automatisierungen funktionsfähig.
    """
    from e2e_helpers import wait_for

    entry_id = tab_person["entry_id"]
    slug = tab_person["slug"]

    # 1) Write one headache entry while it is still visible.
    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "headache", "intensity": 6, "person": slug},
        entry_id=entry_id,
    )
    wait_for(
        lambda: [
            item
            for item in (_symptoms(entry_id, hass_base_url, hass_bearer_token).get("history") or [])
            if item.get("symptom_key") == "headache"
        ],
        bool,
        "the headache entry to appear in the panel history",
        timeout=30,
    )

    # 2) Hide headache and pin fever as the favorite.
    ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/set_settings",
            "entry_id": entry_id,
            "symptom_hidden": ["headache"],
            "symptom_favorites": ["fever"],
        },
    )

    block = wait_for(
        lambda: _symptoms(entry_id, hass_base_url, hass_bearer_token),
        lambda value: "headache" not in (value.get("picker") or []) and bool(value.get("picker")),
        "the picker to drop the hidden symptom",
        timeout=30,
    )

    assert block["picker"][0] == "fever", "der Favorit steht oben"
    assert "headache" not in block["picker"]

    # The catalog still knows the symptom (so history labels resolve) ...
    catalog = {item["key"]: item for item in block["catalog"]}
    assert catalog["headache"]["hidden"] is True
    assert catalog["fever"]["favorite"] is True

    # ... and the existing entry keeps its display name.
    headache_history = [item for item in block["history"] if item.get("symptom_key") == "headache"]
    assert headache_history, "der Eintrag darf nicht verschwinden"
    assert headache_history[0]["symptom_label"], (
        "ein ausgeblendetes Symptom muss seinen Verlaufs-Namen behalten"
    )

    # 3) The write path still accepts it (automations keep working).
    before = _history_ids(entry_id, hass_base_url, hass_bearer_token)
    call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "add_symptom",
        {"symptom": "headache", "intensity": 4, "person": slug},
        entry_id=entry_id,
    )
    wait_for(
        lambda: _history_ids(entry_id, hass_base_url, hass_bearer_token) - before,
        bool,
        "add_symptom to keep working for a hidden symptom",
        timeout=30,
    )

    # Leave the fixture person clean for later tests in this file.
    ws_command(
        hass_base_url,
        hass_bearer_token,
        {
            "type": "health_o_mat/set_settings",
            "entry_id": entry_id,
            "symptom_hidden": [],
            "symptom_favorites": [],
        },
    )
