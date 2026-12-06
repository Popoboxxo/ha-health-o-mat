# Changelog

All notable changes to HA Health-O-Mat are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). Older releases are available on the
[GitHub releases page](https://github.com/Popoboxxo/ha-health-o-mat/releases).

## [0.26.1] — 2026-12-06

### Added

- **Release notes for 0.23.0** (`docs/RELEASE-NOTES-0.23.0.md`), adopted from
  the long-open PR #94 after verifying them against the `v0.23.0` tag (41 lab
  markers, `get_lab_value` present). The rest of that PR is obsolete — it would
  have written `manifest.version` back to 0.23.1 over five later releases.

### Changed

- **`0.23.1` is marked as never released.** It was documented as a fix for the
  0.23.0 cache buster but never tagged or published; the fix shipped in 0.24.0.
  Its release notes pointed users at a version HACS could never install.
- The 0.23.0 notes now point at `0.24.0` instead of the non-existent `0.23.1`.

### Added (guards)

- `tests/test_release_docs.py` fails when a `CHANGELOG.md` version has no tag
  and is not explicitly marked as unreleased, or when a documented release has
  no `docs/RELEASE-NOTES-<version>.md`. Verified by removing the marker: the
  guard goes red.

## [0.26.0] — 2026-12-06

### Added

- **E2E version matrix: the suite now runs against the oldest supported Home
  Assistant too.** `hacs.json` promises `2026.8.0`, but the E2E stack was pinned
  to a single image (`2026.9.1`), so anything that only breaks on the minimum
  version stayed invisible until a user hit it. The compose stack gained two
  knobs — `E2E_HA_IMAGE` (image override) and `E2E_COMPOSE_PROJECT` (so the
  minimum stack can run next to the current one) — and
  `.github/workflows/e2e-matrix.yaml` exercises both ends of the range, deriving
  them from `hacs.json` and the compose default instead of a hardcoded list.
- `tests/test_e2e_matrix.py` guards that coupling: the matrix fails if the
  minimum end stops matching `hacs.json`, if the current end stops matching the
  compose default, or if the override knobs disappear. One test resolves the
  stack with `docker compose config`, so a misplaced variable is caught rather
  than a YAML string matching by accident.

### Verified

- Full suite green against **2026.8.0** (88 passed, 2 skipped) and against the
  current pin.

## [0.25.1] — 2026-12-06

### Fixed

- **The panel could be offered before its JavaScript file existed.** 0.25.0
  moved the whole frontend layer into a background task, but `PANEL_MODULE_URL`
  points at the static path — so the sidebar could offer the panel while
  `/health_o_mat/…` still answered 404. The layer is now split by cost: the
  WS API and the static route (pure in-memory registration) stay in the setup
  path *before* the panel, and only the Lovelace card resources (which touch
  the resource storage) run in the background. A test pins the order.

## [0.25.0] — 2026-12-06

### Changed

- **Entry setup no longer blocks the Home Assistant bootstrap (issue #89).**
  A cold start with two config entries was stuck in HA's
  `Waiting for integrations to complete setup` list for ~14 s, because four
  non-critical steps ran awaited, sequentially, *per entry* after the platform
  forward:

  | Step | Before | Now |
  |---|---|---|
  | Recorder statistics migration | awaited per entry | background task per entry |
  | WS-API + static path | awaited per entry | once per domain, in setup (cheap, order-critical) |
  | Lovelace card resources | awaited per entry | once per domain, background |
  | Retention (drinks/BP/lab) | awaited store write per entry | after start, then every 24 h |
  | Reminder/report timers | awaited in setup | after start (`async_at_started`) |

  Nothing becomes less reliable: all steps were already documented as
  "never setup-critical" and are idempotent. Retention still runs once
  immediately after startup, so a restart does not wait for the first daily
  tick. The static path and the panel decision stay in the setup path on
  purpose: both are in-memory, and `PANEL_MODULE_URL` points at the static
  path — registering it in the background would let the sidebar offer a panel
  whose JS still answers 404. A test guards that order.

## [0.24.3] — 2026-12-06

### Fixed

- **The symptom picker could report a value it did not offer.** Home Assistant
  requires `current_option` to be one of `options`. The stored symptom was
  resolved against the full catalog while `options` was the curated view, so
  hiding a symptom made the select report an option it no longer offered.
  `current_option` now resolves against the offered view and falls back to the
  first visible entry.
- **Hiding every symptom no longer leaves an unusable select.** An empty
  option list is not operable and makes `current_option` invalid by
  definition; the picker falls back to the full catalog in that case.

### Changed

- **Two catalog icons were duplicates** and are now distinct: `cough`
  (`mdi:weather-windy`, was shared with `sore_throat`) and `itching`
  (`mdi:gesture-tap`, was shared with `rash`). A test now guards uniqueness.

## [0.24.2] — 2026-12-06

### Added

- **Per-person symptom catalog curation (REQ-HOM-136):** each person can now
  hide symptoms from the picker and pin favorites to the top, configured in the
  symptom section of the admin panel. Both live in `entry.options`
  (`symptom_hidden`, `symptom_favorites`), are validated against the effective
  catalog (built-in + custom) and survive a restart without a config-entry
  reload.

  Hiding is a **display rule, not a resolution rule**: a hidden symptom keeps
  its name in the history and `add_symptom` still accepts it, so existing
  automations keep working. Blocking it outright would be a separate feature.

### Changed

- `panel_data.symptoms` gained a `picker` list (server-ordered: favorites
  first, hidden excluded). `catalog` stays complete and now carries `hidden`
  and `favorite`, which is what keeps history labels resolvable.
- `get_settings` gained a read-only `symptom_catalog` for the curation table.
- Backup/Restore carry both lists in `symptom_options`; a restore unions
  `hidden` and keeps the backup's favorite order. Older backups without the
  keys stay loadable.

## [0.24.1] — 2026-12-05

### Fixed

- **Symptom frequency counted the same day twice** when entries were stored with
  different timezone offsets. The affected-days counter grouped by
  `timestamp.date()`, i.e. the offset the entry was *written* with, so
  `23:30Z` and `00:30+01:00` (both 00:30 local) counted as two days. Grouping
  now uses the reader's local calendar day.
- **A future-dated symptom counted as "active" before it happened.** The write
  paths reject timestamps more than 5 minutes in the future, but an imported or
  restored backup bypasses them; a negative `now - ts` passed the expiry check.
  The read rule now applies the same tolerance.

## [0.24.0] — 2026-12-05

### Added

- **Symptom tracking (REQ-HOM-136):** symptoms are captured as point events with
  timestamp, intensity **0–10** and an optional note. A curated catalog of **16
  symptoms** ships with the integration; each person can add custom symptoms
  (stable slugs, collision suffixing — the lab-marker pattern).
- **Aggregate bar in panel and card:** daily load (sum of intensities), episode
  count, 7-day trend with a minimum-data guard (no percentage from a single
  entry) and the currently active symptoms.
- **Frequency view:** episodes and affected days per symptom over the last 30
  days.
- **Both ways to end a symptom:** an explicit `intensity: 0` entry ends it
  immediately, and a symptom without a new entry stops being active after a
  **configurable** `symptom_active_hours` (default **12 h**, range **1–72 h**).
  The automatic expiry is a pure read-time rule — nothing is written to the
  store and the history stays honest.
- **Five sensors** (`symptoms_today_load`, `symptoms_active`, `symptoms_trend`,
  `symptoms_frequency`, `symptom_last`) plus a select, a number, a free-text
  field and two buttons for headless input. The aggregated `measurement` sensors
  feed Home Assistant long-term statistics, so the load can be charted against
  drinks, caffeine, blood pressure or wellbeing.
- **Services `add_symptom` / `remove_last_symptom`** and the WebSocket commands
  `add_symptom` / `undo_symptom`; history, void and restore support the new
  `symptoms` kind.
- **Free-text parser:** `"Kopfschmerzen 7"`, `"Übelkeit 4 nach dem Essen"`,
  `"Schwindel"` (default intensity 5), `"kopfschmerz 0"` (ends it).
- **CSV dataset `symptoms`** for external correlation, plus symptom backup and
  restore (`symptom_options`).

### Changed

- **New per-person area `symptoms`** (missing key = active, like the other
  areas), switchable in the admin mask and the options flow.
- **Store schema v6:** adds `symptom_entries` per person with an idempotent
  migrator; existing data is untouched.
- **Shared retention:** symptoms follow the common `retention_months` option —
  no separate control (decision D8).

### Notes

- **No breaking change:** no `unique_id`, entity id or `translation_key` change
  on existing entities. Store schema moves 5 → 6 with a registered migrator;
  `BACKUP_VERSION` stays `3` (additive section).
- **Action item:** after the update every person gets the new symptom entities
  (additive). Disable them via the `symptoms` area if unwanted.
- **Restart Home Assistant after the update** so the cached frontend modules are
  reloaded (cache buster, `PANEL_VERSION` and `CARD_VERSION` are on `0.24.0`).

## [0.23.1] — nie veröffentlicht

> **Historischer Eintrag, kein Release.** Geplant als Fix für den stale
> Cache-Buster aus 0.23.0, aber nie getaggt und nie als GitHub-Release
> veröffentlicht; der Fix ging mit **0.24.0** raus. Weder Tag noch Release
> `v0.23.1` existieren. Eintrag bleibt nur als Historie stehen — HACS verteilt
> ausschließlich echte Releases, es gibt also nichts zu installieren.

### Fixed (in 0.24.0 ausgeliefert)

- **Frontend cache buster was stale on 0.23.0:** `?v=`, `PANEL_VERSION` and
  `CARD_VERSION` still said `0.22.1` while `manifest.version` was `0.23.0`, so
  browsers kept serving the cached modules. Fixed in 0.24.0.

## [0.23.0] — 2026-11-20

### Added

- **Multi-unit read path for lab values (REQ-HOM-135):** `get_lab_value` returns
  the current active lab value converted into a requested or resolved unit.

### Changed

- **Unified `daily_goal_ml` validation bounds** from a single source in
  `const.py`; new length limits for free-text fields.

## [0.22.1] — 2026-11-17

### Fixed

- **Panel performance:** the panel now memoises rendered HTML instead of
  rebuilding the DOM on every `hass` update; a person switch is coalesced into a
  single render; bootstrap is parallelised with the visible person first; the
  refresh debounce was raised from 150 ms to 400 ms; and `panel_data`
  aggregation runs in the executor so the event loop is no longer blocked.
- **New topbar button "Back to Home Assistant":** a same-origin referrer uses
  `history.back()`, otherwise the button falls back to the Home Assistant
  overview; includes German/English translations.
- **E2E stack:** the Home Assistant config folder is now mounted into the E2E
  runner so CSV export tests inside the container can read the exported file
  (these tests were previously red on `main`).

### Notes

- **No breaking change, no migration, no schema bump:** no `unique_id`, entity
  id, `translation_key` or entity-set change; no `async_migrate_entry`, no store
  or backup schema bump.
- **Frontend cache buster bumped:** all `?v=` cache busters, `PANEL_VERSION` and
  `CARD_VERSION` are on `0.22.1`.
- **Restart Home Assistant after the update** so the cached frontend JS modules
  are reloaded.

## [0.22.0] — 2026-11-06

### Added

- **Display units for lab values (REQ-HOM-134):** every lab marker resolves a
  display unit with the precedence **override > factory default > canonical**.
  `LAB_DEFAULT_UNITS` ships typical laboratory units for twelve markers —
  bilirubin, creatinine, total/LDL/HDL cholesterol, triglycerides, fT4, fT3,
  hemoglobin, albumin and hematocrit — while `urea` deliberately stays
  `mmol/L` (F12). Per-person overrides live in
  `entry.options["lab_default_units"]`; unknown or invalid units fall back to
  the canonical unit deterministically and never raise an error.
- **Unit dropdowns in panel and labs card:** the free-text unit input becomes a
  select built from the marker's `allowed_units` (canonical first, custom
  markers included) with an "Other …" free-text branch. Single-entry and
  report forms preselect the resolved display unit; an empty "Other …" unit
  blocks submission with a visible error instead of sending an empty unit.
  The admin mask lets each person override the display unit per marker via
  "Default (…)", including custom markers.
- **Multiple alternative units for custom markers:** additive `alt_units` map
  (`{unit: factor_to_canonical}`) next to the legacy `alt_unit`, which remains
  readable. The admin mask can add and remove additional units; the curated
  `LAB_UNITS` list backs the dropdowns, free-text units are still accepted.
- **Display conversion with one decimal source:** panel and card convert the
  canonical value into the display unit for the value, the reference bounds and
  the chart band, all derived from the same `d = min(base_d + 1, 3)`.
  `in_range` and the badge stay canonically computed.
- **Additive wire additions:** `panel_data.labs.markers[*]` gains
  `default_unit` and `allowed_units`; `get_settings` adds
  `lab_default_units`, `lab_default_units_factory`, `lab_allowed_units` and
  `lab_units`. Existing keys are unchanged.

### Changed

- **New lab option `lab_default_units`:** a display-only option without a
  config-entry reload. It is included in backups and exported as count-only
  (`{"count": n}`) in diagnostics, so marker keys and custom slugs never reach
  the public diagnostics download.
- **Unit spellings are normalised:** an override such as `MG/DL` is stored and
  returned in catalog spelling (`mg/dL`).

### Notes

- **No breaking changes, no migration:** no `unique_id`, entity-id,
  `translation_key` or entity-set change; the store schema stays `5`, the
  config-entry version stays `3` (no `async_migrate_entry`), and
  `BACKUP_VERSION` stays `3`.
- **Sensors, store and CSV stay canonical:** `native_unit_of_measurement`, the
  entity state, long-term statistics, CSV export/import and `in_range` remain
  canonical — the conversion is display-only.
- **Restore does not apply `lab_default_units` in v1 (F14):** the backup
  contains the key, but `plan_restore`/`apply_restore` ignore it, exactly like
  `lab_ref_overrides`. A follow-up issue tracks a full restore/apply path.
- **`urea` stays `mmol/L` (F12):** the catalog factor `0.357` is the BUN scale,
  so displaying `mg/dL` would distort values; the factory default is canonical
  until the catalog is corrected in a separate issue (the factor is unchanged).

## [0.21.0] — 2026-11-04

### Added

- **Measurement-note entity (REQ-HOM-010):** one `text.<person>_measurement_note`
  entity per person with an active blood-pressure area. It holds a note for the
  next reading, survives a restart (stored in the existing `store.inputs`), is
  consumed by the save button, the `add_blood_pressure` service, the
  `health_o_mat/save_measurement` WebSocket command and the CSV import, and
  shows up in `history_json` and in the blood-pressure CSV `notiz` column.
- **Fourth automation blueprint `goal_reached`:** notifies once per `off` → `on`
  transition of the person's daily-goal binary sensor. No helper entity is
  required.
- **Structured error catalog (REQ-HOM-127):** **35 stable codes** replace
  free-form error prose. **29 service** and **32 WebSocket** sites plus **4
  relay helpers** now emit `code` + typed `params`; German and English
  translations ship for all 35 codes, and the frontend resolves errors by
  `code` instead of matching message text.

### Changed

- **Quick-drink option changes apply immediately.** Editing the quick-drink
  amounts now reloads the buttons, so the new amount is booked on the next
  press — previously the old amount was booked until a manual integration
  reload.
- **Error messages are neutral and localizable** instead of German prose; the
  human-readable text is now produced from the code and its params (see
  *Breaking changes*).

### Fixed

- **Blocking I/O moved off the event loop:** `list_import_files`,
  `safe_import_path` (import path validation), `safe_restore_path` (restore
  path validation) and the manifest-version read in diagnostics now run in the
  executor instead of blocking the event loop.
- **`goal_reached` blueprint never rendered `person_name`:** blueprint inputs
  are not automatically available as template variables, so the person name was
  always empty; it is now bound explicitly via a `variables:` block.
- **E2E stack:** the E2E image ships `blueprints/`, and the E2E workflow now
  triggers on blueprint changes as well.

### Breaking changes

- **Error texts are no longer prose.** Automations, scripts or templates that
  parse German error messages must key on `code` (and `params`) instead. The
  codes are stable and documented.
- **WebSocket and service error objects additionally carry
  `translation_domain`, `translation_key` and `translation_placeholders`.** The
  **batch envelope is unchanged**.
- **New `measurement_note` text entity per person** with an active
  blood-pressure area; dashboards that auto-include entities will pick it up.

### Notes

- **No migration:** no `unique_id` change, no entity-registry migration, store
  schema stays `5`, config-entry version stays `3` (no `async_migrate_entry`
  step).

## [0.19.0] — 2026-11-02

### Added

- **Twelve new lab catalog markers (REQ-HOM-133, #73):** `mch`, `erythrocytes`,
  `hematocrit`, `mchc`, `mcv` (blood count), `albumin`,
  `alkaline_phosphatase` (liver), `phosphate` (electrolytes), `uric_acid`
  (kidney), `ciclosporin`, `everolimus` (drug levels) and `hba1c` (metabolism).
  The catalog grows from **29 to 41** entries; existing markers are unchanged.
- **New category `metabolism` ("Stoffwechsel")** with its own warning entity
  (`binary_sensor.<person>_lab_warning_metabolism`), ordered before `other`.
- **Unit required for seven markers:** `mchc`, `hematocrit`, `albumin`,
  `alkaline_phosphatase`, `phosphate`, `uric_acid` and `hba1c` answer with
  `unit_required` when the unit is missing or empty (service, WebSocket command
  and batch import). Custom markers can carry the flag
  (`require_explicit_unit`) as well.
- **More tolerant unit detection:** `umol/L` ≡ `µmol/L`, `10¹²/L` ≡ `10^12/L`
  and `Prozent` ≡ `%` are recognised. Comparison only — the canonical unit is
  still what gets stored.
- **Unit-requirement hint in the UI:** the panel report dialog and the labs card
  indicate when a marker requires a unit.

### Changed

- **`require_explicit_unit` is part of the panel payload** (previously
  deliberately omitted). Only clients evaluating `panel_data` themselves are
  affected; the built-in panel and cards are already adapted.
- Removed dead code leftovers and brought the requirement/spec status up to date
  (no behaviour change).

### Fixed

- Lab marker units spelled as `umol/L`, with superscript exponents
  (`10¹²/L`) or as `Prozent` were not matched against the canonical spellings;
  they now normalise correctly instead of being rejected.

### Notes

- **No migration:** 12 new sensors and 1 new warning binary appear per person;
  `unique_id`s, entity ids, store schema (`schema: 5`) and the `config entry`
  version (3) are unchanged. Existing entities, automations and history are not
  touched.
- **HbA1c in `%` is deliberately unsupported** (`unsupported_unit`) — only
  `mmol/mol`; the non-linear IFCC ↔ DCCT conversion is not part of this release.

## [0.18.0] — 2026-11-02

### Added

- **Service responses, opt-in (REQ-HOM-132, #71):** `export_csv`, `import_csv`,
  `backup`, `restore_backup` and `weekly_report` can return a result to the
  caller (`supports_response`). The response uses flat keys only; the `errors`
  list is capped at 20 entries, and failures stay exceptions instead of becoming
  a quiet response with `errors`.
- **WebSocket command `health_o_mat/import_csv` (#72):** accepts either
  `filename` (a file in the import folder) or `content` (UTF-8 CSV text, max.
  2 MiB); the two are mutually exclusive. The export folder is additionally
  allowed as a CSV source.
- **Atomic lab import per report:** one write per dataset plus a rollback across
  all groups of the report, so a faulty row can no longer leave a half-written
  report behind.
- **Canonical dedupe on `(ts, marker_key)`:** store, import and single-add now
  share the same duplicate rule, independent of the path the value came in
  through.

### Changed

- **Breaking — the import is admin-only:** both `health_o_mat.import_csv` and
  the `health_o_mat/import_csv` WS command require an admin user. Calls from a
  regular user or from a context without a `user_id` no longer import silently
  but report a permission error. Export, backup, restore and the capture
  services are unaffected.
- **Breaking — the blood-pressure warning threshold is inclusive:**
  `>= 140/90` now warns. Previously the panel stayed quiet at exactly 140/90
  while the binary sensor already warned; panel/tile and binary sensor agree
  now. The configurable thresholds themselves are unchanged.
- **Breaking — a correction row with the same `(ts, marker_key)` is rejected:**
  a CSV row with an identical timestamp and marker but a different value is
  `skipped` with reason `duplicate_marker` (previously it could be added on
  top). To correct a value, void the old entry first, then re-import.
- **Breaking (script users only) — `scripts/e2e_bootstrap.py` no longer prints
  secrets:** `--json-out` and stdout contain no passwords or tokens. Only
  relevant when the script is used outside the E2E chain.
- **Internal — E2E hardening:** the HA E2E image is pinned to 2026.9.1 and
  Playwright to 1.47.0; a non-admin bootstrap was added, along with 12
  admin-gate E2E tests and panel/card smoke tests.
- **Internal — requirement/spec status reconciled:** REQ/spec status headers
  were brought back in line with the shipped state.

### Removed

- **Dead code (N-12):** `logic.csv_header_footer` was removed.

[0.18.0]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.17.3...v0.18.0

## [0.17.3] — 2026-11-02

### Added

- **Lab values are a history target (#70):** `list_history` accepts
  `kind=lab_values` (aliases `lab_value`, `lab_readings`), including
  `include_voided`. Each entry carries `id`, `ts`, `created_at`, `voided_at`,
  `voided_by`, `void_reason` plus `marker_key`, `value`, `unit`, `reported_value`
  and `reported_unit`, newest first — so a lab value can be voided or restored by
  its id, symmetric to drinks, blood pressure and wellbeing.
- **Pagination and time filter for `list_history` (#70):** `limit` (1…1000; lab
  values default to 200, an over-cap value is rejected as `invalid_format` instead
  of being silently capped), `offset` (default 0), `has_more` in the response, and
  `since` as an inclusive lower bound compared on the UTC instant (offset- and
  DST-proof). The existing kinds stay unbounded when `limit` is omitted.
- **Void/restore symmetry for lab values (#70):** `void_entry`/`restore_entry` and
  the WebSocket `void`/`restore` accept `kind=lab_values`; the target-to-method
  mapping now lives in a single table in `logic.py`, and the `_LAB_STATE_*` special
  path in the service layer is gone.
- **`report_ref` stays opt-in (#70):** the sensitive report reference is only
  included with `include_report_ref: true` (default `false`).

### Fixed

- **`remove_last_entry` with `kind=lab_values` reports a validation error:** lab
  values have no global "remove last entry" (the undo is marker-specific,
  `remove_last_lab_value`), so the call now returns a clear validation message
  instead of a `KeyError`.

### Changed

- **Internal plan for the open issues:** `docs/PLAN-OPEN-ISSUES.md` records the
  implementation plan for #28, #31, #33 and #70–#73 across releases 0.17.3, 0.18.0
  and 0.19.0.

[0.17.3]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.17.2...v0.17.3

## [0.17.2] — 2026-11-02

### Fixed

- **`device_slug_ambiguous` is gone for renamed persons, renamed devices and
  foreign `device_id`s:** the object-id prefix is no longer taken from the device
  name or a single device link. It is derived from the entities that are about to be
  renamed themselves (their sibling ids, `_sibling_prefix`), so a renamed person or
  device — and a foreign `device_id` — can no longer move or block the pass. Entries
  that stayed on `config entry v2` with `device_slug_ambiguous` migrate on the next
  start.
- **Catalog lab sensors confirm and trim the prefix:** the structural anchors
  (`lab_<key>` catalog markers first) only confirm or word-boundary-trim the prefix
  derived from the migration candidates. A completely hand-renamed id forms its own
  first-token group and can never erase the prefix of the majority group; two equally
  large groups remain a genuine ambiguity instead of a guess.
- **Hint and device deviation are a warning, not a failure:** a diverging device name
  (`hint_mismatch`) or device link (`device_id_mismatch`) is reported once as a
  non-blocking warning. `recoverable` stays `True`, there is no `MIGRATION_ERROR`.

[0.17.2]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.17.1...v0.17.2

## [0.17.1] — 2026-11-02

### Fixed

- **Quick-drink migration no longer fails on hand-renamed entities:** a single
  manually renamed entity (for example `sensor.caro_gewicht`) no longer collapses the
  shared device-anchor prefix. The prefix is now derived from tokens supported by at
  least two anchors and trimmed over the majority of the candidates, so a person whose
  entry stayed on `config entry v2` after `device_slug_ambiguous` migrates on the next
  start. All quick-drink buttons are migrated again instead of being skipped.
- **`custom_entity_id` is a warning, not a failure:** an entity whose id was renamed by
  hand keeps its id on purpose. It is reported in the migration summary as a warning and
  no longer blocks the pass (`recoverable` stays `True`, no `MIGRATION_ERROR`).
- **Diagnostics report orphaned lab entities:** the diagnostics download now compares the
  expected lab-marker `unique_id`s against the entity registry and lists entities that are
  no longer created (`lab_entity_orphans`, count plus items). The report is masked — the
  person and custom marker keys are redacted, values are never included.
- **Long-term statistics are cleared when a person is removed:** `async_remove_entry`
  removes the entry's entities' long-term statistics through the recorder API, so
  statistics of a deleted person no longer linger. When the recorder is not available the
  cleanup is skipped silently.

[0.17.1]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.17.0...v0.17.1

## [0.17.0] — 2026-11-02

### 💥 Breaking changes — entity ids of quick-drink buttons and custom lab markers

- **Quick-drink buttons** are now registered by slot index instead of their label:
  `button.<device>_glas_wasser` → `button.<device>_quick_drink_1`,
  `…_flasche_wasser` → `…_quick_drink_2`, `…_tasse_kaffee` → `…_quick_drink_3`,
  `…_glas_saft` → `…_quick_drink_4` (1-based, order of the configured quick drinks).
- **Custom lab markers** are now registered from their stable key instead of the user
  text: `sensor.<device>_vitamin_d` → `sensor.<device>_lab_vitamin_d`,
  `…_hamoglobin` → `…_lab_h_moglobin` (the key is an ASCII slug).
- **You must update** automations, scripts, dashboards, scenes, helpers and template
  sensors that reference the old ids — Home Assistant does **not** rename references.
- **What stays:** `unique_id`, display names, device assignment, stored measurements and
  history. Recorder metadata (`states_meta`, `statistics_meta`) is rewritten to the new
  `entity_id`; the historical state rows themselves are untouched.
- **Automatic migration:** runs on the first start after the update (`config entry v2 → v3`).
  On an id collision the person is **not loaded** and the log lists the pairs; rename or
  remove the colliding entity and **restart Home Assistant completely** (a reload is
  blocked, the entry is marked unrecoverable).
- **Why a MINOR?** Deliberate decision: the migration is automatic and lossless and
  touches only two entity classes — but the break is real, so treat this section as
  mandatory reading.

### Added

- **Category validation for custom lab markers (REQ-HOM-130, A-1):** a category outside
  `LAB_CATEGORIES` falls back to `other` instead of producing an untranslated warning
  entity with a localized object id.
- **Marker key preservation (REQ-HOM-130, A-2):** a client that re-sends markers without a
  `key` now inherits the stored key when the name matches, so the `unique_id` cannot drift.
- **Drift regression test (REQ-HOM-130, A-3):** every wellbeing state's report-button
  translation is guarded in the master strings and both translations.

### Changed

- **English, language-independent `object_id`s (REQ-HOM-130):** quick-drink buttons and
  custom lab markers now derive their `entity_id` from the stable `unique_id` instead of the
  localized display name, so the ids no longer change with the Home Assistant system
  language. Existing persons are migrated by `async_migrate_entry` (`v2 → v3`) and freshly
  registered persons are pinned via `suggested_object_id`.
- **E2E regression for English object ids (REQ-HOM-130, A-4):** a live test asserts English
  object ids for a freshly registered person on a German-language instance, including the
  area-prefix case.

### Fixed

- **Mixed-language entity ids:** with a German system language, quick-drink buttons and
  custom lab markers could previously be registered with German label slugs; the migration
  resolves the divergence between fresh and migrated installations.

### Migration

1. Install the update via HACS and restart Home Assistant.
2. The config entry migrates automatically from `v2` to `v3` on the first start.
3. Update automations, scripts, dashboards, scenes, helpers and template sensors that use
   the old entity ids (see the table above). A backup before updating is recommended.
4. If the log reports an id collision, the person is not loaded: rename or remove the
   colliding entity and restart Home Assistant completely — a reload is blocked
   (`MIGRATION_ERROR`, `recoverable = False`).
5. After the release, check the device view for orphaned entities that are no longer
   created (for example warning entities for foreign categories, see A-1) and remove them
   manually — never by changing `unique_id`s.

[0.17.0]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.16.2...v0.17.0

## [0.16.2] — 2026-10-31

### Added

- **Batch lab report check-in (REQ-HOM-123):** new `add_lab_report` service and
  WebSocket command record several lab values of one report in a single
  operation — one shared timestamp, one optional `report_ref`, all-or-nothing
  (one invalid row rejects the whole report, empty rows are ignored), tiered
  limits of 60 rows in the UI and 200 on the server, with row-level structured
  errors (`{code, params, message}`), duplicate-marker detection and
  `NaN`/`inf` hardening that also covers the single-value `add_lab_value` path.
- **Multi-row report dialog (REQ-HOM-123):** both the card and the panel lab
  tab gained a dialog that adds, edits and removes rows with hybrid filling
  ("all visible markers" / "recently used markers"), per-row unit dropdowns
  from `alt_units`, and a single-flight submit.
- **Batch undo (REQ-HOM-128):** symmetric `remove_lab_report` service and WS
  command void all active values of one timestamp (optionally narrowed by
  `report_ref`), with a separate audit entry, a confirmation step in the UI and
  individual restores via `restore_entry`.
- **Lab unit conversion column (REQ-HOM-124):** the admin lab section lists the
  legacy-unit × factor → canonical-unit conversion per marker (including custom
  markers), formats the factor through `formatNumber` and flags markers that
  require a unit with an "unit required" badge.
- **Panel disclaimer toggle (REQ-HOM-125):** the medical note in the panel lab
  tab is visible by default and can be hidden through the new
  `lab_hide_panel_disclaimer` option, transported via `panel_data`; an empty
  state covers the "all categories hidden" case and the card disclaimer is now
  localised (German/English).
- **Lab retention (REQ-HOM-129):** new independent `lab_retention_months`
  option (0–120, default 0 = off, keeps the previous behaviour) that voids lab
  readings older than the configured window on setup with
  `void_reason: retention`, without an archive and without touching the
  drink/blood-pressure retention.
- **Example labs dashboard (REQ-HOM-126):** `examples/dashboard-labs-card.yaml`
  shows the labs card in a ready-to-use dashboard, referenced from the README
  and covered by the dashboard tests.
- **Voided lab rows in export/import (REQ-HOM-129):** `lab_values.csv` now
  includes voided rows with `voided_at`/`void_reason`; re-import skips them
  explicitly, header-based, so older files without these columns keep the
  positional behaviour.

### Fixed

- **Hybrid report buttons:** the card and panel report buttons now pass the
  config-entry id and the report dialog stays open after a validation error
  instead of closing and discarding the entered rows.

### Changed

- Documentation covers the batch extension: the README, the service reference,
  the options wizard (lab retention) and the admin section now describe the
  report services, the conversion column, the disclaimer toggle and the voided
  export rows, and the stated unit test count is 1500.
- No breaking changes: data model stays at store schema v5, no config-entry
  migration, no changes to `unique_id`s or entity IDs, and backup/restore
  compatibility is unchanged (backup options are additive).

[0.16.2]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.16.1...v0.16.2

## [0.16.1] — 2026-10-31

### Added

- **`lab_values` in the void and restore services (REQ-HOM-122):** `void_entry`
  and `restore_entry` accept `kind: lab_values`, so the last lab reading of a
  person can be voided and lab datasets can be restored through the services
  instead of the UI only.

### Fixed

- **Lab values missing from the restore selectors:** the `restore_backup`
  dataset selector, the service schema and the panel restore list now offer
  `lab_values`, matching the dataset set the backup format, CSV export and UI
  already used.

### Changed

- Documentation aligned with the four data domains: the README hero, feature
  list, options wizard, entity tables, dashboard examples, card, panel, admin,
  backup/import and E2E chapters now cover lab values, and the unit test count
  is stated as 1395.

[0.16.1]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.16.0...v0.16.1

## [0.16.0] — 2026-10-31

### Added

- **Lab values as a fourth data domain (REQ-HOM-122):** lab readings in nine
  medical categories (liver, kidney, electrolytes, lipids, thyroid, blood
  count, inflammation, digestion, drug levels) plus "other" for custom markers.
  The catalog ships 29 markers with default reference ranges (typical adult
  guide values, not a clinical norm), per-person reference overrides,
  per-category visibility, German name aliases (GPT/GOT/Gamma-GT) and
  bidirectional unit conversion (catalog units plus one optional legacy unit
  pair per custom marker). Values are stored canonically, the reported value
  and unit are kept as `reported_value`/`reported_unit`. An optional
  `report_ref` links a reading to a lab report.
- **Lab entities:** one sensor per marker and one warning binary sensor per
  category. Both are controlled by the new `areas.labs` toggle (options flow
  and admin area checkbox).
- **Lab services:** `add_lab_value` and `remove_last_lab_value`, including
  alias resolution and `unknown_marker` / `unit_required` /
  `unsupported_unit` validation.
- **Lab UI:** a dedicated `health-o-mat-labs-card`, a panel tab with a
  category swipe bar, an overview tile row, an admin section for reference
  overrides, hidden categories, custom markers and the feedback link, plus
  bilingual catalog names (`name_de`/`name_en`) and a medical disclaimer in
  card, panel and README.
- **Lab data portability:** backup format v3, restore dataset `lab_values`
  (including first-wins merge of custom markers and per-record validation on
  unknown markers), CSV export/import as `lab_values.csv`, and `lab_values`
  in the service schemas, WS export and UI dataset selector.

### Changed

- Store schema v4 → v5 (additive `lab_readings[]`); existing data is migrated
  on load without loss. No config-entry migration and no changes to existing
  `unique_id`s, entity IDs or backup compatibility (v1/v2 backups remain
  readable).

[0.16.0]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.15.0...v0.16.0

## [0.15.0] — 2026-10-26

### Added

- **Wellbeing number input:** new `number.…_wellbeing_input` entity (1–10,
  step 1) that reports the same status as the wellbeing select and the report
  buttons, so the history and `wellbeing_score` stay consistent when the value
  is entered numerically.

[0.15.0]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.14.1...v0.15.0

## [0.14.1] — 2026-10-26

### Fixed

- Removed placeholder-like braces from the `restore_backup` person-mapping
  service description (German and English), which Home Assistant validated as
  invalid placeholders and logged during setup.
- Added tests for valid placeholders and cross-language placeholder parity.

[0.14.1]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.14.0...v0.14.1

## [0.14.0] — 2026-10-26

### Added

- **History, corrections and audit:** per-person history for drinks, blood
  pressure and wellbeing; filter active/deleted; inline delete confirmation;
  restore; undo for all three types. Deletions are voided (never hard-deleted
  in the UI) and recorded in an append-only audit log. Audit cap defaults to
  1000 events per person and can be set to unlimited in the admin settings.
- **Backup restore:** merge (default) or replace, partial restore by person,
  dataset and date range, dry-run, person mapping, automatic pre-restore
  backup. Backup v2 includes the retention archive; v1 backups remain readable.
- **German/English UI:** panel, card, editor and admin follow `hass.language`
  via HA-native `common` translations, with a German fallback.
- **Reminders, weekly report and blueprints:** configurable reminders (time,
  days, notify service, quiet hours, conditions), weekly report as a Markdown
  notification (no file), `notify.*` with persistent fallback, and three
  automation blueprints.
- **Options wizard:** menu with optional sections (basics, drinks, wellbeing,
  notifications), skip, defaults and a merge-preserving summary.
- **Backdating:** drinks, blood pressure and wellbeing with a freely chosen
  timestamp (unlimited past, never future), plus “Now/Yesterday” presets.
- **Admin UI:** restore card with dry-run/`REPLACE` confirmation and an
  `audit_limit` field.

### Changed

- Deleting an entry now means **void**; `remove_last_entry` voids the last
  active entry instead of removing it (and supports `wellbeing`).
- CSV export contains active entries by default.
- Backup format v2 (additive); v1 backups are still read.
- Store schema v4 is migrated automatically on startup (IDs, `created_at`,
  void fields, audit log, wellbeing event list).

### Fixed

- Multi-source replace restores aggregate all sources per target and keep
  dry-run counts truthful.
- The archive store is loaded independently of retention, so backups,
  exports and restores include archived periods.
- Restore timestamps, deduplication and range filters are normalised to UTC;
  naive values use the local HA timezone.
- Notify delivery failure falls back to persistent notifications.
- Lifetime and retention writes are protected against partial failures.
- Replace validates records like merge; audit details no longer contain health
  values.
- Restore accepts JSON files from both the import and export folders.
- Partial `areas` updates no longer reactivate disabled areas.
- Export and backup services are admin-gated.

### Migration

1. Install the update via HACS and restart Home Assistant.
2. The store schema migrates automatically and idempotently to v4; create a
   backup first.
3. Existing v1 backups remain importable; new backups are written as v2.
4. Blueprints are not installed by HACS and must be imported manually if needed.
5. Recorder long-term statistics are not adjusted retroactively for corrections
   (documented limitation).

[0.14.0]: https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.13.0...v0.14.0

## [0.13.0] — 2026-10-25

### Added

- Optional confirmation before a wellbeing report: a per-person panel/server
  option and an independent card option, both defaulting to off.
- The confirmation button only appears while a selection is staged.

[0.13.0]: https://github.com/Popoboxxo/ha-health-o-mat/releases/tag/v0.13.0

## [0.12.0] — 2026-10-23

### Fixed

- Undo is disabled when no drink booking exists.
- Card editor person filter has an explicit edit mode.
- Panel admin offers custom images for all ten wellbeing keys.

[0.12.0]: https://github.com/Popoboxxo/ha-health-o-mat/releases/tag/v0.12.0

## [0.10.1] — 2026-10-21

### Fixed

- Wellbeing history stamps the replaced status with its own report timestamp.

[0.10.1]: https://github.com/Popoboxxo/ha-health-o-mat/releases/tag/v0.10.1

## [0.10.0] — 2026-10-21

### Added

- Configurable Lovelace card with display/input flags, drink filters, manual
  amounts and person modes.
- Public `health_o_mat.set_wellbeing` service.

[0.10.0]: https://github.com/Popoboxxo/ha-health-o-mat/releases/tag/v0.10.0

## Older releases

See the [GitHub releases page](https://github.com/Popoboxxo/ha-health-o-mat/releases).
