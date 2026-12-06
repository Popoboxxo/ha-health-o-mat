# Requirements & Roadmap — ha-health-o-mat

**Stand:** 2026-11-04 · **Release-Stand `0.21.0`** (Releases `0.18.0` und `0.19.0` veröffentlicht; **Release `0.21.0` veröffentlicht am 2026-11-04** — Tag `v0.21.0`, `manifest.json` = `0.21.0`, echtes GitHub-Release, `main` @ `640c94d`; die Zwischenversionen `0.19.1` und `0.20.0` wurden bewusst übersprungen und in `0.21.0` gebündelt. **Der echte HACS-Update-Test bleibt manuell und unverifiziert** — Prozedur in `docs/PLAN-AUDIT-2026-11-03.md` §WP-E) · (Entity-ID-Migration auf sprachunabhängige, einheitliche `object_id`s — **REQ-HOM-130 umgesetzt**; Spec `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md` **APPROVED (2026-11-02)**, Audit `docs/reviews/entity-id-stability-audit.md`, Branch `feat/entity-id-migration`, **Releases `0.17.0`/`0.17.1`/`0.17.2` veröffentlicht**; **REQ-HOM-131** (Härtungen A-1…A-4) nachgetragen; zuvor 2026-11-01 Laborwerte — Batch-Erfassung & Sichtbarkeit, **REQ-HOM-123…126/128/129 umgesetzt** — Batch-Erfassung (123), Admin-Umrechnungen (124), Panel-Disclaimer (125), Beispiel-Dashboard (126), Batch-Undo (128) und Labor-Retention (129), Branch `feat/lab-batch-visibility`, **Release 0.16.2 veröffentlicht**; **REQ-HOM-127** damals noch offen (Fehlervertrag/Umbau, eigener Plan) —
inzwischen umgesetzt und mit `0.21.0` veröffentlicht; zuvor 2026-10-31 Laborwerte/Blutwerte als vierte Datendomäne, **REQ-HOM-122**, Branch `feat/lab-values`; zuvor 2026-10-26 UX-P1: **REQ-HOM-115…120 umgesetzt** — Branch `feat/ux-p1`, **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release), Plan `docs/PLAN-UX-P1.md`; zuvor 2026-10-24 Wohlbefinden-Bestätigung vor Übernahme, REQ-HOM-114, `feat/wellbeing-confirm`; 2026-10-21 Konfigurierbare Karte, REQ-HOM-113, `feat/configurable-card`; 2026-10-19 Wohlbefinden-Score & Score-Chart, REQ-HOM-112, `feat/wellbeing-score` + Recorder-Einheiten-Fix `fix/recorder-unit-migration`; 2026-10-18 UI-Ausbau, `feat/ui-pro`) · **Quelle:** Detailliertes System-Review v0.4.0 (+ Vorbefunde AUDIT-2026-09-04), UI-Ausbau `docs/IDEATION-UI-PRO.md`, UX-P1 `docs/PLAN-UX-P1.md`, Laborwerte `docs/superpowers/specs/2026-10-30-lab-values-design.md` + `docs/superpowers/plans/2026-10-31-lab-values.md`, Laborwerte-Erweiterung `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`, Entity-ID-Migration `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md` + Audit `docs/reviews/entity-id-stability-audit.md`
**Status:** Neue Reqs dokumentiert (Kapitel 1) · Funde & Risiken priorisiert (Kapitel 2/3) ·
**REQ-HOM-111** erledigt (Fix F10, Recorder-Statistik-Einheit „ml" → „mL") ·
**REQ-HOM-112** erledigt (Feature, Wohlbefinden-Score & Score-Chart) ·
**REQ-HOM-113** erledigt (Feature, Konfigurierbare Health-O-Mat-Karte) ·
**REQ-HOM-114** erledigt (Wohlbefinden-Bestätigung vor Übernahme) ·
**REQ-HOM-115…120 umgesetzt** (UX-P1, P1, Branch `feat/ux-p1`, 2026-10-26;
**Release 0.14.0 veröffentlicht (2026-10-26)** — Version-Bump/Tag/GitHub-Release):
Korrigierbarkeit/Verlauf/Void-Restore/Audit-Log (115), Backup-Restore inkl. Teil-Restore
und Dry-Run (116), UI-Internationalisierung de/en (117), Erinnerungen/Wochenbericht/
Blueprints (118), Onboarding-/Options-Wizard (119), unbegrenztes Rückdatieren (120) ·
**REQ-HOM-121** erledigt und mit **Release 0.15.0 veröffentlicht (2026-10-26)** (Wohlbefinden-Zahleneingabe als Number-Entity, Branch `feat/wellbeing-number-entity`) ·
**REQ-HOM-122 umgesetzt** (Feature, Laborwerte/Blutwerte als vierte Datendomäne, Branch `feat/lab-values`, 2026-10-31; **Release 0.16.0 veröffentlicht**, `CHANGELOG.md` §[0.16.0]) ·
Belege (REQ-HOM-122): **1395 Unit-Tests**, **19 E2E-Tests** (realer HA-Docker-Stack),
`ruff check .` + `ruff format --check .` clean (63 Dateien) ·
Belege (UX-P1/0.14.0): **1159 Unit-Tests**, **18 E2E-Tests** (realer HA-Docker-Stack),
`ruff check .` + `ruff format --check .` clean ·
**REQ-HOM-123…126/128/129 umgesetzt** (Laborwerte — Batch-Erfassung &
Sichtbarkeit, Spec
`docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`,
2026-11-01; Branch `feat/lab-batch-visibility`, **Release 0.16.2 veröffentlicht**,
`CHANGELOG.md` §[0.16.2]) ·
Belege (REQ-HOM-123…126/128/129): **1500 Unit-Tests** (`pytest -q`, 0 failed),
`ruff check .` + `ruff format --check .` clean; E2E-Suite `tests_e2e/` → **24 Tests**
(19 bestehende + fünf neue Laborwert-Szenarien aus Task 19) ·
**REQ-HOM-127 umgesetzt und mit `0.21.0` veröffentlicht** (Fehlercode-/i18n-Umbau
der bestehenden Pfade — eigenes Vorhaben mit eigenem Plan) ·
**REQ-HOM-130 umgesetzt** (Entity-ID-Migration auf sprachunabhängige,
einheitliche `object_id`s — ConfigFlow `VERSION 2 → 3`, Härtungen A-1…A-4 in
**REQ-HOM-131**, Spec
`docs/superpowers/specs/2026-11-02-entity-id-migration-design.md` (APPROVED
2026-11-02), Audit `docs/reviews/entity-id-stability-audit.md`, Branch
`feat/entity-id-migration`) — **Releases `0.17.0`, `0.17.1` und `0.17.2`
veröffentlicht** (`docs/RELEASE-NOTES-0.17.1.md`,
`docs/RELEASE-NOTES-0.17.2.md`) ·
**REQ-HOM-131 umgesetzt** (Härtungen A-1…A-4 der Migration, siehe eigener
Eintrag) ·
**REQ-HOM-132 umgesetzt** (Optionale Service-Antworten, CSV-Upload und
atomarer Import, Branch `feat/71-72-service-responses-and-import-upload`,
**mit `0.18.0` veröffentlicht** — `CHANGELOG.md` §[0.18.0]) ·
Belege (REQ-HOM-130): **1566 Unit-Tests** (`pytest -q`; CI-äquivalent 1565 passed,
1 skipped), `ruff check .` + `ruff format --check .` clean; E2E-Suite `tests_e2e/`
→ **25 Tests** (24 bestehende + `test_entity_ids_e2e.py`); **Live-Migration auf
`/home/hermes/ha-test` gelaufen** (4 Config-Entries auf Version 3,
`quick_drink_1…4`, `unique_id`s unverändert, keine Fehler); **Negativprobe live
belegt, Restore-Pfad durch Snapshots abgesichert** (3 Buttons migriert, 1
`target_occupied` übersprungen, Entry blieb Version 2 → Kollision aufgelöst →
alle 4 migriert, Version 3; zweiter Neustart idempotent; Custom-Marker
`…_lab_vitamin_d` migriert; Cleanup bit-identisch) ·
Umsetzungsplan Funde/Risiken in **`plan-funde-risiken.md`**, UX-P1 in
**`docs/PLAN-UX-P1.md`** (eigene Plan-Dokumente, Per Planner-Konvention)

**Zwei getrennte Tracks:**

1. **Neue Anforderungen (Features)** — Kapitel 1, REQ-HOM-001…014: dokumentiert,
   Umsetzung in eigener Reihe (nicht Bestandteil des Fix-Plans).
2. **Funde & Risiken** — Kapitel 2, REQ-HOM-101…130: Bugfix-/Qualitätsanforderungen
   aus dem Review; deren priorisierter Umsetzungsplan liegt in
   **`plan-funde-risiken.md`** und ist das jetzt aktuelle Arbeitsprogramm.
   Ergänzt: **REQ-HOM-112** (Wohlbefinden-Score & Score-Chart) — ein Feature-
   Requirement; am Ende von Kapitel 2 (nach REQ-HOM-111) abgelegt
   (Branch `feat/wellbeing-score`) — sowie **REQ-HOM-113** (Konfigurierbare
   Karte, Branch `feat/configurable-card`) nach REQ-HOM-112 und
   **REQ-HOM-114** (Wohlbefinden-Bestätigung vor Übernahme, Branch
   `feat/wellbeing-confirm`) nach REQ-HOM-113. Nach REQ-HOM-114 folgen
   **REQ-HOM-115…120** (UX-P1, Branch `feat/ux-p1`) — der Arbeitsplan dazu liegt
   in **`docs/PLAN-UX-P1.md`** und ist der Release-Schnitt **0.14.0**. Danach
   **REQ-HOM-121** (Wohlbefinden-Zahleneingabe als Number-Entity, Branch
   `feat/wellbeing-number-entity`, Release 0.15.0) und **REQ-HOM-122**
   (Laborwerte/Blutwerte als vierte Datendomäne, Branch `feat/lab-values`).
   Danach **REQ-HOM-123…129** (Laborwerte — Batch-Erfassung & Sichtbarkeit,
   Erweiterung zu REQ-HOM-122, Spec
   `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`;
   Branch `feat/lab-batch-visibility`, **123…126/128/129 umgesetzt**, **Release
   0.16.2 veröffentlicht**). Davon **REQ-HOM-127**
   (Fehlercode-/i18n-Umbau der bestehenden Pfade) als **eigenes Vorhaben mit
    eigenem Plan**, nicht Teil dieser Erweiterung; **128** (Batch-Undo) und
    **129** (Labor-Retention) gehören zur Erweiterung. Nach REQ-HOM-129 folgt
    **REQ-HOM-130** (Entity-ID-Migration auf sprachunabhängige, einheitliche
    `object_id`s, Branch `feat/entity-id-migration`, Spec
    `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md` +
    Audit `docs/reviews/entity-id-stability-audit.md`, Release MINOR `0.17.0`)
    — **umgesetzt** (Releases `0.17.0`–`0.17.2` veröffentlicht).

**Legende:** Priorität P1 (muss bald) / P2 (soll) / P3 (nice-to-have) ·
Aufwand S (< ½ Tag) / M (1–2 Tage) / L (> 2 Tage)

---

## 1. Neue Anforderungen (Features) — dokumentiert

### REQ-HOM-001 — WHO-Blutdruck-Klassifikationssensor
- **Priorität:** P2 · **Aufwand:** S
- **Status: Umgesetzt (Branch `feat/derived-metrics`, 2026-10-14)** — Sensor
  `blood_pressure_category` inkl. de/en-Zustandsübersetzung; Beleg:
  `sensor.py:258-296`, `logic.py` (`bp_category`), `tests/test_logic.py:252-305`,
  `tests/test_sensor.py:476-520`.
- **Beschreibung:** Sensor ordnet die letzte Messung einer WHO-Kategorie zu:
  optimal / normal / hoch-normal / Grad-1 / Grad-2 / Grad-3 / hypertensive Krise.
- **Akzeptanzkriterien:**
  - [x] Reine Klassifikationslogik in logic.py (testbar), Sensor `blood_pressure_category`
  - [x] Zustands-Übersetzung de/en (state-Objekt-Form)
  - [x] Keine Messung → `unknown`; Puls optional unabhängig
  - [x] README-Disclaimer (keine medizinische Beratung) bleibt prominent

### REQ-HOM-002 — Trend-Sensoren (Trinken & Blutdruck)
- **Priorität:** P2 · **Aufwand:** M
- **Status: Umgesetzt (Branch `feat/derived-metrics`, 2026-10-14)** — Sensoren
  `drinks_trend` und `bp_trend` (≥ 3 Messungen sonst `unknown`); Beleg:
  `sensor.py:297-367`, `logic.py:470-570`, `tests/test_logic.py:308-474`,
  `tests/test_sensor.py:522-612`.
- **Beschreibung:** `drinks_trend` (± % heute vs. Vorwoche-Ø) und `bp_trend`
  (steigend/fallend/stabil, Delta über 7-Tage-Mittelwerte).
- **Akzeptanzkriterien:**
  - [x] Logik HA-frei; Mindestdatenschutz (≥ 3 Messungen sonst `unknown`)
  - [x] Numerische Deltas als Attribute; Unit-Tests inkl. Grenzfälle

### REQ-HOM-003 — Streak-Sensor (Tagesziel)
- **Priorität:** P2 · **Aufwand:** S–M
- **Status: Umgesetzt (Branch `feat/derived-metrics`, 2026-10-14)** — Sensor
  `goal_streak` mit Attribut `best_streak`, on-read; Beleg:
  `sensor.py:369-401`, `logic.py:573-624`, `tests/test_logic.py:476-597`,
  `tests/test_sensor.py:614-682`.
- **Beschreibung:** `goal_streak` = Tage in Folge mit erreichtem Tagesziel, on-read.
- **Akzeptanzkriterien:**
  - [x] On-read, kein Reset-Job; Attribut `best_streak`
  - [x] Unit-Tests (Lücken, Randtage, Tagesgrenzen-Verschiebung)

### REQ-HOM-004 — Koffein-Tagessensor
- **Priorität:** P3 · **Aufwand:** S–M
- **Status: Umgesetzt (Branch `feat/derived-metrics`, 2026-10-14)** — Sensor
  `caffeine_today` mit Breakdown-Attribut, Schätztabelle
  `CAFFEINE_MG_PER_100ML`; Beleg: `sensor.py:403-433`, `logic.py:627-658`,
  `tests/test_logic.py:599-660`, `tests/test_sensor.py:659-682`.
- **Beschreibung:** Geschätzte Koffeinzufuhr heute in mg (mg-Tabelle je Getränketyp).
- **Akzeptanzkriterien:**
  - [x] mg-Tabelle in const.py (als „Schätzwerte" kommentiert)
  - [x] Sensor `caffeine_today` + Breakdown-Attribut; Unit-Tests

### REQ-HOM-005 — Tagesgrenze als Option
- **Priorität:** P1 · **Aufwand:** S
- **Status: Erledigt (v0.6.0)** — mit einer bewussten Design-Vereinfachung, siehe
  Akzeptanzkriterien.
- **Beschreibung:** Tagesgrenze (0:00 / 22:00 / 04:00 / benutzerdefiniert hh:mm) als
  Option; `logic.day_start(hour, minute)` ist bereits parametrisiert.
  **Behebt Fund F2 vollständig** (schränkt REQ-HOM-110 zur Übergangslösung ein).
- **Akzeptanzkriterien:**
  - [x] Options-Feld — **erledigt mit vereinfachtem Design:** ein einzelnes
    Ganzzahl-Feld `daily_reset_hour` (0–23, Options-Schritt „init", Default 0)
    statt 4 Voreinstellungen + benutzerdefiniertem hh:mm. Minuten-Granularität
    wurde als YAGNI bewertet (Aufwand/Nutzen) — `logic.day_start(hour, minute)`
    bleibt intern parametrisiert und könnte eine Minute-Option später ohne
    Breaking Change ergänzen.
  - [x] On-read-Fenster respektieren die Grenze — **„heute" und „gestern"**:
    ja, verdrahtet in `sensor.py` (`TodaySensor._today_sums`, `yesterday_ml`-
    Attribut) und `binary_sensor.py` (`GoalReachedEntity._today_ml`), beide lesen
    `entry.options["daily_reset_hour"]`. **`avg_7d`** (Blutdruck-Mittelwert,
    `logic.avg_over_window`) ist bewusst **nicht betroffen**: es ist ein
    rollierendes 7-Tage-Fenster (`now - 7 Tage` bis `now`), kein Tages-Bucket —
    die Tagesgrenze ist darauf konzeptionell nicht anwendbar.
  - [x] Unit-Tests — äquivalent abgedeckt (andere konkrete Uhrzeiten als im
    Kriterium genannt, gleiches Szenario „Buchung kurz vor der Grenze zählt zum
    Vortag"): `tests/test_logic.py::test_today_sums_with_custom_hour_shifts_window`
    (05:00-Buchung bei `hour=6`), `::test_yesterday_window_with_custom_hour_matches_today_sums_boundary`,
    plus Wiring-Regressionstests
    `tests/test_sensor.py::test_today_sensor_uses_daily_reset_hour_from_options`
    (+ `..._yesterday_ml_attribute_uses_same_daily_reset_hour`) und
    `tests/test_binary_sensor.py::test_goal_reached_uses_daily_reset_hour_from_options`.

### REQ-HOM-006 — Automation-Blueprints
- **Priorität:** P2 · **Aufwand:** S
- **Status: Umgesetzt und mit `0.21.0` veröffentlicht (2026-11-04)** — vier Blueprints
  (`evening_reminder`, `blood_pressure_warning`, `weekly_report`,
  `goal_reached`) unter `blueprints/automation/health_o_mat/`, strukturell
  getestet (`tests/test_blueprints.py`) und per **HA-eigenem** Import-/
  Validierungspfad E2E belegt (`tests_e2e/test_blueprints_e2e.py`).
- **Beschreibung:** Blueprints unter `blueprints/automation/health_o_mat/`:
  Abend-Erinnerung (Ziel < 100 %), Blutdruck-Warnung, optional Ziel-erreicht.
- **Akzeptanzkriterien:**
  - [x] Validieren gegen HA-Schema (E2E: Import auf ha-test) — **mit
    dokumentierter Abweichung:** der automatisierte Import läuft nach
    Plan-Entscheidung D8 (`docs/PLAN-OPEN-ISSUES.md:40`) auf dem Compose-Stack
    (Port 8124), **nicht** auf der geteilten Instanz `ha-test`; dort bleibt der
    Import die manuelle Abnahme. Belegt ist der echte HA-Pfad, nicht unser
    YAML-Loader: `blueprint/save` (Admin-WS) → `automation.reload` →
    `blueprint/list` liefert alle vier Blueprints mit Metadaten, Domain und
    exaktem Input-Set; `POST /api/config/automation/config/<id>`
    (`async_validate_config_item`) akzeptiert `goal_reached` und
    `evening_reminder` mit konkreten Inputs und liest sie unverändert zurück;
    Negativfälle werden abgewiesen (`invalid_format` / `Invalid blueprint`,
    fehlender Input → 400); `blueprint/substitute` + `POST /api/template`
    rendern den Personennamen.
  - [x] de/en Beschreibungstexte; Person frei wählbar
- **Belege:** `blueprints/automation/health_o_mat/{evening_reminder,
  blood_pressure_warning,weekly_report,goal_reached}.yaml`;
  `tests/test_blueprints.py` (Struktur, Input-Sets, Entity-Domain,
  Personen-Bindung, Ziel-Trigger); `tests_e2e/test_blueprints_e2e.py`
  (**19 Tests, 19 passed**, Compose-Stack 8124); `pytest -q` → **1751 passed**.
  Der E2E-Lauf deckte einen echten Defekt auf: `evening_reminder` und
  `blood_pressure_warning` referenzierten `person_name` im Jinja-Template, ohne
  es zu binden — HA ersetzt ausschließlich die `!input`-Platzhalter im YAML, das
  Template sah eine undefinierte Variable, der Personenname rendete nie. Beide
  binden jetzt `variables: {person: !input person_name}` und nutzen `person`;
  `weekly_report` braucht keine Bindung (kein Template, reicht
  `!input person_name` direkt als Service-Daten durch). Der Regressionstest in
  `tests/test_blueprints.py` schlägt auf dem Vorher-Stand fehl.
  **Nicht belegt:** es feuert keine Automation (die Seed-Konfiguration enthält
  keinen `automation:`-Include, also existiert keine auslösbare Entity) — ein
  realer Notify-Aufruf ist damit nicht nachgewiesen.

### REQ-HOM-007 — CSV-Import-Service
- **Priorität:** P3 · **Aufwand:** M
- **Status: Erledigt (Branch `feat/import-backup`)** — alle Akzeptanzkriterien
  umgesetzt; siehe zusätzlich die Notiz zu Backup/Restore am Ende dieses Eintrags.
- **Beschreibung:** `health_o_mat.import_csv` — Übernahme Getränke-/Mess-Historie
  (Export-Format, tolerant).
- **Akzeptanzkriterien:**
  - [x] Nur aus `/config/health_o_mat_import/` (Datenschutzregel, kein WWW) —
    Pfad-Whitelist in `importer.safe_import_path`: nur relative Namen unterhalb
    `<config_dir>/health_o_mat_import/`; absolute Pfade, `..`-Traversal,
    Symlink-Escapes und leere Namen werden abgewiesen. Gelesen wird ausschließlich
    aus dem privaten Import-Verzeichnis, **nie** aus `/config/www`
    (`importer.py`, `tests/test_import_backup.py`).
  - [x] Duplikat-Schutz (ts+ml); Ergebnis-Notification (übernommen/skipped/rejected) —
    Getränke werden über `(ts, ml)`, Blutdruck über `(ts, sys, dia)` dedupliziert
    (`plan_import`); der Service gibt `imported/skipped/rejected` (+ `errors`)
    zurück und erzeugt eine `persistent_notification` mit der Zusammenfassung.
    Toleranz: Semikolon-getrennt, UTF-8 mit/ohne BOM, `#`-Kommentare, fehlender/
    abweichender Header (`importer.parse_csv_text`).
  - [x] Rundreise-Tests Export → Import — `tests/test_import_backup.py`
    (`test_plan_import_roundtrip_drinks` sowie Toleranz-, Duplikat- und
    Pfad-Whitelist-Tests).
- **Notiz (über REQ-HOM-007 hinaus):** Zusätzlich existiert ein
  **`health_o_mat.backup`-Service** (JSON-Voll-Export aller Personen/Datensätze/
  Zeiträume, versioniertes Dokument `format`/`version`) nach
  `/config/health_o_mat_export/` (`backup.py`). **Restore ist implementiert** —
  siehe **REQ-HOM-116** (dort `:966-1029`): Merge/Replace, Teil-Restore, Dry-Run
  und Pre-Restore-Backup; mit `0.14.0` veröffentlicht.

### REQ-HOM-008 — Wochenbericht-Service
- **Priorität:** P3 · **Aufwand:** M
- **Status: Umgesetzt** — Service `health_o_mat.weekly_report` mit HA-freier
  Report-Logik und de/en-Textbausteinen; Beleg:
  `reminders.py:614-671` (`render_weekly_report_markdown`),
  `__init__.py:1409-1466` (Service), `services.yaml:326`,
  `tests/test_report.py`, `tests/test_wave_a.py:1134-1260`.
- **Beschreibung:** `health_o_mat.weekly_report` → Markdown-Bericht (Ziel-Ø, Streak,
  BP-Ø/Trend, Wohlbefinden-Histogramm) als Notification.
- **Akzeptanzkriterien:**
  - [x] Report-Logik HA-frei testbar; de/en Textbausteine

### REQ-HOM-009 — Pro-Person Feature-Toggles
- **Priorität:** P3 · **Aufwand:** L
- **Status: Erledigt (Branch `feat/ui-pro`)** — alle Akzeptanzkriterien mit Beleg;
  auf `ha-test` E2E-verifiziert (Reload **und** Neustart).
- **Beschreibung:** Trinken/Blutdruck/Wohlbefinden pro Person an/aus → Entities nur
  für aktive Bereiche.
- **Design:** Toggles in `entry.options["areas"] = {drink, bp, wellbeing}`
  (HA-freie Logik in `areas.py`); fehlender Schlüssel — `areas` selbst oder ein
  einzelner Unter-Schlüssel — bedeutet **aktiv** (Alt-Entry-Migrationspfad).
  Die Plattformen (`sensor.py`, `button.py`, `number.py`, `select.py`, `text.py`,
  `binary_sensor.py`) erzeugen Entities nur für aktive Bereiche; eine
  Options-Änderung löst `async_reload(entry)` aus (`__init__.py::_options_updated`).
  Zusätzlich in der Options-Maske (Schritt „init", Felder `area_drink`/`area_bp`/
  `area_wellbeing`) und in der Admin-Settings-Ansicht des Panels.
- **Akzeptanzkriterien:**
  - [x] De-/Aktivieren ändert KEINE unique_ids (Entities laden/entladen nur) —
    E2E belegt: Registry-Einträge byte-identisch, Reaktivierung = identische
    `entity_id`, Store unverändert (`tests/test_areas.py`,
    `tests/test_areas_wiring.py`).
  - [x] Migrationspfad: Alt-Entries = alle aktiv — `areas.active_areas` behandelt
    fehlende/ungültige Angaben als „alle aktiv" (`tests/test_areas.py`); E2E mit
    frischem Entry ohne `areas`-Schlüssel bestätigt.
  - [x] Regression-Schutz: Ein Bereichs-Toggle (Reload) setzt den Lebenszähler
    **nicht** zurück (`tests/test_areas_wiring.py::test_apply_options_does_not_touch_lifetime`).

### REQ-HOM-011 — Card-Ausbau (kompakt, L1)
- **Priorität:** P3 · **Aufwand:** S–M
- **Status: Erledigt (Branch `feat/ui-pro`)** — kompakte Lese-Zusätze + Editor-Komfort
  (D9).
- **Beschreibung:** Die mitgelieferte Lovelace-Karte (`health-o-mat-card`) um
  kompakte Lese-Mehrwerte ergänzen, ohne sie zum Panel-Ersatz zu machen; **kein**
  Admin/Settings in der Karte.
- **Akzeptanzkriterien:**
  - [x] Hydration-Pace-Badge, Serie (`goal_streak`), Koffein (`caffeine_today`)
    und freundliches WHO-Kategorie-Label (`logic.bp_category`-Schlüssel) angezeigt
  - [x] Editor-Komfort: Personenauswahl via `list_persons` (statt manueller
    `entry_id`-Eingabe), weiterhin Abwärtskompatibilität
  - [x] Bereiche mit Toggle aus werden in der Karte ausgeblendet (REQ-HOM-009)

### REQ-HOM-012 — Person-Ansicht + Deep-Link
- **Priorität:** P3 · **Aufwand:** M
- **Status: Erledigt** — Deep-Link-Mechanik E2E auf
  Registrierungs-/Auslieferungsebene geprüft (Branch `feat/ui-pro`); echte
  Browser-Verifikation (`tests_e2e/`, Playwright) ergänzt und grün
  (Branch `feat/e2e-playwright`, 2026-10-18).
- **Beschreibung:** Adressierbare, vollwertige Person-Seite im Panel mit stabilem
  Deep-Link.
- **Akzeptanzkriterien:**
  - [x] URL-Query `?person=<kennung>` adressiert die Person-Seite
    (`history.pushState` + `popstate`); Tabs (Trinken/BD/Wohlbefinden) bleiben,
    Bereiche mit Toggle aus werden ausgeblendet
  - [x] Kennung = **stabiler Slug** `entry.data["person"]` (nie Anzeigename);
    `list_persons`/`panel_data` liefern `person_slug` + `areas` additiv
  - [x] Browser-Smoke (Playwright) — `tests_e2e/` (6 Tests, realer Browser gegen
    echte HA-Instanz): Panel-Mount, Deep-Link öffnet direkt die Detailansicht,
    Kachel-Klick = `pushState`, Browser-Zurück = `popstate` → Übersicht,
    unbekannter Parameter → sichere Übersicht, abgeschalteter Bereich blendet
    seinen Tab aus. **Beleg (reproduzierbar):** gegen den Docker-HA-Stack aus
    `docker-compose.e2e.yml`
    (`docker compose -f docker-compose.e2e.yml up -d homeassistant`)
    `HASS_BASE_URL=http://localhost:8124 python3 -m pytest tests_e2e/ -v`
    → 6 passed; alternativ gegen die geteilte Instanz `ha-test`
    (`HASS_BASE_URL=http://localhost:8123`). Die Roh-Logs liegen nur flüchtig
    unter `test-results/` (gitignored, wird von Playwright zu Beginn jedes Laufs
    geleert) und taugen daher nicht als Beleg; dauerhafter Beleg ist das
    CI-Artefakt `e2e-test-results` aus `.github/workflows/e2e.yaml`

### REQ-HOM-013 — Admin-/Instanzverwaltung (L3)
- **Priorität:** P3 · **Aufwand:** M–L
- **Status: Erledigt (Branch `feat/ui-pro`)** — E2E: gated Löschen entfernt die
  freischaltende Person und meldet das Panel ohne Neustart ab.
- **Beschreibung:** Verwaltung an einem Ort (admin-gated): Rename/Anzeigename,
  bestehende Per-Person-Settings, Backup-Trigger, Person anlegen, Person löschen.
- **Akzeptanzkriterien:**
  - [x] Rename/Anzeigename + alle bestehenden Settings im Admin-Formular (bereits)
  - [x] **Backup-Trigger** aus dem Panel (`health_o_mat/backup` → ruft genau den
    `health_o_mat.backup`-Service auf, kein Zweitweg)
  - [x] **Person anlegen** via Flow-Verweis/-Start
    (`health_o_mat/start_person_flow` → `config_entries.async_init`), kein
    eigenes WS-CRUD
  - [x] **Person löschen** nur admin-gated + **Doppelbestätigung** (Bestätigung
    muss exakt dem Personen-Slug entsprechen) + Hinweis auf offenen Restore
    (`health_o_mat/delete_person`)
  - [x] Domain-weite Richtigstellung: das Panel wird abgemeldet, wenn die letzte
    freischaltende Person entfernt wurde (vorher erst nach HA-Neustart)

### REQ-HOM-014 — Frontend-Struktur (NFA)
- **Priorität:** P3 · **Aufwand:** S
- **Status: Erledigt (Branch `feat/ui-pro`)**
- **Beschreibung:** Wartbare Frontend-Struktur ohne Bundler-Pflicht.
- **Akzeptanzkriterien:**
  - [x] Panel in native ES-Module gegliedert (Entry + `-base`/`-views`/`-admin`),
    kein npm/esbuild
  - [x] Cache-Busting `?v=<manifest.version>` für Card und Panel-Module;
    JS-Analyse-Test (`tests/test_panel_js.py`) erzwingt die Kopplung an
    `manifest.version`; Bestands-Card-Ressource wird beim Setup auf die
    versionierte URL nachgezogen

### REQ-HOM-010 — Mess-Notiz-Eingabe
- **Priorität:** P3 · **Aufwand:** S
- **Status: Umgesetzt und mit `0.21.0` veröffentlicht (2026-11-04)** — die
  **Text-Entity `measurement_note`** existiert je Person
  (`text.py:85-110`, `translation_key = "measurement_note"`,
  `has_entity_name`, nur bei aktivem Bereich **Blutdruck**
  `text.py:24-25`). Die angefangene Notiz liegt im bereits persistierten
  `store.inputs["note"]` (`store.py:1130-1150`, Store-Schema v2 → kein
  Schema-Bump, kein Migrator) und wird zentral in
  `HealthOMatStore.add_reading` geleert (`store.py:602-605`).
  Beim Speichern gilt die Rangfolge **explizite Notiz > angefangene Notiz**:
  `resolve_reading_note` (`ws_api.py:1506-1517`) wird vom Service
  `add_blood_pressure` (`__init__.py:1216`) und vom WS-Kommando
  `health_o_mat/save_measurement` (`ws_api.py:1553`) genutzt; der
  `SaveReadingButton` übergibt die angefangene Notiz explizit
  (`button.py:151-159`). Die `note`-Parameter in Service, Store, WS, Export
  und Import bleiben unverändert (`__init__.py:1623`, `ws_api.py:1127`,
  `exporter.py:142`, `importer.py:387`).
- **Beschreibung:** Text-Entity `measurement_note`; Wert fließt beim
  `save_measurement` als `note` mit (Service-Parameter existiert schon).
- **Akzeptanzkriterien:**
  - [x] Feld nach Speichern geleert; Note in history_json + CSV sichtbar —
    Leerung `store.py:605`; `history_json` trägt den Reading-Datensatz inkl.
    `note` (`sensor.py:255`); die Blutdruck-CSV hat die Spalte `notiz`
    (`exporter.py:133,142`).
- **Belege:** `tests/test_text.py` (Entity-Aufbau, `unique_id`/`device_info`,
  Transformation, `async_set_value`), `tests/test_store.py` (Pending-Note-
  Roundtrip, zentrales Leeren in `add_reading`),
  `tests/test_import_backup.py` (CSV-Kopf/Re-Import mit Spalte `notiz` —
  der Export-Beleg der Notiz stammt aus dem E2E), `tests/test_button.py`
  (`SaveReadingButton` konsumiert und leert),
  `tests/test_ws_api.py`/`tests/test_wave_a.py` (Service-/WS-Pfad inkl.
  Fallback auf die angefangene Notiz), `tests/test_translations.py`
  (Master + de/en); `pytest -q` → **1741 passed**,
  `ruff check .` + `ruff format --check .` clean. E2E
  `tests_e2e/test_measurement_note_e2e.py` um den Service-Pfad erweitert
  (**5 → 7 Szenarien**, **7 E2E-Tests, 7 passed** (Compose-Stack 8124, inkl. Service-Pfad)): frische Person, Identität
  (`unique_id`, englisch gepinnte `entity_id`, lokalisierter Anzeigename),
  Notiz an gespeicherter Messung, Feld danach leer, Notiz in `history_json`
  + CSV, Bereichs-Toggle behält `unique_id`/`entity_id`.
  Der E2E-Lauf deckte einen Defekt auf: `async_set_value` stieß den
  Entity-State nicht, behoben über `async_write_ha_state()`
  (`text.py:106-110`) und per Unit-Regressionstest gepinnt.
- **Scope:** Nur Blutdruck — `set_wellbeing` hat keinen `note`-Parameter,
  Wohlbefinden ist bewusst **nicht** abgedeckt.

---

## 2. Funde & Risiken (priorisiert)

**Quelle:** System-Review 2026-09-06 · Sortierung nach Risiko, Fundorte im Code.

| # | Risiko | Schwere | REQ | Kurzfix-Ansatz |
|---|---|---|---|---|
| F1 | Quick-Drinks in `entry.data` → Ändern = Integration löschen = **Datenverlust** | 🔴 | 101 | Verlagerung nach Options + Migrator |
| F10 | Recorder-Metadaten der Volumen-Sensoren mit Legacy-Einheit „ml" → HA unterdrückt die **Langzeitstatistik** | 🔴 | 111 | Metadaten-Migration beim Setup (ml → mL) |
| F3 | Store ohne Migrationsroutine → Schema-Wachstum gefährdet Alt-Bestände | 🟡 | 102 | minor_version + Migratoren |
| F2 | README verspricht Tagesgrenze-Feature, das nicht existiert | 🔴 (Doku) | 110 + 005 | Sofort: README-Korrektur; vollständig: Feature 005 |
| F7 | BP-Eingaben nur im RAM → Neustart wirft halbfüllte Messung weg | 🟢 | 104 | Inputs in Store |
| F5 | Service-Übersetzungen fehlen in de/en.json | 🟡 | 107 | Sektionen + Paritätstest |
| F8 | Kein Linting in CI | 🟢 | 106 | ruff + CI-Job |
| F9 | Kein Diagnostics (Support-Pfad) | 🟢 | 105 | diagnostics.py (redacted) |
| F6 | Toter Code `csv_header_footer` | 🟢 | 108 | Entfernen |
| F4 | Store wächst unbegrenzt; linearer Scan je Refresh; Full-Dump je Klick | 🟡 (heute unkritisch) | 109 | Retention/Archiv als Option |

### Die zugehörigen Anforderungen

#### REQ-HOM-101 — Quick-Drinks & Anzeigename nach Options (Fix F1)
- **Priorität:** P1 · **Aufwand:** M
- **Anforderung:** Quick-Drink-Slots (Label/ml/Icon) und optionaler Anzeige-Name im
  Options-Flow editierbar; `entry.data` behält nur strukturelle Felder (person-Slug,
  lifetime_start_ml). ConfigFlow.VERSION 1→2 mit `async_migrate_entry` verlagert
  bestehende Werte bei Update (kein Datenverlust).
- **Akzeptanzkriterien:**
  - [x] Quick-Drink ändern ohne Neu-Anlegen der Integration — Options-Flow „Getränke" (`config_flow.py:302-306,350-352,493`); Migration v1→v2 (`__init__.py:324-357`).
  - [x] Migration Unit-getestet (v0.4.0-Alt-Entry → Options gefüllt, data bereinigt) — `tests/test_wave_a.py:218-241` (v1→v3: `quick_drinks` aus `data` entfernt, nach `options` verschoben).
  - [x] `options.person` überschreibt Device-/Store-Anzeige ohne `entry.data`-Änderung — umgesetzt als `options.person_display` (`entity.py:61-67`, Formularfeld `config_flow.py:421-425`); `entry.data.person` bleibt der stabile Anker.
  - [x] E2E: Update mit Alt-Bestand, Button-Änderung wirksam nach Reload — **belegt**
    (WP-B): `tests_e2e/test_config_migration_e2e.py` — ein auf Version 1
    zurückgeschriebener Alt-Entry wird von HA beim Neustart real migriert
    (`options.quick_drinks` gefüllt, `data` bereinigt, vier Buttons unter den neuen
    IDs, keine Duplikate, Bestandsbuchung erhalten); separat ändert der echte
    Options-Flow einen Quick-Drink, nach dem Reload bleiben `unique_id`/`entity_id`
    stabil und Label/Menge folgen dem neuen Optionswert.

#### REQ-HOM-102 — Store-Migrationspfad (Fix F3)
- **Priorität:** P1 · **Aufwand:** S
- **Anforderung:** `minor_version` + Migrationsfunktionen je Stufe, idempotent.
- **Akzeptanzkriterien:**
  - [x] Alt-JSON v1 lädt unverändert; Migrationstests für jede Stufe — `store.py:170-231` (`_MIGRATIONS`, `migrate_store_data`), `tests/test_wave_a.py:111-142` (v1→aktuell + idempotent), `tests/test_store.py:925-951` (v2→v3), `tests/test_store.py:1140` (v3→v4), `tests/test_store.py:1846-1872` (v4→v5).
  - [x] Vorbereitung für kommende Schemafelder (siehe 104, 109) — v1→v2 ergänzt `inputs` (104), v2→v3 `archived_counts` (109); beide Stufen in `_MIGRATIONS` (`store.py:204-209`).

#### REQ-HOM-103 — Store-Reparaturpfad (Risiko aus F3)
- **Priorität:** P1 · **Aufwand:** S
- **Befund Live-Test (2026-09-06):** Home Assistant sichert kaputtes JSON **selbst**
  (Backup `*.corrupt.<isotime>` + Repairs-Eintrag `storage_corruption_*` im UI) —
  `_store.async_load()` liefert dann einfach None. Eigene Backup-Schicht dafür wäre
  redundant und würde nie feuern.
- **Anforderung:** Nur der Fall „valides JSON, falsches Schema“ bekommt eigene
  Recovery: Datei sichern als `*.invalid-schema-<ts>`, Notification, definierter
  leerer Start.
- **Akzeptanzkriterien:**
  - [x] Schema-Invalid-Unit-Test (Backup-Pfad + Notification); Erstanlage (None) still
  - [x] E2E bewiesen: HA-Backup + Repairs-Issue bei kaputtem JSON, Restore funktioniert

#### REQ-HOM-104 — BP-Eingaben persistieren (Fix F7)
- **Priorität:** P2 · **Aufwand:** S
- **Anforderung:** `inputs`-Dict je Person im Store (Schema via 102), Laden beim Setup,
  Schreiben bei `InputNumber._apply`, Leeren beim Save.
- **Akzeptanzkriterien:**
  - [x] Halbfüllte Eingabe überlebt Neustart (E2E); Save leert Store + Entities —
    **belegt** (WP-B): `tests_e2e/test_input_persistence_e2e.py` setzt die drei
    Eingabe-Entities, startet den Compose-Container neu und liest die Werte aus
    Entity-States und Store-Datei zurück; der echte Save-Button leert danach Store
    **und** Entities und erzeugt genau eine Messung.

#### REQ-HOM-105 — Diagnostics-Plattform (Fix F9)
- **Priorität:** P2 · **Aufwand:** S
- **Anforderung:** `async_get_config_entry_diagnostics`: Versionen, Entity-IDs, Options,
  Zähler — KEINE Gesundheitswerte, keine Personennamen (maskiert), keine Rohzeitstempel.
- **Akzeptanzkriterien:**
  - [x] Redact-Unit-Test; E2E: Download liefert valides JSON — **belegt**:
    Unit-Tests vollständig (`tests/test_diagnostics.py:101-711`,
    `diagnostics.py:108-140`); E2E (WP-B):
    `tests_e2e/test_diagnostics_e2e.py` lädt über HA's eigenen Endpunkt
    `GET /api/diagnostics/config_entry/<entry_id>` — Admin erhält **200** mit
    gültigem JSON (Versionen, Entity-IDs, Options, Zähler, ohne Gesundheitswerte,
    Personennamen und Rohzeitstempel), ein echter Nicht-Admin wird **abgewiesen**.

#### REQ-HOM-106 — ruff-Linting in CI (Fix F8)
- **Priorität:** P2 · **Aufwand:** S
- **Akzeptanzkriterien:**
  - [x] `pyproject.toml` ruff-Konfig; CI-Job `lint`; Codebase ruff-clean (Aufräum-Commit) — `pyproject.toml:5-38`, `.github/workflows/validate.yml:23-33` (`uvx ruff@0.16.3 check .` + `format --check .`); erledigt laut `docs/REVIEW-2026-10-14.md:239` (N-6).

#### REQ-HOM-107 — Service-Übersetzungen de/en (Fix F5)
- **Priorität:** P2 · **Aufwand:** S
- **Akzeptanzkriterien:**
  - [x] `services`-Sektion in de.json (übersetzt) + en.json (= strings.json) — `translations/de.json`/`en.json` `services`-Block (u. a. `test_translations.py:135-190` prüft Service-Doku in allen drei Dateien).
  - [x] Paritätstest: Key-Bäume strings↔de↔en identisch — `tests/test_translations.py:75-91` (`test_req_hom_107_key_tree_parity`, `test_req_hom_107_required_sections_present`).

#### REQ-HOM-108 — Toter Code entfernen (Fix F6)
- **Priorität:** P3 · **Aufwand:** S
- **Status: Umgesetzt (WP2) — mit `0.18.0` veröffentlicht** —
  `logic.csv_header_footer` ist entfernt; `grep` über `custom_components/` und
  `tests/` liefert 0 Treffer. Beleg: `docs/REVIEW-2026-10-14.md` N-12,
  `docs/PLAN-OPEN-ISSUES.md` §WP2 Schritt 5.
- **Akzeptanzkriterien:**
  - [x] `logic.csv_header_footer` entfernt; Tests grün, grep-clean

#### REQ-HOM-109 — Daten-Retention/Archiv (Fix F4)
- **Priorität:** P3 · **Aufwand:** M
- **Anforderung:** Optionale Retention (Monate, Default „aus“): ältere Einträge beim
  Start ins Archiv (`health_o_mat_archive`-Store) verschieben; Export umfasst Archiv.
- **Akzeptanzkriterien:**
  - [x] Default aus = exakt heutiges Verhalten; Summen unverändert; Archiv-Export — `retention_months` Default 0 (`config_flow.py:430-435`), `apply_retention`/Archiv-Store (`store.py:1262-1284,1324-1364`), `exporter.py:55-91` mergt Archiv; Tests `tests/test_wave_a.py:522-568,767-833` und `tests/test_store.py:811-868`. REQ-HOM-129 (Labor-Retention) ist davon getrennt (voidet statt Archiv) und ersetzt diese AK nicht.

#### REQ-HOM-110 — README-Korrektur Tagesgrenze (Fix F2, Übergangslösung)
- **Priorität:** P1 · **Aufwand:** S
- **Status: Erledigt** — mit REQ-HOM-005 (v0.6.0) hinfällig geworden: die
  Übergangslösung (README als "geplant" korrigieren) wurde durch die
  README-Aktualisierung auf den tatsächlich fertigen Feature-Stand ersetzt.
- **Anforderung:** README:25–26 korrigieren (Feature existiert nicht; Verweis auf
  REQ-HOM-005 als geplant). Vollständige Behebung durch 005.
- **Akzeptanzkriterien:**
  - [x] README-Aussage stimmt wieder — README beschreibt jetzt die
    einstellbare Reset-Uhrzeit als fertiges Feature (kein REQ-Verweis mehr,
    analog zu den übrigen fertigen Features im selben Abschnitt).

#### REQ-HOM-111 — Recorder-Statistik-Einheit „ml" → „mL" (Fix F10)
- **Priorität:** P1 · **Aufwand:** S
- **Status: Erledigt (Branch `fix/recorder-unit-migration`)** — E2E auf `ha-test`
  (HA 2026.9.1) verifiziert; kein Versions-Bump in `manifest.json` (Release
  folgt separat).
- **Befund (Live-Test auf `ha-test`, 2026-10-17 → 2026-10-19):** Ältere
  Installationen haben Recorder-Statistik-Metadaten mit der Legacy-Einheit „ml"
  (`unit_class` = NULL). Die Volumen-Sensoren melden die HA-kanonische Einheit
  „mL" (`SensorDeviceClass.VOLUME`) — Home Assistant verweigert deshalb die
  Fortsetzung der Langzeitstatistik:
  `The unit of ... (mL) cannot be converted to the unit of previously compiled
  statistics (ml). Generation of long term statistics will be suppressed`.
  Der HA-Kern heilt das nicht (er migriert nur bei `entity_id`-Änderungen).
  Betroffen sind je Person ausschließlich die beiden Volumen-Sensoren mit
  `state_class` (`sensor_drinks_today` = TOTAL, `sensor_lifetime_total` =
  TOTAL_INCREASING); alle übrigen Sensoren (%, mmHg, mg, d, BPM) haben ihre
  Einheit nie geändert, und number/text/button/select/binary_sensor erzeugen
  per HA-Regel KEINE Recorder-Statistik.
- **Anforderung:** Beim Setup des Config-Entries migriert die Integration die
  Recorder-Metadaten der beiden Volumen-Sensoren je Person von „ml" auf „mL"
  (`async_update_statistics_metadata(..., new_unit_of_measurement="mL",
  new_unit_class="volume")`). Die Migration ist idempotent und verlustfrei
  („ml" ≡ „mL") und **nie setup-kritisch** — Fehler werden geloggt, nicht
  geworfen. Ergänzend melden die beiden Number-Entities
  (`number.…_daily_goal`, `number.…_custom_drink_amount`) ebenfalls „mL"
  (Konsistenz zu den Volumen-Sensoren); die Datenfelder (`daily_goal_ml`,
  `ml` in JSON/CSV) bleiben unverändert. Kein Eingriff in die Health-Daten im
  Store, keine Änderung an `unique_id`/`entity_id`.
- **Akzeptanzkriterien:**
  - [x] Nur die eigenen Volumen-Sensoren werden angefasst — Zuordnung über die
    stabile `unique_id` (`{entry_id}_{key}`) aus der Entity-Registry, KEINE
    `entity_id`-Konstruktion aus dem Person-Slug; Fremd-Domains und
    Nicht-Volume-Einheiten (%, mmHg, mg, d, BPM) bleiben unangetastet
    (`tests/test_statistics.py::test_migration_updates_only_own_legacy_statistics`,
    `::test_fallback_ignores_foreign_units_even_with_legacy_suffix`).
  - [x] Idempotent und verlustfrei — ein zweiter Lauf migriert nichts mehr
    (`::test_migration_is_idempotent`,
    `::test_migration_leaves_canonical_units_untouched`); historische Werte
    bleiben gültig, es wird nichts gelöscht oder umgerechnet.
  - [x] Recorder nicht eingerichtet → Migration wird übersprungen und beim
    nächsten Setup (HA-Neustart/Entry-Reload) nachgeholt; bewusst KEIN
    Start-Event-Retry (der Recorder ist Bootstrap-STAGE_0 und steht damit immer
    bereit, bevor ein Config-Entry-Setup läuft)
    (`::test_migration_is_noop_when_recorder_not_configured`,
    `::test_migration_creates_no_pending_container`).
  - [x] Nie setup-kritisch — Fehler werden geloggt, das Setup läuft weiter
    (`::test_migration_swallows_recorder_errors`,
    `::test_setup_entry_survives_failing_statistics_migration`).
  - [x] Einheiten-Konsistenz: die Volumen-Sensoren melden bereits die
    kanonische Einheit „mL" (`::test_legacy_volume_sensor_keys_match_sensor_unique_ids`),
    die beiden Number-Entities melden jetzt ebenfalls „mL".
  - [x] E2E-Beleg (`ha-test`, HA 2026.9.1): **vorher** 4 `statistic_id`s
    (`sensor.health_o_mat_{max,e2e}_{drinks_today,lifetime_total}`) mit
    Metadaten `ml` (`unit_class` NULL), 24 Recorder-Warnungen über 6 Starts und
    seit 2026-10-17 eingefrorene Kurzzeit-/Langzeitstatistik; **nachher**
    Metadaten `mL` + `unit_class` `volume`, 0 Warnungen nach dem Fix-Restart,
    Kurzzeitstatistik ab 22:05 und Langzeitstatistik ab 2026-10-19 22:00 wieder
    laufend, Kontroll-IDs unverändert, Store-Daten unverändert.
  - [x] Unit-Test-Beleg: `pytest -q` → **580 passed**; `ruff` clean.
  - [x] README dokumentiert die Einheit „mL" (Volumen-Sensoren + Number-Entities)
    sowie den Migrations-Hinweis für Alt-Installationen: Ursache der Legacy-
    Metadaten, automatische Migration beim Setup, Gültigkeit der historischen
    Werte, Verhalten bei deaktiviertem Recorder, Sichtbarkeit der
    Migrationszeile (Log-Level **INFO** für `custom_components.health_o_mat`) und
    die bewusste Entscheidung, **keinen** Lösch-Service für Statistiken
    anzubieten (HA bietet „Statistiken löschen" bereits in der UI).

#### REQ-HOM-112 — Wohlbefinden-Score & Verlaufs-Chart
- **Priorität:** P2 · **Aufwand:** M
- **Status: Implementiert und verifiziert (Branch `feat/wellbeing-score`)** —
  Backend (Logik, Sensor, WebSocket-Payload) und Frontend (Card, Panel) sind
  umgesetzt; die **dedizierte Testabdeckung ist fertig** (Logik, Sensor,
  WS-Payload, Card, Panel — siehe Akzeptanzkriterien) und die Verifikation auf
  `ha-test` ist erfolgt (E2E-Beleg: `docs/e2e-2026-10-19-wellbeing-score/`).
  **Release:** mit `0.10.0` veröffentlicht (Versions-Bump/Tag/GitHub-Release,
  `CHANGELOG.md` §[0.10.0]).
- **Anforderung:** Das Wohlbefinden bekommt eine **korrespondierende numerische
  Darstellung 1 … 10** (1 = „Sehr schlecht" = schlechtester Wert … 10 =
  „Ausgezeichnet" = bester Wert). Die Skala ist **reihenfolgetreu aus den zehn
  Wohlbefinden-Zuständen abgeleitet** (Index + 1) und **wächst automatisch mit**,
  wenn ein neuer Zustand hinzukommt. Die bestehenden Keys bleiben auf den
  ungeraden Stufen 1/3/5/7/9 erhalten. Zusätzlich kann je Key ein eigenes
  PNG/JPG/WebP-Bild in den Options hinterlegt werden (Karte + Panel zeigen es
  statt des Emojis). Der Score ist **rein abgeleitet und on-read**: keine
  eigene Persistenz, kein eigener Store, keine Migration des Datenbestands —
  100 % an die Rohdaten gekoppelt. Sensor `wellbeing_score` (`state_class:
  measurement`, **ohne** Einheit, **ohne** `device_class`; ohne Meldung `unknown`,
  nie 0). Der WebSocket-Payload `health_o_mat/panel_data` wird **additiv** um
  `score` erweitert (aktueller Score im `wellbeing`-Block, Score je Eintrag in
  `wellbeing.history`; bestehende Schlüssel unverändert). Score-Chart in der
  **Card** (kompakt: Badge + Sparkline der letzten 14 Meldungen) und im
  **Panel** (vollständiger SVG-Chart des Verlaufs) — beide **ohne externe
  Bibliothek**, Farben ausschließlich über HA-CSS-Variablen.
- **Akzeptanzkriterien:**
  - [x] Score-Ableitung **reihenfolgetreu** und HA-frei — `logic.wellbeing_score`
    (Index + 1 über `const.WELLBEING_STATES`, zur Aufrufzeit gelesen, damit die
    Liste wachsen kann); unbekannter/fehlender Key → `None` (Sensor: `unknown`),
    **nie 0**. **Beleg:** `tests/test_logic.py::test_req_hom_112_wellbeing_score_maps_every_state_to_index_plus_one`
    (jeder Zustand ⇒ Index + 1) und
    `::test_req_hom_112_wellbeing_score_scale_follows_wellbeing_states`
    (Skala wächst automatisch mit der Zustandsliste); die Randfälle
    (unbekannter Key, fehlender Wert, leerer String, Nicht-String) und die
    Zusage „nie 0" sind ebenfalls in `tests/test_logic.py` abgedeckt
    (`::test_req_hom_112_wellbeing_score_never_returns_zero`).
  - [x] Sensor `wellbeing_score` gehört zum Bereich **Wohlbefinden** — er wird
    nur erzeugt, wenn der Wohlbefinden-Toggle aktiv ist (analog
    `wellbeing_last_reported`); `state_class: measurement`, keine Einheit, kein
    `device_class`; ohne Meldung `unknown`; Attribute `reported_at` (Zeitpunkt
    der Meldung) und `scale_max` (5) — `sensor.py` (`WellbeingScoreSensor`).
    **Beleg:** `tests/test_sensor.py::test_req_hom_112_wellbeing_score_sensor_registered_with_stable_unique_id`
    (stabile `unique_id` `{entry_id}_sensor_wellbeing_score`),
    `::test_req_hom_112_wellbeing_score_sensor_native_value_matches_status`
    (Wert = Score des aktuellen Status) und
    `::test_req_hom_112_wellbeing_score_sensor_follows_area_toggle`
    (Wohlbefinden aus → keine Score-Entity, `unique_id` bleibt unverändert);
    `state_class`, fehlende Einheit/`device_class`, `translation_key`/`icon`,
    `reported_at` und `scale_max` sind ebendort abgedeckt.
  - [x] **Rein abgeleitet:** keine eigene Datenhaltung, keine Store-Erweiterung,
    keine Migration des Datenbestands — der Wert wird on-read aus der letzten
    Rohmeldung berechnet; Ändern/Löschen der Rohmeldung ändert den Score
    automatisch.
  - [x] WS-Payload **additiv** — `score` im `wellbeing`-Block und je Eintrag in
    `wellbeing.history`; bestehende Schlüssel unverändert (rückwärtskompatibel).
    **Beleg:** `tests/test_ws_api.py::test_req_hom_112_wellbeing_block_contains_current_score`
    (aktueller Score im `wellbeing`-Block),
    `::test_req_hom_112_wellbeing_history_entries_contain_score` (Score je
    Verlaufseintrag) und
    `::test_req_hom_112_entity_suffixes_extension_is_additive` (Alt-Schlüssel
    unverändert); Leerfall `tests/test_ws_api.py::test_panel_data_without_store_or_readings`.
  - [x] **Card:** Score-Badge (z. B. „4 / 5") + **kleine Sparkline** der letzten
    14 Meldungen; die Card bleibt einbettbare Kompaktanzeige (kein
    Panel-Ersatz). **Beleg:** `tests/test_card_js.py::test_card_wellbeing_score_and_sparkline_helpers_exist`
    (Score-/Sparkline-Helfer vorhanden) und
    `::test_card_wellbeing_trend_uses_last_14_reports` (Trend = letzte 14
    Meldungen); Badge/Skalenmaximum, Zugänglichkeit und Leerfall sind in
    `tests/test_card_js.py` abgedeckt.
  - [x] **Panel:** vollständiger SVG-Score-Chart (Zeit auf X, Score 1…5 auf Y,
    Y-Achse mit den Extremwerten 1 und 5, Zeitachse, hervorgehobener Marker für
    den aktuellen Wert, Tooltip je Punkt mit Zeitpunkt + Label + Score,
    `aria-label`); **Leerfall** = verständlicher Hinweis statt leerem Chart.
    **Beleg:** `tests/test_panel_js.py::test_panel_base_exposes_wellbeing_chart_helpers`
    (geteilte Chart-Logik im Basis-Modul) und
    `::test_panel_base_wellbeing_chart_marks_current_value_and_axis_extremes`
    (aktueller Wert und Achsen-Extremwerte hervorgehoben); Zeitachse,
    Skalenkonstanten, Leerfall, Theme-Variablen und die Einbindung in den
    Wohlbefinden-Tab sind ebendort abgedeckt.
  - [x] Beide Charts **ohne externe Bibliothek** (Vanilla-SVG), Farben
    ausschließlich über HA-CSS-Variablen (`--primary-color`,
    `--card-background-color`, `--divider-color`, `--secondary-text-color`) →
    light/dark-fähig und mobiltauglich (SVG skaliert, keine feste Pixelbreite).
    **Beleg:** `tests/test_card_js.py::test_card_wellbeing_chart_needs_no_external_library`
    und `tests/test_panel_js.py::test_panel_base_wellbeing_chart_uses_ha_theme_variables`.
  - [x] **Score-Auflösung: der Server ist die Wahrheit** — ist das Feld `score`
    im Objekt vorhanden (auch bei `null`), gilt der **Serverwert** (`null` ⇒
    **kein** Score, keine clientseitige Ersatzableitung); nur bei einem
    **älteren** Server, der das Feld noch nicht kennt, wird der Score
    clientseitig aus dem **kanonischen** Key abgeleitet — exakter Match,
    **case-sensitiv**, wie `logic.wellbeing_score` (Index + 1). Card und Panel
    lösen **identisch** auf (keine zweite Wahrheit, keine Alias-/Case-Divergenz
    zwischen Client und Server). **Beleg:**
    `tests/test_panel_js.py::test_req_hom_112_panel_base_wellbeing_score_follows_server_truth_rule`,
    `::test_req_hom_112_card_wellbeing_score_follows_server_truth_rule`,
    `::test_req_hom_112_card_and_panel_resolve_the_same_wellbeing_score` und
    `::test_req_hom_112_panel_chart_derives_score_from_key_for_legacy_payloads`.
  - [x] **Panel-Kopfzeile und Chart nutzen denselben aufgelösten Score**
    (live-first: Live-Entity, sonst Server-Feld, sonst kanonischer Key) — sie
    können sich deshalb **nicht widersprechen**. **Beleg:**
    `tests/test_panel_js.py::test_req_hom_112_panel_wellbeing_tab_shows_live_score_in_header_and_chart`
    und `::test_req_hom_112_panel_views_passes_current_wellbeing_block_to_chart`.
  - [x] **Der „aktuell"-Marker hängt am aktuellen Wert** — hervorgehoben wird
    ausschließlich der Punkt mit dem **aktuellen** Score (`point-current`); ein
    abgelooster letzter Historienpunkt wird **nicht** markiert. Gibt es keinen
    aktuellen Wert (keine Meldung), wird **kein** Punkt hervorgehoben und die
    Zusammenfassung nennt „letzter Wert" statt „aktuell" — Kopfzeile und Chart
    können sich nicht widersprechen. **Beleg:**
    `tests/test_panel_js.py::test_req_hom_112_panel_chart_marks_exactly_one_current_point`
    (genau ein Marker auf dem aktuellen Wert, der abgeloeste Punkt bleibt
    unmarkiert),
    `::test_req_hom_112_panel_chart_without_current_score_marks_nothing`,
    `::test_req_hom_112_card_without_current_score_has_no_badge_and_no_current_point`
    und
    `::test_req_hom_112_card_with_current_score_shows_badge_and_one_current_point`.
  - [x] **Historie-Semantik (Store), korrigiert in v0.10.1** — ein
    Historieneintrag `{ts, status}` bedeutet „dieser Status wurde zu `ts`
    gemeldet"; der **abgelöste** Status trägt seinen **eigenen Meldezeitpunkt**
    (nicht den Zeitpunkt des Wechsels). Der **aktuelle** Wert steht
    ausschließlich in `wellbeing`. Das Frontend hängt den aktuellen Wert deshalb
    selbst als **letzten** Serienpunkt an (Marker = aktueller Wert); kein
    Schema-Umbau, keine Migration. **Beleg:**
    `tests/test_store.py::test_req_hom_112_wellbeing_history_records_replaced_status_with_report_timestamp`,
    `tests/test_card_js.py::test_req_hom_112_card_wellbeing_series_appends_current_value`
    und `tests/test_panel_js.py::test_req_hom_112_panel_base_exports_wellbeing_series_with_current_point`.
  - [x] **Frontend-Spiegel der Zustandsliste an `const.WELLBEING_STATES`
    gepinnt** — Keys, **Reihenfolge** und **Länge** der JS-Spiegel (Panel:
    `WELLBEING_STATES`, Karte: `WELLBEING_SCALE`) müssen der Server-Skala
    entsprechen; eine neue serverseitige Stufe schlägt damit automatisch
    durch und der Frontend-Spiegel kann nicht still veralten. **Beleg:**
    `tests/test_logic.py::test_req_hom_112_frontend_wellbeing_mirrors_match_server_scale`
    und `::test_req_hom_112_frontend_wellbeing_mirror_check_detects_deviation`.
  - [x] **E2E-Verifikation auf `ha-test` (HA 2026.9.1)** — Kriterium erfüllt:
    Entity `wellbeing_score` existiert und liefert die Werte **1–10**; ohne
    Meldung `unknown` (kein Meldungs-/Fehlertext); `state_class: measurement`
    **ohne** Einheit und **ohne** `device_class`; die Recorder-Statistik läuft
    **ohne** Einheiten-Warnung; der WS-Payload `panel_data` enthält den
    **additiven** `score`-Key (aktueller Wert + je Verlaufseintrag); der
    Score-Chart rendert im **Panel** **und** in der **Card**. **Beleg:** Report
    + Screenshots unter `docs/e2e-2026-10-19-wellbeing-score/`.
  - [x] Unit-Test-Beleg: `pytest -q` → **666 passed**; `ruff` clean.

#### REQ-HOM-113 — Konfigurierbare Health-O-Mat-Karte
- **Priorität:** P2 · **Aufwand:** M
- **Status: Erledigt (Branch `feat/configurable-card`, 2026-10-21)** — umgesetzt
  und getestet; mit **`v0.10.0` veröffentlicht** (`CHANGELOG.md` §[0.10.0]).
  `manifest.json` und die `?v=`-Cache-Buster wurden im Release mitgezogen.
- **Anforderung:** Die mitgelieferte Lovelace-Karte (`custom:health-o-mat-card`)
  wird über den **Karten-Editor** bzw. YAML konfigurierbar — flaches Schema,
  **alle Schlüssel optional**. Die Defaults sind bewusst **nicht** durchgehend
  „Verhalten unverändert": die **Anzeige-Blöcke bleiben unverändert**, die **neuen
  Eingabe-Blöcke** (manuelle Mengen, Blutdruck-Eingabe, Wohlbefinden-Eingabe)
  sind **per Default aktiv** — bestehende Karten erhalten sie beim Update. Das
  ist eine bewusste neue Funktion (im Release v0.10.0 unter „✨ New features"
  gelistet und mit `v0.10.0` veröffentlicht — `CHANGELOG.md` §[0.10.0]; die
  Funktion war in diesem Branch implementiert). Fünf Ziele:
  (1) Auswahl der Quick-Drinks aus den in der Integration konfigurierten
  Getränken (Referenz per Key, keine kartenlokale Zweitliste), (2) konfigurierbare
  manuelle ml-Presets plus optionales freies Zahlenfeld, (3) Blutdruck-Eingabe
  (Systolisch/Diastolisch/Puls + optionale Notiz) ein-/ausschaltbar,
  (4) Wohlbefinden-Eingabe (zehn Zustände + Zahleneingabe) ein-/ausschaltbar, (5) alle
  Anzeige-Blöcke (Personenwahl, Hydration, letzter Blutdruck, letztes
  Wohlbefinden, Undo) einzeln ein-/ausschaltbar. Das Wohlbefinden schreibt über
  den neuen öffentlichen Service `health_o_mat.set_wellbeing` (`person`
  optional, `status` Pflicht); die bestehenden `button.*_report_*`-Entities
  bleiben unverändert. Im Panel erscheint unter dem unveränderten Score-Chart
  zusätzlich die Verlaufsliste (Zeitpunkt + Emoji + Label + Score).
  **Nicht-Ziel:** Panel-Konfiguration, Dashboard-Builder, neue Persistenz von
  Gesundheitsdaten, Änderung von `unique_id`s.
- **Akzeptanzkriterien:**
  - [x] Schema vollständig und flach: `entry_id`, `person`, neun `show_*`-Schalter,
    `drinks`, `manual_amounts`, `allow_custom_amount` sowie der Legacy-Override
    `quick_drinks`; alle optional, unbekannte Werte fallen auf den Default
    zurück (kein Render-Crash). **Default-Semantik:** Anzeige-Blöcke unverändert,
    die drei neuen Eingabe-Blöcke (manuelle Mengen, BD-Eingabe,
    Wohlbefinden-Eingabe) **an** — für Bestandskarten eine bewusste
    Verhaltensänderung (neue Funktion, v0.10.0). **Beleg (Default-Mechanik):**
    `tests/test_card_js.py::test_card_show_flag_list_covers_exactly_the_nine_schema_keys`,
    `::test_card_config_defaults_and_backward_compatibility`.
  - [x] `show_*=false` blendet den Block aus; jeder Block ist ein AND aus
    Integrations-Bereich (`areas`) und Karten-Flag. **Beleg:**
    `::test_card_body_gates_every_block_with_its_flag_and_the_area`.
  - [x] `show_blood_pressure_input: true` **explizit** gewinnt gegen
    `show_blood_pressure: false`; ohne expliziten Wert folgt die Eingabe der
    Anzeige. **Beleg:**
    `::test_card_explicit_bp_input_flag_overrides_display_flag`; E2E
    `tests_e2e/test_card_config_e2e.py::test_req_hom_011_card_explicit_bp_input_overrides_hidden_display`.
  - [x] `show_person: false` ohne `entry_id` → erste Person, kein Dropdown.
    **Beleg:** `::test_card_head_respects_show_person`.
  - [x] `drinks` filtert die Integrations-Quick-Drinks
    (`panel_data.quick_drinks`) nach Key; unbekannte Keys werden ignoriert,
    leer/fehlend = alle (nie ein leerer Zustand). **Beleg:**
    `tests/test_ws_api.py::test_panel_data_quick_drinks_from_options`,
    `::test_panel_data_quick_drinks_default_fallback`,
    `tests/test_card_js.py::test_card_drinks_filter_by_key_and_never_empty`.
  - [x] Legacy-Override `quick_drinks` gewinnt gegenüber `drinks` und der
    Integrationsliste. **Beleg:**
    `::test_card_legacy_quick_drinks_override_wins_over_drinks_filter`.
  - [x] `manual_amounts` (Default `[200, 500]`) und `allow_custom_amount`
    (Default `true`): Preset-Buttons + freies Feld, Ganzzahl-Validierung
    1…10000, Fehler inline. **Beleg:**
    `::test_card_manual_amounts_presets_custom_field_and_bounds`.
  - [x] Blutdruck-Eingabe nutzt `health_o_mat.add_blood_pressure` inkl.
    `note` (einklappbares Feld, Default zu) und Bereichsgrenzen
    (Sys/Dia 40–260, Puls 20–250). **Beleg:**
    `::test_card_bp_input_uses_service_with_note_and_bounds`.
  - [x] Wohlbefinden-Eingabe: zehn Buttons aus der (server-gelieferten) Skala,
    aktiver Zustand markiert (`aria-pressed`), Aufruf von
    `health_o_mat.set_wellbeing`. **Beleg:**
    `::test_card_wellbeing_input_service_scale_and_active_state`.
  - [x] Neuer Service `health_o_mat.set_wellbeing` (`person` optional,
    `status` Pflicht, gültig: `very_bad`/`bad`/`okay`/`good`/`great`);
    ungültiger Status → `ServiceValidationError`; derselbe Store-/Refresh-Pfad
    wie das WS-Kommando. `services.yaml` und
    `strings.json`/`de.json`/`en.json` dokumentieren ihn. **Beleg:**
    `tests/test_wave_a.py::test_set_wellbeing_service_registered_with_schema`,
    `::test_set_wellbeing_service_persists_and_refreshes`,
    `::test_set_wellbeing_service_rejects_unknown_status`,
    `tests/test_translations.py::test_set_wellbeing_service_documented_in_all_translations`.
  - [x] Buchung sendet den Getränketyp (`drink_type` = Label) statt immer
    „Eigen" — Breakdown nach Getränketyp wieder korrekt; manuelle Mengen senden
    „Eigen". **Beleg:**
    `::test_card_drink_booking_sends_the_label_as_drink_type`.
  - [x] Alle Blöcke aus → lesbarer Hinweis statt leerer Karte. **Beleg:**
    `::test_card_all_blocks_off_renders_readable_hint`; E2E
    `tests_e2e/test_card_config_e2e.py::test_req_hom_011_card_all_blocks_off_shows_the_hint`.
  - [x] Editor gruppiert alle neun `show_*`-Schalter als „Anzeige" (4) und
    „Eingabe & Aktionen" (5), lädt die Getränke der Person (lesend) und bietet
    Mehrfachauswahl + Mengenliste + Schalter „freies Feld"; jede Änderung feuert
    `config-changed`. Ohne Personendaten bleibt der Editor bedienbar
    (Hinweis, Auswahl „alle"). **Beleg:**
    `::test_card_editor_renders_all_nine_flags_in_two_groups`,
    `::test_card_editor_loads_drinks_and_renders_selection_and_amounts`,
    `::test_card_editor_dispatches_full_config_with_real_booleans`.
  - [x] Panel: Verlaufsliste unter dem **unveränderten** Score-Chart (letzte 20
    Meldungen) mit Zeitpunkt, Emoji, Label und Score; reine Anzeige, alle Texte
    escaped; der aktuelle Live-Wert bleibt in Kopfzeile/Chart-Marker. **Beleg:**
    `tests/test_panel_js.py::test_panel_wellbeing_history_lists_time_emoji_label_and_score`,
    `::test_panel_wellbeing_history_renders_escaped_entries`.
  - [x] Browser-E2E (Playwright): `tests_e2e/test_card_config_e2e.py` mit
    **7 Tests** — alle Blöcke aus, BD-Anzeige aus, explizite BD-Eingabe,
    Hydration aus, Konfigurations-Neuspeichern, BD-Eingabe schreibt,
    Wohlbefinden-Eingabe schreibt und aktualisiert die UI. **Live-Beleg
    (geteilte Instanz `ha-test`):** Card-E2E **7/7** grün, Panel-E2E **6/6**
    grün (ein HA-Neustart; die deployte Card-JS wurde byte-identisch zum Repo
    verifiziert). Der Live-Lauf deckte einen **Listener-Lifecycle-Defekt** auf
    (Listener waren nur im Konstruktor registriert und gingen beim
    Detach/Re-Attach der Karte verloren) — behoben durch Registrierung in
    `connectedCallback` mit Cleanup in `disconnectedCallback`; **vor** dem
    Release gefunden, kein ausgelieferter Bug.
  - [x] **Datenintegrität beim Personenwechsel:** Ein echter Wechsel der Person
    (nicht das erneute Wählen derselben) verwirft die personenbezogenen
    Blutdruck-/Mengen-Entwürfe und die Inline-Fehler (`_bpDraft`,
    `_amountDraft`, `_bpError`, `_amountError`, `_wbError`, `_actionError`) —
    ein für Person A getippter Entwurf kann damit nie unter Person B gespeichert
    werden. **Beleg:**
    `tests/test_card_js.py::test_card_person_switch_resets_person_scoped_state`
    (statischer Struktur-Pin: Aufräumen ausschließlich hinter der
    Wechsel-Prüfung, damit das erneute Wählen derselben Person nichts löscht) und
    `::test_card_person_switch_drops_person_scoped_drafts` (Node-Verhaltenstest
    inkl. Kontrollfall „dieselbe Person erneut gewählt").
  - [x] Unit-Test-Beleg: `pytest -q` → **733 passed**; `ruff` clean. Die **+3**
    gegenüber dem zuvor dokumentierten Stand stammen aus dem F3-Follow-up
    (Struktur-Pins + Node-Verhaltenstest, siehe Kriterium oben).

#### REQ-HOM-114 — Wohlbefinden-Bestätigung vor Übernahme
- **Priorität:** P2 · **Aufwand:** M (Backend-Option inklusive striktem
  WS-Schema, Panel-Admin-Maske und Detail-Tab, Karten-Option inklusive Editor,
  Unit-/Node-Tests und README)
- **Status: Erledigt (Branch `feat/wellbeing-confirm`, 2026-10-24)** — im
  **Working Tree** umgesetzt und getestet; mit **`v0.13.0` veröffentlicht**
  (`CHANGELOG.md` §[0.13.0]). `manifest.json` und die `?v=`-Cache-Buster wurden
  im Release auf `0.13.0` mitgezogen.
- **Anforderung:** Die Wohlbefindens-Meldung kann optional eine **Bestätigung
  vor der Übernahme** verlangen. Dafür existieren **zwei unabhängige Schalter**
  mit demselben Namen `wellbeing_confirm` (bool, **Default `false`**). Die
  Default-Semantik ist bewusst **kein Verhaltenswechsel**: ohne explizite
  Aktivierung meldet ein Klick/Absenden weiterhin sofort.
  **Teil A — Panel-/Server-Option pro Config-Entry:** Die Option wird pro
  Config-Entry in `entry.options` persistiert und ausschließlich über das
  bestehende WebSocket-Kommando `health_o_mat/set_settings` gelesen/geschrieben
  (Schlüssel in `SETTINGS_KEYS`/`SETTINGS_SCHEMA`, `build_settings`,
  `parse_settings_message`; `get_settings` liefert den Wert). Die Validierung ist
  **strikt bool**: nur echte JSON-Booleans werden akzeptiert; `"true"`,
  `"false"`, `1` und `0` werden mit `invalid_format` und einer präzisen
  Feldmeldung (Schlüsselname + „Boolean") abgelehnt, ohne Teil-Update. Die
  Panel-Admin-Maske bietet eine Checkbox; der Detail-Tab kennt die Option über
  den `panel_data`-Payload und **merkt eine Auswahl vor**, statt sie sofort zu
  melden — erst ein expliziter Bestätigungsbutton übernimmt sie. Die Option ist
  **kein Formularfeld** des Options-Flows und muss dort unverändert erhalten
  bleiben.
  **Teil B — Karten-Option:** Die Lovelace-Karte erhält eine **eigene**
  Konfigurationsoption `wellbeing_confirm` (bool, Default `false`), die der
  Karten-Editor als Checkbox anbietet. Sie ist **nicht an die Server-Option
  gekoppelt**: weder aktiviert die Server-Option die Karte, noch umgekehrt; die
  Karte liest ausschließlich ihre eigene Konfiguration. Bei aktivierter Option
  wird die gewählte Wohlbefindens-Stufe (Key oder numerischer Score)
  **vorgemerkt** und als solche markiert („noch nicht gemeldet"); der
  Bestätigungsbutton erscheint **nur bei aktiver Option und vorhandener
  Vormerkung** und ruft erst dann `health_o_mat.set_wellbeing` auf.
  **Vormerkung (Pending):** Eine Vormerkung ist **personenbezogen** und wird bei
  einem echten Personenwechsel sowie bei einer Neukonfiguration der Karte
  (`setConfig`) beziehungsweise einem Wechsel zur Übersicht oder einem Reload
  des Panels **verworfen** — sie darf nie unter einer anderen Person oder mit
  veralteter Konfiguration übernommen werden. Schlägt die Übernahme fehl, bleibt
  die Vormerkung für einen erneuten Versuch erhalten. **Nicht-Ziel:** Änderung
  von `unique_id`s, neue Persistenz von Gesundheitsdaten, neue Entity-Typen.
- **Akzeptanzkriterien:**
  - [x] Teil A — **Persistenz und Default:** Ohne Option liefert `get_settings`
    `false`; eine gesetzte Option kommt als `true` zurück; `set_settings`
    persistiert echte Booleans über den Options-Pfad und **merged** mit
    bestehenden Optionen (kein Ersetzen). **Beleg:**
    `tests/test_ws_api.py::test_req_hom_114_get_settings_wellbeing_confirm_defaults_false`,
    `::test_req_hom_114_get_settings_returns_configured_wellbeing_confirm`,
    `::test_req_hom_114_set_settings_accepts_bool_and_persists_options`.
  - [x] Teil A — **Strikte bool-Validierung:** `"true"`, `"false"`, `1` und `0`
    werden abgelehnt (`invalid_format`, Feldname und „Boolean" in der Meldung),
    es wird nichts persistiert; derselbe Vertrag gilt für
    `parse_settings_message` (Roundtrip `true` → Options → `build_settings`,
    `"false"` → Feldmeldung). **Beleg:**
    `::test_req_hom_114_set_settings_rejects_non_boolean_wellbeing_confirm`
    (parametrisiert über alle vier Unfug-Werte),
    `::test_req_hom_114_parse_settings_message_roundtrip`,
    `::test_req_hom_114_parse_settings_message_rejects_string_bool`.
  - [x] Teil A — **Detail-Tab kennt die Option ohne `get_settings`:** Der
    `panel_data`-Payload enthält `wellbeing_confirm` als echtes Boolean
    (`isinstance(..., bool)`), Default `false`, gesetzte Option `true`. **Beleg:**
    `::test_req_hom_114_panel_data_carries_wellbeing_confirm`.
  - [x] Teil A — **Admin-Maske:** Checkbox im Wohlbefinden-Bereich
    (`data-field="wellbeing_confirm"`, Label „Wohlbefinden: Bestätigung vor
    Übernahme"), Fallback `false` im Basis-Modul, Sammeln und PATCH-Vergleich im
    Entry-Modul über denselben `set_settings`-Pfad. **Beleg:**
    `tests/test_panel_js.py::test_req_hom_114_panel_admin_has_wellbeing_confirm_checkbox`.
  - [x] Teil A — **Detail-Tab merkt vor statt sofort zu melden:** Die
    vorgemerkte Stufe ist als `pending` markiert, der gespeicherte Zustand bleibt
    `active`, der Bestätigungsbutton („Übernehmen") erscheint nur mit Vormerkung
    und nur bei aktiver Option. **Beleg:**
    `tests/test_panel_js.py::test_req_hom_114_panel_views_show_pending_selection_and_confirm_button`,
    `::test_req_hom_114_panel_views_confirm_button_only_with_pending`,
    `::test_req_hom_114_panel_defers_wellbeing_report_until_confirmation`
    (Kontrollfall `false` meldet sofort; Personenwechsel, Übersicht und Reload
    verwerfen die Vormerkung).
  - [x] Teil A — **Options-Flow erhält die Option:** Obwohl
    `wellbeing_confirm` kein Formularfeld hat, bleibt ein gesetzter Wert nach
    dem Durchlaufen des Options-Flows in `entry.options` erhalten. **Beleg:**
    `tests/test_config_flow.py::test_req_hom_114_options_flow_preserves_wellbeing_confirm`.
  - [x] Teil B — **Karten-Verhalten:** Normalizer-Default `false`, explizit
    `true`/`false` werden übernommen; bei `true` werden Key- und
    Score-Auswahl vorgemerkt (keine Service-Aufrufe im Klickpfad), als `pending`
    markiert und mit Hinweis „noch nicht gemeldet" plus Bestätigungsbutton
    versehen; erst die Bestätigung meldet. Kontrollfall `false`: die Meldung geht
    sofort raus (bisheriges Verhalten). **Beleg:**
    `tests/test_card_js.py::test_req_hom_114_card_defers_wellbeing_report_until_confirmation`,
    `::test_req_hom_114_card_confirm_button_needs_pending_selection`
    (Button hängt an Vormerkung **und** Option, nicht am Modus allein).
  - [x] Teil B — **Pending-Reset und Fehlerfall (Karte):** Personenwechsel und
    `setConfig` verwerfen die Vormerkung; nach einem Fehler bleibt sie für einen
    erneuten Versuch erhalten und die Fehlermeldung ist gesetzt. **Beleg:**
    `::test_req_hom_114_card_defers_wellbeing_report_until_confirmation`
    (Abschnitte `switched`, `reconfigured`, `failed`).
  - [x] Teil B — **Editor:** eigener Schalter „Wohlbefinden: Bestätigung vor
    Übernahme" (`data-key="wellbeing_confirm"`), Default `false`; Einschalten
    setzt explizit `true`, Ausschalten entfernt den Key; der Schalter ist
    **nicht** Teil der auf neun Einträge gepinnten `show_*`-Liste. **Beleg:**
    `::test_req_hom_114_card_editor_has_wellbeing_confirm_checkbox`.
  - [x] **Unabhängigkeit der beiden Optionen:** Karte und Panel beziehen den
    Schalter aus **getrennten** Quellen (Karten-Konfiguration vs.
    `entry.options`/`panel_data`); die jeweiligen Tests setzen bewusst nur eine
    Quelle und belegen das Verhalten der anderen Seite unabhängig davon
    (`::test_req_hom_114_card_defers_wellbeing_report_until_confirmation` vs.
    `tests/test_panel_js.py::test_req_hom_114_panel_defers_wellbeing_report_until_confirmation`).
  - [x] **Doku:** README beschreibt die Karten-Option (Abschnitt
    „Karten-Konfiguration", Default `false`, ausdrücklich unabhängig von der
    Panel-/Server-Option) und die Admin-Option (Abschnitt
    „Admin-/Settings-Ansicht").
  - [x] **Unit-Test-Beleg:** `pytest -q` → **812 passed**; `ruff check .` clean.
  - [x] **E2E-Beleg:** `pytest tests_e2e/ -v` gegen eine reale HA-Instanz
    (Docker, HA `stable`) → **15 passed**, davon **2 neue** Fälle in
    `tests_e2e/test_wellbeing_confirm_e2e.py`: Karten-Option (Vormerkung,
    kein Server-Write vor Bestätigung, Übernahme per Button) und Panel-Admin-
    Option (Checkbox speichert, Panel meldet erst nach Bestätigung).

#### REQ-HOM-115 — Korrigierbarkeit: Verlauf, Void/Restore, Audit-Log
- **Priorität:** P1 · **Aufwand:** L (6–8 Tage)
- **Status: Erledigt (Branch `feat/ux-p1`, 2026-10-26)** — umgesetzt und getestet;
  **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release).
- **Plan:** `docs/PLAN-UX-P1.md`, WS1
- **Anforderung:** Getränke, Blutdruck und Wohlbefinden sind nachträglich
  korrigierbar: je Datentyp gibt es einen **Verlauf** (aktiv/gelöscht), **Löschen
  (Void)**, **Wiederherstellen (Restore)** und **Undo**. Ein **Hard-Delete in der
  UI ist dauerhaft ausgeschlossen** — Löschen bedeutet Void, Wiederherstellen
  bedeutet Restore; vollständige Datenentfernung bleibt ein manueller Vorgang
  außerhalb der UI (dokumentiertes Restrisiko). Jede Änderung erzeugt ein
  **Audit-Ereignis** (wer/was/wann), das Audit-Log ist append-only und enthält
  keine vollen Gesundheitswerte. Der **Audit-Cap** liegt per Default bei **1000
  Ereignissen pro Person**; im Admin ist `0` = **unbegrenzt** einstellbar.
- **Akzeptanzkriterien:**
  - [x] Kein stilles Überschreiben/Entfernen; jede Änderung hat ein Audit-Event —
    Store-Schema **v4** (`STORE_SCHEMA_VERSION = 4`) ergänzt `id`/`created_at`/
    `voided_at`; Add, Void und Restore schreiben je ein Audit-Event.
    **Beleg:** `tests/test_store.py::test_store_migration_to_v4_adds_ids_and_void_fields`,
    `::test_audit_log_records_add_void_restore`,
    `::test_audit_log_covers_reading_and_wellbeing`.
  - [x] Gelöschte Einträge sind in allen abgeleiteten Werten nicht enthalten
    (heute/gestern/Prozent, Trends, Streak, BD-Ø, Koffein, Lifetime,
    Panel-Payload, Sensoren, Export, Import) — aktive Views/`active_entries`
    filtern Voided konsistent in Store, Sensoren, Binary-Sensoren, Select,
    WS-Payload, Export und Import. **Beleg:**
    `tests/test_store.py::test_active_helpers_filter_voided_entries`,
    `::test_active_entry_filters_voided_lists_and_rebuilds_wellbeing`,
    `tests/test_sensor.py::test_m2a_voided_drink_excluded_from_today_percent_yesterday_history`,
    `::test_m2a_voided_reading_excluded_from_bp_sensors`,
    `::test_m2a_voided_wellbeing_excluded_from_since_and_score`,
    `tests/test_binary_sensor.py::test_m2a_goal_reached_ignores_voided_drink`,
    `tests/test_ws_api.py::test_m2a_panel_data_excludes_voided_entries`,
    `tests/test_import_backup.py::test_export_csv_excludes_voided_entries`.
  - [x] Restore stellt den exakten Vorher-Zustand wieder her — `store.restore_*`
    macht Void rückgängig (inkl. Lifetime-Symmetrie und Wohlbefinden-Spiegel).
    **Beleg:** `tests/test_store.py::test_void_and_restore_drink_updates_lifetime`,
    `::test_void_and_restore_reading`,
    `::test_void_and_restore_wellbeing_falls_back_to_predecessor`,
    `tests/test_ws_api.py::test_restore_entry_calls_store_restore`.
  - [x] `remove_last_entry` verliert keine Daten (Void statt Pop) —
    `tests/test_store.py::test_remove_last_drink_voids_entry`,
    `::test_remove_last_drink_skips_already_voided_tail`,
    `::test_remove_last_wellbeing_voids_last_active_event`;
    `tests/test_wave_a.py::test_remove_last_entry_default_kind_removes_drink`,
    `::test_remove_last_entry_kind_blood_pressure_removes_reading`,
    `::test_remove_last_entry_kind_wellbeing_voids_last_report`.
  - [x] Backup enthält Audit- und voided Einträge; CSV exportiert standardmäßig
    nur aktive Einträge (dokumentiert) —
    `tests/test_import_backup.py::test_backup_contains_voided_entries_and_audit`,
    `::test_build_backup_document_counts_voided_separately`,
    `::test_export_csv_excludes_voided_entries`,
    `::test_export_csv_excludes_voided_entries_from_archive`.
  - [x] Kein Hard-Delete in der UI; Audit-Cap wirkt (Default 1000, `0` =
    unbegrenzt); voided Einträge bleiben erhalten — `DEFAULT_AUDIT_LIMIT = 1000`,
    `0` = unbegrenzt. **Beleg:**
    `tests/test_store.py::test_audit_log_cap_prunes_oldest_with_summary`,
    `::test_audit_log_cap_zero_means_unlimited`,
    `::test_audit_log_default_cap_from_const`,
    `tests/test_ws_api.py::test_settings_audit_limit_default_zero_and_validation`.
  - [x] Verlauf/Undo in Panel und Karte; mobil bedienbar; de/en —
    History-API (`list_history` default nur aktiv, `include_voided` additiv),
    Panel-Filter/Inline-Bestätigung + mobile CSS, Karten-Undo für alle Typen.
    **Beleg:** `tests/test_ws_api.py::test_list_history_defaults_to_active_entries_only`,
    `::test_list_history_include_voided_sorted_desc_and_normalized`,
    `::test_list_history_wellbeing_kind`,
    `tests/test_panel_js.py::test_req_hom_115_panel_history_flow`,
    `::test_panel_history_renders_kinds_filter_and_inline_confirm`,
    `::test_panel_history_css_is_mobile_readable`,
    `tests/test_card_js.py::test_card_history_and_undo_for_all_kinds`,
    `tests_e2e/test_history_e2e.py::test_req_hom_115_120_panel_backdates_then_voids_and_restores`.
  - **Beleg:** Unit **1159 passed**, `ruff check .` + `ruff format --check .` clean;
    E2E **18 passed** (realer HA-Docker-Stack).

#### REQ-HOM-116 — Backup-Restore inkl. Teil-Restore und Dry-Run
- **Priorität:** P1 · **Aufwand:** L (5–7 Tage)
- **Status: Erledigt (Branch `feat/ux-p1`, 2026-10-26)** — umgesetzt und getestet;
  **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release).
- **Plan:** `docs/PLAN-UX-P1.md`, WS2
- **Anforderung:** Backups lassen sich validiert und kontrolliert zurückspielen —
  **Merge (Default) und Replace**, zusätzlich **Teil-Restore** nach Person,
  Datensatz (Getränke/Blutdruck/Wohlbefinden) und Zeitraum, immer mit
  **Dry-Run** und **Pre-Restore-Sicherheitsbackup**. Mehrere Personen werden über
  ein explizites **Personen-Mapping** zugeordnet; unbekannte Personen werden
  **nie stillschweigend angelegt**. V1-Backups bleiben lesbar, neuere Versionen
  werden klar abgelehnt.
- **Akzeptanzkriterien:**
  - [x] Restore ist ohne Datenverlust möglich; Dry-Run zeigt die Wahrheit und
    schreibt nichts — Planung HA-frei (`parse_backup_document`/`plan_restore`),
    Apply in genau einem Save. **Beleg:**
    `tests/test_restore.py::test_apply_dry_run_writes_nothing`.
  - [x] Replace ist auf den gewählten Scope begrenzt und doppelt bestätigt —
    Scope nach Person/Datensatz/Zeitraum, `REPLACE_CONFIRM` erzwungen.
    **Beleg:** `tests/test_restore.py::test_replace_full_person_uses_backup_lifetime`,
    `::test_replace_dataset_keeps_other_datasets`,
    `::test_replace_time_range_only_replaces_window`,
    `::test_replace_with_explicit_all_datasets_is_full_scope`,
    `::test_apply_replace_requires_confirm`.
  - [x] Unbekannte Personen werden nie stillschweigend angelegt (Mapping oder
    Fehler/Skip) — **Beleg:**
    `tests/test_restore.py::test_mapping_missing_person_is_an_error`,
    `::test_mapping_ambiguous_slug_is_an_error`,
    `::test_mapping_person_map_accepts_slug_and_source_id`,
    `::test_mapping_by_slug_case_insensitive`.
  - [x] V1-Backups funktionieren; kaputte/neuere Backups werden klar abgelehnt —
    v1 wird auf v4 migriert, unbekannte/zu neue Schemata und ungültige Dokumente
    werden mit `RestoreError` abgewiesen. **Beleg:**
    `tests/test_restore.py::test_apply_v1_backup_end_to_end`,
    `::test_parse_v1_migrates_entries_to_v4`,
    `::test_validate_rejects_invalid_documents`,
    `::test_parse_v2_without_schema_treats_entries_as_legacy`.
  - [x] Vor jedem echten Restore existiert ein Sicherheitsbackup —
    Pre-Restore-Backup im privaten Export-Verzeichnis.
    **Beleg:** `tests/test_restore.py::test_apply_writes_pre_restore_backup_and_audit_event`.
  - [x] Restore ist atomar (Rollback bei Fehler) und admin-only —
    In-Memory-Rollback bei Save-Fehler; Service/WS admin-gated.
    **Beleg:** `tests/test_restore.py::test_apply_rolls_back_in_memory_on_save_failure`,
    `tests/test_wave_a.py::test_restore_backup_service_rejects_non_admin`,
    `tests/test_ws_api.py::test_restore_backup_requires_admin`.
  - [x] Teil-Restore nach Person, Datensatz und Zeitraum —
    `tests/test_restore.py::test_person_filter_accepts_source_slug_source_id_and_target_id`,
    `::test_dataset_filter_limits_changes`,
    `::test_time_filter_is_inclusive_on_ts`.
  - [x] Backup **v2 inklusive Archiv** und Restore des Archivs —
    `tests/test_import_backup.py::test_build_backup_document_includes_archive_additively`,
    `::test_async_backup_includes_archive_store`,
    `tests/test_restore.py::test_parse_v2_keeps_archive`,
    `::test_merge_imports_archive_and_adds_lifetime`,
    `::test_apply_archive_replace_is_persisted`.
  - [x] Admin-Service, WebSocket-Kommando und Panel-/Admin-UI —
    Service `health_o_mat.restore_backup`, WS `health_o_mat/restore_backup`
    (Dry-Run + Apply), Admin-Maske im Panel.
    **Beleg:** `tests/test_wave_a.py::test_restore_backup_service_registered_with_schema`,
    `tests/test_ws_api.py::test_restore_backup_dry_run_returns_plan`,
    `::test_restore_backup_error_is_structured`,
    `tests/test_panel_js.py::test_req_hom_116_panel_restore_flow`.
  - **Beleg:** Unit **1159 passed**, `ruff check .` + `ruff format --check .` clean;
    E2E **18 passed** (realer HA-Docker-Stack).

#### REQ-HOM-117 — UI-Internationalisierung de/en über HA-Translations
- **Priorität:** P1 · **Aufwand:** L (4–6 Tage)
- **Status: Erledigt (Branch `feat/ux-p1`, 2026-10-26)** — umgesetzt und getestet;
  **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release).
- **Plan:** `docs/PLAN-UX-P1.md`, WS3
- **Anforderung:** Panel, Karte und Editor folgen der HA-Sprache — **nur
  HA-nativ de/en**, kein eigenes i18n-Framework. Die UI-Texte liegen als flache
  Schlüssel im von `hassfest` erlaubten `common`-Bereich und werden im Frontend
  über `frontend/get_translations` geladen (mit eingebetteter de/en-Fallback-Map,
  nie rohe Keys). **Entity- und Service-Übersetzungen bleiben unverändert**
  HA-nativ. Datum/Zahlen/relative Zeit laufen über `Intl`/`hass.locale`; ein
  Sprachwechsel zur Laufzeit rendert neu.
- **Akzeptanzkriterien:**
  - [x] Englische HA-Instanz zeigt englische UI; Deutsch bleibt vollständig —
    `common`-Translations in `translations/de.json`/`en.json`, Frontend-Loader
    über `frontend/get_translations`. **Beleg:**
    `tests_e2e/test_i18n_e2e.py::test_req_hom_117_panel_renders_english_labels`,
    `::test_req_hom_117_card_renders_english_labels`.
  - [x] Fehlende Übersetzung fällt sauber zurück und zeigt nie `ui_...`-Rohkeys —
    eingebettete de/en-Fallback-Map in Panel und Karte, Sprachwechsel rendert neu.
    **Beleg:** `tests/test_panel_js.py::test_req_hom_117_panel_translations_load_fallback_and_language_switch`,
    `tests/test_card_js.py::test_req_hom_117_card_inline_translations_and_language_switch`.
  - [x] `hassfest` bleibt grün (nur erlaubte `common`-Struktur) — flache
    Schlüssel im `common`-Bereich, Parität und Platzhalter geprüft. **Beleg:**
    `tests/test_translations.py::test_req_hom_117_common_keys_parity_and_non_empty`,
    `::test_req_hom_117_placeholders_match_between_languages`.
  - [x] Entity-/Service-Übersetzungen unverändert; Paritätstest de/en —
    `tests/test_translations.py::test_req_hom_107_key_tree_parity`,
    `::test_req_hom_117_every_js_key_exists_in_both_languages`.
  - [x] Keine nutzersichtbaren hartkodierten deutschen Strings in Render-Pfaden
    (Logs/Testdaten ausgenommen) — jeder im JS verwendete Key existiert in beiden
    Sprachen (`tests/test_translations.py::test_req_hom_117_every_js_key_exists_in_both_languages`).
  - [x] Sprachwechsel zur Laufzeit wird ohne Reload sichtbar (Neu-Rendern) —
    `tests/test_panel_js.py::test_req_hom_117_panel_translations_load_fallback_and_language_switch`,
    `tests/test_card_js.py::test_req_hom_117_card_inline_translations_and_language_switch`.
  - **Beleg:** Unit **1159 passed**, `ruff check .` + `ruff format --check .` clean;
    E2E **18 passed** (realer HA-Docker-Stack, inkl. `test_i18n_e2e.py` in en-US).

#### REQ-HOM-118 — Erinnerungen, Wochenbericht und Blueprints
- **Priorität:** P1 · **Aufwand:** M–L (5–7 Tage)
- **Status: Erledigt (Branch `feat/ux-p1`, 2026-10-26)** — umgesetzt und getestet;
  **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release).
- **Plan:** `docs/PLAN-UX-P1.md`, WS4
- **Anforderung:** Die Integration erinnert aktiv und liefert einen
  Wochenbericht. **Eingebaute Reminder** laufen über einen beliebigen
  `notify.*`-Service mit **Fallback `persistent_notification`** (Dedup pro Tag,
  Quiet Hours). Der **Wochenbericht wird ausschließlich als Notification**
  (Markdown) versendet — **keine Datei**. Erweiterbare Automationen stehen als
  **Blueprints** (Abend-Erinnerung, BD-Warnung, Wochenbericht) mit frei wählbarer
  Person bereit. Alle Einstellungen sind de/en, Defaults aus, ohne
  Setup-Blockade.
- **Akzeptanzkriterien:**
  - [x] Reminder feuern nur bei erfüllter Bedingung, zur richtigen Zeit, ohne
    Duplikate; Quiet Hours werden respektiert — Scheduler-Timer je Config-Entry,
    Dedup pro Tag, Quiet-Hours-Fenster inkl. Mitternachts-Rollover. **Beleg:**
    `tests/test_reminders.py::test_callback_dedup_same_day`,
    `::test_callback_sends_again_next_day`,
    `::test_callback_skips_quiet_hours`,
    `::test_quiet_hours_midnight_rollover`,
    `::test_setup_registers_both_timers`.
  - [x] Bedingungen abgedeckt: Ziel nicht erreicht, keine Buchung seit X Stunden,
    keine BD-Messung seit X Tagen, keine Wohlbefindens-Meldung seit X Tagen —
    `tests/test_reminders.py::test_reminder_due_goal_and_no_drink`,
    `::test_reminder_due_goal_reached_and_recent_drink`,
    `::test_reminder_due_bp_and_wellbeing_staleness`,
    `::test_reminder_due_voided_drink_does_not_count`.
  - [x] Wochenbericht als Service und optional geplant; Inhalt korrekt;
    Zustellung **nur als Notification** (keine Datei) —
    `tests/test_report.py::test_collect_weekly_metrics_core_numbers`,
    `::test_render_weekly_report_markdown_german_golden`,
    `::test_render_weekly_report_markdown_english`,
    `tests/test_wave_a.py::test_weekly_report_service_sends_one_notification_per_person`,
    `tests/test_reminders.py::test_weekly_callback_sends_report_and_dedups`.
  - [x] Zustellfehler sind sichtbar, aber nicht setup-kritisch — Log statt
    Setup-Abbruch, Fallback auf `persistent_notification`. **Beleg:**
    `tests/test_reminders.py::test_callback_error_is_swallowed`,
    `::test_setup_failure_never_raises`,
    `::test_send_notification_failing_notify_falls_back`.
  - [x] Blueprints sind importierbar und valide; Person frei wählbar — drei
    Blueprints (`evening_reminder`, `blood_pressure_warning`, `weekly_report`),
    Inputs dokumentiert und zweisprachig. **Beleg:**
    `tests/test_blueprints.py::test_blueprint_has_valid_structure`,
    `::test_blueprint_inputs_are_documented_and_bilingual`,
    `::test_weekly_report_blueprint_calls_the_registered_service`.
  - [x] Alle Einstellungen de/en; Defaults aus; keine Setup-Blockade —
    Options-Schritt „Benachrichtigungen" (Defaults alle aus), Timer nur bei
    aktivierter Option. **Beleg:**
    `tests/test_config_flow.py::test_notifications_step_defaults_are_all_off`,
    `tests/test_translations.py::test_m3d_notifications_options_step_documented_in_all_translations`,
    `tests/test_reminders.py::test_setup_disabled_registers_no_timer`.
  - [x] `notify.*`-Service mit Fallback `persistent_notification` —
    `tests/test_reminders.py::test_send_notification_prefers_configured_notify_service`,
    `::test_send_notification_falls_back_to_persistent`,
    `::test_send_notification_empty_service_uses_persistent`.
  - **Beleg:** Unit **1159 passed**, `ruff check .` + `ruff format --check .` clean;
    E2E **18 passed** (realer HA-Docker-Stack).

#### REQ-HOM-119 — Onboarding/Options-Wizard mit optionalen Schritten
- **Priorität:** P1 · **Aufwand:** M (3–4 Tage)
- **Status: Erledigt (Branch `feat/ux-p1`, 2026-10-26)** — umgesetzt und getestet;
  **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release).
- **Plan:** `docs/PLAN-UX-P1.md`, WS5
- **Anforderung:** Der Options-Flow wird ein **Menü mit optionalen Schritten**
  (Grundlagen · Getränke · Wohlbefinden · Benachrichtigungen · Zusammenfassung).
  Jeder Abschnitt ist überspringbar bzw. übernimmt **Defaults**; Änderungen werden
  vorgemerkt und erst in der **Zusammenfassung** gespeichert. Nicht angezeigte
  Optionen bleiben erhalten — **keine Datenverluste**, bestehende Entries
  funktionieren unverändert.
- **Akzeptanzkriterien:**
  - [x] Neuer Nutzer kann mit Defaults in ≤ 2 Schritten abschließen — Menü →
    „Defaults anwenden" springt direkt zur Zusammenfassung. **Beleg:**
    `tests/test_config_flow.py::test_defaults_step_sets_defaults_and_jumps_to_summary`,
    `::test_init_step_shows_menu_with_all_sections`.
  - [x] Jeder optionale Schritt ist überspringbar; Defaults werden angewandt —
    Skip kehrt ohne Änderung ins Menü zurück, Defaults überschreiben nur
    Default-Keys. **Beleg:**
    `tests/test_config_flow.py::test_basics_skip_returns_to_menu_without_changes`,
    `::test_drinks_skip_returns_to_menu_without_changes`,
    `::test_notifications_skip_returns_to_menu_without_changes`,
    `::test_defaults_do_not_drop_previous_pending_changes`.
  - [x] Bestehende Optionen (inkl. `wellbeing_confirm`) bleiben unverändert —
    Merge-Pfad erhält fremde/nicht angezeigte Options-Keys. **Beleg:**
    `tests/test_config_flow.py::test_summary_save_merges_pending_and_preserves_foreign_options`,
    `::test_full_flow_with_skipped_sections_keeps_existing_options`.
  - [x] Nicht angezeigte Options-Keys bleiben beim Speichern erhalten (Merge) —
    `tests/test_config_flow.py::test_summary_save_merges_pending_and_preserves_foreign_options`,
    `::test_defaults_flow_overwrites_default_keys_but_keeps_foreign_options`.
  - [x] Zusammenfassung vor dem Speichern; Abbrechen ändert nichts —
    `tests/test_config_flow.py::test_summary_shows_changed_keys_and_values`,
    `::test_summary_without_changes_shows_placeholder`,
    `::test_cancel_without_save_does_not_create_entry`.
  - [x] Bestehende Entries funktionieren unverändert —
    `tests/test_config_flow.py::test_summary_save_without_changes_keeps_options_identical`,
    `::test_full_flow_with_skipped_sections_keeps_existing_options`.
  - [x] Menü und Schritttexte de/en dokumentiert; README zeigt den Schnellstart
    („Schnellstart: Person anlegen, Defaults nutzen", Options-Wizard).
    **Beleg:** `tests/test_translations.py::test_m3e_options_menu_steps_documented_in_all_translations`,
    `::test_m3e_skip_documented_for_optional_sections`,
    `::test_m3e_summary_documents_changes_placeholder`,
    `::test_m3e_defaults_step_has_description_in_all_translations`.
  - **Beleg:** Unit **1159 passed**, `ruff check .` + `ruff format --check .` clean;
    E2E **18 passed** (realer HA-Docker-Stack).

#### REQ-HOM-120 — Rückdatierte Einträge (unbegrenzt)
- **Priorität:** P1 · **Aufwand:** M (3–4 Tage)
- **Status: Erledigt (Branch `feat/ux-p1`, 2026-10-26)** — umgesetzt und getestet;
  **Release 0.14.0 veröffentlicht (2026-10-26)** (Version-Bump/Tag/GitHub-Release).
- **Plan:** `docs/PLAN-UX-P1.md`, WS6
- **Anforderung:** Getränke, Blutdruck und Wohlbefinden lassen sich mit
  **beliebig weit zurückliegendem Datum/Zeitpunkt** erfassen — **keine
  Zukunft**. Der Erfassungszeitpunkt (`created_at`) wird getrennt vom
  Mess-/Buchungszeitpunkt (`ts`) gespeichert; alle Tages-/Wochen-/Streak-Aggregate
  und Reports verwenden `ts`. **Undo** bezieht sich auf den **zuletzt erfassten**
  Eintrag (Insertion Order), nicht auf den zeitlich größten `ts`.
- **Akzeptanzkriterien:**
  - [x] Rückdatieren funktioniert für alle drei Datentypen, unbegrenzt zurück —
    Service- und WS-Parameter `ts` für Getränk, Blutdruck und Wohlbefinden.
    **Beleg:** `tests/test_wave_a.py::test_req_hom_120_add_drink_service_accepts_ts`,
    `::test_req_hom_120_add_blood_pressure_service_accepts_ts`,
    `::test_req_hom_120_set_wellbeing_service_accepts_ts`,
    `tests/test_ws_api.py::test_req_hom_120_book_drink_sends_backdated_ts`,
    `::test_req_hom_120_save_measurement_sends_backdated_ts`,
    `::test_req_hom_120_set_wellbeing_sends_backdated_ts`.
  - [x] Zukunft wird verständlich abgelehnt — Parser mit Toleranz, Services/WS/
    Panel/Karte validieren und lehnen ab. **Beleg:**
    `tests/test_logic.py::test_req_hom_120_parse_entry_timestamp_rejects_future_with_tolerance`,
    `tests/test_wave_a.py::test_req_hom_120_services_reject_invalid_ts`,
    `tests/test_ws_api.py::test_req_hom_120_ws_rejects_invalid_ts`,
    `tests/test_panel_js.py::test_req_hom_120_panel_sends_ts_and_validates_future`,
    `tests/test_card_js.py::test_req_hom_120_card_sends_ts_and_validates_future`.
  - [x] `created_at` (Erfassung) und `ts` (Messung) sind getrennt gespeichert —
    Store-v4-Felder je Eintrag. **Beleg:**
    `tests/test_store.py::test_add_drink_sets_v4_fields`,
    `::test_add_reading_and_set_wellbeing_set_v4_fields`,
    `tests/test_logic.py::test_req_hom_120_parse_entry_timestamp_accepts_z_and_offsets`.
  - [x] Aggregate, Charts und Reports verwenden den gewählten Zeitpunkt (`ts`) —
    Wohlbefinden-Chronologie/Spiegel folgt `ts`, nicht der Erfassungsreihenfolge.
    **Beleg:** `tests/test_store.py::test_req_hom_120_backdated_wellbeing_current_follows_ts_not_capture_order`,
    `::test_req_hom_120_legacy_mirrors_follow_chronology_after_rebuild`,
    `tests/test_report.py::test_collect_weekly_metrics_ignores_invalid_and_future_timestamps`.
  - [x] Undo entfernt den zuletzt **erfassten**, nicht den zeitlich letzten
    Eintrag; Semantik dokumentiert und getestet —
    `tests/test_store.py::test_req_hom_120_remove_last_wellbeing_uses_capture_order`,
    `::test_req_hom_120_wellbeing_sort_tiebreak_is_created_at_then_insertion`.
  - [x] Ungültige/naive Zeitstempel werden klar abgelehnt bzw. dokumentiert lokal
    interpretiert — **Beleg:**
    `tests/test_logic.py::test_req_hom_120_parse_entry_timestamp_naive_is_local_time`,
    `::test_req_hom_120_parse_entry_timestamp_rejects_garbage`,
    `::test_req_hom_120_parse_entry_timestamp_rejects_too_old_values`,
    `::test_req_hom_120_parse_entry_timestamp_defaults_to_local_reference`.
  - [x] UI bleibt mobil bedienbar; de/en — Panel-/Karten-Zeitfelder mit
    Schnellbuttons, relative-dann-absolute Zeitlabels.
    **Beleg:** `tests/test_panel_js.py::test_req_hom_120_panel_views_render_ts_fields_and_quick_buttons`,
    `::test_req_hom_120_panel_entry_time_is_relative_then_absolute`,
    `tests/test_card_js.py::test_req_hom_120_card_renders_ts_fields_in_all_three_blocks`,
    `::test_req_hom_120_card_payloads_carry_ts`,
    `tests_e2e/test_history_e2e.py::test_req_hom_115_120_panel_backdates_then_voids_and_restores`.
  - **Beleg:** Unit **1159 passed**, `ruff check .` + `ruff format --check .` clean;
    E2E **18 passed** (realer HA-Docker-Stack).

#### REQ-HOM-121 — Wohlbefinden-Zahleneingabe als Number-Entity
- **Priorität:** P2 · **Aufwand:** S
- **Status: Erledigt (Branch `feat/wellbeing-number-entity`, 2026-10-26)** —
  umgesetzt und getestet; **Release 0.15.0 veröffentlicht (2026-10-26)**.
- **Anforderung:** Das Wohlbefinden lässt sich nicht nur über den Select
  (Status-Dropdown) und die Melden-Buttons setzen, sondern auch über eine
  **Number-Entity mit der Score-Skala 1 … N** (N = Anzahl der
  `WELLBEING_STATES`). Die Eingabe bildet den Score über
  `logic.wellbeing_key_for_score` auf den Status-Key ab und meldet ihn über
  denselben Store-Pfad wie Select/Buttons — Verlauf, Score-Sensor und
  Wellbeing-Chronologie bleiben damit konsistent. Die Entity folgt dem
  `areas`-Schalter `wellbeing` (kein Entity bei deaktiviertem Bereich).
- **Akzeptanzkriterien:**
  - [x] Number-Entity `number.…_wellbeing_input` mit `min=1`, `max=N`,
    `step=1`, `mode=BOX`; `native_value` ist der aktuelle Score (bzw.
    `unknown` ohne Meldung). **Beleg:**
    `tests/test_number.py::test_wellbeing_input_native_value_maps_status_to_score`,
    `::test_wellbeing_input_native_value_is_none_without_status`,
    `::test_wellbeing_input_attributes_and_translation_key`.
  - [x] Eine Eingabe meldet den zugehörigen Status über `store.set_wellbeing`
    (inkl. Audit-Limit); ungültige Scores werden ignoriert. **Beleg:**
    `tests/test_number.py::test_wellbeing_input_apply_maps_score_to_status_and_reports`,
    `::test_wellbeing_input_apply_ignores_invalid_score`.
  - [x] Bereichs-Filter: `wellbeing: false` erzeugt keine Number-Entity;
    bestehende Entries ohne `areas` behalten sie. **Beleg:**
    `tests/test_number.py::test_number_setup_wellbeing_disabled_creates_no_wellbeing_number`,
    `::test_number_setup_old_entry_without_options_has_all_areas`.
  - [x] de/en-Übersetzungen (Name „Wohlbefinden-Eingabe" / „Wellbeing input")
    und README/Entity-Tabelle aktualisiert.

#### REQ-HOM-122 — Laborwerte (Blutwerte) als vierte Datendomäne
- **Priorität:** P2 · **Aufwand:** L
- **Status: Erledigt (Branch `feat/lab-values`, 2026-10-31)** — umgesetzt und
  getestet; **Release 0.16.0 veröffentlicht** (`CHANGELOG.md` §[0.16.0],
  `docs/RELEASE-NOTES-0.16.0.md`).
- **Anforderung:** Vierte Datendomäne neben Trinken/Blutdruck/Wohlbefinden:
  Laborwerte in 9 medizinischen Kategorien (Leber, Niere, Elektrolyte, Lipide,
  Schilddrüse, Blutbild, Entzündung, Verdauung, Medikamentenspiegel) +
  „Sonstige" für Custom-Marker. 29 Katalog-Marker mit Default-Referenzbereichen
  (typische Erwachsenen-Richtwerte, keine klinische Norm, Vision §4.2),
  per-Person Referenzbereich-Overrides, Kategorie-Sichtbarkeit, deutsche
  Namens-Aliase (GPT/GOT/Gamma-GT), bidirektionale Einheiten-Konvertierung
  (Katalog + genau ein Alt-Unit-Paar pro Custom-Marker), optionale
  `report_ref` (Link/ID des Laborberichts, rein referenzierend). Zwei neue
  Services (`add_lab_value`, `remove_last_lab_value`), ein Sensor je Marker +
  ein Warn-Binary-Sensor je Kategorie, Admin-UI-Abschnitt, eigene
  Lovelace-Card (`health-o-mat-labs-card`), Panel-Tab mit
  Kategorie-Swipe-Leiste, Overview-Tile-Zeile, vollständige
  Backup/Restore/Export/Import-Integration (Backup v3, Restore-Dataset
  `lab_values`, CSV `lab_values.csv`). Store Schema v4 → v5
  (`lab_readings[]`). Über den ursprünglichen Plan hinaus mitgeliefert:
  `areas.labs` inkl. Toggle im Config-Flow und Admin-Area-Checkbox im Panel,
  `lab_values`-Datensatz in Service-Schemata/WS-Export/UI-Selector,
  zweisprachige Katalog-Namen (`name_de`/`name_en`) sowie Panel-CSS für die
  Lab-UI.
- **Akzeptanzkriterien:**
  - [x] 9 Katalog-Kategorien + „Sonstige", 29 Katalog-Marker mit Referenzbereichen
  - [x] Custom-Marker pro Person (eigene Kategorie/Einheit/Referenz, optional 1 Alt-Unit-Paar)
  - [x] Bidirektionale Einheiten-Konvertierung, kanonische Speicherung, Original als `reported_value`/`reported_unit`
  - [x] `add_lab_value`/`remove_last_lab_value` Services inkl. Alias-Auflösung, `unknown_marker`/`unit_required`/`unsupported_unit`-Validierung
  - [x] Sensor je Marker, Warn-Binary-Sensor je Kategorie, `areas.labs`-Schalter
  - [x] Admin-UI: Referenzbereich-Overrides, Kategorien ausblenden, Custom-Marker-Formular, Feedback-Link
  - [x] Lovelace-Card `health-o-mat-labs-card` + Panel-Tab + Overview-Tile-Zeile
  - [x] Backup v3, Restore-Dataset `lab_values` inkl. Custom-Marker-Merge + Validierung, CSV-Export/-Import
  - [x] Medizin-Disclaimer in Card/Panel/README (Vision §4.2)
  - **Belege:** `tests/test_logic.py`, `tests/test_store.py`,
    `tests/test_lab_services.py`, `tests/test_sensor.py`,
    `tests/test_binary_sensor.py`, `tests/test_ws_api.py`,
    `tests/test_panel_js.py`, `tests/test_card_js.py`, `tests/test_restore.py`,
    `tests/test_import_backup.py`, `tests/test_translations.py`,
    `tests/test_frontend.py`, `tests/test_areas.py`,
    `tests/test_config_flow.py` (alle `test_req_hom_122_*` bzw. die
    Lab-Bereichs-Toggle-Fälle) sowie `tests_e2e/test_lab_values_e2e.py`.
    **Messwerte:** `pytest -q` → **1395 passed** (0 failed, 1 vorbestehende
    DeprecationWarning); E2E `tests_e2e/` → **19 passed** (0 failed);
    `ruff check .` clean, `ruff format --check .` → 63 Dateien formatiert.
- **Anmerkung (bewusste Scope-Entscheidung v1, dokumentierte Grenzen NB-4/NB-6):**
  - **Retention/Archiv gilt nicht für Laborwerte:** `_apply_retention` und
    `restore.py` umfassen ausschließlich `drinks`/`readings`; `lab_readings`
    wächst daher unbegrenzt und bleibt vollständig erhalten. Die Admin-Option
    „Aufbewahrung" (`retention_months`) bezieht sich nur auf Getränke und
    Blutdruckmessungen.
  - **Unbekannter Marker im Restore:** Abweichend von Spec §8 bricht der Restore
    nicht ab — der betroffene Record wird mit einer Warnung übersprungen, der
    `errors`-Zähler erhöht sich, der Restore läuft weiter.
    `merge_lab_custom_markers` arbeitet **first-wins** pro `key`: bei mehreren
    Quellen mit demselben Custom-Marker-Key gewinnt die erste Definition (inkl.
    `unit`/`alt_unit`), spätere abweichende Definitionen werden ignoriert.

#### REQ-HOM-123 — Batch-Check-in eines Laborberichts (`add_lab_report`)
- **Priorität:** P2 · **Aufwand:** L
- **Status: Umgesetzt (2026-11-01, Branch `feat/lab-batch-visibility`)** —
  Akzeptanzkriterien erfüllt; Belege am Kapitelende.
- **Spec:** `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§2 Service-Vertrag, §2.3 Zeilen-Form, §2.4 Fehlervertrag, §2.5
  Fehlercodes/Reihenfolge, §2.6 Duplikate, §2.7/§2.8 Store und Audit, §3
  WS-Vertrag, §6 Mehrzeilen-Dialog, §11 Akzeptanzkriterien, §13 Risiken)
- **Bezug:** Erweiterung zu **REQ-HOM-122**; kein neues Datenmodell
  (Store-Schema bleibt v5, `unique_id`s unverändert, Backup/Restore/CSV
  unberührt).
- **Anforderung:** Ein Laborbefund ist als **ein Vorgang** erfassbar statt als
  N Einzelaufrufe: Service `health_o_mat.add_lab_report` und WS-Kommando
  `health_o_mat/add_lab_report` nehmen eine Liste von Zeilen
  (`{marker, value, unit}`) mit **einem gemeinsamen** `ts` und **einer**
  `report_ref` entgegen (kein Per-Zeile-`ts`, kein `batch_id`). Eine
  **Teilmenge ist erlaubt** (leere Zeilen werden ignoriert), jede befüllte
  Zeile muss valide sein — **alles-oder-nichts**: ein Fehler hinterlässt weder
  Lesungen noch Audit-Einträge. Ein **Duplikat** desselben aufgelösten Markers
  im Batch ist ein **Fehler** (`duplicate_marker`, Alias-Kollision zählt), kein
  „last wins". Die Limits sind gestuft: **60** Zeilen im UI-Dialog (Soft-Cap)
  und **200** befüllte Zeilen als Server-Hartgrenze. Fehler werden
  **strukturiert** als `{code, params, message}` geliefert (Service:
  `ServiceValidationError(message)`; WS: Ergebnis-Envelope mit
  `{ok: false, error}` — `send_error` bleibt Transport-/Entry-Fehlern
  vorbehalten). Der Vorgang erzeugt genau **einen** Store-Write, **einen**
  Coordinator-Refresh und **einen** Audit-Eintrag (`lab_values_added`, ohne
  `report_ref`). Card und Panel bieten dazu einen Mehrzeilen-Dialog mit
  Hybrid-Füllung („Alle sichtbaren Marker", „Zuletzt verwendete Marker") und
  einem Einheiten-Dropdown je Zeile (kanonisch + `alt_units` + Freitext);
  `add_lab_value` bleibt der schnelle Tagespfad und wird mit demselben
  Zahlen-Helper **`NaN`/`inf`-gehärtet** (`invalid_value` statt stilles
  Speichern).
- **Akzeptanzkriterien:**
  - [x] Service: YAML-Beispiel aus §2.11 → `lab_readings` wächst um **4**
    Einträge, alle mit demselben `ts`/`report_ref`; der Service gibt **nichts**
    zurück.
  - [x] WS: derselbe Bericht liefert `{"ok": true, "written": 4, "ts": …}`.
  - [x] Ungültige Zeile 3 (unbekannter Marker) → Service:
    `ServiceValidationError` mit `Zeile 3 (kreatinin): unknown_marker`; WS:
    `{"ok": false, "error": {"code": "unknown_marker", "params": {"row": 3,
    "marker": "kreatinin"}}}`; `lab_readings` **und** `audit_log` unverändert.
  - [x] Zeilennummer = Originalzeile inkl. Leerzeilen (Leerzeile in Position 2
    → Fehler in Zeile 3 meldet `row: 3`).
  - [x] Leerzeilen werden ignoriert: 3 Zeilen, davon 1 leer bzw. `{}` → 2
    Werte, kein Fehler.
  - [x] Fehlercodes in genau dieser Reihenfolge: `invalid_ts`, `empty_report`,
    `too_many_rows` (201 befüllte Zeilen, `limit: 200`), `unknown_marker`,
    `unit_required`, `invalid_value`, `unsupported_unit`, `duplicate_marker`.
  - [x] Personenauflösung **vor** `invalid_ts`: unbekannte Person + kaputter
    `ts` → Entry-Fehler.
  - [x] `gpt` + `alt` im selben Batch → `duplicate_marker` mit `first_row`.
  - [x] Genau **ein** `_async_save`, **ein** `signal_refresh`, **ein**
    Audit-Eintrag `lab_values_added` (`count`, `marker_keys`/`reading_ids`
    ≤ 20, `created_at`, kein `report_ref`).
  - [x] `add_lab_value` mit `NaN`/`inf` → `invalid_value` (**Fixed**, gleicher
    Helper).
  - [x] Dialog: Start 1 leere Zeile, **60er**-Cap, Knöpfe „Alle sichtbaren
    Marker anlegen" und „Zuletzt verwendete Marker anlegen" (dedupe, Cap
    beachtet), Einheiten-Dropdown je Zeile mit kanonisch + `alt_units` +
    Freitext.
- **Belege:** `tests/test_logic.py::test_req_hom_123_*` (u. a.
  `test_req_hom_123_validate_rows_converts_and_keeps_reported_values`,
  `::test_req_hom_123_validate_rows_reports_alias_duplicate_with_first_row`,
  `::test_req_hom_123_validate_rows_rejects_more_than_200_filled_rows`),
  `tests/test_store.py::test_req_hom_123_add_lab_readings_*` (ein Save, ein
  Audit, Detail-Cap 20, Rollback),
  `tests/test_lab_services.py::test_req_hom_123_*` (Service-Vertrag,
  Leerzeilen, Personenauflösung vor `ts`, `NaN`/`inf`),
  `tests/test_ws_api.py::test_req_hom_123_*` (Envelope, strukturierte Fehler,
  `panel_data`), `tests/test_card_js.py::test_req_hom_123_*`,
  `tests/test_panel_js.py::test_req_hom_123_*`,
  `tests/test_translations.py` (Service-Parität); E2E:
  `tests_e2e/test_lab_values_e2e.py::test_req_hom_123_lab_report_dialog_writes_and_rejects_duplicates`,
  `::test_req_hom_123_hybrid_button_prefills_visible_markers`.

#### REQ-HOM-124 — Umrechnungen in der Admin-UI sichtbar
- **Priorität:** P2 · **Aufwand:** S–M
- **Status: Umgesetzt (2026-11-01, Branch `feat/lab-batch-visibility`)** —
  Akzeptanzkriterien erfüllt; Belege am Kapitelende.
- **Spec:** `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§7 Admin-UI, §11 Akzeptanzkriterien)
- **Bezug:** Erweiterung zu **REQ-HOM-122** (Admin-UI der Laborwerte, Katalog
  und Custom-Marker); rein additive Anzeige.
- **Anforderung:** Die in den Laborwert-Markern hinterlegten
  Einheiten-Umrechnungen sind in der Admin-Referenztabelle **sichtbar**: je
  Alt-Einheit-Paar die Richtung `{Alt-Einheit} × {Faktor} → {kanonische
  Einheit}`, der Faktor **locale-fähig** formatiert (immer über
  `formatNumber`/`Intl.NumberFormat`, kein hartkodiertes Trennzeichen, keine
  String-Konkatenation des Rohwerts), leeres Alt-Einheiten-Paar → `—`. Marker
  mit verpflichtender Einheitenangabe tragen ein Badge „Einheit Pflicht".
  Optional (Nice-to-have) zeigt die Custom-Marker-Zeile zusätzlich ihren
  Faktor — ebenfalls locale-fähig über denselben Formatter. Keine neue
  Server-API — die Werte stammen aus dem bereits gelieferten Katalog
  (`settings.lab_catalog`).
- **Akzeptanzkriterien:**
  - [x] Katalog-Tabelle zeigt für `creatinine` mit **Systemsprache DE**
    `mg/dL × 88,4 → µmol/L` und mit **EN** `mg/dL × 88.4 → µmol/L` (Test setzt
    die Sprache explizit; Faktor kommt aus `formatNumber`, kein hartkodiertes
    Trennzeichen).
  - [x] Marker mit leerem `alt_units` zeigen `—`.
  - [x] `urine_protein_creatinine_ratio` zeigt Badge „Einheit Pflicht" +
    Alt-Einheit.
  - [x] Kein neuer WS-Request/keine API-Änderung (Werte stammen aus
    `settings.lab_catalog`).
  - [x] Neue Keys in `strings.json`/`de`/`en` und in `_REQ_HOM_122_UI_KEYS`.
  - [x] (Nice-to-have) Custom-Marker-Zeile zeigt
    `alt: <Einh.> × {formatNumber(factor)}` (locale-fähig).
- **Belege:** `tests/test_panel_js.py::test_req_hom_124_admin_conversion_column_is_locale_aware`,
  `::test_req_hom_124_admin_conversion_uses_format_number`;
  `tests/test_translations.py::test_req_hom_122_common_ui_keys_exist_in_all_three_files`
  deckt `ui_admin_lab_conversion`, `ui_admin_lab_conversion_required` und
  `ui_admin_lab_conversion_none` in Master/de/en ab; E2E:
  `tests_e2e/test_lab_values_e2e.py::test_req_hom_124_admin_conversion_column_visible`.

#### REQ-HOM-125 — Medizin-Hinweis im Panel-Lab-Tab
- **Priorität:** P2 · **Aufwand:** S
- **Status: Umgesetzt (2026-11-01, Branch `feat/lab-batch-visibility`)** —
  Akzeptanzkriterien erfüllt; Belege am Kapitelende.
- **Spec:** `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§7.4 Disclaimer-Schalter, §8 Medizin-Hinweis im Panel, §11
  Akzeptanzkriterien)
- **Bezug:** Präzisiert das Kriterium „Medizin-Disclaimer in Card/Panel/README"
  aus **REQ-HOM-122** für den Panel-Lab-Tab, ohne REQ-HOM-122 rückwirkend
  umzuformulieren.
- **Anforderung:** Der Panel-Tab „Laborwerte" trägt einen **kontextbezogenen
  Medizin-Hinweis** mit demselben Wortlaut wie die Labs-Card (deutsch exakt
  gleich, englische Fassung sinngemäß), sichtbar **oberhalb** der
  Kategorie-Leiste und **für alle Nutzer** — ohne Admin-Rechte und ohne
  `get_settings`-Aufruf. Der Hinweis ist **abschaltbar** über die
  Admin-Checkbox „Medizin-Hinweis im Panel ausblenden", die die Option
  `lab_hide_panel_disclaimer` (bool, Default `false` = sichtbar) über den
  bestehenden strikten Settings-Pfad schreibt; der Lab-Tab liest den Zustand
  ausschließlich aus `panel_data.lab_hide_panel_disclaimer` (nicht aus
  `_settings`). Der Hinweis erscheint **auch im Leerfall**; sind alle
  Kategorien ausgeblendet, lautet der Leerzustand „Alle Kategorien
  ausgeblendet". Der Karten-Disclaimer wird in dieser Erweiterung über den Key
  `ui_card_lab_disclaimer` lokalisiert (de wortgleich zum bisherigen Text, en
  übersetzt, folgt `setCardLanguage`); der übrige Kartentext bleibt deutsch.
  Die Stilklasse `.labs-disclaimer` wird für das Panel in `PANEL_CSS`
  definiert (gleiche Optik, getrennte Stylesheets). Die Option landet in
  `backup.lab_options` und in der Diagnostics-Redaktionsliste.
- **Akzeptanzkriterien:**
  - [x] Lab-Tab zeigt den Hinweis ohne Admin-Rechte und **ohne**
    `get_settings`; Quelle ist `panel_data.lab_hide_panel_disclaimer`.
  - [x] Hinweis ist **auch im Leerfall** sichtbar (alle Kategorien
    ausgeblendet) und der Leerzustand textet „Alle Kategorien ausgeblendet".
  - [x] Admin-Checkbox „Medizin-Hinweis im Panel ausblenden" schreibt
    `lab_hide_panel_disclaimer`; nach `true` ist der Hinweis im Tab weg, nach
    `false` wieder da (ohne Reload-Sonderweg).
  - [x] Statischer JS-Test: Lab-Tab-Quelle referenziert weder `_settings` noch
    `isAdmin`.
  - [x] Karten-Disclaimer nutzt `ui_card_lab_disclaimer` (de wortgleich zum
    bisherigen Text, en übersetzt) und folgt `setCardLanguage`; Paritätstest
    grün.
  - [x] `.labs-disclaimer` in `PANEL_CSS` definiert.
  - [x] `lab_hide_panel_disclaimer` in Backup und Diagnostics-Redaktion.
- **Belege:** `tests/test_panel_js.py::test_req_hom_125_*` (Disclaimer vor dem
  Leerzustand, „Alle Kategorien ausgeblendet", kein `_settings`/`isAdmin`,
  `.labs-disclaimer` in `PANEL_CSS`, Admin-Checkbox),
  `tests/test_ws_api.py::test_req_hom_125_*` (`panel_data`-Flag, Settings
  akzeptiert/lehnt Nicht-Boolean ab),
  `tests/test_card_js.py::test_req_hom_125_*` (lokalisierter Disclaimer,
  Sprachwechsel, Parität), `tests/test_import_backup.py::test_req_hom_129_backup_collects_lab_retention_and_disclaimer`,
  `tests/test_diagnostics.py::test_req_hom_129_redacts_new_lab_options_as_counts_only`;
  E2E:
  `tests_e2e/test_lab_values_e2e.py::test_req_hom_125_panel_disclaimer_visibility_and_empty_state`.

#### REQ-HOM-126 — Beispiel-Dashboard für die Labs-Card
- **Priorität:** P3 · **Aufwand:** S
- **Status: Umgesetzt (2026-11-01, Branch `feat/lab-batch-visibility`)** —
  Akzeptanzkriterien erfüllt; Belege am Kapitelende.
- **Spec:** `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§9 Beispiel-Dashboard, §9.1 Testanpassung, §11 Akzeptanzkriterien)
- **Bezug:** Erweiterung zu **REQ-HOM-122** (Labs-Card); reine
  Dokumentations-/Beispiel-Anforderung ohne Produktcode-Änderung.
- **Anforderung:** Ein kopierbares Beispiel-Dashboard für die Laborwerte-Karte
  liegt unter `examples/dashboard-labs-card.yaml` (Kommentar-Kopf,
  Import-Hinweis, mehrere Ansichten), ist im README verlinkt und besteht die
  bestehende Dashboard-Sammelprüfung der Tests **ohne** Ausnahme-Regel für die
  neue Datei. Das Beispiel referenziert keine Entities (die Karte liest den
  Panel-Payload) und nutzt ausschließlich die von der Karte unterstützten
  Konfigurationsschlüssel; ein aktiver Personenfilter auf eine nicht
  existierende Person wird vermieden (auskommentiert) und im README erläutert.
- **Akzeptanzkriterien:**
  - [x] `examples/dashboard-labs-card.yaml` existiert, parst, nutzt nur
    `custom:health-o-mat-labs-card`-Keys aus `LABS_CARD_KEYS`.
  - [x] `pytest tests/test_dashboards.py` grün ohne Ausnahme-Regel für die neue
    Datei.
  - [x] README listet das neue Beispiel.
- **Belege:** `tests/test_dashboards.py::test_req_hom_126_labs_card_example_exists_and_uses_only_labs_keys`
  (zwei Ansichten, ausschließlich `LABS_CARD_KEYS`, Sammelprüfung ohne
  Ausnahme-Regel für die neue Datei); das README verlinkt
  `examples/dashboard-labs-card.yaml`; E2E:
  `tests_e2e/test_lab_values_e2e.py::test_req_hom_126_labs_card_example_dashboard_renders`.

#### REQ-HOM-127 — Fehlercode-/i18n-Umbau der bestehenden Pfade (eigener Plan)
- **Priorität:** P2 · **Aufwand:** M–L
- **Status: Umgesetzt und mit `0.21.0` veröffentlicht (2026-11-04)** — Akzeptanzkriterien
  erfüllt; Belege am Kapitelende. Separat von
  der Batch-Erweiterung (REQ-HOM-123…129) mit eigenem Konzept und Plan.
- **Spec:** `docs/superpowers/specs/2026-11-03-error-contract-design.md`
  (Vertrag §4/§5, Kanäle §5.2–5.5, Client-Lokalisierung §5.6, Frontend §7.5,
  Relais-Pflicht §7.7, Akzeptanzkriterien §11); Ursprung:
  `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§2.4 Fehlervertrag, §3.3 Gemeinsame Regeln, §11 Akzeptanzkriterien, §14
  Offene Punkte)
- **Plan:** `docs/superpowers/plans/2026-11-03-error-contract.md`
- **Bezug:** Die Batch-Erweiterung liefert nur das Referenzformat
  (`{code, params}`) und die Werte-Tabelle; die Migration der **bestehenden**
  Services/WS-Fehler ist ausdrücklich nicht Teil dieses Konzepts.
- **Anforderung:** Der Server liefert Fehler **strukturiert** als
  `{code, params}`; die UI lokalisiert die Meldungstexte. Die **bestehenden**
  Services und WS-Kommandos werden von Prosa/`send_error` auf dieses
  code-only/strukturierte Format migriert. Umsetzung und Reihenfolge gehören in
  einen eigenen Plan (Planner-Konvention), nicht in diese Erweiterung.
- **Akzeptanzkriterien:**
  - [x] Bestehende Services/WS-Fehler sind auf code-only/strukturiert
    (`{code, params}`) migriert; die Meldungstexte werden lokalisiert
    (35-Code-Katalog `errors.ERROR_SPECS`, 29 Service- und 32 WS-Fehlerstellen,
    `exceptions`-Übersetzungen de/en).
  - [x] Der Batch-Pfad bleibt beim Referenzformat (`{code, params, message}`,
    **ohne** `translation_*`); die Batch-Spec liefert dafür nur das
    Referenzformat (§2.4) und die Werte-Tabelle.
- **Belege:**
  - **Katalog:** `custom_components/health_o_mat/logic.py` —
    `ERROR_SPECS` mit **35 Codes** (`params`, `template`, `row_template`) plus
    `RAW_ECHO_CODES`; `build_error` liefert sprachneutrale `message`-Templates.
    HA-Projektion ausschließlich in `errors.py` (`validation_error`,
    `send_ws_error`, `relay_error`); Invariante `code == translation_key`.
  - **Migrierte Stellen:** **29 Service-** und **32 WS-Fehlerstellen** nutzen
    den Katalog; **4 Relais-Stellen** (`export_failed`, `backup_failed`,
    `import_failed`, `restore_failed`) reichen `translation_domain`/
    `translation_key`/`translation_placeholders` durch, statt die Meldung zu
    verlieren.
  - **Übersetzungen:** **35 `exceptions`-Einträge** in `strings.json` sowie
    `translations/de.json`/`translations/en.json` mit **identischen
    Platzhalter-Sets** je Code.
  - **Batch unverändert:** Envelope bleibt `{code, params, message}` — **keine**
    `translation_*`-Keys; die Lokalisierung erfolgt clientseitig aus `code` +
    `params` (Konzept §5.4).
  - **Frontend löst per Code auf:** `translation_key || code` hat Vorrang vor
    `message`, Platzhalter aus `translation_placeholders || params`; unbekannter
    Code fällt auf `message`, dann auf den Code zurück (nie leer, nie roher
    `ui_…`-Key). Ergänzter Key: `ui_panel_lab_report_row_hint` in Master/de/en.
  - **Tests:** `pytest -q` → **1865 passed**; `ruff check .` clean,
    `compileall` OK. E2E `tests_e2e/` → **73 passed** auf dem Compose-Stack
    (Port 8124), inkl. lokalisierter Darstellung de/en, Unknown-Code-Fallback
    und Batch-Envelope ohne `translation_*`.
  - **Bewusst nicht migriert** (Konzept §7.6): Entity-Aktionen in `button.py`/
    `text.py` (kein Service-/WS-Aufruf) — Folgekandidat ohne eigene REQ.
  - **Release:** mit `0.21.0` veröffentlicht (2026-11-04, Tag `v0.21.0`,
    `manifest.json` = `0.21.0`, echtes GitHub-Release).

#### REQ-HOM-128 — Batch-Undo (`remove_lab_report`)
- **Priorität:** P2 · **Aufwand:** S–M
- **Status: Umgesetzt (2026-11-01, Branch `feat/lab-batch-visibility`)** —
  Akzeptanzkriterien erfüllt; Belege am Kapitelende.
- **Spec:** `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§2.13 Service-Vertrag, §2.9 Audit-Log, §3.2 WS-Kommando, §6.5 UI-Aktion,
  §11 Akzeptanzkriterien, §13 Risiken)
- **Bezug:** Erweiterung zu **REQ-HOM-122**; Gegenstück zu **REQ-HOM-123**
  (ein Bericht = ein Vorgang). Kein neues Datenmodell, kein `batch_id`.
- **Anforderung:** Ein versehentlich erfasster Laborbericht ist in **einem
  Schritt** verwerfbar: Service `health_o_mat.remove_lab_report` (und
  WS-Kommando `health_o_mat/remove_lab_report`) voidet **alle aktiven** Werte
  desselben `ts` — mit gesetztem `report_ref` nur die passenden. Voiden bedeutet
  `voided_at`/`voided_by`/`void_reason = "report_discarded"` setzen (kein
  Hard-Delete). Der Zeitvergleich läuft über den **Instant** (Offset-Varianten
  derselben Zeit treffen). Card und Panel bieten die Aktion „Diesen Bericht
  verwerfen" nur bei aktivem `labs.last_report` und mit Sicherheitsabfrage;
  Wiederherstellung erfolgt einzeln über den bestehenden `restore_entry`
  (`kind: lab_values`) — kein Gruppen-Restore.
- **Akzeptanzkriterien:**
  - [x] Service `remove_lab_report` mit `ts` (Pflicht) + `report_ref` (optional)
    voidet **alle** aktiven Werte dieses Zeitpunkts (mit `report_ref`: nur
    passende).
  - [x] Grenzfall dokumentiert + getestet: ohne `report_ref` werden bei
    mehreren Berichten mit identischem `ts` **alle** verworfen; mit
    `report_ref` nur der passende.
  - [x] Zeitvergleich über Instant (Offset-Varianten derselben Zeit treffen).
  - [x] Kein Treffer → `no_active_report`; ungültiges `ts` → `invalid_ts`.
  - [x] Ein Audit-Eintrag `lab_report_voided` (`count`, `reading_ids` ≤ 20,
    `created_at`), `void_reason = "report_discarded"`, ein Save, Rollback bei
    Save-Fehler.
  - [x] UI: „Diesen Bericht verwerfen" nur bei aktivem `labs.last_report`, mit
    Sicherheitsabfrage; nach Erfolg verschwindet die Aktion nach Refresh.
  - [x] Wiederherstellung einzeln über `restore_entry` (`kind: lab_values`)
    funktioniert.
- **Belege:** `tests/test_logic.py::test_req_hom_128_lab_report_matches_*`
  (Instant-Vergleich, `report_ref`-Filter, kaputte/fehlende `ts`),
  `tests/test_store.py::test_req_hom_128_void_lab_report_*` (nur passender
  Instant, ohne Ref alle, ein Audit, kein Write ohne Treffer, Rollback),
  `tests/test_lab_services.py::test_req_hom_128_*` (Service-Vertrag,
  `no_active_report`, `invalid_ts`, Schema), `tests/test_ws_api.py::test_req_hom_128_*`,
  `tests/test_card_js.py::test_req_hom_128_*` (nur bei `last_report`,
  Sicherheitsabfrage), `tests/test_panel_js.py::test_req_hom_128_*`; der
  Einzel-Restore läuft über den generischen `restore_entry`-Pfad
  (`tests/test_lab_services.py::test_req_hom_122_restore_entry_restores_voided_lab_reading`).
  (Kein eigener E2E-Fall — die neuen E2E-Szenarien decken 123/124/125/126 ab;
  das Verwerfen ist über die Unit-/JS-Tests belegt.)

#### REQ-HOM-129 — Labor-Retention (`lab_retention_months`)
- **Priorität:** P2 · **Aufwand:** S–M
- **Status: Umgesetzt (2026-11-01, Branch `feat/lab-batch-visibility`)** —
  Akzeptanzkriterien erfüllt; Belege am Kapitelende.
- **Spec:** `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`
  (§2.14 Retention, §2.15 Export/Import-Folgen, §2.16 Backup/Restore, §11
  Akzeptanzkriterien, §13 Risiken)
- **Bezug:** Erweiterung zu **REQ-HOM-122**; schließt die dort dokumentierte
  Grenze „Retention/Archiv gilt nicht für Laborwerte" (Anmerkung NB-4) auf
  eigene, unabhängige Weise — **voiden statt archivieren**.
- **Anforderung:** Laborwerte erhalten eine **eigene** Retention-Option
  `lab_retention_months` (int, Default **`0` = aus** = bisheriges Verhalten,
  Bereich `0…120`) im Options-Wizard-Schritt „Grundlagen" direkt neben
  `retention_months`. Bei `> 0` werden beim Setup (und nach einer
  Options-Änderung) **nur aktive** Laborwerte älter als N Monate **voidet**
  (`void_reason = "retention"`) — **kein Archiv**, keine Listenkürzung, keine
  Änderung an Getränken/BD; die Läufe sind idempotent. Genau **ein**
  Audit-Eintrag `lab_values_retention` pro Lauf, nur wenn `count > 0`. Voidete
  Werte bleiben einzeln über `restore_entry` (`kind: lab_values`)
  wiederherstellbar. `lab_values.csv` enthält auch voidete Zeilen inkl.
  `voided_at`/`void_reason`; der Re-Import zählt sie als `skipped`. Die Option
  landet in `backup.lab_options` und in der Diagnostics-Redaktionsliste.
- **Akzeptanzkriterien:**
  - [x] `lab_retention_months` (Default `0` = aus) im Options-Wizard
    „Grundlagen" neben `retention_months`, Bereich 0…120.
  - [x] Bei `> 0` werden beim Setup **nur** aktive Laborwerte älter als N
    Monate **voidet** (`void_reason = "retention"`), kein Archiv, keine
    Listenkürzung, keine Änderung an Getränken/BD.
  - [x] Genau **ein** Audit-Eintrag `lab_values_retention` pro Lauf, nur wenn
    `count > 0`; Wiederholungslauf ohne neue alte Werte erzeugt keinen
    Eintrag.
  - [x] `restore_entry` (`kind: lab_values`) macht einen retention-voideten
    Wert wieder aktiv.
  - [x] `lab_values.csv` enthält voidete Zeilen inkl. `voided_at`/
    `void_reason`; `drinks.csv` und Blutdruck-CSV bleiben unverändert (nur
    aktive).
  - [x] Re-Import der exportierten voideten Zeilen zählt sie als `skipped`,
    nicht als neu.
- **Belege:** `tests/test_store.py::test_req_hom_129_void_lab_readings_before_*`
  (nur ältere aktive Werte, idempotent, Rollback),
  `tests/test_lab_services.py::test_req_hom_129_*` (Optionswert,
  Default-No-op, Void vor Cutoff),
  `tests/test_config_flow.py::test_req_hom_129_basics_step_*` (Bereich 0…120),
  `tests/test_import_backup.py::test_req_hom_129_*` (Backup-Optionen, CSV mit
  voideten Zeilen inkl. `voided_at`/`void_reason`, Re-Import = `skipped`,
  Altdatei ohne Spalten, Spalten in beliebiger Kopfzeilen-Position),
  `tests/test_diagnostics.py::test_req_hom_129_redacts_new_lab_options_as_counts_only`,
  `tests/test_ws_api.py::test_req_hom_129_settings_merge_keeps_lab_retention`;
  der Einzel-Restore (`kind: lab_values`) ist über
  `tests/test_lab_services.py::test_req_hom_122_restore_entry_restores_voided_lab_reading`
  abgedeckt.

#### REQ-HOM-130 — Entity-ID-Migration auf sprachunabhängige, einheitliche `object_id`s
- **Priorität:** P1 · **Aufwand:** L
- **Status: Überwiegend umgesetzt (teilweise)** (Branch `feat/entity-id-migration`,
  2026-11-02) — Migration, Pinning, Repair-Issue und Erfolgs-Notification sind
  implementiert und belegt; offen ist allein der echte HACS-Install-/Update-Pfad
  (der Update-Pfad 0.16.2 → 0.19.0 ist **simuliert** belegt, siehe unten). Die
  Härtungen A-1…A-4 stehen in **REQ-HOM-131**. **Releases `0.17.0`, `0.17.1`
  und `0.17.2` veröffentlicht** (`docs/RELEASE-NOTES-0.17.1.md`, `docs/RELEASE-NOTES-0.17.2.md`);
  danach folgten `0.18.0` und `0.19.0` (`manifest.json:22` = `0.19.0`).
  **Aktueller Release-Stand: `0.21.0`** (`0.19.1` und `0.20.0` wurden
  übersprungen und in `0.21.0` gebündelt).
- **Spec:** `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md`
  (§1 Ziel/Nicht-Ziele, §2 Ziel-Schemata, §3 Migration `VERSION 2 → 3`,
  §4 Härtungen A-1…A-4, §5 Release, §6 Teststrategie inkl. §6.3 Live-Test,
  §6.5 Akzeptanzkriterien, §8.2 REQ-Vorschlag)
- **Bezug:** Audit `docs/reviews/entity-id-stability-audit.md` §5 **Variante B**
  (Befunde **F-1** `QuickDrinkButton`, **F-2** Custom-Labor-Marker); baut auf
  **REQ-HOM-101** (Config-Entry-Migration v1→v2, `async_migrate_entry`) auf.
- **Anforderung:** Zwei Entity-Klassen leiteten ihre `object_id` vor der
  Migration aus Nutzertext bzw. deutschen Default-Labels ab (`QuickDrinkButton`
  → `…_glas_wasser`, Custom-`LabValueSensor` → `…_vitamin_d`). Nach dem Update
  folgen **alle** `object_id`s einem einheitlichen, sprachunabhängigen Schema:
  Quick-Drinks `{device_slug}_quick_drink_<n>` (**1-basiert**), Custom-Marker
  `{device_slug}_lab_<key>` (nur bei slug-sicherem `key`, sonst Skip). Der
  **Bestand** wird über einen `async_migrate_entry`-Pass (ConfigFlow
  `VERSION 2 → 3`) migriert, damit ein frisch aufgesetztes und ein migriertes
  System für dieselbe Person **dieselben** IDs erzeugen; die Pinning-Overrides
  (`suggested_object_id`) gehören dazu. **Unverändert bleiben:** `unique_id`,
  `original_name`, `device_id`, Store-Inhalt und Verlauf (geändert wird
  ausschließlich `entity_id`/`new_entity_id`). Kollisionen und nicht
  eindeutig auflösbarer `device_slug` führen zu einem **sichtbaren,
  wiederholbaren Fehlschlag** (Version bleibt, Warnung mit Paarliste, Retry
  beim nächsten Start, kein halb migrierter Entry). Zusätzlich die vier
  Härtungen aus Spec §4 (A-1 Kategorie-Validierung, A-2 Key-Erhalt, A-3
  Drift-Test `WELLBEING_STATES`, A-4 E2E-Regression englische IDs). **Nicht-Ziel:**
  automatische Anpassung von Nutzer-Automationen/Skripten/Dashboards (technisch
  nicht möglich), Löschen von Entities, Datenmigration im Store.
- **Release (bewusste Abweichung von der Repo-Regel):** Veröffentlicht wird
  **MINOR `0.17.0`** trotz `entity_id`-Änderung — die Projektregel
  „Rename = Breaking Change → MAJOR" wird hier ausdrücklich **übersteuert**
  (Nutzerentscheidung, Spec §5.4). **Konsequenz:** Nutzer sehen nur einen
  Minor-Sprung und rechnen nicht mit dem Bruch; deshalb ist der
  **💥-Migrationshinweis verpflichtend** und steht **an erster Stelle** des
  `CHANGELOG.md`-Blocks `[0.17.0]` sowie in `docs/RELEASE-NOTES-0.17.0.md`
  (Alt→Neu-Tabelle, Anpassungsliste, Hinweis „Verlauf bleibt"). **Nutzer müssen
  Automationen, Skripte, Dashboards, Szenen, Helfer und Template-Sensoren mit
  alten IDs selbst anpassen** (HA benennt nicht automatisch um); **der Verlauf
  bleibt erhalten** (Recorder-Metadaten `states_meta`/`statistics_meta` werden
  auf die neue `entity_id` umgeschrieben, die historischen Zustandszeilen nicht).
  `MIGRATION_ERROR` ist nicht wiederherstellbar (`state.recoverable = False`,
  Reload/Unload gesperrt) — nur ein vollständiger HA-Neustart wiederholt die
  Migration.
- **Akzeptanzkriterien:**
  - [x] Nach der Migration sind die IDs der Standard-Quick-Drinks
    `…_quick_drink_1…4` und der Custom-Marker `…_lab_<key>`; die alten IDs
    existieren nicht mehr (Spec §8.2 Nr. 1, §2.1/§2.2).
    *Beleg:* `tests/test_entry_migration.py` (17 Tests), Live-Lauf auf
    `/home/hermes/ha-test` (4 Entries auf Version 3, `quick_drink_1…4`),
    `tests_e2e/test_entity_ids_e2e.py`.
  - [x] `unique_id`s sind vor/nach identisch; `original_name` und `device_id`
    unverändert (Mengen-Diff leer); keine doppelten/verwaisten Entities; die
    Registry-Felder `entity_category`, `labels`, `aliases`, `area_id`,
    `hidden_by` und `disabled_by` sind identisch (nur `new_entity_id` wird
    gesetzt) (Spec §8.2 Nr. 2, §6.5 Nr. 2/3/7).
    *Beleg:* `tests/test_entry_migration.py::test_req_hom_130_registry_fields_survive_the_rename`,
    `::test_req_hom_130_callback_sets_only_new_entity_id`; Live-Lauf (4 Entries
    auf Version 3, `unique_id`s unverändert).
  - [x] Verlauf/Statistik ist unter der neuen `entity_id` verfügbar; der
    Store-Inhalt ist unverändert (Spec §8.2 Nr. 3, §6.5 Nr. 1/5).
    *Beleg:* Live-Lauf Task 15 auf `/home/hermes/ha-test` — Store-Datei
    unverändert, Statistik unter der neuen `entity_id`, `unique_id`s unverändert,
    keine Fehler im Log.
  - [x] Zweiter Start ändert nichts (**Idempotenz**); Kollision
    (`target_occupied`) oder nicht eindeutiger `device_slug`
    (`device_slug_ambiguous`/`_unresolved`) → **Version bleibt stehen**,
    Warnung mit Paarliste, Retry beim nächsten Start, der Entry wird nicht halb
    migriert geladen; die **Version wird nur bei Erfolg** (leerer
    `plan.skipped`, kein `schema_drift`) in genau **einem**
    `async_update_entry` auf 3 gesetzt (Spec §8.2 Nr. 4, §3.3/§3.4, §6.5 Nr. 4).
    *Beleg:* `tests/test_entry_migration.py::test_req_hom_130_second_run_is_noop`,
    `::test_req_hom_130_collision_skips_and_keeps_version`,
    `::test_req_hom_130_collision_retry_after_fix`,
    `::test_req_hom_130_schema_drift_warns_and_fails`.
  - [x] Härtungen A-1…A-4: `LAB_CATEGORIES`-Fremdwerte fallen auf `other`
    (**A-1**), keylose Marker erben bei exakter Namensgleichheit den bestehenden
    `key` (**A-2**), Drift-Test für `WELLBEING_STATES` → `report_*` in Master/
    `de`/`en` (**A-3**), E2E-Regression für englische `object_id`s bei
    Systemsprache `de` inklusive Area-Fall (**A-4**) (Spec §8.2 Nr. 5, §4).
    *Beleg:* `tests/test_logic.py::test_req_hom_130_normalize_*` (A-1/A-2),
    `tests/test_ws_api.py::test_req_hom_130_set_settings_keeps_key_for_previous_name`
    (A-2), `tests/test_restore.py::test_req_hom_130_restore_inherits_key_from_current`
    (A-2), `tests/test_translations.py::test_req_hom_130_wellbeing_report_buttons_cover_every_state`
    (A-3), `tests_e2e/test_entity_ids_e2e.py` (A-4).
  - [x] `pytest -q`, `ruff check .`, `ruff format --check .` und
    `pytest tests_e2e/` sind grün; die **Live-Migration auf der geteilten
    Testinstanz `/home/hermes/ha-test`** ist inklusive Negativprobe (Kollision
    präparieren → Skip + Version 2 → auflösen → Retry → Version 3) dokumentiert
    (Spec §8.2 Nr. 6, §6.3/§6.4).
    *Beleg:* Suiten grün (1566 Unit-Tests, 25 E2E-Tests, ruff clean); Live-Lauf
    `E2E-Tab` (`/var/tmp/opencode/migration-live/REPORT.md`): Kollisionsprobe →
    **3 Buttons migriert, 1 `target_occupied` übersprungen**, **Entry blieb auf
    Version 2** (Live-State `migration_error`); nach Kollisionsauflösung +
    Neustart **alle 4 Buttons migriert, Version 3** (nur der übersprungene
    Button erneut geschrieben); **zweiter Neustart idempotent**
    (`core.entity_registry`/`core.config_entries` byte-identisch, 0
    added/removed/changed im Entry-Subset); Custom-Marker
    `…_lab_vitamin_d` korrekt migriert (`stale_marker_key`-Pfad); Cleanup
    danach **bit-identisch** (Device-Registry und Store sha256 unverändert,
    423 Entities wie zuvor, keine Duplikate).
  - [x] **Restore-Prozedur** der Testinstanz ist belegt: bei Bedarf werden
    `core.entity_registry`, `core.device_registry` und `core.config_entries`
    **gemeinsam** aus dem Snapshot zurückgespielt (einzeln wäre der Entry auf
    Version 3 bei alten IDs und liefe nie wieder); Acceptance danach
    `version == 2` und `unique_id`-Menge == Snapshot (Spec §6.3 Phase 4
    Schritt 17).
    *Beleg:* Vor jeder Schreiboperation wurden `core.config_entries`,
    `core.device_registry`, `core.entity_registry` und der Store mit
    sha256 gesichert (`/var/tmp/opencode/migration-live/before/`); das
    Zurückspielen selbst war **nicht nötig** — der Cleanup endete bit-identisch
    zum Snapshot (Device-Registry und Store `sha256` unverändert), das
    Verfahren bleibt in der Spec §6.3 Phase 4 dokumentiert.
  - [x] **Release:** `manifest.version`/Tag `v0.17.0` (MINOR, bewusste
    Abweichung), alle `?v=`-Cache-Buster und JS-Versionskonstanten mitgezogen,
    💥-Migrationshinweis an erster Stelle in `CHANGELOG.md` und
    `docs/RELEASE-NOTES-0.17.0.md` (Spec §5.1/§5.3/§5.4).
    **Stand:** `0.17.0`, `0.17.1` und `0.17.2` veröffentlicht
    (`docs/RELEASE-NOTES-0.17.1.md`, `docs/RELEASE-NOTES-0.17.2.md`);
    danach folgten `0.18.0` und `0.19.0` (`manifest.json:22` = `0.19.0`,
    `CHANGELOG.md` §[0.18.0]/§[0.19.0]); Release-Commit `19c61f0`
    (`chore(release): 0.17.0`) gemergt. **Aktueller Release-Stand: `0.21.0`**
    (`0.19.1`/`0.20.0` übersprungen, in `0.21.0` gebündelt).
  - [ ] **HACS-Update-Test** — **teilweise**: Der **Update-Pfad 0.16.2 →
    0.19.0** ist auf dem **Compose-Stack (Port 8124)** **simuliert** belegt:
    Entry-Version **2 → 3**, **4 Quick-Drink-Renames**, **82 alte
    `unique_id`s erhalten** (95 Entities danach, +13 gegenüber 0.19.0),
    Getränke **750 ml** / BD **124/82/64** / Wohlbefinden **7** / Labor-CRP
    **3,2 mg/L** unverändert und lesbar, **eine** Erfolgs-Notification
    (`entity_id_migration_<entry_id>`), **kein** Repair-Issue, **kein**
    `Migration handler not found`, zweiter Neustart idempotent. **Die
    HACS-Mechanik selbst ist damit nicht geprüft** — das gepinnte E2E-Image
    enthält kein HACS, die Integration ist read-only bind-gemountet, und HACS
    verlangt einen interaktiven GitHub-Device-Flow. Der echte
    HACS-Install-/Update-Pfad bleibt offen.
    *Beleg:* Welle-1-Lauf auf dem Compose-Stack (Port 8124); das Laufprotokoll
    liegt nicht im Repo. **Manuelle Betreiber-Prozedur** (8 Schritte,
    Voraussetzungen, Abschlusskriterium): `docs/PLAN-AUDIT-2026-11-03.md` §WP-E.
    **Stand 2026-11-04: weiterhin offen/teilweise** — auch das Release `0.21.0`
    ändert daran nichts; bis zu einem grünen manuellen Lauf mit Belegdokument
    bleibt dieser AK unverifiziert.
  - [x] **Folge-REQ aus Spec §9 O-1 — umgesetzt:** Repair-Issue
    (`ir.async_create_issue`, `translation_key="migration_blocked"`, stabile ID
    `migration_blocked_<entry_id>`, skalares `data` mit `entry_id`,
    `blocked_count`, `drift_count` und nummerierten Paar-Strings) für den
    Kollisions-/`device_slug_ambiguous`-/`device_slug_unresolved`-/`aborted`-Fall;
    `persistent_notification` genau einmal nach erfolgreicher Migration mit
    stabiler `entity_id_migration_<entry_id>` (nur bei echten Renames, nie
    setup-kritisch); `async_remove_entry` löscht ein zurückgebliebenes Issue.
    *Beleg:* `custom_components/health_o_mat/__init__.py`
    (`_migration_blocked_issue_id`, `_async_create_migration_blocked_issue`,
    `_delete_migration_blocked_issue`, `_async_notify_entity_ids_changed`,
    `async_remove_entry`), `custom_components/health_o_mat/migration.py`
    (`SKIP_*`/`MIGRATION_ABORTED_REASON`, `MigrationSkip`),
    `strings.json`/`translations/de.json`/`translations/en.json`
    (`issues.migration_blocked`), `tests/test_entry_migration.py`
    (`::test_req_hom_130_blocked_pass_creates_one_repair_issue`,
    `::test_req_hom_130_clean_pass_creates_no_issue_and_deletes_it`,
    `::test_req_hom_130_success_notifies_once_in_german`,
    `::test_req_hom_130_notification_failure_keeps_success`,
    `::test_req_hom_130_no_notification_without_renames`),
    `tests/test_remove_entry.py`
    (`::test_remove_entry_deletes_blocked_migration_issue`,
    `::test_remove_entry_deletes_issue_even_with_entities`).
- **Belege:** Spec `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md`
  (Ziel-Schemata, Migrationsverträge, Teststrategie §6.1–§6.4) und Audit
  `docs/reviews/entity-id-stability-audit.md` (F-1/F-2, §5 Variante B).
  **Unit:** `pytest -q` → **1566 passed** (0 failed); CI-äquivalent
  **1565 passed, 1 skipped**; `ruff check .` + `ruff format --check .` clean.
  Neue/erweiterte Testdateien: `tests/test_entity_id_migration.py` (HA-freie
  Plan-/Slug-Logik), `tests/test_entry_migration.py` (**17 Tests**),
  `tests/test_button.py::test_req_hom_130_quick_drink_suggested_object_id_is_one_based`,
  `tests/test_sensor.py::test_req_hom_130_custom_lab_suggested_object_id_uses_key`,
  `tests/test_logic.py` (A-1/A-2), `tests/test_ws_api.py` (A-2),
  `tests/test_restore.py` (A-2), `tests/test_translations.py` (A-3).
  **E2E:** `tests_e2e/` → **25 Tests**, neu
  `tests_e2e/test_entity_ids_e2e.py` (A-4).
  **Live:** Migration auf der geteilten Testinstanz `/home/hermes/ha-test`
  gelaufen — **4 Config-Entries auf Version 3**, Quick-Drink-IDs
  `quick_drink_1…4`, `unique_id`s unverändert, keine Fehler im Log.
  **Negativprobe belegt** (`/var/tmp/opencode/migration-live/REPORT.md`):
  Kollisionsprobe → **3 migriert, 1 `target_occupied` übersprungen, Entry
  blieb auf Version 2**; nach Kollisionsauflösung + Neustart **alle 4
  migriert, Version 3**; zweiter Neustart **idempotent** (Registry und
  Config-Entries byte-identisch); Custom-Marker `…_lab_vitamin_d` migriert;
  Cleanup **bit-identisch** zum Snapshot. Das Folge-REQ aus Spec §9 O-1
  (Repair-Issue + Erfolgs-Notification) ist **umgesetzt**; offen bleibt allein
  der **echte HACS-Install-/Update-Pfad** (der Update-Pfad ist simuliert
  belegt); die Releases `0.17.0`–`0.17.2` sind veröffentlicht.

#### REQ-HOM-131 — Härtungen zur Entity-ID-Migration (A-1…A-4)
- **Priorität:** P1 · **Aufwand:** M
- **Status: Umgesetzt (0.17.0/0.17.1/0.17.2)** — die vier Härtungen aus Spec §4
  sind implementiert und getestet; `0.17.1`/`0.17.2` beheben zusätzlich die
  Migrationspräfix-Fälle `device_slug_ambiguous`
  (`docs/RELEASE-NOTES-0.17.1.md`, `docs/RELEASE-NOTES-0.17.2.md`;
  `manifest.json:22` = `0.19.0`; `0.17.2` war der Stand dieser Härtungen).
- **Spec:** `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md`
  §4 (A-1…A-4), §6.1/§6.4, §8.2 Nr. 5
- **Bezug:** Ergänzt **REQ-HOM-130** (dort waren die Härtungen zunächst
  mitgeführt); der Migrationsplan
  `docs/superpowers/plans/2026-11-02-entity-id-migration.md:37, 122` führt sie
  als eigenes REQ. Ändert **keine** `unique_id` und keine bestehende `object_id`.
- **Anforderung:**
  - **A-1 Kategorie-Validierung:** Eine Custom-Marker-Kategorie außerhalb von
    `LAB_CATEGORIES` fällt auf `other` (keine Warn-Entity mit unbekanntem
    `lab_warning_<kategorie>`-Key).
  - **A-2 Key-Erhalt:** Eingehende Custom-Marker ohne `key` erben bei exakter
    Namensgleichheit den vorhandenen `key` aus `previous` (WS und Restore);
    explizit gesendete Keys gewinnen weiterhin.
  - **A-3 Drift-Test:** Für jeden Key in `WELLBEING_STATES` existiert
    `entity.button.report_<key>.name` in Master, `de` und `en`.
  - **A-4 E2E-Regression:** Bei Systemsprache `de` erzeugt eine frisch angelegte
    Person englische `object_id`s (`…_drinks_today`,
    `…_blood_pressure_warning`, `…_quick_drink_1`), inklusive Area-Präfix.
- **Akzeptanzkriterien:**
  - [x] **A-1:** Fremd-Kategorie → `other`, bekannte Kategorie bleibt. Beleg:
    `logic.py:1017-1070` (`normalize_lab_custom_markers`),
    `tests/test_logic.py::test_req_hom_130_normalize_rejects_unknown_category`.
  - [x] **A-2:** Keyloser Eintrag erbt den Key, expliziter Key gewinnt. Beleg:
    `tests/test_logic.py::test_req_hom_130_normalize_keeps_key_for_previous_name`,
    `::test_req_hom_130_normalize_explicit_key_wins`,
    `tests/test_ws_api.py::test_req_hom_130_set_settings_keeps_key_for_previous_name`,
    `tests/test_restore.py::test_req_hom_130_restore_inherits_key_from_current`.
  - [x] **A-3:** Jeder Wellbeing-Zustand hat einen `report_*`-Namen in Master/
    `de`/`en`. Beleg:
    `tests/test_translations.py::test_req_hom_130_wellbeing_report_buttons_cover_every_state`.
  - [x] **A-4:** E2E-Regression englische `object_id`s bei Systemsprache `de`.
    Beleg:
    `tests_e2e/test_entity_ids_e2e.py::test_req_hom_131_fresh_person_gets_language_independent_entity_ids`.
  - [x] **Release:** Härtungen sind mit `0.17.0` veröffentlicht; die
    Präfix-Fixes folgten als `0.17.1`/`0.17.2` (Belege siehe Status).
- **Belege:** siehe Akzeptanzkriterien; Spec §4; Release Notes
  `docs/RELEASE-NOTES-0.17.1.md`, `docs/RELEASE-NOTES-0.17.2.md`.

#### REQ-HOM-132 — Optionale Service-Antworten, CSV-Upload und atomarer Import
- **Priorität:** P1 · **Aufwand:** M
- **Status: Umgesetzt** (Branch `feat/71-72-service-responses-and-import-upload`,
  2026-11-01) — **mit `0.18.0` veröffentlicht** (`CHANGELOG.md` §[0.18.0]).
- **Bezug:** Issues **#71** (Service-Responses) und **#72** (Import von außen);
  Plan `docs/PLAN-OPEN-ISSUES.md` §3 WP1 inkl. D6, D7, D7b und O-2/O-3; Doku
  `docs/SERVICE-RESPONSES.md`.
- **Anforderung:** Die fünf Verwaltungs-Services `export_csv`, `import_csv`,
  `backup`, `restore_backup` und `weekly_report` antworten **optional**
  (`SupportsResponse.OPTIONAL`, nie `ONLY`) mit einem flachen
  snake_case-Kontrakt; Aufrufe ohne `return_response` bleiben unverändert.
  Fehler bleiben Exceptions, Teilausfälle werden als Daten geliefert
  (`weekly_report` je Person, `errors` ≤ 20). Der CSV-Import ist auf beiden
  Pfaden (Service **und** WebSocket `health_o_mat/import_csv`) **admin-only**,
  akzeptiert genau eine Quelle (`filename` über die Whitelist Import-/privater
  Export-Ordner **oder** `content` ≤ 2 MiB, nie auf Platte) und unterstützt
  ausschließlich `;` + UTF-8 (kein Sniffing, kein `cp1252`). Laborwerte werden
  je Bericht atomar und je Dataset in **einem** Speichervorgang geschrieben;
  Dedupe ist kanonisch `(ts, marker_key)` (auch voided, auch mit abweichendem
  Wert → `skipped`/`duplicate_marker`, kein Abbruch).
- **Akzeptanzkriterien (Plan §3 WP1 AK 1–8):**
  - [x] Responses nur bei `return_response`, exakte Key-Mengen; `export_csv`
    mit `filenames` und `rows` = Summe (O-2).
  - [x] `errors` ≤ 20, Zähler autoritativ, Fachfehler als Exception.
  - [x] WS „genau eines" von `filename`/`content`, 2-MiB-Cap, Admin-Gate auf
    Service und WS.
  - [x] CSV aus dem Export-Ordner importierbar; `,`/cp1252 werden abgelehnt.
  - [x] Atomarer Importpfad (ein Save je Dataset, ein Audit je Bericht,
    Rollback über alle Gruppen), wiederholbar ohne Duplikate.
  - [x] Einzel-Add (`add_lab_value`/`add_lab_report`, Service und WS) lehnt
    `(ts, marker_key)`-Duplikate ab.
  - [x] `weekly_report`-Teilausfall: Person A `delivered:true`, Person B
    `delivered:false`, `failed ≥ 1`, Response kommt zurück.
  - [x] `pytest -q` grün, `ruff` clean, `services.yaml`/README/Doku aktualisiert.
- **Belege:** `tests/test_import_backup.py` (Response-Kontrakte, `errors`-Cap,
  Export-Ordner, `,`-Ablehnung, cp1252, `content`-Upload, `(ts, marker_key)`-Dedupe,
  ein Save je Dataset, Admin-Gate des Services), `tests/test_wave_a.py`
  (`SupportsResponse.OPTIONAL`, `weekly_report`-Teilausfall, Restore-Response),
  `tests/test_ws_api.py` (WS-Import: genau eine Quelle, 2-MiB-Grenze ±1 Byte,
  Admin-Gate, Fehlercode), `tests/test_store.py` (Dedupe, Bulk-Save,
  Snapshot-Rollback über N Gruppen), `tests/test_lab_services.py`
  (Einzel-Add `duplicate_marker` mit echtem Store).

---

#### REQ-HOM-133 — Laborwert-Katalog #73: 12 Marker, Kategorie `metabolism`, Einheiten-Härtung
- **Priorität:** P1 · **Aufwand:** M
- **Status: Umgesetzt** (Branch `feat/73-lab-catalog-and-units`, 2026-11-01) —
  **mit `0.19.0` veröffentlicht** (`CHANGELOG.md` §[0.19.0]).
- **ID-Wahl:** **133 ist die nächste freie ID** — geprüft per
  `grep -rn "REQ-HOM-133\|REQ-HOM-134"` über das Repo (0 Treffer); 131 ist
  durch die Migrations-Härtungen A-1…A-4 belegt, 132 durch die optionalen
  Service-Antworten/CSV-Upload (`REQ-HOM-132`). Keine bestehende REQ wurde
  umnummeriert.
- **Bezug:** GitHub-Issue **#73**; Plan `docs/PLAN-OPEN-ISSUES.md` §3 WP3
  inkl. §2 D1/D3 und O-1 (Katalog 1:1 aus dem Issue); Beschluss **B3**
  (Custom-Marker-`require_explicit_unit`); baut auf **REQ-HOM-122** auf.
- **Anforderung:** Der Laborwert-Katalog wächst um zwölf Marker — `mch`,
  `erythrocytes`, `hematocrit`, `mchc`, `albumin`, `phosphate`, `mcv`,
  `uric_acid`, `alkaline_phosphatase`, `ciclosporin`, `everolimus`, `hba1c` —
  auf **41 Keys** (29 Bestands-Keys unverändert). Neue Kategorie
  **`metabolism`** („Stoffwechsel") **vor** `other`; `other` bleibt Fallback.
  Kanonisch ist immer die Einheit der Katalogspalte, `alt_units` rechnet
  **gemeldet → kanonisch** (`reported * factor`), `reported_value`/
  `reported_unit` bleiben erhalten. Für `mchc`, `hematocrit`, `albumin`,
  `alkaline_phosphatase`, `phosphate`, `uric_acid`, `hba1c` ist die Einheit
  **Pflicht** (`require_explicit_unit`): fehlt sie (auch als Leerstring/
  Whitespace), liefern Service, WebSocket **und** Batch `unit_required`
  statt `unsupported_unit`. Der Einheitenvergleich ist tolerant (ASCII `u` →
  Mikro-Präfix, Superscript-Exponenten, `Prozent` ≡ `%`), aber nie
  stillschweigend falsch: `U/l` bleibt Enzymeinheit, HbA1c in `%` bleibt
  `unsupported_unit`. `require_explicit_unit` wird über `panel_data`
  ausgeliefert (`ws_api.py:730`). Die Warnung „Einheit erforderlich" erscheint
  als deaktivierte Dropdown-Zeile im Einheiten-Select des **Berichts-Dialogs**
  (Karte `_unitOptions`, Panel `unitOptions`) und im Placeholder des
  Karten-Einheitenfelds der Schnelleingabe (`_updateUnitPlaceholder`); das
  Freitext-Feld `lab-add-unit` der Panel-Schnelleingabe bleibt als „optional"
  beschriftet — dort lehnt der Server korrekt mit `unit_required` ab.
  Custom-Marker dürfen das Flag selbst setzen (Default `False`).
- **Akzeptanzkriterien (Plan §3 WP3 AK 1–4):**
  - [x] `LAB_CATEGORIES` enthält `metabolism` direkt vor `other`; alle 12
    Marker sind auflösbar, haben `canonical_unit` und erscheinen als Sensor
    (`unique_id = {entry_id}_lab_{key}`); `hba1c`+`binary_lab_warning_metabolism`.
  - [x] `alt_units` rechnet in die kanonische Einheit: Hämatokrit 42 % →
    0,42 L/L · Albumin 4,5 g/dL → 45 g/L · Phosphat 3,5 mg/dL → **1,13015**
    mmol/L · Harnsäure 350 µmol/L → **5,8835** mg/dL · AP 1,2 µkat/L → 72 U/L;
    `reported_value`/`reported_unit` bleiben; `unit=""` bei den sieben
    Pflicht-Markern → `unit_required`, bei optionalen → kanonische Einheit.
  - [x] `_norm_unit`: `umol/l` ≡ `µmol/l`, `10¹²/L` ≡ `10^12/L`,
    `Prozent` ≡ `%`; `U/l` wird **nicht** `µ/l`. Dropdown-Warnung
    („Einheit erforderlich") bei Pflicht-Markern; Custom-Marker mit
    `require_explicit_unit: true` erzwingt die Einheit (B3).
  - [x] 29 Bestands-Keys unverändert + 12 neue = **41 Keys**;
    `pytest -q` grün, `ruff` clean, README-Katalogtabelle aktualisiert.
- **Belege:** `tests/test_logic.py` (Katalogform/41 Keys, `_norm_unit`-Tabelle
  inkl. `U/l`-Negativfall, `convert_lab_value` je neuem `alt_unit` mit
  `pytest.approx(abs=1e-6)`, HbA1c-`%`-Ablehnung, Batch-`unit_required`,
  Custom-Marker-Flag — `test_req_hom_133_*` sowie die tragenden
  `test_req_hom_122_*`-Fälle), `tests/test_lab_services.py` (Service-Leerstring),
  `tests/test_ws_api.py` (WS-Leerstring, `panel_data`-Flag),
  `tests/test_diagnostics.py` (Sollmenge inkl. `metabolism`),
  `tests/test_panel_js.py` (`test_req_hom_133_panel_unit_dropdown_warns_only_for_required_markers`,
  `test_req_hom_133_panel_unit_options_read_the_required_flag`),
  `tests/test_card_js.py` (`test_req_hom_133_labs_card_unit_dropdown_warns_for_required_marker`,
  `test_req_hom_133_labs_card_reads_require_explicit_unit`).
  `tests/test_translations.py` ist in diesem Branch unverändert (die
  `lab_warning_*`-Parität deckt `metabolism` bereits dynamisch über
  `test_req_hom_122_lab_warnings_cover_every_non_other_category` ab).

---

#### REQ-HOM-134 — Anzeige-Einheiten für Laborwerte (Werkseinstellungen + Personen-Override)
- **Priorität:** P2 · **Aufwand:** M
- **Status: Umgesetzt (Release `0.22.0` ausstehend)**
  (Branch `feat/lab-default-units`, 2026-11-06; noch nicht veröffentlicht).
  Die **Unit-/JS- und E2E-Belege sind vollständig** (`test_req_hom_134_*`,
  siehe AK „Test-Belege" und „Test-Belege E2E"); **alle Akzeptanzkriterien sind
  abgehakt**, offen ist ausschließlich der Release `0.22.0` (Tag/GitHub
  Release, Tag ↔ `manifest.version`).
- **ID-Wahl:** **134 ist die nächste freie ID** — vor der Anlage geprüft per
  `grep -rn "REQ-HOM-134"` über das Repo (nur Spec-Verweise, kein REQ-Eintrag);
  133 ist durch den Laborwert-Katalog belegt. Keine bestehende REQ wurde
  umnummeriert.
- **Spec:** `docs/superpowers/specs/2026-11-05-lab-default-units-design.md`
  (§5 Datenmodell, §6 Logik, §7 Wire-Vertrag, §8 Anzeige-Konvertierung,
  §9 UI, §11 i18n, §14 Release).
- **Bezug:** Baut auf **REQ-HOM-122** (Laborwerte) und **REQ-HOM-133**
  (Katalog, `alt_units`, `require_explicit_unit`) auf; ergänzt
  `docs/superpowers/specs/2026-10-30-lab-values-design.md` §3
  (Einheiten-Konvertierung).
- **Anforderung:** Laborwerte werden weiterhin **kanonisch** gespeichert,
  exportiert und als Sensor geführt (State, `native_unit_of_measurement`,
  Langzeitstatistik unverändert); **nur die Anzeige** in Panel und Karte
  rechnet in die Anzeige-Einheit zurück (D1). Je Marker gilt eine
  **Werkseinstellung** (`LAB_DEFAULT_UNITS`, „typische Labor-Alltagseinheit"),
  die **pro Person** über `entry.options["lab_default_units"]` übersteuerbar
  ist (D3/D4); die Auflösungsreihenfolge ist **Override > Werkseinstellung >
  kanonische Einheit**, eine ungültige oder unbekannte Einheit fällt
  deterministisch auf die kanonische Einheit zurück — **nie** ein Fehler.
  Gespeicherte Schreibweisen werden auf die Katalogschreibweise normalisiert
  (tolerant über `_norm_unit`, `MG/DL` → `mg/dL`). Die UI erhält je Marker
  `default_unit` und `allowed_units` (kanonisch zuerst, inkl. Custom-Marker)
  sowie `lab_units` als Einheiten-Katalog; die Einheiten-Eingabe wird vom
  Freitextfeld zum **Dropdown** („Andere …" + Freitext, mehrere Alt-Einheiten
  je Custom-Marker über `alt_units`; Legacy-`alt_unit` bleibt dauerhaft
  lesbar). Wert, Referenzgrenze und Chart-Band leiten ihre Dezimalstellen aus
  **einem gemeinsamen** `d = min(base_d + 1, 3)` ab, der `in_range`-Badge
  bleibt kanonisch berechnet. Backup enthält den Key additiv; **Restore
  spielt `lab_default_units` in v1 nicht zurück** (F14, wie
  `lab_ref_overrides`); Diagnostics liefert den Key **count-only**. Kein
  Store-Schema-Bump, keine Migration, keine Entity-Identitäts-Änderung.
- **Akzeptanzkriterien:**
  - [x] `const.py` trägt `LAB_DEFAULT_UNITS` (jeder Wert ist `canonical_unit`
    oder ein `alt_units`-Key, jeder Key existiert in `LAB_MARKERS`) und
    `LAB_UNITS` (Katalogschreibweisen); `urea` bleibt bewusst auf `mmol/L`
    (BUN-Skala, §14, O-1). Beleg: `const.py:636-682`.
  - [x] HA-freie Logik: `lab_allowed_units` (kanonisch zuerst, dedupliziert,
    Custom-Marker inklusive), `resolve_lab_display_unit`
    (Override > Werkseinstellung > kanonisch, ungültig → kanonisch),
    `normalize_lab_default_units` (Alias-Key, unbekannter Marker → weg,
    idempotent), `convert_lab_display_value` (Round-Trip zu
    `convert_lab_value`), `lab_display_decimals` (`d = min(base_d + 1, 3)`).
    Beleg: `logic.py:1232-1370`.
  - [x] Wire-Vertrag: `SETTINGS_KEYS`/`SETTINGS_SCHEMA`/`build_settings`/
    `parse_settings_message` führen `lab_default_units`, `get_settings`
    liefert zusätzlich `lab_default_units_factory`, `lab_allowed_units` und
    `lab_units`; `_labs_block` liefert je Marker `default_unit` +
    `allowed_units`. Beleg: `ws_api.py:691-742`, `:2120`, `:2141-2146`,
    `:2243`.
  - [x] Persistenz additiv: `backup.py:224` schreibt `lab_default_units` je
    Entry; `diagnostics.py:104` listet den Key in `_LAB_OPTION_KEYS`
    (**count-only**, keine Marker-Keys/Slugs); `restore.py` **unverändert**
    (F14).
  - [x] UI: Anzeige-Select in Admin-Katalog- **und** Custom-Zeilen samt
    „Standard (…)"-Option, Einheiten-Dropdowns in Einzel- und
    Berichts-Formular („Andere …" + Pflicht-Fehler bei leerem Freitext),
    Add/Remove weiterer Alt-Einheiten, Anzeige-Konvertierung mit
    gemeinsamer Dezimalableitung in Panel und Karte.
  - [x] i18n: sechs neue `common`-Keys (§11) in `strings.json` (Master) sowie
    `translations/de.json`/`en.json`, Key-Baum und `{unit}`-Platzhalter
    paritätisch; `ui_panel_lab_unit_custom` bleibt unverändert.
  - [x] Version: `manifest.json` → `0.22.0` (bare SemVer), **kein**
    `async_migrate_entry`, kein Store-/Backup-Schema-Bump; Tag `v0.22.0` ↔
    `manifest.version` (Release steht noch aus).
  - [x] Test-Belege **Unit/JS** gemäß Spec §12 nachgezogen — Belege:
    `tests/test_logic.py::test_req_hom_134_lab_default_units_are_allowed_catalog_units`,
    `::test_req_hom_134_lab_default_units_urea_stays_canonical`,
    `::test_req_hom_134_lab_units_cover_every_catalog_spelling`,
    `::test_req_hom_134_lab_allowed_units_canonical_first_and_deduped`;
    `tests/test_ws_api.py::test_req_hom_134_settings_keys_include_lab_default_units`,
    `::test_req_hom_134_build_settings_exposes_display_unit_metadata`,
    `::test_req_hom_134_parse_settings_message_normalizes_default_units`,
    `::test_req_hom_134_parse_settings_message_pops_before_schema_run`,
    `::test_req_hom_134_parse_settings_message_rejects_non_object_defaults`,
    `::test_req_hom_134_parse_settings_validates_defaults_against_new_marker_set`,
    `::test_req_hom_134_set_get_roundtrip_for_default_units`,
    `::test_req_hom_134_labs_block_resolves_catalog_default_unit`,
    `::test_req_hom_134_labs_block_resolves_custom_default_unit`,
    `::test_req_hom_134_labs_block_invalid_override_pins_canonical`;
    `tests/test_diagnostics.py::test_req_hom_134_lab_default_units_are_count_only`,
    `::test_req_hom_134_lab_default_units_registered_as_count_only_key`,
    `::test_req_hom_134_async_diagnostics_counts_default_units`;
    `tests/test_import_backup.py::test_req_hom_134_legacy_backup_without_default_units_stays_readable`;
    `tests/test_restore.py::test_req_hom_134_restore_ignores_lab_default_units`;
    `tests/test_areas_wiring.py::test_req_hom_134_lab_default_units_change_does_not_reload`;
    `tests/test_panel_js.py::test_req_hom_134_admin_display_selects_at_both_places`,
    `::test_req_hom_134_admin_custom_unit_outside_vocabulary_keeps_value`,
    `::test_req_hom_134_panel_collects_display_unit_overrides`,
    `::test_req_hom_134_panel_report_fill_sets_marker_and_default_unit`,
    `::test_req_hom_134_panel_entry_form_preselects_default_unit`,
    `::test_req_hom_134_panel_empty_row_rule_and_reuse_set_default_unit`,
    `::test_req_hom_134_panel_submit_blocks_empty_custom_unit`,
    `::test_req_hom_134_panel_marker_row_uses_one_decimal_source`,
    `::test_req_hom_134_admin_custom_form_has_unit_select_and_alt_add_remove`,
    `::test_req_hom_134_panel_marker_row_uses_lab_display_value`;
    `tests/test_card_js.py::test_req_hom_134_labs_card_selects_default_unit_and_form`,
    `::test_req_hom_134_labs_card_marker_row_shows_converted_value_and_range`,
    `::test_req_hom_134_labs_card_reported_subline_compares_normalized`,
    `::test_req_hom_134_labs_card_fill_reuses_row_and_sets_default_unit`,
    `::test_req_hom_134_labs_card_empty_row_rule_and_reuse_source`,
    `::test_req_hom_134_labs_card_blocks_empty_custom_unit`,
    `::test_req_hom_134_labs_card_eight_boundary_pairs_share_one_decimal_source`,
    `::test_req_hom_134_panel_and_card_display_oracle_matches_python`,
    `::test_req_hom_134_labs_card_text_contains_unit_keys`,
    `::test_req_hom_134_labs_card_text_matches_translation_files`.
  - [x] **Test-Belege E2E** gemäß Spec §12.3/§12.4 (`tests_e2e/`) — grün auf
    der geteilten HA-Testinstanz: `tests_e2e/` für
    `test_lab_values_e2e.py` + `test_diagnostics_e2e.py` → **14 passed,
    0 failed, 0 skipped**. Belege:
    `tests_e2e/test_lab_values_e2e.py::test_req_hom_134_default_unit_display_and_canonical_sensor`,
    `::test_req_hom_134_lab_csv_stays_canonical`,
    `::test_req_hom_134_boundary_value_and_reference_share_decimals`,
    `::test_req_hom_134_empty_custom_unit_blocks_submit`;
    `tests_e2e/test_diagnostics_e2e.py::test_req_hom_134_diagnostics_default_units_are_count_only`,
    `::test_req_hom_134_diagnostics_legacy_entry_without_default_units`.
- **Belege (Implementierung):** siehe Akzeptanzkriterien (`const.py`,
  `logic.py`, `ws_api.py`, `backup.py`, `diagnostics.py`,
  `www/health-o-mat-panel-*.js`, `www/health-o-mat-labs-card.js`,
  `strings.json`/`translations`); Test-Belege siehe AK „Test-Belege" und
  AK „Test-Belege E2E" (beide vollständig).

---

#### REQ-HOM-135 — Produktiver Multi-Unit-Lese-Pfad für Laborwerte (WS-Kommando `get_lab_value`)
- **Kategorie:** Kernfunktionalität · **Priorität:** P2 · **Aufwand:** S
- **Status: Umgesetzt (noch kein Release)** (Branch
  `feat/lab-multiunit-validation-hardening`, 2026-11-20; `manifest.json`
  weiterhin `0.22.1`, kein Versions-Bump in diesem Schritt).
- **ID-Wahl:** **135 ist die nächste freie ID** — vor der Anlage geprüft per
  `grep -rn "REQ-HOM-135"` über das Repo (0 Treffer). 134 ist durch die
  Anzeige-Einheiten-Lösung belegt. Keine bestehende REQ wurde umnummeriert.
- **Bezug:** `docs/concept-multi-unit-conversion-plan.md` §3 Schritt 4 +
  §6 Nutzerentscheidungen (Q1 Kombination A+B, Q2 Scope nur Labor, Q3 Katalog
  bleibt `const.py`); baut auf **REQ-HOM-122** (Laborwerte) und
  **REQ-HOM-133** (Katalog/`alt_units`) auf und **erweitert REQ-HOM-134**
  über dessen eigenen Scope hinaus: REQ-HOM-134 hatte „Keine neuen Services /
  WS-Kommandos" und „kein Produktionsaufrufer" für
  `convert_lab_display_value()`/`lab_display_decimals()` als Nicht-Ziel
  dokumentiert (`docs/superpowers/specs/2026-11-05-lab-default-units-design.md`
  §4) — dieses Nicht-Ziel wird hiermit für genau diesen neuen Scope
  **widerrufen**, der Rest von REQ-HOM-134 (Store/Sensor bleiben kanonisch,
  kein Schema-Bump) gilt unverändert fort. Eigene REQ statt Amendment, weil
  eine neue, eigenständig nutzbare Nutzerfähigkeit entsteht (ein Marker
  gezielt in einer beliebigen erlaubten Einheit **zurücklesen**, nicht nur
  anzeige-rendern) — analog zum bisherigen Muster, nach dem jede über eine
  bestehende REQ hinausgehende Fähigkeit eine eigene ID bekommt (vgl.
  REQ-HOM-133 → REQ-HOM-134).
- **Anforderung:** Für Laborwerte gibt es einen produktiven,
  on-read-konvertierenden Lese-Pfad: das neue WS-Kommando
  `health_o_mat/get_lab_value` (`ws_api.py::websocket_get_lab_value`) liefert
  zu `entry_id` + `marker` den **aktuellen aktiven** Laborwert
  (`store.last_active_lab_reading`) umgerechnet in eine **Zieleinheit**
  (`target_unit`, optional). Ist `target_unit` angegeben, muss sie zu den
  für den Marker erlaubten Einheiten gehören (`logic.lab_allowed_units`,
  case-/whitespace-insensitiv); sonst `unsupported_unit`. Fehlt
  `target_unit`, gilt dieselbe Präzedenz wie im Panel (Override >
  Werkseinstellung > kanonisch, `logic.resolve_lab_display_unit`). Die
  Umrechnung nutzt ausschließlich die bestehenden, bereits für die Anzeige
  genutzten Funktionen `logic.convert_lab_display_value()` und
  `logic.lab_display_decimals()` — kein neuer Konvertierungscode, kein
  neues Store-Feld. Die Antwort trägt zusätzlich `canonical_value`/
  `canonical_unit` und `reported_value`/`reported_unit` als
  Herkunfts-Metadaten sowie `ts`. Fehlerfälle: unbekannte/nicht bereite
  Person → Entry-Fehler, unbekannter Marker → bestehender
  Marker-Resolver-Fehler, kein aktiver Messwert → `no_active_value`,
  nicht erlaubte Zieleinheit → `unsupported_unit`. Store, Sensor-State,
  `native_unit_of_measurement`, CSV-Export und Entity-Menge bleiben
  **unverändert kanonisch** (kein Store-Schema-Bump, keine neue Entity,
  kein Config-Entry-Versions-Bump) — Scope ist ausschließlich Labor
  (Trinken/Blutdruck bewusst außen vor, Q2).
- **Akzeptanzkriterien:**
  - [x] `health_o_mat/get_lab_value` konvertiert einen vorhandenen aktiven
    Messwert korrekt in eine explizit angeforderte, erlaubte Zieleinheit.
  - [x] Ohne `target_unit` greift die Panel-Präzedenz (Override >
    Werkseinstellung > kanonisch).
  - [x] Unbekannte/nicht erlaubte Zieleinheit → `unsupported_unit`;
    unbekannter Marker → bestehender Resolver-Fehler; kein aktiver
    Messwert → `no_active_value`; nicht bereite/unbekannte Person →
    Entry-Fehler.
  - [x] Antwort enthält `value`/`unit`/`decimals` (Anzeige) **und**
    `canonical_value`/`canonical_unit`/`reported_value`/`reported_unit`/`ts`
    (Herkunft) ohne Store-Mutation.
- **Belege:** `custom_components/health_o_mat/ws_api.py`
  (`COMMAND_GET_LAB_VALUE`, `websocket_get_lab_value`,
  `_match_lab_target_unit`); `tests/test_ws_api.py`, Abschnitt
  „`get_lab_value` (Multi-Unit-Lese-Pfad, Schritt 4)" — 7 Tests, alle grün:
  `test_req_hom_134_websocket_get_lab_value_converts_to_requested_unit`,
  `::test_req_hom_134_websocket_get_lab_value_unknown_marker_sends_error`,
  `::test_req_hom_134_websocket_get_lab_value_unsupported_target_unit_sends_error`,
  `::test_req_hom_134_websocket_get_lab_value_falls_back_to_default_unit`,
  `::test_req_hom_134_websocket_get_lab_value_falls_back_to_canonical_without_default`,
  `::test_req_hom_134_websocket_get_lab_value_no_reading_sends_error`,
  `::test_req_hom_134_websocket_get_lab_value_unloaded_person_sends_not_found`.
  **Hinweis zur Benennung:** Die Testfunktionen tragen (historisch, aus dem
  Umsetzungsschritt heraus) weiterhin das Präfix `test_req_hom_134_*`, obwohl
  sie hier als Beleg für REQ-HOM-135 geführt werden — der Code gehört
  eindeutig zum in REQ-HOM-134 widerrufenen Nicht-Ziel „kein
  Produktionsaufrufer" und damit zu dieser REQ. Kein Umbenennen in diesem
  Schritt (reine Doku-Änderung, kein Code-/Test-Edit).

---

#### REQ-HOM-136 — Symptom-Tracking (Zeitpunkt, Häufigkeit, Tagesbelastung)
- **Kategorie:** Kernfunktionalität · **Priorität:** P2 · **Aufwand:** L
- **Status: Umgesetzt (0.24.0, Auswertungs-Fix 0.24.1, Katalog-Kuration 0.24.2, Picker-Vertrag 0.24.3)** — Branches `feat/symptom-tracking`, `feat/symptom-visibility-favorites`.
  Konzept: `docs/superpowers/specs/2026-12-05-symptom-tracking-design.md`;
  Umsetzungsplan: `docs/superpowers/plans/2026-12-05-symptom-tracking.md`
  (Wave 1–11, alle umgesetzt). REQ-HOM-136 in der Anforderungsliste abgehakt.
- **ID-Wahl:** **136 ist die nächste freie ID** — vor der Anlage per
  `grep -rn "REQ-HOM-136\|REQ-HOM-137"` über das Repo geprüft (0 Treffer). 135 ist
  durch den Multi-Unit-Lese-Pfad belegt. Keine bestehende REQ wurde umnummeriert.
- **Bezug:** `docs/IDEATION-VISION.md` §5.1 („Symptome/Schmerz, Krankheitsepisoden")
  und §5.2 („Korrelationen"); baut auf **REQ-HOM-009** (Pro-Person-Areas),
  **REQ-HOM-115** (Void/Restore/Audit), **REQ-HOM-120** (Rückdatieren),
  **REQ-HOM-127** (Fehlerkatalog), **REQ-HOM-117** (i18n) und dem Katalog/Custom-Muster
  aus **REQ-HOM-122/133** auf.
- **Anforderung:** Pro Person lassen sich Symptome als **Punkt-Ereignisse** mit
  Zeitpunkt erfassen: Symptom (kuratierter Katalog **plus** nutzerdefinierte eigene
  Symptome), Intensität **0…10**, optionale Notiz. Erfassung über Panel-Tab, Karte,
  Service (`health_o_mat/add_symptom`), Freitext-Parser und Entities (Select/Number/
  Button/Text). Die „Gesamtleiste" besteht aus **Tagesbelastung** (Summe der
  Intensitäten im Tracking-Tag), **7-Tage-Trend** (mit Mindestdaten-Schutz) und den
  **gerade aktiven Symptomen**; hinzu kommt die **Häufigkeit** je Symptom (Episoden +
  betroffene Tage der letzten 30 Tage). Ein Symptom endet **beides**: explizit
  (`intensity: 0`) **oder** automatisch nach einer **konfigurierbaren**
  Aktivitätsdauer (`symptom_active_hours`, Default 12, Bereich 1…72) als reine
  Leseregel ohne Store-Schreibzugriff. Korrelationen erfolgen **HA-nativ** über
  Entities/Attribute (Langzeitstatistik) plus CSV-Dataset `symptoms` — **kein** eigener
  Statistik-Motor und **keine** medizinische Klassifikation. Persistenz als
  `symptom_entries[]` je Person mit Store-Schema **v6** (idempotenter Migrator,
  additiv); Void/Restore/Audit über die bestehenden Maps (`kind: "symptoms"`).
  Retention ist **eine gemeinsame** (`retention_months`), kein eigener Symptom-Regler.
  Diagnostics bleiben **zählerbasiert** (keine Symptom-Keys, keine Notizen).
- **Akzeptanzkriterien:**
  - [x] `symptom_entries[]` je Person mit `id`/`ts`/`created_at`/`symptom_key`/
        `intensity`/`note`/`src`/`voided_*`; Schema v6 mit idempotentem Migrator
        (v1–v5 laden unverändert).
  - [x] Katalog `SYMPTOMS` + `symptom_custom` (Slug-Kollisionen `_2`, `_3`;
        `previous`-Vererbung), gemergt über `effective_symptoms`.
  - [x] Aggregation HA-frei: `symptom_day_load`, `symptom_trend` (Mindestdaten),
        `symptom_active` (**explizites Ende + automatisches Auslaufen** über
        `symptom_active_hours`, inkl. `expires_at`), `symptom_frequency`.
  - [x] Entities: Tagesbelastung, aktive Symptome, Trend, Häufigkeit, letztes Symptom
        plus Select/Number/Button/Text — **keine** Entity je Symptom.
  - [x] Bereich `symptoms` in `areas.py` (fehlender Schlüssel = aktiv, wie REQ-HOM-009).
  - [x] Option `symptom_active_hours` (Default 12, 1…72) in Admin-Maske, Options-Flow
        und `panel_data` (`active_window_hours`), ohne Entry-Reload.
  - [x] Service `add_symptom` + `remove_last_symptom`, WS-Kommandos, `panel_data`-Block
        additiv, History/Void/Restore mit `kind: "symptoms"`.
  - [x] Freitext-Parser (Katalog/Custom, Umlaut-tolerant, Default-Intensität **5**,
        `0` beendet, Ambiguität → Fehler ohne Schreiben).
  - [x] Backup/Restore inkl. `symptom_entries` und `symptom_custom`; Diagnostics nur
        Zähler; CSV-Dataset `symptoms`; gemeinsame Retention `retention_months`.
  - [x] i18n de/en vollständig (Entities, States, Services, neue Fehlercodes,
        Panel-Keys) inkl. Paritätstest.
  - [x] Frontend: Panel-Tab (Position nach Wohlbefinden), Gesamtleiste, Karten-Flags
        mit additiven Defaults; Mirror-Pinning-Test `SYMPTOMS` ↔ JS.
- **Entschieden (vor Umsetzung geklärt):** O1 **beides** (explizites Ende + Auto-Auslauf
  über `symptom_active_hours`), O2 Default-Intensität **5**, O3 Quick-Buttons je Symptom
  **später** (Opt-in), O4 **eine gemeinsame Retention**, O5 Notiz gecappt
  (`HISTORY_ATTRIBUTE_LIMIT`).

---

## 3. Mapping Funde → Anforderungen

| Fund | Schwere | REQ (Fix) | Vollständige Lösung |
|---|---|---|---|
| F1 Quick-Drinks in entry.data | 🔴 | 101 | — |
| F2 README-Tagesgrenze | 🔴 (Doku) | 110 | 005 (Feature) |
| F3 Store-Migration fehlt | 🟡 | 102 + 103 | — |
| F4 Wachstum/Performance | 🟡 | 109 | — |
| F5 services-i18n | 🟡 | 107 | — |
| F6 Toter Code | 🟢 | 108 | — |
| F7 BP-Inputs nur RAM | 🟢 | 104 | — |
| F8 Kein Linting | 🟢 | 106 | — |
| F9 Kein Diagnostics | 🟢 | 105 | — |
| F10 Recorder-Metadaten „ml" ≠ Sensor-Einheit „mL" | 🔴 | 111 | — |

---

## 4. Changelog der Anforderungen

| Datum | Änderung |
|---|---|
| 2026-12-06 | **REQ-HOM-136 nachgebessert — Picker-Vertrag + Icons (Release 0.24.3)**: HA schreibt für Select-Entities vor, dass `current_option` in `options` liegt. `SymptomPickerSelect.current_option` löste den gespeicherten Key gegen den VOLLEN Katalog auf, während `options` die kuratierte Sicht lieferte — nach dem Ausblenden eines gespeicherten Symptoms meldete die Entity einen Wert, den sie nicht anbot. Jetzt löst `current_option` gegen die angebotene Sicht auf (Fallback: erster sichtbarer Eintrag). Zusätzlich fällt `symptom_picker_options` bei vollständig ausgeblendetem Katalog auf den vollen Katalog zurück: eine leere Optionsliste ist nicht bedienbar und macht jede `current_option` ungültig. Catalog-Icons vereinheitlicht (`cough` → `mdi:weather-windy`, `itching` → `mdi:gesture-tap`), beide gegen die MaterialDesign-Quelle geprüft, plus Eindeutigkeits-Test. **Belege:** `tests/test_select.py` (2 neue, beide schlagen auf dem Stand 0.24.2 fehl), `tests/test_logic.py` (1); `pytest -q` → **2092 passed, 2 skipped**; ruff clean. |
| 2026-12-06 | **REQ-HOM-136 erweitert — Katalog-Kuration je Person (Release 0.24.2)**: `OPTION_SYMPTOM_HIDDEN` und `OPTION_SYMPTOM_FAVORITES` als neue Options, pure Logik in `logic.normalize_symptom_hidden`/`normalize_symptom_favorites`/`symptom_picker_options`. **Bewusste Entscheidung: Ausblenden ist eine ANZEIGE-Regel, keine Auflösungs-Regel.** `effective_symptoms`/`resolve_symptom*` ignorieren beide Optionen, deshalb behalten vorhandene Verlaufs-Einträge ihren Namen und `add_symptom` bleibt für bestehende Automatisierungen gültig — ein echtes Verbot wäre ein separates Konzept. Konsumenten: `select.symptom_picker` (Options + `async_select_option` validiert gegen die kuratierte Sicht), `panel_data.symptoms` (neues `picker`-Feld in Server-Reihenfolge, `catalog` bleibt vollständig und trägt `hidden`/`favorite`), Panel-Tab und Karte (`block.picker`), Admin-Maske (Kurations-Tabelle + read-only `symptom_catalog`). Backup/Restore: `symptom_options` sichert beide Listen; Restore unioniert `hidden` und behält die Favoriten-Reihenfolge, alte Backups ohne Kuration bleiben ladbar. Diagnostics count-only (welche Symptome jemand ausblendet ist gesundheitsbezogen). i18n in Master, `de` und `en` (Parität exakt). **Belege:** `tests/test_logic.py` (7), `tests/test_ws_api.py` (4), `tests/test_select.py` (2), `tests/test_restore.py` (2), `tests/test_diagnostics.py` (1), `tests/test_panel_js.py` (1), `tests/test_card_js.py` (1), `tests_e2e/test_symptoms_e2e.py` (1 Live-Test); `pytest -q` → **2089 passed, 2 skipped**; ruff clean. |
| 2026-12-05 | **REQ-HOM-136 nachgebessert — zwei Auswertungsfehler (Release 0.24.1)**: `symptom_frequency` gruppierte betroffene Tage über `ts.date()`, also die Zeitzone des Eintrags — derselbe lokale Tag zählte doppelt, sobald Einträge mit unterschiedlichem Offset vorlagen (`23:30Z` + `00:30+01:00` → 2 Tage statt 1). Gruppierung läuft jetzt über den lokalen Kalendertag des Lesers. `symptom_active` wertete Zukunfts-Zeitstempel als aktiv (negatives `now - ts` bestand den Auslauf-Test); Import/Restore umgehen die Schreibprüfung, deshalb gilt die Toleranz `ENTRY_TS_FUTURE_TOLERANCE` jetzt auch beim Lesen. **Belege:** `tests/test_logic.py` — drei neue Regressionstests, von denen zwei auf dem Stand 0.24.0 fehlschlagen; `pytest -q` → **2072 passed, 2 skipped**; ruff clean. Kein Schema-Update, nichts zu migrieren. |
| 2026-12-05 | **REQ-HOM-136 umgesetzt — Symptom-Tracking (Release 0.24.0)** (Branch `feat/symptom-tracking`; Konzept `docs/superpowers/specs/2026-12-05-symptom-tracking-design.md`, Plan `docs/superpowers/plans/2026-12-05-symptom-tracking.md`, **Wave 1–11 alle umgesetzt**): Punkt-Ereignisse mit Zeitstempel, Intensität 0–10 und optionaler Notiz; Katalog `const.SYMPTOMS` (16) + per-Person-Custom-Symptome (`normalize_symptom_custom`, stabile Slugs, Kollisions-Suffixe, `previous`-Vererbung); neuer Bereich `AREA_SYMPTOMS` (fehlender Key = aktiv); Store-Schema **v6** (`symptom_entries`, idempotenter Migrator `_migrate_v5_to_v6`, v1→v6-Kettentest) mit `add/void/restore/remove_last_symptom`; HA-freie Aggregation `symptom_day_load`/`symptom_trend`/`symptom_active`/`symptom_frequency` (+ `symptom_days_affected`, `symptom_picker_key`); **beides** beim Beenden: explizit (`intensity: 0`) **und** automatisch über `symptom_active_hours` (Default 12, 1–72) als reine Leseregel; Freitext-Parser `symptom_parser.parse_symptom` („Kopfschmerzen 7", Default 5, `0` beendet, Mehrdeutigkeit → Fehler); Services `add_symptom`/`remove_last_symptom` + WS `add_symptom`/`undo_symptom`; Entities (5 Sensoren, Select, Number, 2 Buttons, Text); `panel_data.symptoms` (Katalog, Heute, Trend, Aktive, Häufigkeit, Verlauf, `hide_disclaimer`) additiv; Panel-Tab „Symptome" (nach Wohlbefinden) + Karten-Flags `show_symptoms`/`show_symptom_input` + `symptoms`-Filter; Definitionen in `const.py` (`SYMPTOM_INTENSITY_MIN/MAX`, `SYMPTOM_DEFAULT_INTENSITY`, `MIN/MAX_SYMPTOM_ACTIVE_HOURS`, Option-Keys); Fehlercodes `unknown_symptom`/`invalid_intensity`/`symptom_ambiguous` (Katalog jetzt **38** Codes, `invalid_intensity` in `RAW_ECHO_CODES`); Settings/Options (`symptom_custom`, `symptom_active_hours` strikt int, `symptom_hide_panel_disclaimer` strikt bool); CSV-Dataset `symptoms`, Backup `symptom_options`, Restore-Datensatz `symptoms` inkl. Custom-Merge, Diagnostics **count-only**, gemeinsame Retention (`apply_retention`/`append_archive` um Symptome erweitert). **Belege:** `tests/test_logic.py`, `tests/test_symptom_parser.py` (neu), `tests/test_store.py`, `tests/test_symptom_services.py` (neu), `tests/test_ws_api.py`, `tests/test_sensor.py`, `tests/test_select.py`, `tests/test_number.py`, `tests/test_button.py`, `tests/test_text.py`, `tests/test_import_backup.py`, `tests/test_restore.py`, `tests/test_diagnostics.py`, `tests/test_panel_js.py`, `tests/test_card_js.py`, `tests/test_translations.py`; `pytest -q` → **2039 passed, 2 skipped**; `ruff check`/`ruff format --check` clean. Release 0.24.0 (MINOR, additiv; Store-Schema 5→6 mit Migrator, `BACKUP_VERSION` bleibt 3). |
| 2026-12-05 | **REQ-HOM-136 neu angelegt — Symptom-Tracking (Zeitpunkt, Häufigkeit, Tagesbelastung)** (Spezifikation `docs/superpowers/specs/2026-12-05-symptom-tracking-design.md`, Umsetzungsplan `docs/superpowers/plans/2026-12-05-symptom-tracking.md`, Status ENTWURF/geplant): Symptome als Punkt-Ereignisse mit Zeitstempel, Intensität 0–10 und optionaler Notiz; Katalog `SYMPTOMS` (16 Einträge) plus nutzerdefinierte Symptome; Gesamtleiste aus Tagesbelastung, 7-Tage-Trend (Mindestdaten-Schutz) und aktiven Symptomen; Häufigkeit je Symptom (Episoden + betroffene Tage/30 Tage). **O1 entschieden: beides** — explizites Ende (`intensity: 0`) **und** automatisches Auslaufen nach `symptom_active_hours` (Default 12, konfigurierbar 1…72) als reine Leseregel ohne Store-Schreibzugriff. **O2** Default-Intensität 5, **O3** Quick-Buttons später/opt-in, **O4** eine gemeinsame Retention, **O5** Notiz-Cap. Korrelation HA-nativ über Entities/Attribute und CSV-Dataset `symptoms`, kein eigener Statistik-Motor, keine medizinische Klassifikation. Persistenz `symptom_entries[]` je Person, Store-Schema **v6** (idempotenter Migrator, additiv), Void/Restore/Audit über die bestehenden Maps (`kind: "symptoms"`), neuer Bereich `symptoms` in `areas.py`. **Kein Code, kein Release** — reine Anforderungs-/Design-/Plan-Dokumentation. |
| 2026-12-05 | **Hotfix `0.23.1` — Frontend-Cache-Buster des 0.23.0-Releases** (Branch `fix/release-0.23.0-cache-buster`, Commit `4f2ca54`): `manifest.version` stand auf `0.23.0`, während alle Panel-/Karten-Module weiterhin `?v=0.22.1`, `PANEL_VERSION` und `CARD_VERSION` = `0.22.1` deklarierten — der Browser lieferte nach dem Update die gecachten Alt-Module aus, die 0.23.0-Änderungen waren unsichtbar. Cache-Buster und Versionskonstanten sind jetzt gemeinsam auf `0.23.1` (mit `manifest.version`), die beiden Guard-Tests `test_every_version_query_matches_manifest_version` und `test_js_version_constants_match_manifest_version` sind wieder grün. Zusätzlich die fehlende 0.23.0-Release-Dokumentation nachgezogen (`CHANGELOG.md`, `docs/RELEASE-NOTES-0.23.0.md`, `docs/RELEASE-NOTES-0.23.1.md`). **Belege:** `pytest -q` → **1943 passed, 2 skipped**, `ruff check .` + `ruff format --check .` clean. Keine Entity-/Schema-/Migrationsänderung. |
| 2026-11-20 | **REQ-HOM-135 neu angelegt — Produktiver Multi-Unit-Lese-Pfad für Laborwerte** (Branch `feat/lab-multiunit-validation-hardening`, Konzept `docs/concept-multi-unit-conversion-plan.md` §3 Schritt 4/§6): neues WS-Kommando `health_o_mat/get_lab_value` (`ws_api.py::websocket_get_lab_value`) liest den kanonischen Laborwert und rechnet ihn on-read in eine angeforderte/aufgelöste Zieleinheit um — widerruft für diesen Scope das in REQ-HOM-134 dokumentierte Nicht-Ziel „kein Produktionsaufrufer"/„keine neuen WS-Kommandos". Eigene REQ statt Amendment, da eine neue, eigenständige Nutzerfähigkeit (gezieltes Zurücklesen in Ziel-Einheit) entsteht. Store/Sensor/Entity-Menge bleiben kanonisch unverändert, kein Schema-/Versions-Bump. **Belege:** `tests/test_ws_api.py` Abschnitt „`get_lab_value` (Multi-Unit-Lese-Pfad, Schritt 4)", 7 Tests grün. **Kein Release/Tag** — `manifest.json` bleibt `0.22.1`. Keine Code-/Teständerung in diesem Schritt (reine REQ-Dokumentation). |
| 2026-11-04 | **Release `0.21.0` veröffentlicht** (Tag `v0.21.0`, `manifest.json` = `0.21.0`, echtes GitHub-Release — nicht Draft/Pre-Release, `main` @ `640c94d`). **Die Zwischenversionen `0.19.1` und `0.20.0` wurden bewusst übersprungen und in `0.21.0` gebündelt.** Enthalten: **REQ-HOM-010** (Mess-Notiz-Eingabe), **REQ-HOM-006** (vierter Blueprint `goal_reached` + Blueprint-E2E), **REQ-HOM-127** (Fehlercode-/i18n-Vertrag) sowie die Fixes und die **WP-B-E2E-Abdeckung**. **Neue E2E-Dateien** (alle grün, E2E-Suite `tests_e2e/` → **73 Tests**): `tests_e2e/e2e_helpers.py` (gemeinsame Helfer), `test_config_migration_e2e.py` (REQ-HOM-101 AK4: Legacy-Entry + Quick-Drink nach Reload), `test_diagnostics_e2e.py` (REQ-HOM-105: Admin 200, Nicht-Admin abgewiesen), `test_input_persistence_e2e.py` (REQ-HOM-104: Neustart) und `test_i18n_e2e.py` (REQ-HOM-127: Rendering). Damit **abgehakt:** REQ-HOM-101 AK4, REQ-HOM-104 und REQ-HOM-105. **REQ-HOM-130 (HACS-Update-Test) bleibt offen/teilweise:** die HACS-Mechanik ist weiterhin **nicht verifiziert** (manuelle Betreiber-Prozedur in `docs/PLAN-AUDIT-2026-11-03.md` §WP-E, kein automatisierter Beleg). Keine Code-/Teständerung in diesem Schritt. |
| 2026-11-03 | **REQ-HOM-127 umgesetzt — Fehlercode-/i18n-Vertrag für bestehende Services und WS-Pfade** (Branch `feat/127-error-contract-impl`; Konzept `docs/superpowers/specs/2026-11-03-error-contract-design.md`, Plan `docs/superpowers/plans/2026-11-03-error-contract.md`): zentraler **35-Code-Katalog** `errors.ERROR_SPECS` (HA-frei in `logic.py`, `params`/`template`/`row_template`, `RAW_ECHO_CODES`) mit HA-Projektion ausschließlich in `errors.py` (`validation_error`, `send_ws_error`, `relay_error`; Invariante `code == translation_key`); **29 Service-** und **32 WS-Fehlerstellen** von Prosa/`send_error` auf den Katalog migriert; **4 Relais-Stellen** (`export_failed`, `backup_failed`, `import_failed`, `restore_failed`) reichen `translation_domain`/`translation_key`/`translation_placeholders` durch; **35 `exceptions`-Übersetzungen** in `strings.json`/`translations/de.json`/`translations/en.json` mit identischen Platzhalter-Sets; **Batch-Envelope unverändert** `{code, params, message}` **ohne** `translation_*` (Lokalisierung clientseitig aus `code` + `params`); Frontend löst ausschließlich **per Code** auf (`translation_key || code`, dann `translation_placeholders || params`, Unknown-Code-Fallback auf `message`, dann Code), ergänzter Key `ui_panel_lab_report_row_hint`. **Belege:** `pytest -q` → **1865 passed**, `ruff check .` clean, `compileall` OK; E2E `tests_e2e/` → **73 passed** auf dem Compose-Stack (8124), inkl. lokalisierter Darstellung de/en, Unknown-Code-Fallback und Batch-Envelope ohne `translation_*`. **Kein Release/Tag** — `0.21.0` ist geplant, aber nicht geschnitten. |
| 2026-11-03 | **Welle 3 — REQ-HOM-006 Blueprint-E2E umgesetzt (noch kein Release):** vierter Blueprint `blueprints/automation/health_o_mat/goal_reached.yaml` (Ziel-erreicht, Trigger `off → on` des Binärsensors `…_daily_goal_reached`, kein Helfer nötig); **echter Defekt behoben** — `evening_reminder` und `blood_pressure_warning` referenzierten `person_name` im Jinja-Template, ohne es zu binden (HA substituiert nur `!input`), daher rendete der Personenname nie; beide binden jetzt `variables: {person: !input person_name}` und nutzen `person`, `weekly_report` braucht keine Bindung (kein Template); `tests/test_blueprints.py` um die Bindungs-Regression erweitert (schlägt auf dem Vorher-Stand fehl); `README.md`-Blueprint-Liste drei → vier. **Belege:** `pytest -q` → **1751 passed**; neu `tests_e2e/test_blueprints_e2e.py` → **19 Tests, 19 passed** auf dem Compose-Stack (8124) — Import über Admin-WS `blueprint/save` → `automation.reload` → `blueprint/list` (alle vier mit Metadaten, Domain, exaktem Input-Set), HA-eigene Automationsvalidierung (`POST /api/config/automation/config/<id>`, `async_validate_config_item`) akzeptiert `goal_reached` und `evening_reminder` mit konkreten Inputs und liest sie zurück, Negativfälle abgewiesen (`invalid_format` / `Invalid blueprint`, fehlender Input → 400), `blueprint/substitute` + `POST /api/template` rendern den Personennamen (Vorher-Variante ohne). **Nicht belegt:** keine Automation feuert tatsächlich (kein `automation:`-Include in der Seed-Konfiguration, also keine auslösbare Entity) — kein realer Notify-Aufruf. **Kein Release/Tag** — 0.20.0 ist nicht veröffentlicht. |
| 2026-11-02 | **Welle 2 — REQ-HOM-010 Mess-Notiz umgesetzt (Branch `feat/010-measurement-note`, Plan `docs/superpowers/plans/2026-11-02-measurement-note.md`):** neue Text-Entity `{entry_id}_text_measurement_note` (`translation_key = "measurement_note"`, `has_entity_name`, `mdi:note-text-outline`, max. 255 Zeichen, Gate `AREA_BP`); die angefangene Notiz liegt im bereits persistierten `store.inputs["note"]` (Store-Schema v2, kein Schema-Bump/Migrator) und wird zentral in `HealthOMatStore.add_reading` geleert, sodass Button, Service, WS und CSV-Import denselben Choke-Point nutzen; `SaveReadingButton` reicht die Notiz mit; nach dem Validator-Befund fließt die angefangene Notiz auch über den Service `add_blood_pressure` und das WS-Kommando `health_o_mat/save_measurement` (`resolve_reading_note`: explizite Notiz gewinnt, sonst die angefangene); Note sichtbar in `history_json` und in der Blutdruck-CSV-Spalte `notiz` (Spalten additiv, Bestandsimporte unverändert). **Belege:** `pytest -q` → **1741 passed**, `ruff check .` + `ruff format --check .` clean; E2E `tests_e2e/test_measurement_note_e2e.py` um den Service-Pfad erweitert (**5 → 7 Szenarien**, **7 E2E-Tests, 7 passed** (Compose-Stack 8124, inkl. Service-Pfad)) — frische Person, Identität (`unique_id`, englisch gepinnte `entity_id`, lokalisierter Anzeigename), Notiz an gespeicherter Messung, Feld danach leer, Notiz in `history_json` + CSV, Bereichs-Toggle behält `unique_id`/`entity_id`. Der E2E-Lauf deckte einen Defekt auf: `async_set_value` stieß den Entity-State nicht — behoben via `async_write_ha_state()`, gepinnt durch Unit-Regressionstest. **Scope:** nur Blutdruck (`set_wellbeing` hat keinen `note`-Parameter). **Kein Release/Tag** — 0.20.0 ist nicht veröffentlicht. |
| 2026-11-02 | **Welle 1 — REQ-HOM-130-Restpunkte umgesetzt (Branch `feat/130-migration-repairs`, Commit `4d32166`, PR #75):** Repair-Issue im blockierten Migrationsfall (stabile ID `migration_blocked_<entry_id>`, `is_fixable=False`, skalares `data` mit Paarliste, `translation_key="migration_blocked"`, Löschung bei sauberem Pass und in `async_remove_entry`), genau eine Erfolgs-Notification nach echten Renames (`entity_id_migration_<entry_id>`, nie setup-kritisch), Übersetzungen in `strings.json`/`translations/de.json`/`translations/en.json`. **Update-Pfad 0.16.2 → 0.19.0** auf dem Compose-Stack (Port 8124) **simuliert** belegt: Entry v2→v3, 4 Quick-Drink-Renames, 82 alte `unique_id`s erhalten (95 Entities danach, +13 gegenüber 0.19.0), Getränke 750 ml / BD 124/82/64 / Wohlbefinden 7 / Labor-CRP 3,2 mg/L unverändert lesbar, eine Notification, kein Repair-Issue, kein `Migration handler not found`, zweiter Neustart idempotent. **Nicht belegt:** die HACS-Mechanik selbst (kein HACS im gepinnten E2E-Image, Integration read-only bind-gemountet, HACS braucht interaktiven GitHub-Device-Flow) — REQ-HOM-130 bleibt deshalb **teilweise**. **Belege:** `tests/test_entry_migration.py`, `tests/test_remove_entry.py`; `pytest -q` → **1719 passed**, `ruff check .` + `ruff format --check .` clean. Kein Release/Tag. |
| 2026-09-06 | Initiale Anlage; nach Review-Feedback in zwei Tracks getrennt: Features (001–010) dokumentiert, Funde & Risiken (101–110) priorisiert; **Umsetzungsplan ausgelagert nach `plan-funde-risiken.md`** (Planner-Konvention: Pläne = eigene Dokumente) |
| 2026-10-15 | REQ-HOM-007 (CSV-Import) als **erledigt** markiert (Branch `feat/import-backup`, alle Akzeptanzkriterien [x] mit Beleg); Notiz ergänzt: `backup`-Service als JSON-Voll-Export existiert, **Restore war seinerzeit offen** (inzwischen durch REQ-HOM-116 erledigt) |
| 2026-10-18 | UI-Ausbau (Branch `feat/ui-pro`): **REQ-HOM-009** (Pro-Person Feature-Toggles) **erledigt** (Options `areas`, bedingtes Entity-Setup, E2E auf `ha-test`); **neu angelegt** REQ-HOM-011 (Card-Ausbau), **012** (Person-Ansicht + Deep-Link), **013** (Admin-/Instanzverwaltung), **014** (Frontend-Struktur, NFA) — alle erledigt. Nebenfixes gegen durch die Toggles ausgelöste Reloads: Lebenszähler wird im Reload-Pfad nicht mehr zurückgesetzt, Panel wird beim Entfernen der letzten freischaltenden Person abgemeldet, Bestands-Card-Ressource auf den Cache-Buster nachgezogen. **Offen:** Browser-Smoke (Playwright) für den Deep-Link (REQ-HOM-012) |
| 2026-10-19 | **Recorder-Einheiten-Fix** (Branch `fix/recorder-unit-migration`): **neu angelegt** REQ-HOM-111 (Fix F10, P1, Aufwand S) — **erledigt**. Die Integration migriert beim Config-Entry-Setup die Recorder-Statistik-Metadaten der beiden Volumen-Sensoren je Person von der Legacy-Einheit „ml" auf die HA-kanonische Einheit „mL" (`new_unit_of_measurement="mL"`, `new_unit_class="volume"`); bislang unterdrückte HA die Langzeitstatistik komplett („Generation of long term statistics will be suppressed"). Migration ist idempotent und verlustfrei, läuft bei deaktiviertem Recorder erst beim nächsten Setup (HA-Neustart/Entry-Reload) und ist nie setup-kritisch; die beiden Number-Entities melden nun ebenfalls „mL" (Datenfelder `daily_goal_ml` / `ml` in JSON/CSV unverändert), `unique_id`/`entity_id` und `manifest.json` unangetastet. E2E auf `ha-test` (HA 2026.9.1): vorher 4 `statistic_id`s mit `ml` (`unit_class` NULL) + 24 Recorder-Warnungen über 6 Starts + eingefrorene Statistik seit 2026-10-17, nachher `mL` + `unit_class` `volume`, 0 Warnungen, Kurzzeit-/Langzeitstatistik wieder laufend (ab 22:05 bzw. 2026-10-19 22:00), Kontroll-IDs und Store-Daten unverändert; `pytest -q` 580 passed, ruff clean. README: Einheiten-Angaben auf „mL" vereinheitlicht + Migrations-Hinweis für Alt-Installationen ergänzt |
| 2026-10-19 | **Neu angelegt: REQ-HOM-112 — Wohlbefinden-Score & Verlaufs-Chart** (Branch `feat/wellbeing-score`): numerische Darstellung des Wohlbefindens **1…5**, reihenfolgetreu aus den fünf Zuständen abgeleitet und **rein abgeleitet/on-read** (keine eigene Persistenz, keine Migration); Sensor `wellbeing_score` (`measurement`, ohne Einheit/`device_class`, `unknown` ohne Meldung, Attribute `reported_at`/`scale_max`); **additiver** `score`-Key im WS-Payload `health_o_mat/panel_data` (aktueller Wert + je `wellbeing.history`-Eintrag, bestehende Schlüssel unverändert); Score-Chart in der **Card** (Badge + kompakte Sparkline der letzten 14 Meldungen) und im **Panel** (vollständiger SVG-Chart, Y-Achse 1–5, aktueller Wert als Marker, Leerfall mit Hinweis) — beide ohne externe Bibliothek, Farben nur über HA-CSS-Variablen. **Belege:** `tests/test_logic.py::test_req_hom_112_wellbeing_score_maps_every_state_to_index_plus_one`, `tests/test_sensor.py::test_req_hom_112_wellbeing_score_sensor_native_value_matches_status`, `tests/test_ws_api.py::test_req_hom_112_wellbeing_block_contains_current_score`, `tests/test_card_js.py::test_card_wellbeing_score_and_sparkline_helpers_exist`, `tests/test_panel_js.py::test_panel_base_exposes_wellbeing_chart_helpers` (weitere Fälle in den jeweiligen Dateien); `pytest -q` → **666 passed**; `ruff` clean. **E2E-Beleg:** Verifikation auf `ha-test` (HA 2026.9.1) — Report + Screenshots unter `docs/e2e-2026-10-19-wellbeing-score/`. **Code-Review:** durch, keine Blocker — der 🟡-Befund (Panel löste den Score für Kopfzeile und Chart aus zwei Quellen auf) und die 🟢-Befunde (Alias-/Case-Divergenz zwischen Client und Server, undokumentierte dritte Skala-Kopie) sind behoben; der Frontend-Spiegel ist per Mirror-Pinning-Test an `const.WELLBEING_STATES` gebunden (Keys + Reihenfolge + Länge). **Marker-Semantik:** der „aktuell"-Marker hängt am aktuellen Wert (ohne Meldung wird kein Punkt hervorgehoben, die Zusammenfassung nennt „letzter Wert" statt „aktuell"); **Label/Emoji** werden **live-first** aufgelöst (Live-Entity vor veraltetem `panel_data`-Snapshot). **Offen:** der **Release** (Versions-Bump `manifest.version` + `?v=`-Cache-Buster zusammen, Tag, GitHub-Release) |
| 2026-10-18 | **REQ-HOM-012 vollständig erledigt** (Branch `feat/e2e-playwright`): echter Browser-Smoke ergänzt — `tests_e2e/` (Playwright + pytest, 6 Tests) gegen eine reale HA-Instanz plus `scripts/e2e_bootstrap.py` (idempotentes Onboarding/Config-/Options-Flow-Bootstrap), Docker-Stack (`docker-compose.e2e.yml`, `Dockerfile.e2e`, `docker/ha_config_e2e/`) und CI-Workflow `.github/workflows/e2e.yaml` (workflow_dispatch + wöchentlich + PR-Pfadfilter). Unit-Suite unverändert HA-frei (`pytest -q` → 552 passed), E2E nur bei explizitem Aufruf (eigene `tests_e2e/pytest.ini`) |
| 2026-10-21 | **Neu angelegt: REQ-HOM-113 — Konfigurierbare Health-O-Mat-Karte** (Branch `feat/configurable-card`) — **erledigt**. Flaches Schema, alle Schlüssel optional; **Default-Semantik:** die Anzeige-Blöcke bleiben unverändert, die drei neuen Eingabe-Blöcke (manuelle Mengen, BD-Eingabe, Wohlbefinden-Eingabe) sind **per Default aktiv** — bestehende Karten erhalten sie beim Update (bewusste neue Funktion, veröffentlicht in v0.10.0 unter „✨ New features"): neun `show_*`-Schalter (4 Anzeige + 5 Eingabe/Aktionen), `drinks` (Keys aus `panel_data.quick_drinks`, unbekannte ignoriert, leer = alle), `manual_amounts` (Default `[200, 500]`), `allow_custom_amount` (Default `true`), Legacy-Override `quick_drinks` (gewinnt); `show_blood_pressure_input: true` explizit gewinnt gegen `show_blood_pressure: false`; `show_person: false` ohne `entry_id` → erste Person ohne Dropdown; alle Blöcke aus → lesbarer Hinweis. **Backend:** `panel_data.quick_drinks` additiv; neuer öffentlicher Service `health_o_mat.set_wellbeing` (`person` optional, `status` Pflicht, fünf Keys, `ServiceValidationError` bei Unfug, gleicher Store-/Refresh-Pfad) — `button.*_report_*` unverändert; Kartenbuchung sendet `drink_type` (Label) statt „Eigen". **Panel:** Verlaufsliste (Zeitpunkt + Emoji + Label + Score, letzte 20) unter dem unveränderten Score-Chart. **Editor:** gruppiert alle neun Schalter als „Anzeige" (4) und „Eingabe & Aktionen" (5) — Abweichung vom Plan („6/5"). **Belege:** `tests/test_card_js.py` (u. a. `test_card_show_flag_list_covers_exactly_the_nine_schema_keys`, `test_card_explicit_bp_input_flag_overrides_display_flag`, `test_card_drinks_filter_by_key_and_never_empty`, `test_card_editor_renders_all_nine_flags_in_two_groups`), `tests/test_wave_a.py::test_set_wellbeing_service_*`, `tests/test_panel_js.py::test_panel_wellbeing_history_lists_time_emoji_label_and_score`, E2E `tests_e2e/test_card_config_e2e.py` (**7 Tests**; Live-Lauf auf der geteilten Instanz `ha-test`: Card-E2E **7/7**, Panel-E2E **6/6** grün, ein HA-Neustart, deployte Card-JS byte-identisch verifiziert; der Lauf fand vor dem Release einen Listener-Lifecycle-Defekt — Listener waren nur im Konstruktor registriert, behoben durch `connectedCallback`-Registrierung mit `disconnectedCallback`-Cleanup); `pytest -q` → **733 passed**; `ruff` clean. **Release:** v0.10.0 veröffentlicht (`manifest.version` + alle `?v=`-Cache-Buster gemeinsam gebumpt). |
| 2026-10-21 | **v0.10.1 — Fix: Wohlbefinden-Verlauf stempelt den abgelösten Status mit seinem eigenen Meldezeitpunkt** (Branch `fix/wellbeing-history-timestamp`): `store.set_wellbeing` archiviert den abgelösten Status jetzt mit `wb["ts"]` (Meldezeitpunkt) statt mit dem Zeitstempel der ablösenden Meldung. Dadurch zeigt die Verlaufsliste im Panel/der Card den Vorgänger nicht mehr fälschlich als „vor 2 min", direkt nachdem ein neuer Zustand gemeldet wurde. Kein Schema-Umbau, keine Migration. Tests: `tests/test_store.py::test_req_hom_112_wellbeing_history_records_replaced_status_with_report_timestamp` (umbenannt/angepasst) sowie `STORE-017`; `pytest -q` → 733 passed; `ruff` clean. Release v0.10.1 (Patch). |
| 2026-10-23 | **Wellbeing-Ausbau** (Branch `feat/wellbeing-10-scale-images`): Skala auf **1–10** erweitert (bestehende Keys auf 1/3/5/7/9), numerischer Service-/WS-Input (`score`) zusätzlich zum Key, konfigurierbare eigene Bilder je Key (Options-Schritt „Wohlbefinden-Bilder", PNG/JPG/WebP), Wohlbefinden-Zahleneingabe in Card und Panel, Blutdruck-Verlaufsgraph (sys/dia) in Card und Panel sowie Personen-Modus/Filter (`person_mode`, `person_filter`, `default_person`) in der Karte. `pytest -q` → 778 passed. |
| 2026-10-23 | **v0.12.0 — Undo-/Personenfilter-/Admin-Bild-Fixes** (Branch `fix/undo-person-filter-images-admin`): Undo-Button in Card und Panel wird ohne vorhandene Getränkebuchung deaktiviert (`panel_data.undo.drink`) statt einen Service-/WS-Fehler auszulösen; Personen-Filter im Karten-Editor hat einen expliziten Bearbeitungsmodus („Alle Personen“ abwählen → Einzelauswahl), im Modus `fixed` werden die Filter-Checkboxen ausgeblendet; der Panel-Admin-Dialog bietet jetzt Bildfelder für alle zehn Wellbeing-Keys (`set_settings`/`get_settings` um `wellbeing_images` erweitert, serverseitig normalisiert). `pytest -q` → 787 passed; `ruff` clean. |
| 2026-10-24 | **Neu angelegt: REQ-HOM-114 — Wohlbefinden-Bestätigung vor Übernahme** (Branch `feat/wellbeing-confirm`) — **erledigt im Working Tree**, noch kein Commit/Release und **kein Versions-Bump**. Zwei **unabhängige** Schalter `wellbeing_confirm` (bool, Default `false` → kein Verhaltenswechsel): **Teil A** als Panel-/Server-Option pro Config-Entry in `entry.options` über `health_o_mat/set_settings` (`SETTINGS_KEYS`/`SETTINGS_SCHEMA`, `build_settings`, `parse_settings_message`; **strikt bool** — `"true"`/`"false"`/`1`/`0` → `invalid_format`, ohne Teil-Update), Checkbox in der Admin-Maske, `panel_data` liefert den Wert als echtes Boolean, Detail-Tab merkt die Auswahl vor (eigene `pending`-Markierung) und meldet erst per Bestätigungsbutton; **Teil B** als eigenständige Karten-Option mit Editor-Checkbox, Vormerkung (Key oder Score) + Bestätigungsbutton, **nicht** an die Server-Option gekoppelt; Vormerkung wird bei Personenwechsel, `setConfig`, Wechsel zur Übersicht und Reload verworfen, bleibt bei einem Fehler für den erneuten Versuch erhalten. **Belege:** `tests/test_ws_api.py` (7 Testfunktionen `test_req_hom_114_*`, u. a. `::test_req_hom_114_set_settings_rejects_non_boolean_wellbeing_confirm`, `::test_req_hom_114_panel_data_carries_wellbeing_confirm`), `tests/test_panel_js.py::test_req_hom_114_panel_admin_has_wellbeing_confirm_checkbox`, `::test_req_hom_114_panel_defers_wellbeing_report_until_confirmation`, `tests/test_card_js.py::test_req_hom_114_card_defers_wellbeing_report_until_confirmation`, `::test_req_hom_114_card_editor_has_wellbeing_confirm_checkbox`, `tests/test_config_flow.py::test_req_hom_114_options_flow_preserves_wellbeing_confirm`; `pytest -q` → **807 passed**, `ruff check .` clean (**Implementierer-Angabe**; die parallel laufende Tester-Verifikation bleibt abzuwarten). README („Karten-Konfiguration" + Admin-Abschnitt) aktualisiert. |
| 2026-10-25 | **v0.13.0 — Wohlbefinden-Bestätigung vor Übernahme (REQ-HOM-114)** (Branch `feat/wellbeing-confirm`): zwei unabhängige Optionen `wellbeing_confirm` (Default `false`) — pro Person in der Panel-Admin-Maske und als eigene Karten-Option; Auswahl wird vorgemerkt, erst der Bestätigungsbutton meldet. Options-Flow erhält nicht gezeigte Optionen. Unit `812 passed`, E2E `15 passed` (2 neue), ruff check/format clean. Release v0.13.0 (MINOR). |
| 2026-10-25 | **Neu aufgenommen: REQ-HOM-115…120 — UX-P1 / Release 0.14.0** (Branch `feat/ux-p1`): sechs P1-Anforderungen aus `docs/PLAN-UX-P1.md` (WS1–WS6) in Kapitel 2 nach REQ-HOM-114 eingetragen, **Status: Offen — geplant für 0.14.0**, Akzeptanzkriterien als offene Checkboxen. Inhalt: **115** Korrigierbarkeit (Verlauf, Void/Restore, Audit-Log; kein Hard-Delete in der UI; Audit-Cap Default 1000 Ereignisse/Person, Admin `0` = unbegrenzt), **116** Backup-Restore (Merge/Replace + Teil-Restore nach Person/Datensatz/Zeitraum, Dry-Run, Pre-Restore-Backup, Personen-Mapping), **117** UI-i18n **nur HA-nativ de/en** über `common`-Translations/`frontend/get_translations` (Entity-/Service-Translations unverändert), **118** Reminder (`notify.*` + persistenter Fallback), Wochenbericht **nur als Notification** (Markdown, keine Datei) und Blueprints, **119** Options-Wizard mit optionalen Schritten/Defaults und Zusammenfassung ohne Datenverluste, **120** unbegrenzt rückdatierte Einträge (keine Zukunft, `created_at` vs. `ts`, Undo = zuletzt erfasst). Keine bestehenden REQ-IDs umnummeriert; Umsetzung/Belege stehen aus. |
| 2026-10-26 | **REQ-HOM-115…120 umgesetzt (Branch `feat/ux-p1`, Release 0.14.0 veröffentlicht (2026-10-26)):** Void/Restore + Audit-Log (Store v4, Cap Default 1000/`0` = unbegrenzt, kein Hard-Delete in der UI, History-API/-UI, Undo für alle Typen) (115); Backup-Restore mit Merge/Replace, Teil-Restore nach Person/Datensatz/Zeitraum, Dry-Run, Personen-Mapping und Pre-Restore-Backup, Backup v2 inkl. Archiv, Admin-Service/WS/UI (116); HA-native UI-i18n de/en über `common`-Translations mit Loader, Fallback und Laufzeit-Sprachwechsel (117); Reminder/Scheduler mit Quiet Hours und Dedup, `notify.*`-Fallback, Wochenbericht nur als Notification, drei Blueprints, Options-Schritt (118); Options-Wizard mit Menü, optionalen/überspringbaren Schritten, Defaults, Zusammenfassung und Merge-Erhalt (119); unbegrenztes Rückdatieren über `ts` getrennt von `created_at`, Wellbeing-Chronologie, Panel-/Karten-Zeitfelder, Undo = zuletzt erfasst (120). **Belege:** 1159 Unit-Tests, 18 E2E-Tests (realer HA-Docker-Stack, inkl. `test_history_e2e.py` und `test_i18n_e2e.py`), `ruff check .` + `ruff format --check .` clean. |
| 2026-10-26 | **Code-Review-Fixes vor dem 0.14.0-Release (Branch `feat/ux-p1`):** B-1 many-to-one Replace aggregiert Quellrecords pro Ziel/Datensatz, dedupliziert und leert den Scope einmal (Drinks/Readings/Wellbeing/Archiv; Dry-Run == Apply); B-2 Archiv-Store wird beim Setup unabhängig von `retention_months` geladen (nur bei vorhandener Datei) und beim Restore on demand; S-1 naive Restore-Zeitfenster gelten als lokale HA-Zeitzone (UI sendet UTC-ISO); S-2 Dedup normalisiert auf UTC; S-3 `notify.*` mit `blocking=True` + persistent-Fallback bei Handler-Fehlern; S-4 `set_lifetime_ml` nur bei expliziter Änderung (Dirty-Tracking, Wizard-Save nach Buchungen sicher); S-5 Retention schreibt erst Archiv, dann Haupt-Store (Rollback bei Fehler); S-6 Replace validiert Records wie Merge; S-9 Audit-Details ohne Gesundheitswerte (nur `src`/`reason`); S-11 Restore-Liste/Pfad-Whitelist um `health_o_mat_export/*.json` erweitert; S-13 partielles `areas`-Update reaktiviert keine deaktivierten Bereiche; S-14 Export-/Backup-Services admin-gated; N-1 E2E-Docstrings korrigiert; N-7 Replace-Dry-Run ohne `REPLACE`-Bestätigung. **Belege:** `pytest -q` → **1159 passed**, `ruff check .` + `ruff format --check .` clean (kein Live-E2E, Stack gestoppt). |
| 2026-10-26 | **v0.14.0 veröffentlicht** (PR #44, Merge-Commit `618bda8`, Tag `v0.14.0`): Release-Dreiklang abgeschlossen; Tag ↔ `manifest.version` 0.14.0 synchron, alle `?v=`-Cache-Buster auf 0.14.0. CI auf dem Branch-Head: lint, tests, validate (hassfest/HACS) und E2E grün; 1159 Unit-Tests, 18 E2E-Tests, ruff clean. Release-Notes (de/en) unter `docs/RELEASE-NOTES-0.14.0.md`, GitHub-Release: <https://github.com/Popoboxxo/ha-health-o-mat/releases/tag/v0.14.0>. Feature-Branch `feat/ux-p1` bleibt erhalten; HACS-Update-Test und Alt-Entity-Cleanup auf der Dev-Instanz stehen als Betriebs-Follow-up aus. |
| 2026-10-26 | **Neu angelegt: REQ-HOM-121 — Wohlbefinden-Zahleneingabe als Number-Entity** (Branch `feat/wellbeing-number-entity`) — **erledigt und mit Release 0.15.0 veröffentlicht (2026-10-26)**. Neue Number-Entity `number.…_wellbeing_input` (1…10, `step=1`, `mode=BOX`) als UI-loser Gegenpart zu Select und Melden-Buttons: `native_value` liefert den aktuellen Score, eine Eingabe wird über `logic.wellbeing_key_for_score` auf den Status-Key abgebildet und über `store.set_wellbeing` (inkl. Audit-Limit) gemeldet. Bereichs-Filter `wellbeing: false` erzeugt keine Entity; de/en-Übersetzungen und README ergänzt. **Belege:** `tests/test_number.py` (Wellbeing-Input-Fälle + Bereichs-Filter), `pytest -q` → **1167 passed**, `ruff check .` + `ruff format --check .` clean. **Release:** v0.15.0 veröffentlicht (MINOR, keine Migration; Release-Notes: `docs/RELEASE-NOTES-0.15.0.md`). |
| 2026-10-26 | **v0.14.1 — Übersetzungs-Platzhalter-Fix + Dev-Instanz-Upgrade-Test:** Auf `ha-test` (HA 2026.9.1) wurde **HACS 2.0.5 temporär installiert**, `Popoboxxo/ha-health-o-mat` als Custom-Repository (`integration`) registriert und der echte **HACS-Install/Update-Pfad** getestet: Installation **v0.14.0** (HACS `installed_version=v0.14.0`, `pending_upgrade=true`) → Update **v0.14.1** (`pending_upgrade=false`), jeweils mit Neustart/Verifikation; danach HACS + GitHub-Token wieder entfernt. Zusätzlich Upgrade **0.10.2 → 0.14.0** per `bin/sync`: Store-Schema **v3 → v4** migriert (17 Einträge, keine Datenverluste), 4 Config-Entries geladen, **172 Entities** vollständig vorhanden, **keine verwaisten Entities/Devices** (Registry vs. States und Device-Registry geprüft); HACS-Test-Entities nach Entfernen ebenfalls bereinigt. Im Setup-Log fiel ein HA-Übersetzungsfehler auf: `restore_backup.fields.person_map.description` enthielt `{Quelle: Ziel-Entry-ID}` bzw. `{source: target entry ID}` und wurde als ungültiger Platzhalter validiert. **Fix:** Beschreibungen in `services.yaml`, `strings.json`, `de.json`, `en.json` ohne Platzhalter-Klammern; neue Tests für gültige Platzhalter und sprachübergreifende Platzhalter-Parität. **Belege:** `pytest -q` → **1161 passed**, `ruff check .` + `ruff format --check .` clean; Dev-Instanz nach Sync auf 0.14.1 ohne den Übersetzungsfehler. Patch-Release v0.14.1 (keine Migration, keine Entity-Änderungen). |
| 2026-10-31 | **Neu angelegt und umgesetzt: REQ-HOM-122 — Laborwerte (Blutwerte) als vierte Datendomäne** (Branch `feat/lab-values`): Spec `docs/superpowers/specs/2026-10-30-lab-values-design.md`, Implementierungsplan `docs/superpowers/plans/2026-10-31-lab-values.md`. 9 Kategorien, 29 Katalog-Marker, Custom-Marker mit optionalem Alt-Unit-Paar, bidirektionale Einheiten-Konvertierung, zwei neue Services, Sensor je Marker + Warn-Binary je Kategorie, Admin-UI, eigene Lovelace-Card, Panel-Tab mit Swipe, Overview-Tile-Zeile, Backup v3/Restore/CSV-Export/-Import; ergänzend `areas.labs` mit Config-Flow-Toggle und Admin-Area-Checkbox, `lab_values` in Service-Schemata/WS-Export/UI-Selector, zweisprachige Katalog-Namen (`name_de`/`name_en`) und Lab-Panel-CSS. Store Schema v4 → v5. **Belege:** `pytest -q` → **1395 passed** (0 failed, 1 vorbestehende DeprecationWarning), E2E `tests_e2e/` → **19 passed**, `ruff check .` clean, `ruff format --check .` → 63 Dateien formatiert. Seinerzeit noch kein Release/Tag; mit `0.16.0` veröffentlicht (`CHANGELOG.md` §[0.16.0]). |
| 2026-11-01 | **Neu aufgenommen: REQ-HOM-123…126 — Laborwerte: Batch-Erfassung & Sichtbarkeit** (Branch **noch nicht angelegt**; Spec `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`, Erweiterung zu REQ-HOM-122): **Status: Offen — geplant (Spec beschlossen, Umsetzung ausstehend)**, Akzeptanzkriterien 1:1 aus Spec §11 als offene Checkboxen. Inhalt: **123** Batch-Check-in eines Laborberichts (`add_lab_report` als Service + WS-Kommando + Mehrzeilen-Dialog in Card und Panel; Teilmenge erlaubt, jede befüllte Zeile valide, alles-oder-nichts, ein Store-Write/ein Refresh/ein Audit-Eintrag), **124** Umrechnungen in der Admin-UI sichtbar (Katalog-Spalte „Umrechnung" mit Alt-Einheit × Faktor → kanonische Einheit, „Einheit Pflicht"-Badge, Faktor locale-fähig über `formatNumber`, Custom-Marker-Faktor als Nice-to-have), **125** kontextbezogener Medizin-Hinweis im Panel-Tab „Laborwerte" (v1 immer sichtbar, Wortlaut wie Card), **126** Beispiel-Dashboard `examples/dashboard-labs-card.yaml` + README-Verweis + `tests/test_dashboards.py`-Erweiterung. Kein neues Datenmodell (Store-Schema bleibt v5, `unique_id`s unverändert, Backup/Restore/CSV unberührt); REQ-HOM-122 bleibt gültig, sein Kriterium „Medizin-Disclaimer in Card/Panel/README" wird durch REQ-HOM-125 präzisiert. Belege folgen mit der Umsetzung. |
| 2026-11-01 | **Neu aufgenommen: REQ-HOM-127…129 — Laborwerte-Erweiterung, Nachträge** (Branch **noch nicht angelegt**; Spec `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`, §2.13/§2.14/§11): **127** Fehlercode-/i18n-Umbau der bestehenden Services/WS-Pfade auf strukturierte `{code, params}` + lokalisierte Meldungen — **eigener Plan, nicht Teil dieser Erweiterung** (§2.4/§14); **128** Batch-Undo `remove_lab_report` (voidet alle aktiven Werte desselben `ts`, optional gefiltert per `report_ref`, Grenzfall identischer `ts`, `no_active_report`/`invalid_ts`, ein Audit `lab_report_voided`, UI-Aktion „Diesen Bericht verwerfen" mit Sicherheitsabfrage, Einzel-Restore) — P2; **129** Labor-Retention `lab_retention_months` (Default `0` = aus, Options-Wizard „Grundlagen", 0…120, voidet beim Setup Laborwerte älter als N Monate mit `void_reason = "retention"`, kein Archiv, `restore_entry`-fähig, ein Audit `lab_values_retention`, Export enthält voidete Zeilen inkl. `voided_at`/`void_reason`, Re-Import = `skipped`) — P2. Akzeptanzkriterien 1:1 aus Spec §11 als offene Checkboxen. |
| 2026-11-01 | **REQ-HOM-123…125 an die finalen Spec-Entscheidungen angepasst** (Spec `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`): **123** — ein gemeinsames `ts`, Duplikat im Batch = Fehler (`duplicate_marker`, Alias-Kollision), gestufte Limits **60** (UI) / **200** (Server), Hybrid-Füllung („Alle sichtbaren Marker"/„Zuletzt verwendete Marker"), Einheiten-Dropdown je Zeile, strukturierte Fehler `{code, params, message}` (§2.4) und `NaN`/`inf`-Härtung auch im Einzelpfad (`add_lab_value`); **124** — Faktor auch bei Custom-Markern (Nice-to-have) und Locale-Formatierung über `formatNumber`; **125** — Hinweis **abschaltbar** über die Admin-Checkbox `lab_hide_panel_disclaimer` (Transport über `panel_data`, **nicht** `get_settings`; Default `false` = sichtbar), Leerzustandstext „Alle Kategorien ausgeblendet", Karten-Disclaimer via `ui_card_lab_disclaimer` lokalisiert, Backup + Diagnostics-Redaktion. **126** bleibt unverändert (P3). |
| 2026-11-01 | **REQ-HOM-123…126/128/129 umgesetzt — Laborwerte: Batch, Undo, Retention & Sichtbarkeit** (Branch `feat/lab-batch-visibility`; Spec `docs/superpowers/specs/2026-11-01-lab-values-batch-and-visibility-design.md`, Plan `docs/superpowers/plans/2026-11-01-lab-values-batch-and-visibility.md`): Service + WS `add_lab_report` (ein `ts`/`report_ref`, Leerzeilen ignoriert, Limits 60/200, strukturierte Fehler `{code, params, message}`, ein Store-Write/ein Audit `lab_values_added` mit Rollback), symmetrisches `remove_lab_report` (voidet alle aktiven Werte eines Zeitpunkts, optional per `report_ref`, Audit `lab_report_voided`, UI-Aktion mit Sicherheitsabfrage), Mehrzeilen-Dialog in Card und Panel (Hybrid-Füllung, Einheiten-Dropdown aus `alt_units`, Single-Flight), Admin-Spalte „Umrechnung" + Badge „Einheit Pflicht", Panel-Medizin-Hinweis (Default sichtbar, abschaltbar über `lab_hide_panel_disclaimer`, Transport via `panel_data`), Karten-Disclaimer lokalisiert, Labor-Retention `lab_retention_months` (Default 0, voidet statt Archiv, ein Audit `lab_values_retention`), `lab_values.csv` inkl. voideter Zeilen + `voided_at`/`void_reason` (Re-Import: `skipped`, header-basiert und unabhängig vom Bestand; Altdateien ohne die Spalten behalten das Positionsverhalten), Beispiel-Dashboard `examples/dashboard-labs-card.yaml`. Kein neues Datenmodell (Store v5, `unique_id`s unverändert, Backup/Restore-Format unberührt; Backup-Options additiv). **Belege:** `pytest -q` → **1500 passed** (0 failed), `ruff check .` + `ruff format --check .` clean; E2E-Suite `tests_e2e/` → **24 Tests** (19 bestehende + fünf neue Laborwert-Szenarien aus Task 19). **REQ-HOM-127 bleibt offen** (eigener Plan). **Seinerzeit kein Release/Tag in diesem Schritt**; mit `0.16.2` veröffentlicht (`CHANGELOG.md` §[0.16.2]). |
| 2026-11-01 | **Neu angelegt und umgesetzt: REQ-HOM-133 — Laborwert-Katalog #73 (12 Marker, Kategorie `metabolism`, Einheiten-Härtung, B3)** (Branch `feat/73-lab-catalog-and-units`; Plan `docs/PLAN-OPEN-ISSUES.md` §3 WP3, §2 D1/D3/O-1): **ID 133** ist die nächste freie Nummer — 131 (Migrations-Härtungen A-1…A-4) und 132 (Service-Antworten/CSV-Upload) sind vergeben, `REQ-HOM-133`/`-134` hatten vor der Anlage **0 Treffer** im Repo. Inhalt: `LAB_MARKERS` 29 → **41** Keys (Bestand unverändert), neue Kategorie `metabolism` vor `other`, `alt_units` = gemeldet→kanonisch, `require_explicit_unit` für sieben Marker (Service/WS/Batch → `unit_required` auch bei Leerstring), tolerante `_norm_unit` (`u`→µ nur vor Mikro-Einheiten, Superscript-Exponenten, `Prozent`→`%`), HbA1c-`%` bleibt `unsupported_unit`, Flag in `panel_data` + Dropdown-Warnung in Karte/Panel, B3 Custom-Marker-Flag. Rein additiv: keine `unique_id`-, Store- oder Entry-Version-Änderung, `manifest.version` unangetastet. |
| 2026-11-02 | **REQ-HOM-130 umgesetzt — Entity-ID-Migration auf sprachunabhängige `object_id`s** (Branch `feat/entity-id-migration`; Spec `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md`, Plan `docs/superpowers/plans/2026-11-02-entity-id-migration.md`): Quick-Drinks `…_quick_drink_<n>` (1-basiert), Custom-Marker `…_lab_<key>`, Migration über `async_migrate_entry` (`ConfigFlow VERSION 2 → 3`, HA-freies `migration.py`, Callback setzt nur `new_entity_id`, Drift-Diagnose, fail-closed bei Kollision), Pinning für Neuregistrierungen; Härtungen **A-1** Kategorie-Validierung (`other`-Fallback), **A-2** Key-Erhalt (WS + Restore), **A-3** `WELLBEING_STATES`-Drift-Test, **A-4** E2E-Regression englische IDs (weiterhin in REQ-HOM-130 integriert, kein separates Folge-REQ). `unique_id`s, Store und Verlauf unverändert. Bewusst **MINOR 0.17.0** (Nutzerentscheidung, Spec §5.4); README-Kasten „Entity-IDs ab 0.17.0" ergänzt. **Belege:** `pytest -q` → **1566 passed** (CI-äquivalent 1565 passed, 1 skipped), `ruff` clean; `tests_e2e/` → **25 Tests** (neu `test_entity_ids_e2e.py`); Live-Migration auf `/home/hermes/ha-test` (4 Entries auf Version 3, `quick_drink_1…4`, `unique_id`s unverändert, keine Fehler). **Live-Negativprobe und Restore-Pfad sind belegt** (Kollisionsprobe: 3 migriert / 1 `target_occupied` übersprungen, Entry blieb Version 2 → nach Kollisionsauflösung + Neustart alle 4 migriert/Version 3, zweiter Neustart idempotent, Custom-Marker `…_lab_vitamin_d` migriert, Cleanup bit-identisch; `/var/tmp/opencode/migration-live/REPORT.md`). **Seinerzeit offen:** Tag/GitHub-Release, HACS-Update-Test danach und das Folge-REQ aus Spec §9 O-1 (Repair-Issue + Erfolgs-Notification); die Releases `0.17.0`–`0.17.2` sind veröffentlicht, offen bleiben HACS-Update-Test und das Folge-REQ. |
| 2026-11-02 | **B2 — Doku-Statusdrift bereinigt (Branch `chore/28-31-ci-and-e2e-hardening`):** **REQ-HOM-131** (Härtungen A-1…A-4) nachgetragen — Status **umgesetzt (0.17.0/0.17.1/0.17.2)**; die frühere Zuordnung „kein separates Härtungs-REQ" in REQ-HOM-130 ist damit überholt. **REQ-HOM-130** Release-Status von „0.17.0 noch nicht veröffentlicht" auf `0.17.2` korrigiert (`manifest.json:22`, `docs/RELEASE-NOTES-0.17.1.md`, `-0.17.2.md`). **REQ-HOM-001…004** und **008** mit belegtem Status „Umgesetzt" ergänzt; **REQ-HOM-006** (Blueprints: E2E-Import fehlt) und **REQ-HOM-010** (Text-Entity `measurement_note` fehlt) als **teilweise** belegt (für REQ-HOM-010 überholt: in Welle 2 umgesetzt, siehe Eintrag oben); **REQ-HOM-108** auf umgesetzt (grep-clean). **REQ-HOM-132** geprüft: Eintrag vollständig (Titel, Status, AK, Belege). Spec-Statusköpfe nachgezogen: Lab-Werte 0.16.0, Batch/Sichtbarkeit 0.16.2, Lexikon/Reset-Uhrzeit umgesetzt. `docs/REVIEW-2026-10-14.md`: N-11/N-13/N-14 mit Beleg auf erledigt. Keine Code-/Teständerung. |
| 2026-11-02 | **Backlog-Abgleich gegen Release 0.19.0:** Release-Kopf auf `0.19.0` (0.18.0/0.19.0 veröffentlicht); REQ-HOM-132 (0.18.0) und REQ-HOM-133 (0.19.0) ohne „noch kein Release"; „Restore offen" in REQ-HOM-007 und der Changelog-Zeile durch REQ-HOM-116 ersetzt; REQ-HOM-101/102/106/107/109-AK mit Beleg abgehakt, REQ-HOM-101 AK 4 und REQ-HOM-105 (E2E) offen; Release-Aussagen REQ-HOM-108/112/113/114 korrigiert. Keine Code-/Teständerung. |
| 2026-11-02 | **Neu aufgenommen: REQ-HOM-130 — Entity-ID-Migration auf sprachunabhängige, einheitliche `object_id`s** (Branch `feat/entity-id-migration` **noch nicht angelegt**; Spec `docs/superpowers/specs/2026-11-02-entity-id-migration-design.md` **APPROVED (2026-11-02)**, Audit `docs/reviews/entity-id-stability-audit.md` §5 Variante B): **P1 · Aufwand L · Status „Offen — geplant"** (überholt — **umgesetzt**, siehe Eintrag darüber). Inhalt: Migration der zwei abweichenden Entity-Klassen (Audit F-1 `QuickDrinkButton`, F-2 Custom-Labor-Marker) auf ein einheitliches Schema — Quick-Drinks `…_quick_drink_<n>` (**1-basiert**, aus der 0-basierten `unique_id` abgeleitet), Custom-Marker `…_lab_<key>` (nur bei slug-sicherem `key`, sonst Skip) — über `async_migrate_entry` (ConfigFlow `VERSION 2 → 3`, `async_migrate_entries` **awaited**) inklusive `suggested_object_id`-Pinning für Neuregistrierungen; `unique_id`, `original_name`, `device_id`, Store und Verlauf bleiben unverändert. Fail-closed bei Kollision/nicht eindeutigem `device_slug` (`target_occupied`, `device_slug_ambiguous`/`_unresolved`, `invalid_key`), **Version wird nur bei Erfolg** in genau einem `async_update_entry` gesetzt, Idempotenz + Retry nach Teil-Lauf. **Härtungen A-1…A-4** in REQ-HOM-130 integriert (Spec §4 führt sie ausdrücklich „in denselben Plan" und §8.2 nimmt sie in denselben REQ-Vorschlag auf — daher **kein** separates Härtungs-REQ): A-1 Kategorie-Validierung (`LAB_CATEGORIES`-Fremdwerte → `other`), A-2 Key-Erhalt für keylose Marker per Namens-Match (`previous`-Parameter), A-3 Drift-Test `WELLBEING_STATES` → `report_*` (Master/de/en), A-4 E2E-Regression englischer `object_id`s bei Systemsprache `de` inkl. Area-Fall. **Release: MINOR `0.17.0`** — **bewusste Abweichung** von der Repo-Regel „Entity-Änderung = MAJOR" (Nutzerentscheidung, Spec §5.4); Konsequenz: 💥-Migrationshinweis **an erster Stelle** in `CHANGELOG.md` und `docs/RELEASE-NOTES-0.17.0.md`, Nutzer müssen Automationen/Skripte/Dashboards/Szenen/Helfer/Template-Sensoren selbst anpassen, **der Verlauf bleibt** (Recorder-Metadaten werden auf die neue `entity_id` umgeschrieben). **Verbindlich:** Live-Migrationstest auf der geteilten Testinstanz `/home/hermes/ha-test` inkl. Negativprobe (Kollision + Retry) und Restore-Prozedur (Registry + Device-Registry + Config-Entries **gemeinsam** zurückspielen). Akzeptanzkriterien 1:1 aus Spec §8.2/§6.5 als offene Checkboxen; Belege folgen mit der Umsetzung. |
| 2026-11-06 | **Neu angelegt: REQ-HOM-134 — Anzeige-Einheiten für Laborwerte (Werkseinstellungen + Personen-Override)** (Branch `feat/lab-default-units`, Spec `docs/superpowers/specs/2026-11-05-lab-default-units-design.md`): Laborwerte bleiben **kanonisch** gespeichert, exportiert und als Sensor geführt (State, Einheit, Langzeitstatistik unverändert); nur die Anzeige in Panel und Karte konvertiert zurück. Je Marker gilt `LAB_DEFAULT_UNITS` als Werkseinstellung, pro Person übersteuerbar via `entry.options["lab_default_units"]` (Override > Werkseinstellung > kanonisch, ungültig → kanonisch, nie ein Fehler). Einheiten werden zum Dropdown („Andere …" + Freitext), Custom-Marker tragen mehrere `alt_units` (Legacy `alt_unit` bleibt lesbar); Backup enthält den Key additiv, **Restore spielt ihn in v1 nicht zurück** (F14), Diagnostics nur `{"count": n}`. Additiv: kein Store-/Backup-Schema-Bump, keine Migration, keine Entity-Identitäts-Änderung — **MINOR `0.22.0`** (Tag `v0.22.0` ↔ `manifest.version`, noch nicht veröffentlicht). Implementierung im Working Tree; die Unit-/JS-Belege sind nachgezogen und die E2E-Belege nach Spec §12.3/§12.4 sind grün (`tests_e2e/test_lab_values_e2e.py` + `tests_e2e/test_diagnostics_e2e.py` → 14 passed, 0 failed, 0 skipped; 1936 Unit-/JS-Tests passed, `ruff` clean). Alle AK abgehakt; offen ist nur der Release `0.22.0`. |
