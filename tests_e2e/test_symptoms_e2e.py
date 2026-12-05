"""E2E: Symptom-Tracking (REQ-HOM-136) gegen die echte HA-Instanz.

Deckt die Verträge ab, die nur zur Laufzeit existieren: Service-Schreibpfad
(inkl. Ablehnung ohne Schreibzugriff), explizites Beenden, automatisches
Auslaufen, History/Undo, CSV-Export und den Bereichs-Toggle.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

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
    old = (datetime.now(UTC) - timedelta(hours=30)).isoformat()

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

    assert response.status_code in (400, 422), response.text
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

    result = call_service(
        hass_base_url,
        hass_bearer_token,
        "health_o_mat",
        "export_csv",
        {"dataset": "symptoms", "person": tab_person["slug"]},
        entry_id=entry_id,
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
