---
pipeline_stages:
  implement: 1
---

# Symptom-Tracking (REQ-HOM-136) — Implementation Plan

> Status: geplant (Spezifikation abgenommen, O1–O5 entschieden)

**Goal:** Symptome als Punkt-Ereignisse mit Zeitstempel, Intensität 0–10 und optionaler
Notiz pro Person erfassen — über Panel, Karte, Service, Freitext-Parser und Entities —
und daraus eine **Gesamtleiste** (Tagesbelastung, 7-Tage-Trend, aktive Symptome,
Häufigkeit je Symptom) sowie HA-native Korrelationsflächen (Langzeitstatistik +
CSV-Dataset `symptoms`) bereitstellen. Ein Symptom endet **explizit**
(`intensity: 0`) **oder automatisch** nach der konfigurierbaren
`symptom_active_hours` (Default 12, 1…72) — Letzteres ist eine reine Leseregel ohne
Store-Schreibzugriff.

**Architecture:** Der Store bekommt eine fünfte Event-Liste `symptom_entries[]` im
**exakt gleichen Eintrags-Shape** wie `drinks`/`readings`/`wellbeing_entries`/
`lab_readings`. Dadurch greifen Void/Restore, Audit, History-API und Retention ohne
Sonderweg. Aggregation, Katalog- und Custom-Normalisierung sowie der Freitext-Parser
sind **HA-frei** in `logic.py`/`symptom_parser.py` (testbar ohne HA-Paket). Katalog und
Custom-Symptome folgen dem Labor-Muster (`LAB_MARKERS`/`lab_custom_markers`):
stabile Slugs, Kollisions-Suffixe, `effective_symptoms()` als einzige Lookup-Quelle.
Es gibt **keine Entity pro Symptom** — Auswertung je Symptom lebt in Attributen und im
Panel.

**Tech Stack:** Python 3.13 / HA Custom Component, `voluptuous`-Schemas,
pytest mit Fake-HA (`tests/conftest.py`), Node 22 für die `www/*.js`-Assertions,
Playwright-E2E gegen den Compose-Stack (`tests_e2e/`).

**Spec:** `docs/superpowers/specs/2026-12-05-symptom-tracking-design.md` — **verbindlich**.
**REQ:** `docs/REQUIREMENTS.md` → REQ-HOM-136.
**Branch:** `feat/symptom-tracking` (Branch-Guard: nie auf `main`).
**Release:** MINOR **0.24.0** (neue Entities + neuer Bereich = additiv, keine
`unique_id`-Änderung; Breaking-Notes **nicht** erforderlich, aber Aktionshinweis
„neue Entities erscheinen").

---

## Anker-Status (geprüft gegen `main @ b110646`, 2026-12-05)

Bewusst **Symbol-/Datei-Anker statt Zeilennummern** — Zeilen driften, Symbole nicht.

| Baustein | Anker |
|---|---|
| Event-Listen + Migrationskette | `store.py`: `HealthOMatStore`, `_MIGRATIONS`, `migrate_store_data`, `_append_audit`, `active_entry` |
| Wellbeing-Event-Muster (Vorlage) | `store.py::set_wellbeing` / `void_wellbeing` / `restore_wellbeing` / `remove_last_wellbeing` |
| Labor-Katalog + Custom (Vorlage) | `logic.py::normalize_lab_custom_markers`, `effective_lab_markers`, `resolve_lab_marker`; `const.py::LAB_MARKERS` |
| Bereiche | `areas.py`: `AREAS`, `DEFAULT_AREAS`, `_normalize`, `active_areas` |
| Aggregations-Muster | `logic.py`: `day_start`, `window_sums`, `today_sums`, `drinks_trend`, `bp_trend` |
| History-/Void-Maps | `logic.py`: `HISTORY_KINDS`, `HISTORY_LIST_BY_KIND`, `VOID_METHOD_BY_KIND`, `RESTORE_METHOD_BY_KIND`, `REMOVE_LAST_METHOD_BY_KIND`, `_KIND_ALIASES`; `ws_api.py::_history_item`, `build_history` |
| Fehlerkatalog | `logic.py::ERROR_SPECS`, `build_error`; `errors.py::validation_error`, `send_ws_error` |
| Services | `__init__.py::_SERVICE_NAMES`, `async_setup_services`; `services.yaml` |
| Entity-Basis | `entity.py::HealthOMatEntity` (`unique_id`, `suggested_object_id`), `signal_refresh` |
| Test-Trick (kein HA-Paket) | `tests/conftest.py` (Fake-`sys.modules`) |
| Frontend-Registry | `health-o-mat-panel-base.js`: `AREA_KEYS`, `AREA_LABELS`, `TABS`; `wellbeingTab`/`labsTab` als Vorlage |
| Karten-Schema | `www/health-o-mat-card.js` (flaches Options-Schema, `show_*`-Flags) |
| Release-Guards | `tests/test_panel_js.py::test_every_version_query_matches_manifest_version`, `::test_js_version_constants_match_manifest_version` |
| Backup/Restore/Diagnostics | `backup.py::_entry_counts`, `build_backup_document`; `restore.py::plan_restore`/`apply_restore`; `diagnostics.py` |

**Lokale Verifikation (Umgebung ohne `pip`/`node` im Host):** Die Suite läuft über einen
Container; dieser Befehl ist die Referenz für alle Tasks:

```bash
docker run --rm -v "$PWD":/src:ro -w /tmp python:3.13-slim bash -lc '
  apt-get update -qq >/dev/null && apt-get install -y -qq nodejs >/dev/null 2>&1
  pip install -q pytest voluptuous pyyaml ruff==0.16.3
  cp -r /src /tmp/w && cd /tmp/w && python -m pytest tests -q && ruff check . && ruff format --check .'
```

---

## Global Constraints

- **`unique_id` nie ändern.** Keine Entity pro Symptom ⇒ Symptom-Keys landen **nicht**
  in `unique_id`s. Bestehende Entity-IDs bleiben unverändert.
- **Kein Namens-Literal** in Entities: `has_entity_name = True` +
  `_attr_translation_key`, Anzeigename ausschließlich aus `strings.json`/`translations`.
- **Store-Schema-Bump nur mit Migrator:** `STORE_SCHEMA_VERSION` 5 → 6 **und**
  `_MIGRATIONS[5]` im selben Commit, plus v1→v6-Kettentest und Idempotenz-Test.
- **Kein Hard-Delete:** Löschen ist `void` (Audit), Wiederherstellen `restore`.
- **On-read aggregieren**, kein Reset-Job; Tagesgrenze immer `daily_reset_hour`.
- **HA-frei bleibt HA-frei:** `logic.py`/`symptom_parser.py` importieren kein
  `homeassistant`; neue HA-Imports brauchen einen Eintrag in `tests/conftest.py`.
- **Fehler nur über den Katalog** (`logic.ERROR_SPECS`), `code == translation_key`,
  `params` typisiert, keine Gesundheitsdaten in `message`/`params`.
- **i18n Pflicht** in `strings.json` **und** `translations/de.json`/`en.json`
  (Paritätstest existiert).
- **Diagnostics nur Zähler** — keine Symptom-Keys, keine Notizen.
- **Kein Export nach `/config/www`** (öffentlich erreichbar).
- **Commits:** Conventional Commits, Englisch, Imperativ, ≤ 72 Zeichen erste Zeile.
  Plan/Prosa Deutsch, Code/Kommentare/Tests Englisch.
- **Release-Dreiklang + Cache-Buster:** `manifest.version`, alle `?v=`,
  `PANEL_VERSION`, `CARD_VERSION` **gemeinsam** bumpen — der 0.23.0-Fehler
  (Fix `4f2ca54`) darf sich nicht wiederholen; die zwei Guard-Tests sind Pflicht.

---

## Wave 1 — Fundament: Katalog, Bereich, Store v6, Aggregation

**Ziel:** Datenmodell und reine Logik stehen und sind ohne HA vollständig getestet.
Nach dieser Welle gibt es **keine** sichtbare Änderung (kein Service, keine Entity).

### Task 1.1 — Katalog + Konstanten (`const.py`)

Dateien: `custom_components/health_o_mat/const.py`

1. `SYMPTOMS: list[dict]` mit den 16 Einträgen aus der Spec §2.2
   (`key`, `name_de`, `name_en`, `icon`). Kommentar: **Position ist keine Skala.**
2. `SYMPTOM_INTENSITY_MIN = 0`, `SYMPTOM_INTENSITY_MAX = 10`,
   `SYMPTOM_DEFAULT_INTENSITY = 5`.
3. `DEFAULT_SYMPTOM_ACTIVE_HOURS = 12`, `MIN_SYMPTOM_ACTIVE_HOURS = 1`,
   `MAX_SYMPTOM_ACTIVE_HOURS = 72`.
4. `SYMPTOM_NOTE_MAX_LEN = 255`.
5. Options-Keys: `OPTION_SYMPTOM_CUSTOM = "symptom_custom"`,
   `OPTION_SYMPTOM_ACTIVE_HOURS = "symptom_active_hours"`,
   `OPTION_SYMPTOM_HIDE_DISCLAIMER = "symptom_hide_panel_disclaimer"`.
6. `STORE_SCHEMA_VERSION = 6` + Kommentarzeile in der Stufen-Doku
   („v6 = +symptom_entries je Person (REQ-HOM-136)").

**Tests:** `tests/test_logic.py::test_req_hom_136_symptom_catalog_keys_are_stable_slugs`
(Snake-Case, keine Duplikate, 16 Einträge, `name_de`/`name_en` nicht leer),
`::test_req_hom_136_symptom_intensity_bounds_match_scale`.

### Task 1.2 — Bereich `symptoms` (`areas.py`)

1. `AREA_SYMPTOMS = "symptoms"`, Aufnahme in `AREAS` und `DEFAULT_AREAS` (**`True`** —
   fehlender Schlüssel = aktiv, REQ-HOM-009).
2. Docstring der Datei um den fünften Bereich ergänzen.

**Tests:** `tests/test_areas.py::test_req_hom_136_symptoms_area_defaults_active`,
`::test_req_hom_136_areas_normalize_keeps_symptoms_when_missing`,
`::test_req_hom_136_areas_equal_ignores_missing_symptoms_key`.

### Task 1.3 — Store-Schema v6 (`store.py`)

1. `_migrate_v6(entry)` → `entry.setdefault("symptom_entries", [])`; Eintrag in
   `_MIGRATIONS[5]`.
2. Neuer-Bestand-Initialisierung in `_default_entry`/`entry()` ergänzen
   (`"symptom_entries": []`) — dieselbe Stelle wie `lab_readings`.
3. Methoden (Muster `set_wellbeing`/`void_wellbeing`/`restore_wellbeing`):
   - `add_symptom(entry_id, ts_iso, symptom_key, intensity, note=None, src="service",
     created_ts_iso=None, actor=None, audit_limit=…)`
   - `active_symptom_entries(entry_id)` (chronologisch, `voided_at` gefiltert)
   - `last_active_symptom(entry_id)`
   - `void_symptom(...)`, `restore_symptom(...)`, `remove_last_symptom(...)`
4. `active_entry()` filtert `symptom_entries` wie die übrigen Listen (zentrale Stelle,
   keine Sonderbehandlung im Frontend).
5. Audit-Kinds: `symptom_added`, `entry_voided`, `entry_restored` (bestehende Namen).
6. Kein `inputs`-Feld nötig (Picker-Wert nutzt `inputs["symptom_picker"]`).

**Tests:** `tests/test_store.py` — v5→v6 idempotent, v1→v6 Kette, Alt-Bestand ohne
`lab_readings`+ohne `symptom_entries`, `add_symptom` schreibt `id`/`created_at`/
`voided_*`, `void`/`restore`/`remove_last`, Audit-Eintrag vorhanden, Save-Fehler
rollt In-Memory zurück (Deepcopy-Snapshot-Muster).

### Task 1.4 — Reine Logik: Custom-Symptome (`logic.py`)

1. `normalize_symptom_custom(raw, previous=None)` — Slugs, Kollisionen `_2`/`_3`
   (Katalog **und** bereits vergebene Custom-Keys), `previous`-Vererbung,
   unbrauchbare Einträge überspringen, `icon` optional.
2. `effective_symptoms(custom=None) -> dict[str, dict]` mit `is_custom`.
3. `resolve_symptom(raw_key, custom=None)` — Alias (Key, `name_de`, `name_en`,
   slugifizierter Name) → Katalog → Custom; `None` = kein Treffer, **nie** automatisch
   einen Custom-Eintrag anlegen.

**Tests:** `tests/test_logic.py::test_req_hom_136_*` — Slug-Normalisierung,
Katalog-Kollision, `_2`-Suffix, `previous`-Erbung, Merge/`is_custom`,
`resolve_symptom` case-/umlaut-tolerant, unbekannt → `None`.

### Task 1.5 — Reine Logik: Aggregation (`logic.py`)

1. `symptom_day_load(entries, now, hour=0, minute=0)` → `{load, episodes,
   max_intensity, by_symptom}`; `intensity == 0` zählt weder als Episode noch als Last.
2. `symptom_trend(entries, now, days=7, min_active_days=3)` → `{percent, avg_recent,
   avg_previous}` oder `None` (Vorzeitraum 0 **oder** zu wenige aktive Tage).
3. `symptom_active(entries, now, window_hours=DEFAULT_SYMPTOM_ACTIVE_HOURS)` →
   Liste `{key, intensity, since, note, expires_at}`; Regeln aus Spec §3.3
   (explizites Ende gewinnt, sonst `now - ts <= window_hours`), sortiert nach
   Intensität absteigend.
4. `symptom_frequency(entries, now, days=30)` → `{key: {episodes, days}}`.
5. `symptom_active_hours_from_options(options)` — clamp auf 1…72, Default 12
   (Muster `logic.audit_limit_from_options`).

**Tests:** `tests/test_logic.py` — Fenstergrenzen, `daily_reset_hour`, DST, voided
ausgeschlossen, `intensity: 0`, exakte Auslauf-Grenze (ein Tick davor aktiv, danach
inaktiv), `expires_at`, `window_hours` 1/72, Trend-`None`-Fälle, Häufigkeit über
mehrere Einträge/Tag.

**Wave-DoD:** Suite grün, ruff clean, **keine** Entity-/Service-Änderung; `grep` belegt,
dass kein bestehender Test angepasst werden musste.

---

## Wave 2 — Eingabepfade: Services, Parser, Fehlercodes

### Task 2.1 — Neue Fehlercodes (`logic.ERROR_SPECS`)

Drei Codes, `code == translation_key`, `params` typisiert:

| Code | `params` | Template |
|---|---|---|
| `unknown_symptom` | `("symptom",)` | `unknown_symptom (symptom={symptom})` |
| `invalid_intensity` | `("value",)` | `invalid_intensity (value={value})` |
| `symptom_ambiguous` | `("symptom",)` | `symptom_ambiguous (symptom={symptom})` |

`invalid_intensity` in `RAW_ECHO_CODES` aufnehmen (Roh-Echo ≤ 64 Zeichen, Muster
`invalid_value`) — oder bewusst **nicht**, wenn der Wert nie gerendert werden soll;
Entscheidung im Code kommentieren.

**Tests:** `tests/test_errors.py` — Katalogkonsistenz (`params` ⊂ Template),
`tests/test_translations.py` — de/en-Texte vorhanden, Platzhalter-Sets identisch.

### Task 2.2 — Freitext-Parser (`symptom_parser.py`, neu, HA-frei)

`parse_symptom(text, symptoms=None, default_intensity=SYMPTOM_DEFAULT_INTENSITY)
-> SymptomParse` mit `ok`, `symptom_key`, `intensity`, `note`, `error`.

1. Grammatik `<symptom> [<intensität>] [notiz]`; Zahl 0–10 direkt nach dem Symptom
   **oder** am Ende; Rest wird Notiz (`strip`, max. `SYMPTOM_NOTE_MAX_LEN`).
2. Umlaut-/case-Normalisierung (`ä/ae`, `ö/oe`, `ü/ue`, `ß/ss`), Mehrfach-Whitespace.
3. Keine Zahl → `default_intensity` (5). Zahl außerhalb 0–10 → `error="invalid_intensity"`.
4. Kein/unbekanntes Symptom → `error="unknown_symptom"`; mehrdeutiger Name →
   `error="symptom_ambiguous"`.
5. Fehlerfall ⇒ **keine** Teil-Ergebnisse (`symptom_key=None`).

**Tests:** `tests/test_symptom_parser.py` (neu) — alle Varianten aus Spec §5.2 plus
Grenzfälle (`"kopfschmerz 10"`, `"kopfschmerz 11"`, `"kopfschmerz 0"`,
`"Übelkeit 4 nach dem essen"`, `"schwindel"`, leer, nur Zahl, Custom-Name, Ambiguität).

### Task 2.3 — Service `add_symptom` + `remove_last_symptom`

Dateien: `__init__.py`, `services.yaml`

1. `"add_symptom"`, `"remove_last_symptom"` in `_SERVICE_NAMES`.
2. Schema: `person` optional, `symptom` Pflicht, `intensity` Pflicht (`vol.All(int,
   vol.Range(0, 10))`), `note` optional (`vol.Length(max=255)`), `ts` optional.
3. Handler: Person auflösen (`get_runtime_data`), Symptom über `logic.resolve_symptom`
   (Custom aus `entry.options`), Intensität validieren, `ts` über
   `logic.parse_entry_timestamp` (Muster `add_drink`), dann `store.add_symptom` +
   `signal_refresh`.
4. Fehler ausschließlich `errors.validation_error(code, params)`.
5. `services.yaml`: Felder mit `name`/`description`/`example` (deutsche Texte wie die
   übrigen Services).

**Tests:** `tests/test_symptom_services.py` (neu) — Happy Path (Katalog, Custom,
Note, `ts` rückdatiert), `unknown_symptom`, `invalid_intensity` (11, -1, 3.5),
`invalid_ts` (Zukunft > 5 min, vor 1900), `person_not_found`,
`remove_last_symptom` (nichts vorhanden → `nothing_to_remove`), Audit-Eintrag,
Coordinator-Refresh.

### Task 2.4 — Freitext-Entity

Datei: `text.py` — `SymptomFreeTextEntity` (`_attr_translation_key = "symptom_freetext"`,
`native_max = 120`), Gate `AREA_SYMPTOMS`.

1. `async_set_value` → `parser.parse_symptom`; Fehler → `HomeAssistantError` mit dem
   lokalisierten Katalogtext; Erfolg → `store.add_symptom` + `signal_refresh` +
   **`async_write_ha_state()`** (Regression aus REQ-HOM-010).
2. Nach Erfolg Feld leeren (Muster Getränke-Freitext).

**Tests:** `tests/test_text.py` — bucht korrekt, Fehler schreibt nichts, State wird
nach dem Schreiben angestoßen, `area_symptoms: false` erzeugt keine Entity.

**Wave-DoD:** Erfassung funktioniert ohne UI (Service + Freitext) und ist getestet.

---

## Wave 3 — WS/API: `panel_data`, History, Void/Restore

Dateien: `ws_api.py`, `logic.py`

1. `COMMAND_ADD_SYMPTOM = "health_o_mat/add_symptom"`,
   `COMMAND_UNDO_SYMPTOM = "health_o_mat/undo_symptom"`; Registrierung in der
   Kommando-Tabelle (Muster `COMMAND_ADD_LAB_VALUE`), nicht in der Admin-Liste
   (Schreibpfad für alle Rollen wie `book_drink`).
2. `_UNDO_ALIASES`/`normalize_undo_kind` um `symptom`/`symptoms` erweitern;
   `UNDO_SYMPTOM = "symptoms"`.
3. `logic.HISTORY_KINDS` + `"symptoms"`; `HISTORY_LIST_BY_KIND["symptoms"] =
   "symptom_entries"`; `VOID_METHOD_BY_KIND` → `void_symptom`; `RESTORE_METHOD_BY_KIND`
   → `restore_symptom`; `REMOVE_LAST_METHOD_BY_KIND` → `remove_last_symptom`;
   `_KIND_ALIASES` (`symptom`, `symptoms`, `symptom_entries`).
4. `_history_item` um den `symptoms`-Zweig erweitern (`symptom_key`, `intensity`,
   `note`, `src`).
5. `_symptoms_block(entry, store, now)` → Payload aus Spec §5.3
   (`scale_max`, `active_window_hours`, `catalog` aus `effective_symptoms`,
   `today`, `trend`, `active`, `frequency`, `history` = letzte 100 aktiv, Cap
   `HISTORY_ATTRIBUTE_LIMIT`). Nur wenn `AREA_SYMPTOMS` aktiv, sonst leerer Block.
6. `build_panel_data` um `"symptoms": ...` erweitern (additiv, bestehende Keys
   unverändert).

**Tests:** `tests/test_ws_api.py` — Block vollständig/additiv, `active_window_hours`
aus Options, Fehlerpfade der beiden Kommandos, `list_history` mit
`kind="symptoms"` (Sortierung, `since`, `has_more`, voided-Filter,
`invalid_history_kind` bei Unfug), `void_entry`/`restore_entry`/`undo_last` mit
`kind="symptoms"`, `panel_data` bei deaktiviertem Bereich = leerer Block.

**Wave-DoD:** API-Vertrag steht; Panel/Karte können daraus bauen.

---

## Wave 4 — Entities

Dateien: `sensor.py`, `number.py`, `select.py`, `button.py`, `binary_sensor.py` (nur
falls nötig — aktuell **nicht** geplant)

1. **Sensoren** (Gate `AREA_SYMPTOMS`), `translation_key` je Klasse:
   `SymptomsTodayLoadSensor` (`sensor_symptoms_today_load`, `measurement`,
   Attribute `episodes`, `max_intensity`, `by_symptom`),
   `SymptomsActiveSensor` (`sensor_symptoms_active`, `measurement`, Attribute
   `active`, `active_window_hours`),
   `SymptomsTrendSensor` (`sensor_symptoms_trend`, `%`, `measurement`,
   `avg_recent`/`avg_previous`, `None` bei Mindestdatenmangel),
   `SymptomsFrequencySensor` (`sensor_symptoms_frequency`, `measurement`,
   `by_symptom`, `days_affected`, `window_days`),
   `SymptomLastSensor` (`sensor_symptom_last`, String, **ohne** `state_class`,
   Attribute `intensity`, `at`, `note`, `symptom_label`).
2. **Select** `SymptomPickerSelect` (`select_symptom_picker`): Options = effektive
   Symptom-Keys; Auswahl liegt in `store.inputs["symptom_picker"]`
   (`set_inputs`, neustart-fest), `current_option` liest von dort.
3. **Number** `SymptomIntensityNumber` (`number_symptom_intensity`, 0–10, `step=1`,
   `mode=BOX`): Wert = letzte Intensität des gewählten Symptoms; Setzen schreibt
   einen Eintrag (`> 0`) bzw. den „beendet"-Eintrag (`0`) und refresht.
4. **Buttons** `SymptomLogButton` (`button_symptom_log`) und
   `SymptomClearButton` (`button_symptom_clear`): schreiben Picker-Symptom mit
   aktueller Number-Intensität bzw. Intensität 0.
5. `translation_key` für alle; **kein** `_attr_name`.

**Tests:** `tests/test_sensor.py` — State/Attribute je Sensor, leerer Bestand
(`unknown`/0), `area_symptoms: false` → keine Entities, `unique_id` stabil,
Reaktivierung erzeugt dieselbe Entity; `tests/test_select.py` — Options-Menge inkl.
Custom, Picker persistiert; `tests/test_number.py` — Schreiben erzeugt Eintrag,
`0` beendet, Grenzen; `tests/test_button.py` — beide Buttons; Mirror-Pinning-Test
der JS-`SYMPTOMS`-Liste gegen `const.SYMPTOMS` (Key, Reihenfolge, Anzahl) in
`tests/test_panel_js.py`.

**Wave-DoD:** Alle Entities funktionieren headless; Entity-Menge bleibt konstant
(5 Sensoren + Select + Number + 2 Buttons + Text).

---

## Wave 5 — i18n

Dateien: `strings.json` (Master, en), `translations/de.json`, `translations/en.json`

1. `entity.sensor.*` (5), `entity.number.symptom_intensity`,
   `entity.select.symptom_picker` + `entity.select.symptom_picker.state.<key>` für
   **alle 16** Katalog-Keys, `entity.button.symptom_log`/`symptom_clear`,
   `entity.text.symptom_freetext`.
2. `services.add_symptom.*` + `services.remove_last_symptom.*`.
3. `exceptions.unknown_symptom` / `invalid_intensity` / `symptom_ambiguous` de/en
   mit identischen Platzhalter-Sets.
4. `ui_common_area_symptoms`, `ui_panel_tab_symptoms`, `ui_panel_symptom_*`
   (Gesamtleiste, Häufigkeit, Disclaimer, „Beendet", „aktiv bis", Leerfälle).
5. Custom-Symptome bleiben unübersetzt (dokumentiert).

**Tests:** `tests/test_translations.py` — Key-Parität strings/de/en, alle 16
State-Keys vorhanden, Platzhalter-Sets identisch, keine fehlenden `ui_panel_symptom_*`.

---

## Wave 6 — Panel-Tab

Dateien: `www/health-o-mat-panel-base.js`, `www/health-o-mat-panel-views.js`,
`www/health-o-mat-panel.js`, `www/health-o-mat-panel-admin.js`

1. `AREA_KEYS` + `"symptoms"`, `AREA_LABELS`, `TABS`-Eintrag **nach `wellbeing`,
   vor `labs`**.
2. `symptomsTab(panel, data, entryId)`:
   Kachelzeile (Tagesbelastung, Episoden, Trend mit Pfeil, aktive Anzahl),
   Schnell-Eingabe (Picker, Intensität 0–10, Notiz, `tsFieldHtml`, „Melden"/„Beendet"),
   aktive Liste mit „aktiv bis" + „Beendet"-Knopf je Zeile,
   `historySection(panel, entryId, "symptoms")` als **einzige** Verlaufsquelle,
   Häufigkeitstabelle (30 Tage), Disclaimer mit Abschalt-Option,
   Korrelations-Hinweis.
3. Dispatch in `renderDetail` (`else if (activeTab === "symptoms")`).
4. Admin-Maske: Checkbox „Symptome", `symptom_active_hours` (Number-Feld 1–72),
   Disclaimer-Schalter, Custom-Symptom-Editor (Name + Icon, add/remove).

**Tests:** `tests/test_panel_js.py` — Tab nur bei aktivem Bereich, Position,
Fallback; Gesamtleiste rendert Trend-Pfeil und Leerfälle; „Beendet" sendet
`intensity: 0`; `active_window_hours` aus dem Payload; Admin-Felder vorhanden;
bestehende Tabs unverändert.

---

## Wave 7 — Karte

Datei: `www/health-o-mat-card.js`

1. Neue optionale Schema-Keys: `show_symptoms` (Default `true`),
   `show_symptom_input` (Default `true`), `symptoms` (Default `[]` = alle).
2. Rendering: Belastung/Trend/aktive Symptome + Schnell-Eingabe; Schreibpfad über
   `health_o_mat/add_symptom` (oder die bestehenden Service-Namen, wie die Karte es
   heute für Getränke/BP tut).
3. Editor: Felder in „Anzeige" (`show_symptoms`) und „Eingabe & Aktionen"
   (`show_symptom_input`), Symptom-Filter als Multi-Checkbox.
4. Bestehende Konfigurationen ohne die neuen Keys verhalten sich unverändert.

**Tests:** `tests/test_card_js.py` — Defaults, Flag-Wirkung, Filter,
Editor-Rendering, Fehler-/Leerfälle, „Beendet"-Pfad, keine Regression der neun
bestehenden `show_*`-Keys.

---

## Wave 8 — Integration: CSV, Backup/Restore, Diagnostics, Retention

1. **CSV** (`exporter.py`, `services.yaml`): `EXPORT_DATASETS` um `"symptoms"`,
   Dataset `all` schließt es ein; Datei `symptoms_<person>_<ts>.csv`, Header
   `zeitstempel;person;symptom;intensitaet;notiz;erfasst_am;voided_at;void_reason`;
   nur aktive Zeilen (Labor bleibt die dokumentierte Ausnahme).
2. **Backup** (`backup.py`): `_entry_counts` um `symptom_entries` (additiv,
   `{total, active, voided}`); `symptom_options` (Custom-Symptome +
   `symptom_active_hours`) als eigene Sektion **neben** `lab_options`;
   `BACKUP_VERSION` bleibt **3** (additiv, alte Backups lesbar). Docstring der
   Version ergänzen.
3. **Restore** (`restore.py`): Datensatz `symptoms` in `plan_restore`/`apply_restore`
   (Merge/Replace, Dry-Run == Apply, Dedupe über `id`), `symptom_options`-Merge.
4. **Diagnostics** (`diagnostics.py`): nur Zähler
   (`{"symptom_entries": {...}, "symptom_custom": {"count": n}}`), keine Keys/Notizen;
   `OPTION_SYMPTOM_ACTIVE_HOURS` als Wert (unkritisch) oder `count`-only — im Code
   begründen.
5. **Retention** (`__init__.py`/`store.py`): `symptom_entries` in
   `apply_retention`/`append_archive` aufnehmen. **Achtung:** Signatur von
   `apply_retention(entry_id, kept_drinks, kept_readings)` erweitern und alle Aufrufer
   + Archiv-Exportpfad + Restore anpassen — das ist der invasivste Schritt; eigener
   Commit.

**Tests:** `tests/test_report.py`/`test_import_backup.py` — CSV-Datei + Zeilen,
Backup-Counts, Restore Merge/Replace/Dry-Run, Diagnostics-Redaktion (kein
Symptom-Key im Ergebnis), Retention verschiebt Symptome ins Archiv und der Export
führt beide zusammen.

---

## Wave 9 — Settings/Options

1. `ws_api.SETTINGS_KEYS`/`SETTINGS_SCHEMA`: `OPTION_SYMPTOM_CUSTOM` (list),
   `OPTION_SYMPTOM_ACTIVE_HOURS` (`_strict_int`, 1…72),
   `OPTION_SYMPTOM_HIDE_DISCLAIMER` (`_strict_bool`).
2. `parse_settings_message`: Custom-Symptome über
   `logic.normalize_symptom_custom(raw, previous)` normalisieren (Muster
   `lab_custom_markers`, `previous` aus den aktuellen Options).
3. `build_settings`: `symptom_custom` (normalisiert), `symptom_active_hours`,
   `symptom_hide_panel_disclaimer`.
4. `config_flow.py`: Options-Schritt „init" um `area_symptoms` (Default = aktiv) und
   `symptom_active_hours` (Default = aktueller Wert) erweitern;
   `AREAS_INPUT_KEYS`/`areas_from_user_input` ergänzen.
5. **Kein** Entry-Reload durch `symptom_active_hours` (nur Anzeige/Ableitung) —
   analog `lab_default_units`; `symptom_custom` erzeugt keine Entities, braucht also
   auch keinen Reload.

**Tests:** `tests/test_ws_api.py` — Schema-Grenzen (0/73 → Fehler, `"12"` → Fehler),
Normalisierung, `get_settings`-Felder; `tests/test_config_flow.py` —
Options-Flow erhält `area_symptoms` und `symptom_active_hours`, deaktivierte
Bereiche bleiben deaktiviert.

---

## Wave 10 — Beispiel-Dashboard, Docs, Release-Vorbereitung

1. `examples/dashboard-symptoms.yaml`: `history-graph` (Belastung vs. Trinken vs.
   Wohlbefinden, 14 Tage) + `statistics-graph` (Wochenmittel) + Symptom-Karte.
2. `README.md`: Entities-Tabelle, Feature-Absatz, Abschnitt „Korrelationen" mit den
   Sensor-Paaren aus Spec §7.1, Aktionshinweis „neue Entities nach Update".
3. `CHANGELOG.md` 0.24.0 (Added/Changed/Notes), `docs/RELEASE-NOTES-0.24.0.md`
   (de/en, Summary + ✨ + „kein Breaking" + Upgrade + Full-Changelog-Link).
4. **Release-Dreiklang:** `manifest.version` = `0.24.0`, alle `?v=`,
   `PANEL_VERSION`, `CARD_VERSION` **gemeinsam** — die zwei Guard-Tests laufen im
   selben Commit mit.
5. `docs/REQUIREMENTS.md`: REQ-HOM-136-Status + Changelog-Zeile mit Belegen.

---

## Wave 11 — E2E (Pre-Release, Compose-Stack) — ERLEDIGT

Datei: `tests_e2e/test_symptoms_e2e.py` (9 Tests; am 2026-12-05 gegen den
Compose-Stack `docker compose -f docker-compose.e2e.yml up` ausgeführt)

Erkenntnisse aus dem ersten echten Lauf (alle behoben):
- Das Runner-Image ist **Python 3.10** → `datetime.UTC` nicht verfügbar.
- `call_service` postet ohne `?return_response`; Services mit Response-Vertrag
  (`export_csv`, `backup`) brauchen die Query explizit.
- HA mappt `ServiceValidationError` über REST auf **HTTP 500** (nicht 400) —
  dokumentiert in `tests_e2e/e2e_helpers.py`; der Test prüfte fälschlich 400.
- `restore_backup` muss auf die Fixture-Person gescoped werden: die geteilte
  Instanz sammelt fremde Personen, ein Voll-Backup ist ohne `person_map` nicht
  mergebar.
- `SHOW_KEYS` der Karte und die Tab-Erwartungen mussten die neuen Symptom-
  Schalter/-Tabs aufnehmen.
- Der Bootstrap schreibt `area_symptoms`/`area_labs` jetzt explizit.

Zwei **echte Produktfehler**, die erst der Live-Lauf zeigte (Markup-Tests
konnten beide nicht sehen, weil sie nur gerendertes HTML prüfen):

1. `WS.addSymptom`, `WS.addSymptomText` und `WS.undoSymptom` fehlten im
   geteilten `WS`-Objekt (`health-o-mat-panel-base.js`). Das Panel sendete
   damit `type: undefined` — der Symptom-Tab rendert vollständig, schreibt
   aber nie etwas. Fix + Guard-Test
   `test_every_used_ws_command_is_exported` (prüft jedes `WS.<key>` aller
   Module gegen die Definition).
2. `restore._resolve_persons` wandte den `persons`-Filter **nach** der
   Auflösung an: eine fremde, mehrdeutige Person im Backup ließ den ganzen
   Plan scheitern, obwohl sie gar nicht ausgewählt war. Auflösungsprobleme
   werden jetzt aufgeschoben und nur für tatsächlich gefilterte Quellen
   gemeldet; der Filtervertrag (Slug, Quelle-ID, `person_map`-Schlüssel und
   -Ziel) bleibt unverändert.

Zusätzlich gehärtet: `_wait_state_available` im Measurement-Note-E2E — ein
Registry-Eintrag ist noch kein Live-State, und ein `text.set_value` in diesem
Fenster schreibt stillschweigend nichts.

1. Service-Pfad schreibt Eintrag; Sensor-Update sichtbar.
2. Freitext-Pfad bucht korrekt; Fehlerfall schreibt nichts.
3. `intensity: 0` beendet; Sensor „aktiv" fällt auf 0.
4. Automatisches Auslaufen: Eintrag mit `ts = now - (window+1h)` → nicht aktiv;
   mit `ts = now` → aktiv (Option vorher auf 1 setzen, um den Test schnell zu halten).
5. CSV-Export enthält die Zeile.
6. `area_symptoms: false` → keine Entities; Reaktivierung → dieselbe `entity_id`.
7. Backup → Restore → Symptome + Custom-Symptome unverändert.
8. Panel-Tab rendert (Smoke) und „Beendet" funktioniert.

---

## Verifikation (Definition of Done)

| Prüfung | Erwartung |
|---|---|
| `pytest -q` | grün, inkl. aller neuen Tests; bestehende Tests **unverändert** |
| `ruff check .` / `ruff format --check .` | clean |
| `tests_e2e/` | neue Datei grün, bestehende Suiten unverändert grün |
| Guard-Tests Cache-Buster | grün (0.24.0 überall identisch) |
| Migrationskette | v1→v6 + v5→v6 + Doppellauf idempotent |
| Entity-Identität | keine `unique_id`-/`entity_id`-Änderung an Bestands-Entities |
| Diagnostics | kein Symptom-Key, keine Notiz im Export |
| Release | `manifest.version` ↔ Tag ↔ Cache-Buster synchron |

## Risiken & Rollback

| Risiko | Gegenmaßnahme | Rollback |
|---|---|---|
| Retention-Umbau (Wave 8.5) berührt Archiv/Restore | eigener Commit, Dry-Run-Test „Apply == Dry-Run", Bestandsdaten-Fixture | Commit einzeln revertierbar |
| `symptom_key`-Drift | keine Entity pro Symptom; Slugs nur in Daten | Daten bleiben lesbar, Keys normalisieren |
| Custom-Slug-Kollision | Normalizer + Tests | idempotente Re-Normalisierung |
| Neue Entities bei Bestandsnutzern | additiv, `area_symptoms` abschaltbar, Aktionshinweis | Bereich deaktivieren |
| Cache-Buster vergessen | Guard-Tests + Release-Checkliste | Patch-Release (wie 0.23.1) |

## Task-Reihenfolge (empfohlen)

`1.1 → 1.2 → 1.3 → 1.4 → 1.5` (Fundament, testbar ohne UI) →
`2.1 → 2.2 → 2.3 → 2.4` (Erfassung headless) → `3` (API) →
`4 → 5` (Entities + i18n) → `6 → 7` (UI) → `8 → 9` (Integration/Settings) →
`10` (Docs/Release) → `11` (E2E).

Wellen 4–7 können nach Wave 3 parallelisiert werden (Entities/i18n zuerst, weil die
UI deren Keys und Payload-Felder braucht).
