"""Tests: Restore-Engine (M2c) — Planung, Merge/Replace, Dry-Run, Apply.

Die Planungslogik ist HA-frei testbar; Apply nutzt einen Fake-Hass mit
gemocktem Store-Backend. Es werden keine echten Dateien außerhalb von
``tmp_path`` berührt.
"""

from __future__ import annotations

import asyncio
import copy
import importlib.util
import json
import os
import sys
import types
import uuid
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
import yaml

_COMPONENT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "health_o_mat")
)

_PKG = "_hom_restore_test_pkg"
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


for _name in ("const", "entity", "store", "backup", "importer", "restore"):
    _load(_name)

const_module = sys.modules[f"{_PKG}.const"]
store_module = sys.modules[f"{_PKG}.store"]
backup_module = sys.modules[f"{_PKG}.backup"]
restore = sys.modules[f"{_PKG}.restore"]
_DOMAIN = const_module.DOMAIN


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def _fresh_store(entries: dict | None = None):
    store = store_module.HealthOMatStore(MagicMock())
    store._store = MagicMock()
    store._store.async_load = AsyncMock(return_value=None)
    store._store.async_save = AsyncMock(return_value=None)
    _run(store.async_load())
    if entries is not None:
        _run(store.async_set_entries(copy.deepcopy(entries)))
    return store


def _drink(ts: str, ml: int, type_: str = "Wasser", **extra) -> dict:
    record = {
        "id": str(uuid.uuid4()),
        "ts": ts,
        "ml": ml,
        "type": type_,
        "src": "button",
        "created_at": ts,
        "voided_at": None,
        "voided_by": None,
        "void_reason": None,
    }
    record.update(extra)
    return record


def _reading(ts: str, sys_: int, dia: int, **extra) -> dict:
    record = {
        "id": str(uuid.uuid4()),
        "ts": ts,
        "sys": sys_,
        "dia": dia,
        "pulse": 60,
        "note": "",
        "src": "button",
        "created_at": ts,
        "voided_at": None,
        "voided_by": None,
        "void_reason": None,
    }
    record.update(extra)
    return record


def _wellbeing(ts: str, key: str, **extra) -> dict:
    record = {
        "id": str(uuid.uuid4()),
        "ts": ts,
        "key": key,
        "created_at": ts,
        "voided_at": None,
        "voided_by": None,
        "void_reason": None,
    }
    record.update(extra)
    return record


def _entry(
    person: str,
    *,
    drinks=None,
    readings=None,
    wellbeing=None,
    lab=None,
    total=0,
    audit=None,
):
    return {
        "person": person,
        "drinks": copy.deepcopy(drinks or []),
        "readings": copy.deepcopy(readings or []),
        "wellbeing_entries": copy.deepcopy(wellbeing or []),
        "lab_readings": copy.deepcopy(lab or []),
        "audit_log": copy.deepcopy(audit or []),
        "total_ml_lifetime": total,
        "inputs": {},
        "archived_counts": {"drinks": 0, "readings": 0},
    }


def _lab(ts: str, marker_key: str, value: float, *, unit: str = "U/L", **extra) -> dict:
    record = {
        "id": str(uuid.uuid4()),
        "ts": ts,
        "marker_key": marker_key,
        "value": value,
        "unit": unit,
        "created_at": ts,
        "voided_at": None,
        "voided_by": None,
        "void_reason": None,
    }
    record.update(extra)
    return record


def _doc(entries: dict, *, version: int = 2, schema: int = 4, archive: dict | None = None):
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": version,
        "schema": schema,
        "created": "2026-10-14T12:00:00",
        "persons": {key: value.get("person", "") for key, value in entries.items()},
        "counts": {},
        "entries": copy.deepcopy(entries),
    }
    if version >= 2:
        document["archive_entries"] = copy.deepcopy(archive or {})
        document["archive_schema"] = 4
        document["archive_counts"] = {}
    return document


def _hass(tmp_path: Path, store, archive_store=None):
    hass = MagicMock()
    hass.config.config_dir = str(tmp_path)
    hass.config.path = MagicMock(side_effect=lambda *parts: os.path.join(str(tmp_path), *parts))
    hass.async_add_executor_job = AsyncMock(side_effect=lambda fn, *args: fn(*args))
    hass.services.async_call = AsyncMock()
    hass.data = {_DOMAIN: {"shared": {"store": store}}}
    if archive_store is not None:
        hass.data[_DOMAIN]["shared"]["archive_store"] = archive_store
    hass.config_entries.async_get_entry = MagicMock(return_value=None)
    return hass


def _write_import_file(tmp_path: Path, document: dict, name: str = "backup.json") -> str:
    folder = tmp_path / "health_o_mat_import"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(document), encoding="utf-8")
    return name


def _now(monkeypatch):
    fixed = types.SimpleNamespace(now=lambda: datetime(2026, 10, 25, 12, 0, 0))
    monkeypatch.setattr(restore, "dt_util", fixed)
    monkeypatch.setattr(backup_module, "dt_util", fixed)


# ============================================================================
# Parse / Validate
# ============================================================================


def test_parse_v1_migrates_entries_to_v4():
    """[M2c] v1-Backup wird über die Store-Migrationskette auf v4 normalisiert."""
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": 1,
        "created": "2026-01-01T00:00:00",
        "entries": {
            "src": {
                "person": "Max",
                "drinks": [{"ts": "2026-01-01T08:00:00", "ml": 250, "type": "Kaffee"}],
                "wellbeing": {"status": "good", "ts": "2026-01-01T09:00:00"},
                "wellbeing_history": [],
                "total_ml_lifetime": 250,
            }
        },
    }

    parsed = restore.parse_backup_document(document)

    assert parsed["version"] == 1
    assert parsed["schema"] == const_module.STORE_SCHEMA_VERSION
    entry = parsed["entries"]["src"]
    assert entry["drinks"][0]["id"]
    assert entry["drinks"][0]["created_at"] == "2026-01-01T08:00:00"
    assert entry["drinks"][0]["voided_at"] is None
    assert entry["wellbeing_entries"][0]["key"] == "good"
    assert entry["audit_log"] == []
    assert parsed["archive_entries"] == {}


def test_parse_v2_keeps_archive():
    """[M2c] v2-Backup behält Archiv-Einträge."""
    document = _doc(
        {"src": _entry("Max")},
        archive={"src": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []}},
    )

    parsed = restore.parse_backup_document(document)

    assert parsed["entries"]["src"]["person"] == "Max"
    assert parsed["archive_entries"]["src"]["drinks"][0]["ml"] == 500


@pytest.mark.parametrize(
    ("document", "fragment"),
    [
        ({"format": "other", "version": 2, "entries": {}}, "Format"),
        ({"format": backup_module.BACKUP_FORMAT, "version": 99, "entries": {}}, "Version 99"),
        ({"format": backup_module.BACKUP_FORMAT, "version": 2, "entries": []}, "entries"),
        (
            {"format": backup_module.BACKUP_FORMAT, "version": 2, "entries": {"e": 1}},
            "kein Objekt",
        ),
        (
            {
                "format": backup_module.BACKUP_FORMAT,
                "version": 2,
                "schema": 99,
                "entries": {},
            },
            "Schema",
        ),
        ({"format": backup_module.BACKUP_FORMAT, "entries": {}}, "Version"),
    ],
)
def test_validate_rejects_invalid_documents(document, fragment):
    """[M2c] Format/Version/Entries/Schema werden klar geprüft."""
    error = restore.validate_backup(document)
    assert error and fragment in error
    with pytest.raises(restore.RestoreError):
        restore.parse_backup_document(document)


# ============================================================================
# Mapping
# ============================================================================


def _current_entries(*entries):
    return {entry_id: entry for entry_id, entry in ((item[0], item[1]) for item in entries)}


def test_mapping_by_slug_case_insensitive():
    """[M2c] Ohne person_map wird eindeutig über den Slug (case-insensitive) gemappt."""
    backup = _doc({"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])})
    current = _current_entries(("target", _entry("max")))

    plan = restore.plan_restore(backup, current)

    assert plan.errors == []
    assert plan.persons["src"] == "target"
    assert plan.persons["Max"] == "target"


def test_mapping_person_map_accepts_slug_and_source_id():
    """[M2c] person_map darf Source-Slug oder Source-Entry-ID als Schlüssel nutzen."""
    backup = _doc(
        {
            "src-a": _entry("Max"),
            "src-b": _entry("Caro"),
        }
    )
    current = _current_entries(("t1", _entry("Ziel A")), ("t2", _entry("Ziel B")))

    plan = restore.plan_restore(backup, current, person_map={"Max": "t1", "src-b": "t2"})

    assert plan.errors == []
    assert plan.persons["src-a"] == "t1"
    assert plan.persons["src-b"] == "t2"


def test_mapping_missing_person_is_an_error():
    """[M2c] Keine automatische Neuanlage: unbekannte Person → Fehler."""
    backup = _doc({"src": _entry("Max")})
    current = _current_entries(("target", _entry("Caro")))

    plan = restore.plan_restore(backup, current)

    assert plan.errors
    assert "person_map" in plan.errors[0]


def test_mapping_ambiguous_slug_is_an_error():
    """[M2c] Mehrere Ziel-Personen mit gleichem Slug → Fehler statt Raten."""
    backup = _doc({"src": _entry("Max")})
    current = _current_entries(("t1", _entry("Max")), ("t2", _entry("max")))

    plan = restore.plan_restore(backup, current)

    assert plan.errors
    assert "mehrdeutig" in plan.errors[0]


def test_person_filter_accepts_source_slug_source_id_and_target_id():
    """[M2c] persons-Filter akzeptiert Quelle-Slug, Quelle-ID und Ziel-ID."""
    backup = _doc(
        {
            "src-a": _entry("Max"),
            "src-b": _entry("Caro"),
        }
    )
    current = _current_entries(("t1", _entry("Max")), ("t2", _entry("Caro")))

    by_slug = restore.plan_restore(backup, current, persons=["max"])
    by_source = restore.plan_restore(backup, current, persons=["src-b"])
    by_target = restore.plan_restore(backup, current, persons=["t1"])

    assert set(by_slug.persons.values()) == {"t1"}
    assert set(by_source.persons.values()) == {"t2"}
    assert set(by_target.persons.values()) == {"t1"}


# ============================================================================
# Filter
# ============================================================================


def test_dataset_filter_limits_changes():
    """[M2c] datasets-Filter verändert nur die gewählten Listen."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[_drink("2026-10-14T08:00:00", 250)],
                readings=[_reading("2026-10-14T09:00:00", 120, 80)],
                wellbeing=[_wellbeing("2026-10-14T10:00:00", "good")],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(backup, current, datasets=["blood_pressure"])

    target = plan.target_entries["t1"]
    assert target["drinks"] == []
    assert len(target["readings"]) == 1
    assert target["wellbeing_entries"] == []
    assert set(plan.counts["t1"]) == {"blood_pressure"}


def test_time_filter_is_inclusive_on_ts():
    """[M2c] from/to filtern inklusiv auf ts (nicht created_at)."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[
                    _drink("2026-10-01T00:00:00", 100),
                    _drink("2026-10-15T00:00:00", 200),
                    _drink("2026-10-31T23:59:59", 300),
                    _drink("2026-11-01T00:00:00", 400),
                ],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(
        backup,
        current,
        from_ts="2026-10-15T00:00:00",
        to_ts="2026-10-31T23:59:59",
    )

    assert [item["ml"] for item in plan.target_entries["t1"]["drinks"]] == [200, 300]


def test_invalid_time_range_raises():
    """[M2c] from > to bzw. kaputte ISO-Werte werden abgelehnt."""
    backup = _doc({"src": _entry("Max")})
    current = _current_entries(("t1", _entry("Max")))

    with pytest.raises(restore.RestoreError):
        restore.plan_restore(
            backup, current, from_ts="2026-10-20T00:00:00", to_ts="2026-10-10T00:00:00"
        )
    with pytest.raises(restore.RestoreError):
        restore.plan_restore(backup, current, from_ts="kein-datum")


# ============================================================================
# Merge
# ============================================================================


def test_merge_skips_duplicates_including_voided():
    """[M2c] Duplikate werden auch gegen voided Bestand erkannt (kein Auferstehen)."""
    existing = _drink("2026-10-14T08:00:00", 250, "Wasser", voided_at="2026-10-14T09:00:00")
    backup = _doc({"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250, "Wasser")])})
    current = _current_entries(("t1", _entry("Max", drinks=[existing])))

    plan = restore.plan_restore(backup, current)

    assert plan.counts["t1"]["drinks"]["skipped"] == 1
    assert plan.counts["t1"]["drinks"]["added"] == 0
    assert len(plan.target_entries["t1"]["drinks"]) == 1


def test_merge_id_collision_assigns_new_uuid():
    """[M2c] Vorhandene Backup-ID im Ziel → neue UUID, Konflikt gezählt."""
    shared_id = "11111111-1111-1111-1111-111111111111"
    backup = _doc(
        {"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250, "Wasser", id=shared_id)])}
    )
    current = _current_entries(
        (
            "t1",
            _entry("Max", drinks=[_reading("2026-10-13T08:00:00", 120, 80, id=shared_id)]),
        )
    )

    plan = restore.plan_restore(backup, current)

    assert plan.counts["t1"]["drinks"]["conflicts"] == 1
    new_drink = plan.target_entries["t1"]["drinks"][-1]
    assert new_drink["id"] != shared_id


def test_merge_lifetime_adds_only_active_imported_ml():
    """[M2c] Merge addiert nur aktive neu importierte Getränke zum Lebenszähler."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[
                    _drink("2026-10-14T08:00:00", 250),
                    _drink("2026-10-14T09:00:00", 500, voided_at="2026-10-14T10:00:00"),
                ],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max", total=1000)))

    plan = restore.plan_restore(backup, current)

    assert plan.target_entries["t1"]["total_ml_lifetime"] == 1250
    assert plan.target_entries["t1"]["drinks"][1]["voided_at"] is not None


def test_merge_rebuilds_wellbeing_mirrors():
    """[M2c] Wellbeing-Spiegel werden über die Store-Logik neu gebaut."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                wellbeing=[
                    _wellbeing("2026-10-14T08:00:00", "bad"),
                    _wellbeing("2026-10-14T09:00:00", "good"),
                ],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(backup, current)

    entry = plan.target_entries["t1"]
    assert entry["wellbeing"]["status"] == "good"
    assert entry["wellbeing_history"] == [{"ts": "2026-10-14T08:00:00", "status": "bad"}]


# ============================================================================
# Replace
# ============================================================================


def test_replace_full_person_uses_backup_lifetime():
    """[M2c] Replace im Gesamt-Personen-Scope setzt den Backup-Lebenszähler."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[_drink("2026-10-14T08:00:00", 250)],
                total=250,
            )
        }
    )
    current = _current_entries(
        ("t1", _entry("Max", drinks=[_drink("2026-10-13T08:00:00", 900)], total=900))
    )

    plan = restore.plan_restore(backup, current, mode="replace")

    entry = plan.target_entries["t1"]
    assert [item["ml"] for item in entry["drinks"]] == [250]
    assert entry["total_ml_lifetime"] == 250
    assert plan.counts["t1"]["drinks"]["added"] == 1


def test_replace_dataset_keeps_other_datasets():
    """[M2c] Replace eines Datensatzes lässt die übrigen unangetastet."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[_drink("2026-10-14T08:00:00", 250)],
                readings=[_reading("2026-10-14T09:00:00", 120, 80)],
            )
        }
    )
    current_readings = [_reading("2026-10-13T09:00:00", 130, 85)]
    current = _current_entries(("t1", _entry("Max", readings=current_readings)))

    plan = restore.plan_restore(backup, current, mode="replace", datasets=["drinks"])

    entry = plan.target_entries["t1"]
    assert entry["readings"] == current_readings
    assert entry["total_ml_lifetime"] == 250


def test_replace_time_range_only_replaces_window():
    """[M2c] Replace mit from/to ersetzt nur Einträge im Zeitraum; Lifetime per Delta."""
    old_inside = _drink("2026-10-15T08:00:00", 300)
    old_outside = _drink("2026-10-01T08:00:00", 400)
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[_drink("2026-10-15T09:00:00", 250)],
                total=250,
            )
        }
    )
    current = _current_entries(("t1", _entry("Max", drinks=[old_inside, old_outside], total=700)))

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        from_ts="2026-10-15T00:00:00",
        to_ts="2026-10-15T23:59:59",
    )

    entry = plan.target_entries["t1"]
    assert [item["ml"] for item in entry["drinks"]] == [400, 250]
    assert entry["total_ml_lifetime"] == 650


def test_replace_never_negative_lifetime():
    """[M2c] Lifetime wird bei Teil-Replace nie negativ."""
    backup = _doc({"src": _entry("Max", drinks=[])})
    current = _current_entries(
        (
            "t1",
            _entry("Max", drinks=[_drink("2026-10-15T08:00:00", 300)], total=100),
        )
    )

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        from_ts="2026-10-15T00:00:00",
        to_ts="2026-10-15T23:59:59",
    )

    assert plan.target_entries["t1"]["total_ml_lifetime"] == 0


# ============================================================================
# Archiv
# ============================================================================


def test_merge_imports_archive_and_adds_lifetime():
    """[M2c] Merge übernimmt Archiv-Einträge und zählt aktive ml zum Lifetime."""
    backup = _doc(
        {"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])},
        archive={"src": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []}},
    )
    current = _current_entries(("t1", _entry("Max", total=0)))

    plan = restore.plan_restore(backup, current, current_archive_entries={})

    assert plan.target_archive_entries["t1"]["drinks"][0]["ml"] == 500
    assert plan.target_entries["t1"]["total_ml_lifetime"] == 750


def test_replace_clears_archive_in_scope():
    """[M2c] Replace leert auch den Archiv-Scope und setzt Backup-Archiv neu."""
    backup = _doc(
        {"src": _entry("Max")},
        archive={"src": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []}},
    )
    current = _current_entries(("t1", _entry("Max")))
    archive_current = {
        "t1": {
            "drinks": [_drink("2024-01-01T08:00:00", 300)],
            "readings": [],
        }
    }

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        current_archive_entries=archive_current,
    )

    assert plan.target_archive_entries["t1"]["drinks"][0]["ml"] == 500
    assert plan.target_entries["t1"]["total_ml_lifetime"] == 0


# ============================================================================
# Apply
# ============================================================================


def _apply_setup(tmp_path, monkeypatch, current_entries, archive_entries=None):
    _now(monkeypatch)
    store = _fresh_store(current_entries)
    archive = _fresh_store(archive_entries) if archive_entries is not None else None
    hass = _hass(tmp_path, store, archive)
    return hass, store, archive


def test_apply_dry_run_writes_nothing(tmp_path, monkeypatch):
    """[M2c] Dry-Run liefert den Plan, schreibt aber nichts."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(
        tmp_path,
        _doc({"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])}),
    )
    store._store.async_save.reset_mock()

    result = _run(
        restore.async_restore_from_file(hass, store, None, {"filename": filename, "dry_run": True})
    )

    assert result["dry_run"] is True
    assert result["applied"] is False
    assert result["backup_path"] is None
    assert result["plan"]["totals"]["added"] == 1
    store._store.async_save.assert_not_awaited()
    assert store.entry("t1")["drinks"] == []
    assert not list(tmp_path.glob("health_o_mat_export/*.json"))


def test_apply_writes_pre_restore_backup_and_audit_event(tmp_path, monkeypatch):
    """[M2c] Echter Restore schreibt Pre-Backup und ein restore_backup-Audit-Event."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(
        tmp_path,
        _doc({"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])}),
    )
    store._store.async_save.reset_mock()

    result = _run(
        restore.async_restore_from_file(hass, store, None, {"filename": filename}, actor="user-1")
    )

    assert result["applied"] is True
    store._store.async_save.assert_awaited_once()
    assert result["backup_path"] and os.path.isfile(result["backup_path"])
    pre = json.loads(Path(result["backup_path"]).read_text(encoding="utf-8"))
    assert pre["format"] == backup_module.BACKUP_FORMAT
    entry = store.entry("t1")
    assert entry["drinks"][0]["ml"] == 250
    assert entry["audit_log"][-1]["action"] == "restore_backup"
    assert entry["audit_log"][-1]["actor"] == "user-1"
    assert entry["audit_log"][-1]["details"]["mode"] == "merge"


def test_apply_does_not_copy_audit_by_default(tmp_path, monkeypatch):
    """[M2c] Fremdes Audit-Log wird standardmäßig nicht übernommen."""
    foreign = {
        "id": "audit-from-backup",
        "ts": "2020-01-01T00:00:00",
        "action": "drink_added",
        "kind": "drinks",
        "target_id": None,
        "actor": None,
        "details": {},
    }
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(
        tmp_path,
        _doc(
            {
                "src": _entry(
                    "Max",
                    drinks=[_drink("2026-10-14T08:00:00", 250)],
                    audit=[foreign],
                )
            }
        ),
    )

    _run(restore.async_restore_from_file(hass, store, None, {"filename": filename}))

    ids = [event["id"] for event in store.entry("t1")["audit_log"]]
    assert "audit-from-backup" not in ids


def test_apply_can_import_audit_when_explicitly_requested(tmp_path, monkeypatch):
    """[M2c] restore_audit=True importiert Audit-Ereignisse dedupliziert über id."""
    foreign = {
        "id": "audit-from-backup",
        "ts": "2020-01-01T00:00:00",
        "action": "drink_added",
        "kind": "drinks",
        "target_id": None,
        "actor": None,
        "details": {},
    }
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(
        tmp_path,
        _doc(
            {
                "src": _entry(
                    "Max",
                    drinks=[_drink("2026-10-14T08:00:00", 250)],
                    audit=[foreign, dict(foreign)],
                )
            }
        ),
    )

    _run(
        restore.async_restore_from_file(
            hass, store, None, {"filename": filename, "restore_audit": True}
        )
    )

    events = store.entry("t1")["audit_log"]
    assert [event["id"] for event in events].count("audit-from-backup") == 1
    assert events[-1]["action"] == "restore_backup"


def test_apply_replace_requires_confirm(tmp_path, monkeypatch):
    """[M2c] Replace ohne/mit falscher Bestätigung wird abgelehnt (Service-Pfad)."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(tmp_path, _doc({"src": _entry("Max")}))
    store._store.async_save.reset_mock()

    for confirm in (None, "RESTORE", "replace"):
        data = {"filename": filename, "mode": "replace"}
        if confirm is not None:
            data["confirm"] = confirm
        with pytest.raises(restore.RestoreError):
            _run(restore.async_restore_from_file(hass, store, None, data))
    store._store.async_save.assert_not_awaited()


def test_apply_rolls_back_in_memory_on_save_failure(tmp_path, monkeypatch):
    """[M2c] Save-Fehler → In-Memory-Bestand unverändert."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    before = copy.deepcopy(store.entry("t1"))
    store._store.async_save = AsyncMock(side_effect=RuntimeError("disk full"))
    filename = _write_import_file(
        tmp_path,
        _doc({"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])}),
    )

    with pytest.raises(restore.RestoreError):
        _run(restore.async_restore_from_file(hass, store, None, {"filename": filename}))

    assert store.entry("t1") == before


def test_apply_v1_backup_end_to_end(tmp_path, monkeypatch):
    """[M2c] v1-Backup wird normalisiert und erfolgreich eingespielt."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(
        tmp_path,
        {
            "format": backup_module.BACKUP_FORMAT,
            "version": 1,
            "created": "2026-01-01T00:00:00",
            "entries": {
                "src": {
                    "person": "Max",
                    "drinks": [{"ts": "2026-01-01T08:00:00", "ml": 250, "type": "Kaffee"}],
                    "total_ml_lifetime": 250,
                }
            },
        },
    )

    result = _run(restore.async_restore_from_file(hass, store, None, {"filename": filename}))

    assert result["applied"] is True
    entry = store.entry("t1")
    assert entry["drinks"][0]["ml"] == 250
    assert entry["drinks"][0]["id"]
    assert entry["total_ml_lifetime"] == 250


def test_safe_import_path_rejects_traversal(tmp_path, monkeypatch):
    """[M2c] Restore liest nur aus dem Import-Ordner (kein Traversal)."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})

    with pytest.raises(restore.RestoreError):
        _run(restore.async_restore_from_file(hass, store, None, {"filename": "../evil.json"}))


def test_restore_runs_path_validation_in_executor(tmp_path, monkeypatch):
    """[M3] Die Restore-Pfadprüfung läuft im Executor, nicht auf dem Loop."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(tmp_path, _doc({"src": _entry("Max")}))

    _run(
        restore.async_restore_from_file(hass, store, None, {"filename": filename, "dry_run": True})
    )

    calls = [await_call.args for await_call in hass.async_add_executor_job.await_args_list]
    assert (restore.safe_restore_path, str(tmp_path), filename) in calls


def test_apply_archive_replace_is_persisted(tmp_path, monkeypatch):
    """[M2c] Archiv-Store wird beim Replace mitgeschrieben."""
    hass, store, archive = _apply_setup(
        tmp_path,
        monkeypatch,
        {"t1": _entry("Max")},
        {"t1": {"drinks": [_drink("2024-01-01T08:00:00", 300)], "readings": []}},
    )
    filename = _write_import_file(
        tmp_path,
        _doc(
            {"src": _entry("Max")},
            archive={"src": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []}},
        ),
    )

    _run(
        restore.async_restore_from_file(
            hass,
            store,
            archive,
            {"filename": filename, "mode": "replace", "confirm": "REPLACE"},
        )
    )

    assert archive.entry("t1")["drinks"][0]["ml"] == 500


def test_merge_does_not_duplicate_across_main_and_archive():
    """[M2c] Ein im Haupt-Store vorhandener Eintrag wird nicht ins Archiv dupliziert."""
    record = _drink("2026-10-14T08:00:00", 250, "Wasser")
    backup = _doc(
        {"src": _entry("Max", drinks=[record])},
        archive={"src": {"drinks": [record], "readings": []}},
    )
    current = _current_entries(("t1", _entry("Max", drinks=[record])))

    plan = restore.plan_restore(backup, current, current_archive_entries={})

    assert plan.counts["t1"]["drinks"]["added"] == 0
    assert plan.counts["t1"]["drinks"]["skipped"] == 2
    assert plan.target_archive_entries["t1"]["drinks"] == []


def test_replace_with_explicit_all_datasets_is_full_scope():
    """[M2c] Explizit alle Datensätze zählen als Gesamt-Personen-Scope."""
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[_drink("2026-10-14T08:00:00", 250)],
                total=250,
            )
        }
    )
    current = _current_entries(
        ("t1", _entry("Max", drinks=[_drink("2026-10-13T08:00:00", 900)], total=900))
    )

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        datasets=["drinks", "blood_pressure", "wellbeing", "lab_values"],
    )

    assert plan.target_entries["t1"]["total_ml_lifetime"] == 250


def test_replace_reuses_backup_ids_after_clearing_scope():
    """[M2c] Replace übernimmt Backup-IDs, wenn der alte Eintrag im Scope entfernt wird."""
    record_id = "22222222-2222-2222-2222-222222222222"
    backup = _doc({"src": _entry("Max", drinks=[_drink("2026-10-15T08:00:00", 250, id=record_id)])})
    current = _current_entries(
        (
            "t1",
            _entry(
                "Max",
                drinks=[_drink("2026-10-15T07:00:00", 250, id=record_id)],
                total=250,
            ),
        )
    )

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        from_ts="2026-10-15T00:00:00",
        to_ts="2026-10-15T23:59:59",
    )

    assert plan.counts["t1"]["drinks"]["conflicts"] == 0
    assert plan.target_entries["t1"]["drinks"][0]["id"] == record_id


def test_parse_v2_without_schema_treats_entries_as_legacy():
    """[M2c] Fehlende Schema-Markierung wird als Altbestand migriert."""
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": 2,
        "created": "2026-01-01T00:00:00",
        "entries": {
            "src": {
                "person": "Max",
                "wellbeing": {"status": "good", "ts": "2026-01-01T09:00:00"},
                "wellbeing_history": [],
            }
        },
    }

    parsed = restore.parse_backup_document(document)

    assert parsed["schema"] == const_module.STORE_SCHEMA_VERSION
    assert parsed["entries"]["src"]["wellbeing_entries"][0]["key"] == "good"


# ============================================================================
# Review-Fixes B-1/S-1/S-2/S-6/N-7
# ============================================================================


def test_replace_many_to_one_aggregates_drinks():
    """[B-1] many-to-one Replace verliert keine Quelle und leert den Scope einmal."""
    backup = _doc(
        {
            "src-a": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)], total=250),
            "src-b": _entry("Max", drinks=[_drink("2026-10-14T09:00:00", 500)], total=500),
        }
    )
    current = _current_entries(
        ("t1", _entry("Max", drinks=[_drink("2026-10-13T08:00:00", 900)], total=900))
    )

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        person_map={"src-a": "t1", "src-b": "t1"},
    )

    assert plan.errors == []
    assert [item["ml"] for item in plan.target_entries["t1"]["drinks"]] == [250, 500]
    assert plan.counts["t1"]["drinks"]["added"] == 2
    # Full-Scope + mehrere Quellen → Delta statt Setzen (kein Doppelzählen).
    assert plan.target_entries["t1"]["total_ml_lifetime"] == 750
    assert any("mehrere Quellen" in warning for warning in plan.warnings)


def test_replace_many_to_one_aggregates_readings_and_wellbeing():
    """[B-1] Aggregation gilt auch für Messungen und Wohlbefinden."""
    backup = _doc(
        {
            "src-a": _entry(
                "Max",
                readings=[_reading("2026-10-14T08:00:00", 120, 80)],
                wellbeing=[_wellbeing("2026-10-14T08:30:00", "good")],
            ),
            "src-b": _entry(
                "Max",
                readings=[_reading("2026-10-14T09:00:00", 130, 85)],
                wellbeing=[_wellbeing("2026-10-14T09:30:00", "bad")],
            ),
        }
    )
    current = _current_entries(
        (
            "t1",
            _entry(
                "Max",
                readings=[_reading("2026-10-13T08:00:00", 110, 70)],
                wellbeing=[_wellbeing("2026-10-13T08:30:00", "okay")],
            ),
        )
    )

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        person_map={"src-a": "t1", "src-b": "t1"},
    )

    assert [(r["sys"], r["dia"]) for r in plan.target_entries["t1"]["readings"]] == [
        (120, 80),
        (130, 85),
    ]
    assert [w["key"] for w in plan.target_entries["t1"]["wellbeing_entries"]] == [
        "good",
        "bad",
    ]
    assert plan.counts["t1"]["blood_pressure"]["added"] == 2
    assert plan.counts["t1"]["wellbeing"]["added"] == 2


def test_replace_many_to_one_aggregates_archive():
    """[B-1] Auch Archiv-Records beider Quellen bleiben erhalten."""
    backup = _doc(
        {"src-a": _entry("Max"), "src-b": _entry("Max")},
        archive={
            "src-a": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []},
            "src-b": {"drinks": [_drink("2025-02-01T08:00:00", 300)], "readings": []},
        },
    )
    current = _current_entries(("t1", _entry("Max")))
    archive_current = {"t1": {"drinks": [_drink("2024-01-01T08:00:00", 100)], "readings": []}}

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        person_map={"src-a": "t1", "src-b": "t1"},
        current_archive_entries=archive_current,
    )

    assert sorted(item["ml"] for item in plan.target_archive_entries["t1"]["drinks"]) == [300, 500]
    assert plan.archive_changed is True


def test_replace_many_to_one_removes_in_window_archive_once():
    """[B-1] many-to-one Replace leert den Archiv-Scope genau einmal (kein Doppel-Remove)."""
    backup = _doc(
        {"src-a": _entry("Max"), "src-b": _entry("Max")},
        archive={
            "src-a": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []},
            "src-b": {"drinks": [_drink("2025-02-01T08:00:00", 300)], "readings": []},
        },
    )
    current = _current_entries(("t1", _entry("Max", total=500)))
    archive_current = {
        "t1": {
            "drinks": [
                _drink("2025-01-15T08:00:00", 400),
                _drink("2024-06-01T08:00:00", 100),
            ],
            "readings": [],
        }
    }

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        person_map={"src-a": "t1", "src-b": "t1"},
        from_ts="2025-01-01",
        to_ts="2025-12-31T23:59:59",
        current_archive_entries=archive_current,
    )

    archive_actions = [
        action for action in plan.actions if action.get("archive") and action["dataset"] == "drinks"
    ]
    assert len(archive_actions) == 1
    assert archive_actions[0]["removed"] == 1
    assert archive_actions[0]["added"] == 2
    assert archive_actions[0]["sources"] == ["src-a", "src-b"]
    # Der im Zeitraum liegende Alt-Record ist weg, der außerhalb bleibt erhalten,
    # beide Quellen sind aggregiert (kein Datenverlust).
    assert sorted(item["ml"] for item in plan.target_archive_entries["t1"]["drinks"]) == [
        100,
        300,
        500,
    ]
    # Lebenszähler: 500 (Bestand) − 400 (entfernter Archiv-Record) + 800 (Quellen).
    assert plan.target_entries["t1"]["total_ml_lifetime"] == 900


def test_replace_many_to_one_archive_dry_run_matches_apply(tmp_path, monkeypatch):
    """[B-1] Archiv-Scope: Dry-Run und Apply liefern dasselbe Ergebnis."""
    archive_current = {
        "t1": {
            "drinks": [
                _drink("2025-01-15T08:00:00", 400),
                _drink("2024-06-01T08:00:00", 100),
            ],
            "readings": [],
        }
    }
    hass, store, archive = _apply_setup(
        tmp_path,
        monkeypatch,
        {"t1": _entry("Max", total=500)},
        archive_current,
    )
    filename = _write_import_file(
        tmp_path,
        _doc(
            {"src-a": _entry("Max"), "src-b": _entry("Max")},
            archive={
                "src-a": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []},
                "src-b": {"drinks": [_drink("2025-02-01T08:00:00", 300)], "readings": []},
            },
        ),
    )
    data = {
        "filename": filename,
        "mode": "replace",
        "person_map": {"src-a": "t1", "src-b": "t1"},
        "from": "2025-01-01",
        "to": "2025-12-31T23:59:59",
    }

    dry = _run(restore.async_restore_from_file(hass, store, archive, {**data, "dry_run": True}))
    applied = _run(
        restore.async_restore_from_file(hass, store, archive, {**data, "confirm": "REPLACE"})
    )

    assert dry["plan"]["totals"] == applied["totals"]
    assert sorted(item["ml"] for item in archive.entry("t1")["drinks"]) == [100, 300, 500]
    assert store.entry("t1")["total_ml_lifetime"] == 900


def test_replace_many_to_one_dry_run_matches_apply(tmp_path, monkeypatch):
    """[B-1] Dry-Run-Counts und Apply-Ergebnis sind identisch (kein Datenverlust)."""
    hass, store, _archive = _apply_setup(
        tmp_path,
        monkeypatch,
        {
            "t1": _entry(
                "Max",
                drinks=[_drink("2026-10-13T08:00:00", 900)],
                total=900,
            )
        },
    )
    filename = _write_import_file(
        tmp_path,
        _doc(
            {
                "src-a": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)], total=250),
                "src-b": _entry("Max", drinks=[_drink("2026-10-14T09:00:00", 500)], total=500),
            }
        ),
    )
    data = {
        "filename": filename,
        "mode": "replace",
        "person_map": {"src-a": "t1", "src-b": "t1"},
    }

    dry = _run(restore.async_restore_from_file(hass, store, None, {**data, "dry_run": True}))
    applied = _run(
        restore.async_restore_from_file(hass, store, None, {**data, "confirm": "REPLACE"})
    )

    assert dry["plan"]["totals"] == applied["totals"]
    assert dry["plan"]["totals"]["added"] == 2
    assert [item["ml"] for item in store.entry("t1")["drinks"]] == [250, 500]


def test_replace_dry_run_allowed_without_confirm(tmp_path, monkeypatch):
    """[N-7] Nur der Apply-Lauf verlangt REPLACE — der Dry-Run nie."""
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    filename = _write_import_file(
        tmp_path,
        _doc({"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])}),
    )

    result = _run(
        restore.async_restore_from_file(
            hass, store, None, {"filename": filename, "mode": "replace", "dry_run": True}
        )
    )

    assert result["dry_run"] is True
    assert result["plan"]["mode"] == "replace"
    assert store.entry("t1")["drinks"] == []
    with pytest.raises(restore.RestoreError):
        _run(
            restore.async_restore_from_file(
                hass, store, None, {"filename": filename, "mode": "replace"}
            )
        )


@pytest.mark.parametrize(
    ("zone", "outside", "inside"),
    [
        # Europe/Berlin (+02:00 im Oktober): 00:00 lokal = 22:00 UTC am Vortag.
        ("Europe/Berlin", "2026-10-14T21:30:00+00:00", "2026-10-14T22:30:00+00:00"),
        # America/New_York (-04:00): 00:00 lokal = 04:00 UTC.
        ("America/New_York", "2026-10-15T03:00:00+00:00", "2026-10-15T05:00:00+00:00"),
    ],
)
def test_naive_time_bounds_use_local_timezone(monkeypatch, zone, outside, inside):
    """[S-1] Naive from/to-Werte gelten als lokale HA-Zeitzone (nicht UTC)."""
    from zoneinfo import ZoneInfo

    monkeypatch.setattr(
        restore,
        "dt_util",
        types.SimpleNamespace(DEFAULT_TIME_ZONE=ZoneInfo(zone)),
    )
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[
                    _drink(outside, 100),
                    _drink(inside, 200),
                ],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        from_ts="2026-10-15T00:00:00",
        to_ts="2026-10-15T23:59:59",
    )

    assert [item["ml"] for item in plan.target_entries["t1"]["drinks"]] == [200]


def test_replace_time_boundary_keeps_records_outside_local_window(monkeypatch):
    """[S-1] Replace löscht nichts außerhalb des (lokal interpretierten) Fensters."""
    from zoneinfo import ZoneInfo

    monkeypatch.setattr(
        restore,
        "dt_util",
        types.SimpleNamespace(DEFAULT_TIME_ZONE=ZoneInfo("Europe/Berlin")),
    )
    kept = _drink("2026-10-14T21:30:00+00:00", 400)  # 23:30 lokal am 14.
    inside = _drink("2026-10-14T22:30:00+00:00", 300)  # 00:30 lokal am 15.
    backup = _doc({"src": _entry("Max", drinks=[_drink("2026-10-15T12:00:00+00:00", 250)])})
    current = _current_entries(("t1", _entry("Max", drinks=[kept, inside], total=700)))

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        from_ts="2026-10-15T00:00:00",
        to_ts="2026-10-15T23:59:59",
    )

    assert [item["ml"] for item in plan.target_entries["t1"]["drinks"]] == [400, 250]


def test_dedup_treats_same_instant_as_duplicate():
    """[S-2] Offset vs. Z desselben Instants ergibt denselben Dedup-Schlüssel."""
    existing = _drink("2026-10-14T08:00:00Z", 250, "Wasser")
    backup = _doc(
        {
            "src": _entry(
                "Max",
                drinks=[_drink("2026-10-14T10:00:00+02:00", 250, "Wasser")],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max", drinks=[existing])))

    plan = restore.plan_restore(backup, current)

    assert plan.counts["t1"]["drinks"]["skipped"] == 1
    assert plan.counts["t1"]["drinks"]["added"] == 0


def test_replace_dedupes_same_instant_across_sources():
    """[S-2] Auch im aggregierten Replace wird derselbe Instant nur einmal übernommen."""
    backup = _doc(
        {
            "src-a": _entry("Max", drinks=[_drink("2026-10-14T08:00:00Z", 250, "Wasser")]),
            "src-b": _entry("Max", drinks=[_drink("2026-10-14T10:00:00+02:00", 250, "Wasser")]),
        }
    )
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(
        backup,
        current,
        mode="replace",
        person_map={"src-a": "t1", "src-b": "t1"},
    )

    assert plan.counts["t1"]["drinks"]["added"] == 1
    assert plan.counts["t1"]["drinks"]["skipped"] == 1
    assert len(plan.target_entries["t1"]["drinks"]) == 1


def test_replace_skips_invalid_records_like_merge():
    """[S-6] Replace validiert Backup-Records (kein `ml: "abc"` im Store)."""
    invalid = _drink("2026-10-14T08:00:00", 250)
    invalid["ml"] = "abc"
    backup = _doc({"src": _entry("Max", drinks=[invalid])})
    current = _current_entries(
        ("t1", _entry("Max", drinks=[_drink("2026-10-13T08:00:00", 100)], total=100))
    )

    plan = restore.plan_restore(backup, current, mode="replace")

    assert plan.target_entries["t1"]["drinks"] == []
    assert plan.counts["t1"]["drinks"]["errors"] == 1
    assert plan.counts["t1"]["drinks"]["added"] == 0


def test_restore_command_loads_archive_store_on_demand(tmp_path, monkeypatch):
    """[B-2] Restore lädt den Archiv-Store bei Bedarf (kein stilles Ignorieren)."""
    store = _fresh_store({"t1": _entry("Max")})
    archive = _fresh_store({})
    created: list[str | None] = []

    def _make_archive(hass_, storage_key=None):
        created.append(storage_key)
        return archive

    monkeypatch.setattr(store_module, "HealthOMatStore", _make_archive)
    hass = _hass(tmp_path, store)
    filename = _write_import_file(
        tmp_path,
        _doc(
            {"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])},
            archive={"src": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []}},
        ),
    )

    result = _run(
        restore.async_restore_command(hass, {"filename": filename, "dry_run": True}, actor=None)
    )

    assert created == ["health_o_mat_archive"]
    assert result["plan"]["totals"]["added"] == 2
    assert hass.data[_DOMAIN]["shared"]["archive_store"] is archive


def test_restore_command_on_demand_archive_is_written(tmp_path, monkeypatch):
    """[B-2] On-demand geladener Archiv-Store wird beim Restore mitgeschrieben."""
    store = _fresh_store({"t1": _entry("Max")})
    archive = _fresh_store({})

    monkeypatch.setattr(
        store_module,
        "HealthOMatStore",
        lambda hass_, storage_key=None: archive,
    )
    hass = _hass(tmp_path, store)
    filename = _write_import_file(
        tmp_path,
        _doc(
            {"src": _entry("Max", drinks=[_drink("2026-10-14T08:00:00", 250)])},
            archive={"src": {"drinks": [_drink("2025-01-01T08:00:00", 500)], "readings": []}},
        ),
    )

    _run(restore.async_restore_command(hass, {"filename": filename}, actor=None))

    assert store.entry("t1")["drinks"][0]["ml"] == 250
    assert archive.entry("t1")["drinks"][0]["ml"] == 500
    assert store.entry("t1")["total_ml_lifetime"] == 750


# ============================================================================
# Laborwerte (REQ-HOM-122)
# ============================================================================


def test_req_hom_122_dedup_key_lab_values_uses_ts_marker_value():
    from custom_components.health_o_mat.restore import _dedup_key

    record = {"ts": "2026-10-31T09:00:00", "marker_key": "alt", "value": 32.0}
    assert _dedup_key("lab_values", record) == ("2026-10-31T09:00:00", "alt", 32.0)


def test_req_hom_122_lab_values_in_datasets_and_dataset_list():
    from custom_components.health_o_mat import restore

    assert "lab_values" in restore.DATASETS
    assert restore.DATASET_LIST["lab_values"] == "lab_readings"


def test_req_hom_122_restore_backup_selector_offers_lab_values():
    """[REQ-HOM-122] Der `restore_backup`-Selector listet Laborwerte wie die Engine."""
    services_yaml = yaml.safe_load(
        (Path(_COMPONENT_DIR) / "services.yaml").read_text(encoding="utf-8")
    )
    field = services_yaml["restore_backup"]["fields"]["datasets"]
    options = [option["value"] for option in field["selector"]["select"]["options"]]

    assert options == list(restore.DATASETS), (
        "services.yaml-Selector weicht von restore.DATASETS ab"
    )
    assert "lab_values" in options


def test_req_hom_122_void_and_restore_selectors_offer_lab_values():
    """[REQ-HOM-122] `void_entry`/`restore_entry` bieten das Lab-Ziel im Selector an."""
    services_yaml = yaml.safe_load(
        (Path(_COMPONENT_DIR) / "services.yaml").read_text(encoding="utf-8")
    )

    for service in ("void_entry", "restore_entry"):
        field = services_yaml[service]["fields"]["kind"]
        options = [option["value"] for option in field["selector"]["select"]["options"]]
        assert "lab_values" in options, f"{service}: lab_values fehlt im Selector"
        for value in ("drinks", "blood_pressure", "wellbeing"):
            assert value in options, f"{service}: {value} fehlt im Selector"


def test_req_hom_122_dataset_alias_lab_readings_resolves_to_lab_values():
    from custom_components.health_o_mat.restore import _normalize_datasets

    assert _normalize_datasets(["lab_readings"]) == ("lab_values",)


def test_req_hom_122_merge_lab_custom_markers_appends_new_keys():
    from custom_components.health_o_mat.restore import merge_lab_custom_markers

    current = [{"key": "vitamin_d", "name": "Vitamin D", "category": "other", "unit": "ng/mL"}]
    incoming = [{"key": "ferritin", "name": "Ferritin", "category": "other", "unit": "µg/L"}]
    merged = merge_lab_custom_markers(current, incoming)
    assert {m["key"] for m in merged} == {"vitamin_d", "ferritin"}


def test_req_hom_122_merge_lab_custom_markers_keeps_existing_definition_on_key_clash():
    """Merge semantics (REQ-HOM-116): existing wins, no silent overwrite."""
    from custom_components.health_o_mat.restore import merge_lab_custom_markers

    current = [
        {
            "key": "vitamin_d",
            "name": "Vitamin D (eigene Def.)",
            "category": "other",
            "unit": "ng/mL",
        }
    ]
    incoming = [
        {
            "key": "vitamin_d",
            "name": "Vitamin D (Backup-Def.)",
            "category": "other",
            "unit": "nmol/L",
        }
    ]
    merged = merge_lab_custom_markers(current, incoming)
    assert len(merged) == 1
    assert merged[0]["name"] == "Vitamin D (eigene Def.)"


def test_req_hom_122_unknown_lab_marker_keys_flags_missing_marker():
    from custom_components.health_o_mat.restore import unknown_lab_marker_keys

    records = [{"marker_key": "alt"}, {"marker_key": "not_a_marker"}]
    assert unknown_lab_marker_keys(records, []) == ["not_a_marker"]


def test_req_hom_122_unknown_lab_marker_keys_accepts_merged_custom_marker():
    from custom_components.health_o_mat.restore import unknown_lab_marker_keys

    records = [{"marker_key": "vitamin_d"}]
    custom = [{"key": "vitamin_d", "name": "Vitamin D", "category": "other", "unit": "ng/mL"}]
    assert unknown_lab_marker_keys(records, custom) == []


def test_req_hom_122_plan_restore_adds_lab_values_and_merges_markers():
    """Restore bringt Messwerte UND die zugehörigen Custom-Marker mit (§8)."""
    incoming = [{"key": "ferritin", "name": "Ferritin", "category": "other", "unit": "µg/L"}]
    backup = _doc({"src": _entry("Max", lab=[_lab("2026-10-31T09:00:00", "ferritin", 120.0)])})
    backup["lab_options"] = {"src": {"lab_custom_markers": incoming}}
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(
        backup,
        current,
        datasets=["lab_values"],
        lab_options=backup["lab_options"],
        current_lab_custom_markers={"t1": []},
    )

    assert plan.counts["t1"]["lab_values"]["added"] == 1
    assert plan.target_entries["t1"]["lab_readings"][0]["marker_key"] == "ferritin"
    assert [marker["key"] for marker in plan.lab_custom_markers_by_target["t1"]] == ["ferritin"]
    assert plan.warnings == []


def test_req_hom_122_plan_restore_warns_and_skips_unknown_marker():
    backup = _doc(
        {
            "src": _entry(
                "Max",
                lab=[
                    _lab("2026-10-31T09:00:00", "alt", 32.0),
                    _lab("2026-10-31T10:00:00", "not_a_marker", 1.0),
                ],
            )
        }
    )
    current = _current_entries(("t1", _entry("Max")))

    plan = restore.plan_restore(backup, current, datasets=["lab_values"])

    assert plan.counts["t1"]["lab_values"]["added"] == 1
    assert plan.counts["t1"]["lab_values"]["errors"] == 1
    assert any("not_a_marker" in warning for warning in plan.warnings)
    assert [record["marker_key"] for record in plan.target_entries["t1"]["lab_readings"]] == ["alt"]


def test_req_hom_122_lab_values_are_never_written_to_archive():
    """Das Retention-Archiv kennt nur Getränke/Messungen, keine Laborwerte."""
    backup = _doc({"src": _entry("Max", lab=[_lab("2026-10-31T09:00:00", "alt", 32.0)])})
    current = _current_entries(("t1", _entry("Max")))
    archive = {"t1": {"drinks": [], "readings": []}}

    plan = restore.plan_restore(
        backup,
        current,
        datasets=["lab_values"],
        current_archive_entries=archive,
    )

    assert plan.counts["t1"]["lab_values"]["added"] == 1
    assert plan.target_archive_entries["t1"] == {"drinks": [], "readings": []}


def test_req_hom_122_apply_merges_custom_markers_into_options(tmp_path, monkeypatch):
    """Nach erfolgreichem Store-Save landen die gemergten Marker in entry.options."""
    current_marker = {
        "key": "vitamin_d",
        "name": "Vitamin D",
        "category": "other",
        "unit": "ng/mL",
    }
    incoming_marker = {"key": "ferritin", "name": "Ferritin", "category": "other", "unit": "µg/L"}
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    target_entry = types.SimpleNamespace(
        entry_id="t1", options={"lab_custom_markers": [current_marker]}
    )
    hass.config_entries.async_get_entry = MagicMock(return_value=target_entry)
    hass.config_entries.async_entries = MagicMock(return_value=[target_entry])
    hass.config_entries.async_update_entry = MagicMock()
    document = _doc({"src": _entry("Max", lab=[_lab("2026-10-31T09:00:00", "ferritin", 120.0)])})
    document["lab_options"] = {"src": {"lab_custom_markers": [incoming_marker]}}
    filename = _write_import_file(tmp_path, document)

    result = _run(
        restore.async_restore_from_file(
            hass,
            store,
            None,
            {"filename": filename, "datasets": ["lab_values"]},
        )
    )

    assert result["applied"] is True
    assert store.entry("t1")["lab_readings"][0]["marker_key"] == "ferritin"
    hass.config_entries.async_update_entry.assert_called_once()
    args, kwargs = hass.config_entries.async_update_entry.call_args
    assert args[0] is target_entry
    merged = kwargs["options"]["lab_custom_markers"]
    assert {marker["key"] for marker in merged} == {"vitamin_d", "ferritin"}


def test_req_hom_122_apply_does_not_touch_options_when_save_fails(tmp_path, monkeypatch):
    """Kein halb-angewandter Restore: Options erst nach erfolgreichem Store-Save."""
    incoming_marker = {"key": "ferritin", "name": "Ferritin", "category": "other", "unit": "µg/L"}
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    target_entry = types.SimpleNamespace(entry_id="t1", options={"lab_custom_markers": []})
    hass.config_entries.async_get_entry = MagicMock(return_value=target_entry)
    hass.config_entries.async_entries = MagicMock(return_value=[target_entry])
    hass.config_entries.async_update_entry = MagicMock()
    store._store.async_save = AsyncMock(side_effect=RuntimeError("disk full"))
    document = _doc({"src": _entry("Max", lab=[_lab("2026-10-31T09:00:00", "ferritin", 120.0)])})
    document["lab_options"] = {"src": {"lab_custom_markers": [incoming_marker]}}
    filename = _write_import_file(tmp_path, document)

    with pytest.raises(restore.RestoreError):
        _run(
            restore.async_restore_from_file(
                hass,
                store,
                None,
                {"filename": filename, "datasets": ["lab_values"]},
            )
        )

    hass.config_entries.async_update_entry.assert_not_called()


def test_req_hom_130_restore_inherits_key_from_current():
    """[REQ-HOM-130] A keyless backup never shifts existing keys (A-2)."""
    current = [{"key": "vitamin_d", "name": "Vitamin D", "unit": "ng/mL"}]
    incoming = [{"name": "Vitamin D", "unit": "ng/mL"}]
    merged = restore.merge_lab_custom_markers(current, incoming)
    assert [marker["key"] for marker in merged] == ["vitamin_d"]


def test_req_hom_130_restore_inherits_explicit_key_from_current():
    """[REQ-HOM-130] A keyless backup marker with a non-slug local key (A-2).

    The local key was pinned explicitly (or inherited earlier); re-deriving it
    from the name in the backup would register a second marker with a new key —
    that key is part of the `unique_id`, so the entity would shift.
    """
    current = [{"key": "vit_d3", "name": "Vitamin D", "unit": "ng/mL"}]
    incoming = [{"name": "Vitamin D", "unit": "ng/mL"}]
    merged = restore.merge_lab_custom_markers(current, incoming)
    assert [marker["key"] for marker in merged] == ["vit_d3"]


def test_req_hom_134_restore_ignores_lab_default_units(tmp_path, monkeypatch):
    """[REQ-HOM-134/F14] Restore wendet `lab_default_units` in v1 nicht an.

    Der Key wird wie `lab_ref_overrides`/`lab_hidden_categories` behandelt:
    Backup enthält ihn, `apply_restore` ignoriert ihn. Kein
    `async_update_entry` durch diesen Key, kein Listener-Feuer.
    """
    hass, store, _archive = _apply_setup(tmp_path, monkeypatch, {"t1": _entry("Max")})
    target_entry = types.SimpleNamespace(
        entry_id="t1",
        options={"lab_custom_markers": [], "lab_default_units": {"creatinine": "µmol/L"}},
    )
    listener = MagicMock()
    hass.config_entries.async_get_entry = MagicMock(return_value=target_entry)
    hass.config_entries.async_entries = MagicMock(return_value=[target_entry])
    hass.config_entries.async_update_entry = MagicMock(
        side_effect=lambda entry, **kwargs: listener(entry, **kwargs)
    )
    document = _doc({"src": _entry("Max", lab=[_lab("2026-10-31T09:00:00", "alt", 32.0)])})
    document["lab_options"] = {
        "src": {
            "lab_default_units": {"creatinine": "mg/dL"},
            "lab_custom_markers": [],
        }
    }
    filename = _write_import_file(tmp_path, document)

    result = _run(
        restore.async_restore_from_file(
            hass,
            store,
            None,
            {"filename": filename, "datasets": ["lab_values"]},
        )
    )

    assert result["applied"] is True
    # Der Laborwert kommt mit, die Anzeige-Option bleibt unangetastet.
    assert store.entry("t1")["lab_readings"][0]["marker_key"] == "alt"
    hass.config_entries.async_update_entry.assert_not_called()
    listener.assert_not_called()
    assert target_entry.options["lab_default_units"] == {"creatinine": "µmol/L"}


# --- REQ-HOM-136: Symptome im Restore ---------------------------------------


def _symptom(ts: str, key: str = "headache", intensity: int = 7, **extra) -> dict:
    record = {
        "id": f"s-{ts}-{key}",
        "ts": ts,
        "symptom_key": key,
        "intensity": intensity,
        "note": None,
        "src": "panel",
        "created_at": ts,
        "voided_at": None,
        "voided_by": None,
        "void_reason": None,
    }
    record.update(extra)
    return record


def test_req_hom_136_restore_plan_accepts_symptoms_dataset():
    """[REQ-HOM-136] `symptoms` ist ein vollwertiger Restore-Datensatz."""
    assert "symptoms" in restore.DATASETS
    assert restore.DATASET_LIST["symptoms"] == "symptom_entries"

    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"e1": "Caro"},
        "entries": {
            "e1": {"person": "Caro", "symptom_entries": [_symptom("2026-12-05T08:00:00Z")]}
        },
    }

    plan = restore.plan_restore(
        document,
        {"e1": {"person": "Caro"}},
        mode="merge",
        datasets=["symptoms"],
        person_map={"e1": "e1"},
        current_symptom_custom={},
    )

    assert plan.errors == []
    assert plan.counts["e1"]["symptoms"]["added"] == 1
    assert plan.target_entries["e1"]["symptom_entries"][0]["symptom_key"] == "headache"


def test_req_hom_136_restore_merges_custom_symptoms_from_backup():
    """[REQ-HOM-136] Eigene Symptome werden beim Restore mitgebracht (Merge)."""
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"e1": "Caro"},
        "entries": {
            "e1": {
                "person": "Caro",
                "symptom_entries": [_symptom("2026-12-05T08:00:00Z", "tinnitus")],
            }
        },
        "symptom_options": {"e1": {"symptom_custom": [{"name": "Tinnitus"}]}},
    }

    plan = restore.plan_restore(
        document,
        {"e1": {"person": "Caro"}},
        mode="merge",
        datasets=["symptoms"],
        person_map={"e1": "e1"},
        symptom_options=document["symptom_options"],
        current_symptom_custom={},
    )

    assert plan.errors == []
    assert [item["key"] for item in plan.symptom_custom_by_target["e1"]] == ["tinnitus"]


def test_req_hom_136_restore_dedupes_identical_symptoms():
    """[REQ-HOM-136] Derselbe Eintrag wird beim Merge nicht dupliziert."""
    existing = {"e1": {"person": "Caro", "symptom_entries": [_symptom("2026-12-05T08:00:00Z")]}}
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"e1": "Caro"},
        "entries": {
            "e1": {"person": "Caro", "symptom_entries": [_symptom("2026-12-05T08:00:00Z")]}
        },
    }

    plan = restore.plan_restore(
        document, existing, mode="merge", datasets=["symptoms"], current_symptom_custom={}
    )

    assert plan.counts["e1"]["symptoms"]["skipped"] == 1
    assert len(plan.target_entries["e1"]["symptom_entries"]) == 1


def test_req_hom_136_restore_replace_clears_symptom_scope():
    """[REQ-HOM-136] Replace ersetzt die Symptome im Zeitfenster."""
    existing = {
        "e1": {
            "person": "Caro",
            "symptom_entries": [_symptom("2026-12-04T08:00:00Z", "pain", 5)],
        }
    }
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"e1": "Caro"},
        "entries": {
            "e1": {"person": "Caro", "symptom_entries": [_symptom("2026-12-05T08:00:00Z")]}
        },
    }

    plan = restore.plan_restore(
        document,
        existing,
        mode="replace",
        datasets=["symptoms"],
        from_ts="2026-12-05T00:00:00Z",
        current_symptom_custom={},
    )

    kept = plan.target_entries["e1"]["symptom_entries"]
    assert [item["symptom_key"] for item in kept] == ["pain", "headache"]


def test_req_hom_136_persons_filter_ignores_foreign_ambiguous_entries():
    """A `persons` filter must not fail on persons outside the selection.

    Regression (live E2E, shared instance): a backup accumulated several
    persons with the same slug. Even with `persons: ["Caro"]` the plan failed,
    because the filter was applied AFTER resolving every source entry and the
    ambiguous foreign person produced an error.
    """

    def _entry(slug: str) -> dict:
        return {"person": slug, "symptom_entries": [_symptom("2026-12-05T08:00:00Z")]}

    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"src-a": "Caro", "src-b": "Dup", "src-c": "Dup"},
        "entries": {"src-a": _entry("Caro"), "src-b": _entry("Dup"), "src-c": _entry("Dup")},
    }
    # Target knows Caro once, "Dup" TWICE (ambiguous) -> must not matter here.
    current = {
        "t-caro": {"person": "Caro"},
        "t-dup-1": {"person": "Dup"},
        "t-dup-2": {"person": "Dup"},
    }

    plan = restore.plan_restore(
        document,
        current,
        mode="merge",
        datasets=["symptoms"],
        persons=["Caro"],
        current_symptom_custom={},
    )

    assert plan.errors == [], plan.errors
    assert plan.counts["t-caro"]["symptoms"]["added"] == 1


def test_req_hom_136_persons_filter_still_reports_unknown_selection():
    """Selecting a person that is not in the backup stays an error."""
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"src-a": "Caro"},
        "entries": {"src-a": {"person": "Caro", "symptom_entries": []}},
    }

    plan = restore.plan_restore(
        document,
        {"t-caro": {"person": "Caro"}},
        mode="merge",
        datasets=["symptoms"],
        persons=["Niemand"],
        current_symptom_custom={},
    )

    assert any("Unbekannte Person im Filter" in err for err in plan.errors), plan.errors


def test_req_hom_136_persons_filter_accepts_explicit_person_map_target():
    """Ein person_map-Ziel im Filter muss die Quelle mit auswählen."""

    def _entry(slug: str) -> dict:
        return {"person": slug, "symptom_entries": [_symptom("2026-12-05T08:00:00Z")]}

    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"src-alias": "Altname"},
        "entries": {"src-alias": _entry("Altname")},
    }
    current = {"t-caro": {"person": "Caro"}}

    plan = restore.plan_restore(
        document,
        current,
        mode="merge",
        datasets=["symptoms"],
        persons=["t-caro"],
        person_map={"src-alias": "t-caro"},
        current_symptom_custom={},
    )

    assert plan.errors == [], plan.errors
    assert plan.counts["t-caro"]["symptoms"]["added"] == 1


def test_req_hom_136_restore_unions_hidden_and_keeps_favorite_order():
    """[REQ-HOM-136] Katalog-Kuration überlebt einen Restore.

    `hidden` unioniert (mehr ausblenden ist die sichere Richtung), `favorites`
    behält die Reihenfolge des Backups.
    """
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"src-a": "Caro"},
        "entries": {"src-a": {"person": "Caro", "symptom_entries": []}},
        "symptom_options": {
            "src-a": {
                "symptom_custom": [],
                "symptom_hidden": ["nausea"],
                "symptom_favorites": ["fever", "headache"],
            }
        },
    }

    plan = restore.plan_restore(
        document,
        {"t-caro": {"person": "Caro"}},
        mode="merge",
        datasets=["symptoms"],
        current_symptom_custom={},
        symptom_options=document["symptom_options"],
    )

    assert plan.errors == [], plan.errors
    assert plan.symptom_hidden_by_target["t-caro"] == ["nausea"]
    assert plan.symptom_favorites_by_target["t-caro"] == ["fever", "headache"]


def test_req_hom_136_restore_ignores_missing_or_broken_curation():
    """[REQ-HOM-136] Alte Backups ohne Kuration bleiben ladbar."""
    document = {
        "format": backup_module.BACKUP_FORMAT,
        "version": backup_module.BACKUP_VERSION,
        "schema": 6,
        "persons": {"src-a": "Caro"},
        "entries": {"src-a": {"person": "Caro", "symptom_entries": []}},
        "symptom_options": {"src-a": {"symptom_custom": []}},
    }

    plan = restore.plan_restore(
        document,
        {"t-caro": {"person": "Caro"}},
        mode="merge",
        datasets=["symptoms"],
        current_symptom_custom={},
        symptom_options=document["symptom_options"],
    )

    assert plan.errors == [], plan.errors
    assert "t-caro" not in plan.symptom_hidden_by_target
    assert "t-caro" not in plan.symptom_favorites_by_target
