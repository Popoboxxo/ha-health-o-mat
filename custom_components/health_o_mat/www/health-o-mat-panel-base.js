/**
 * Health-O-Mat — Panel base module.
 *
 * Leaf module of the panel's native ES-module split: no imports, only the
 * shared constants, WebSocket command names, the component CSS and pure
 * helpers (formatting, parsing, area + person lookups) reused by the views and
 * admin modules.
 *
 * Cache-busting: the module is served with `cache_headers=True`; every import
 * specifier in sibling panel modules therefore carries the integration version
 * as a query parameter (kept in sync with manifest.json by tests/test_panel_js.py).
 */

/* --- panel identity ------------------------------------------------------- */

/* Kept in the entry module: `PANEL_TAG` is the registered webcomponent name. */

/* --- static data ---------------------------------------------------------- */

/* Quick drinks for the "Trinken" tab. `type` is the canonical drink label
 * stored on the drink (`store.add_drink`), used for the caffeine breakdown. */
export const QUICK_DRINKS = [
  {
    label: "Glas Wasser",
    labelKey: "ui_common_drink_glass_water",
    ml: 200,
    emoji: "\u{1F4A7}",
    type: "Wasser",
  },
  {
    label: "Flasche",
    labelKey: "ui_common_drink_bottle",
    ml: 500,
    emoji: "\u{1F376}",
    type: "Wasser",
  },
  {
    label: "Kaffee",
    labelKey: "ui_common_drink_coffee",
    ml: 250,
    emoji: "\u2615",
    type: "Kaffee",
  },
  {
    label: "Saft",
    labelKey: "ui_common_drink_juice",
    ml: 200,
    emoji: "\u{1F964}",
    type: "Saft",
  },
];

/* Wellbeing taps (mirrors const.WELLBEING_STATES). Index + 1 = Score;
 * bestehende Keys liegen auf den ungeraden Stufen (1/3/5/7/9). */
export const WELLBEING_STATES = [
  { key: "very_bad", label: "Sehr schlecht", emoji: "\u{1F62D}", image: "" },
  { key: "awful", label: "Elend", emoji: "\u{1F616}", image: "" },
  { key: "bad", label: "Schlecht", emoji: "\u{1F641}", image: "" },
  { key: "poor", label: "Mäßig", emoji: "\u{1F614}", image: "" },
  { key: "okay", label: "Okay", emoji: "\u{1F610}", image: "" },
  { key: "mixed", label: "Durchwachsen", emoji: "\u{1F615}", image: "" },
  { key: "good", label: "Gut", emoji: "\u{1F642}", image: "" },
  { key: "very_good", label: "Sehr gut", emoji: "\u{1F60A}", image: "" },
  { key: "great", label: "Großartig", emoji: "\u{1F604}", image: "" },
  { key: "excellent", label: "Ausgezeichnet", emoji: "\u{1F929}", image: "" },
];

/* Skala eines panel_data-Payloads: serverseitig inkl. eigener Bilder, sonst
 * der gepinnte Mirror. Defensiv: fehlende/kaputte Einträge werden gefiltert. */
export function wellbeingScale(data) {
  const server = data && Array.isArray(data.wellbeing_scale) ? data.wellbeing_scale : [];
  const cleaned = server
    .map((state) => ({
      key: state && state.key != null ? String(state.key) : "",
      label: state && state.label ? String(state.label) : "",
      emoji: state && state.emoji ? String(state.emoji) : "",
      image: state && state.image ? String(state.image) : "",
    }))
    .filter((state) => state.key)
    .map((state) => ({
      ...state,
      // The label is a UI string, not user data: translate by canonical key.
      label: t(`ui_common_wb_${state.key}`, state.label),
    }));
  if (cleaned.length) return cleaned;
  return WELLBEING_STATES.map((state) => ({
    ...state,
    label: t(`ui_common_wb_${state.key}`, state.label),
  }));
}

/* Emoji oder eigenes Bild eines Wellbeing-Zustands. */
export function wellbeingVisual(state, cls) {
  const css = cls ? String(cls) : "wb-img";
  const emoji = escapeHtml((state && state.emoji) || "\u{1F642}");
  const image = state && state.image ? String(state.image) : "";
  if (!image) return `<span class="emoji" aria-hidden="true">${emoji}</span>`;
  return `<img class="${escapeHtml(css)}" src="${escapeHtml(image)}" alt="" loading="lazy" onerror="this.style.display='none';this.nextElementSibling.style.display='inline'" /><span class="emoji" aria-hidden="true" style="display:none">${emoji}</span>`;
}

/* WHO blood-pressure category keys (logic.bp_category) -> label + colour. */
export const BP_CATEGORIES = {
  optimal: { label: "Optimal", labelKey: "ui_common_bp_optimal", cls: "good" },
  normal: { label: "Normal", labelKey: "ui_common_bp_normal", cls: "good" },
  high_normal: { label: "Hochnormal", labelKey: "ui_common_bp_high_normal", cls: "ok" },
  grade_1: { label: "Hypertonie Grad 1", labelKey: "ui_common_bp_grade_1", cls: "warn" },
  grade_2: { label: "Hypertonie Grad 2", labelKey: "ui_common_bp_grade_2", cls: "warn" },
  grade_3: { label: "Hypertonie Grad 3", labelKey: "ui_common_bp_grade_3", cls: "bad" },
  crisis: { label: "Krise", labelKey: "ui_common_bp_crisis", cls: "bad" },
};

/* Pace labels (ws_api.compute_pace). */
export const PACE_INFO = {
  goal_reached: {
    text: "Tagesziel erreicht",
    textKey: "ui_common_pace_goal_reached",
    cls: "good",
  },
  ahead: { text: "Auf Kurs (voraus)", textKey: "ui_common_pace_ahead", cls: "good" },
  on_track: { text: "Auf Kurs", textKey: "ui_common_pace_on_track", cls: "ok" },
  behind: { text: "Zu langsam", textKey: "ui_common_pace_behind", cls: "warn" },
};

/* WebSocket commands. Admin-only ones are server-gated as well (see the entry
 * module header). */
export const WS = {
  listPersons: "health_o_mat/list_persons",
  panelData: "health_o_mat/panel_data",
  subscribe: "health_o_mat/subscribe",
  bookDrink: "health_o_mat/book_drink",
  undoLast: "health_o_mat/undo_last",
  saveMeasurement: "health_o_mat/save_measurement",
  setWellbeing: "health_o_mat/set_wellbeing",
  // Symptome (REQ-HOM-136). Without these entries the panel sends
  // `type: undefined`, the call fails and NOTHING is written — the whole
  // symptom tab is dead while the markup still renders.
  addSymptom: "health_o_mat/add_symptom",
  addSymptomText: "health_o_mat/add_symptom_text",
  undoSymptom: "health_o_mat/undo_symptom",
  // Laborwerte (REQ-HOM-122).
  addLabValue: "health_o_mat/add_lab_value",
  addLabReport: "health_o_mat/add_lab_report",
  removeLabReport: "health_o_mat/remove_lab_report",
  listHistory: "health_o_mat/list_history",
  voidEntry: "health_o_mat/void_entry",
  restoreEntry: "health_o_mat/restore_entry",
  getUiSettings: "health_o_mat/get_ui_settings",
  setUiSettings: "health_o_mat/set_ui_settings",
  // Admin-only (server-gated; see "Admin surface" above).
  getSettings: "health_o_mat/get_settings",
  setSettings: "health_o_mat/set_settings",
  exportCsv: "health_o_mat/export_csv",
  startPersonFlow: "health_o_mat/start_person_flow",
  deletePerson: "health_o_mat/delete_person",
  backup: "health_o_mat/backup",
  restoreBackup: "health_o_mat/restore_backup",
  listImportFiles: "health_o_mat/list_import_files",
};

/* Feature areas per person (mirrors areas.py). A missing key means "enabled". */
export const AREA_KEYS = ["drink", "bp", "wellbeing", "symptoms", "labs"];

export const AREA_LABELS = {
  drink: "Trinken",
  bp: "Blutdruck",
  wellbeing: "Wohlbefinden",
  symptoms: "Symptome",
  labs: "Laborwerte",
};

/* Detail tabs, in fixed order; `area` links a tab to its feature toggle. */
export const TABS = [
  { key: "drink", label: "Trinken", labelKey: "ui_common_area_drink", area: "drink" },
  { key: "bp", label: "Blutdruck", labelKey: "ui_common_area_bp", area: "bp" },
  {
    key: "wellbeing",
    label: "Wohlbefinden",
    labelKey: "ui_common_area_wellbeing",
    area: "wellbeing",
  },
  // Subjektives Empfinden gehört neben das Wohlbefinden, nicht zu den Messwerten.
  { key: "symptoms", label: "Symptome", labelKey: "ui_panel_tab_symptoms", area: "symptoms" },
  { key: "labs", label: "Laborwerte", labelKey: "ui_panel_tab_labs", area: "labs" },
];

/* Detail-Tab -> kanonisches Korrektur-Ziel der History-API. */
export const TAB_HISTORY_KIND = {
  drink: "drinks",
  bp: "blood_pressure",
  wellbeing: "wellbeing",
  symptoms: "symptoms",
};

/* Korrektur-Ziel -> Anzeige-Label (Filter/Statustexte). */
export const HISTORY_KIND_LABELS = {
  drinks: "Getränke",
  blood_pressure: "Blutdruck",
  wellbeing: "Wohlbefinden",
  symptoms: "Symptome",
};

export const HISTORY_KIND_KEYS = {
  drinks: "ui_common_kind_drinks",
  blood_pressure: "ui_common_kind_blood_pressure",
  wellbeing: "ui_common_kind_wellbeing",
  symptoms: "ui_common_kind_symptoms",
};

/* Maximal gerenderte Einträge je Verlauf (die API liefert bereits neueste
 * zuerst; der Deckel hält die Liste mobil kurz). */
export const HISTORY_LIMIT = 50;

/* Restore-Verwaltung (REQ-HOM-116 UI): Datensätze und Bestätigungswort
 * spiegeln `restore.DATASETS`/`restore.REPLACE_CONFIRM`. */
export const RESTORE_DATASETS = [
  { value: "drinks", label: "Getränke", labelKey: "ui_common_dataset_drinks" },
  { value: "blood_pressure", label: "Blutdruck", labelKey: "ui_common_dataset_blood_pressure" },
  { value: "wellbeing", label: "Wohlbefinden", labelKey: "ui_common_dataset_wellbeing" },
  { value: "lab_values", label: "Laborwerte", labelKey: "ui_common_dataset_lab_values" },
];
export const RESTORE_MODES = [
  { value: "merge", label: "Zusammenführen", labelKey: "ui_common_mode_merge" },
  { value: "replace", label: "Ersetzen", labelKey: "ui_common_mode_replace" },
];
export const RESTORE_CONFIRM_WORD = "REPLACE";

/* Admin settings form. Structural limits mirror the backend schema so obvious
 * mistakes are caught before a round-trip; they are NOT a security boundary —
 * the server validates everything again. They are deliberately never STRICTER
 * than the server (ws_api.SETTINGS_SCHEMA), otherwise a value the server would
 * accept could not be saved. */
export const SETTINGS_LIMITS = {
  goalMin: 1,
  goalMax: 20000,
  resetMin: 0,
  resetMax: 23,
  // Both BP thresholds are validated as const.MIN_BP_VALUE..MAX_BP_VALUE
  // server-side (40..260) — one shared pair, intentionally.
  thresholdMin: 40,
  thresholdMax: 260,
  retentionMin: 0,
  retentionMax: 120,
  // Audit log cap: 0 = unlimited; MAX_AUDIT_LIMIT in const.py.
  auditMin: 0,
  auditMax: 1000000,
  quickMlMin: 1,
  quickMlMax: 10000,
  maxQuickDrinks: 4,
  minQuickDrinks: 1,
  // Symptom activity window (REQ-HOM-136); mirrors const.py 1..72.
  symptomHoursMin: 1,
  symptomHoursMax: 72,
};

/* Display fallbacks used ONLY when `get_settings` omits a key (the contract
 * lists every key, so this is a defensive default, not a data model). The
 * numbers mirror const.py (DEFAULT_DAILY_GOAL_ML, DEFAULT_SYS_THRESHOLD, …). */
export const SETTINGS_FALLBACKS = {
  daily_goal_ml: 2000,
  daily_reset_hour: 0,
  sys_threshold: 140,
  dia_threshold: 90,
  retention_months: 0,
  audit_limit: 1000,
  enable_sidebar_panel: false,
  wellbeing_confirm: false,
  quick_icon: "mdi:cup-water",
};

/* Export datasets (mirrors the `export_csv` service schema). */
export const EXPORT_DATASETS = [
  { value: "all", label: "Alles", labelKey: "ui_common_dataset_all" },
  { value: "drinks", label: "Getränke", labelKey: "ui_common_dataset_drinks" },
  {
    value: "blood_pressure",
    label: "Blutdruck",
    labelKey: "ui_common_dataset_blood_pressure",
  },
  {
    value: "lab_values",
    label: "Laborwerte",
    labelKey: "ui_common_dataset_lab_values",
  },
];

export const RING_RADIUS = 42;
export const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;
/* Schreibbursts (z. B. mehrere Buchungen hintereinander) sollen nicht sieben
 * Reload-Zyklen pro Sekunde auslösen — 400 ms bündelt sie, ohne das Panel für
 * den Nutzer spürbar träge zu machen. */
export const REFRESH_DEBOUNCE_MS = 400;

/* --- component CSS -------------------------------------------------------- */

export const PANEL_CSS = `
  :host {
    display: block; min-height: 100vh;
    background: var(--primary-background-color, #fafafa);
    color: var(--primary-text-color, #212121);
    -webkit-tap-highlight-color: transparent;
  }
  * { box-sizing: border-box; }
  .page { display: flex; flex-direction: column; min-height: 100vh; }

  .topbar {
    position: sticky; top: 0; z-index: 5;
    display: flex; align-items: center; gap: 8px; padding: 8px 12px;
    background: var(--app-header-background-color, var(--primary-color, #03a9f4));
    color: var(--app-header-text-color, var(--text-primary-color, #fff));
    box-shadow: 0 1px 4px rgba(0,0,0,.2);
  }
  .topbar .title { flex: 1; display: flex; align-items: center; gap: 8px;
    font-size: 1.05rem; font-weight: 600; min-width: 0; }
  .topbar .title .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .icon-btn {
    font: inherit; cursor: pointer; border: none; border-radius: 10px;
    background: rgba(255,255,255,.16); color: inherit;
    min-width: 44px; min-height: 44px; padding: 0 10px; font-size: 1.2rem;
    display: inline-flex; align-items: center; justify-content: center;
  }
  .icon-btn:active { transform: scale(.95); }
  .icon-btn[disabled] { opacity: .5; cursor: default; }

  .content { flex: 1; width: 100%; max-width: 1200px; margin: 0 auto; padding: 12px; }
  .footer {
    padding: 10px 12px 18px; text-align: center;
    font-size: .72rem; color: var(--secondary-text-color, #727272);
  }

  .grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
  @media (min-width: 600px) { .grid { grid-template-columns: repeat(2, 1fr); } }
  @media (min-width: 1000px) {
    .grid { grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
  }

  .tile {
    text-align: left; font: inherit; cursor: pointer;
    display: flex; flex-direction: column; gap: 10px; padding: 14px;
    border-radius: 16px;
    background: var(--card-background-color, var(--ha-card-background, #fff));
    color: var(--primary-text-color, #212121);
    border: 1px solid var(--divider-color, rgba(0,0,0,.08));
    box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08));
    transition: box-shadow .12s ease, transform .12s ease;
  }
  .tile:hover { box-shadow: 0 3px 12px rgba(0,0,0,.16); }
  .tile:active { transform: scale(.99); }
  .tile:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  .tile.loading { cursor: default; opacity: .85; }
  .tile-head { display: flex; align-items: center; gap: 8px; }
  .tile-name { flex: 1; font-size: 1.05rem; font-weight: 600; min-width: 0;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tile-main { display: flex; align-items: center; gap: 14px; }
  .tile-stats { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .tile-ml { font-size: 1.15rem; font-weight: 700; }
  .tile-sub { font-size: .8rem; color: var(--secondary-text-color, #727272); }
  .tile-row { display: flex; align-items: center; gap: 8px; font-size: .92rem;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tile-row .em, .tile-row .emoji { font-size: 1.1rem; flex: none; }
  .tile-row .muted { color: var(--secondary-text-color, #727272); }

  .dot { width: 10px; height: 10px; border-radius: 50%;
    background: var(--primary-color, #03a9f4); flex: none; }

  .ring { position: relative; width: 132px; height: 132px; flex: none; }
  .ring.compact { width: 72px; height: 72px; }
  .ring svg { width: 100%; height: 100%; display: block; }
  .ring-track { fill: none; stroke: var(--divider-color, rgba(0,0,0,.12)); stroke-width: 8; }
  .ring-fill {
    fill: none; stroke: var(--primary-color, #03a9f4); stroke-width: 8; stroke-linecap: round;
    transition: stroke-dashoffset .45s ease;
  }
  .ring-fill.done { stroke: var(--success-color, #43a047); }
  .ring-label {
    position: absolute; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center; text-align: center; line-height: 1.12;
  }
  .ring-pct { font-weight: 700; font-size: 1.5rem; }
  .ring.compact .ring-pct { font-size: .95rem; }
  .ring-sub { font-size: .72rem; color: var(--secondary-text-color, #727272); margin-top: 2px; }

  .card {
    background: var(--card-background-color, var(--ha-card-background, #fff));
    border: 1px solid var(--divider-color, rgba(0,0,0,.08));
    border-radius: 16px; padding: 14px;
    display: flex; flex-direction: column; gap: 12px;
  }

  .btn {
    font: inherit; cursor: pointer; border: none; border-radius: 12px;
    padding: 12px 14px; min-height: 48px;
    background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff);
    font-weight: 600; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    touch-action: manipulation; transition: filter .15s ease, transform .1s ease;
  }
  .btn:hover { filter: brightness(1.06); }
  .btn:active { transform: scale(.98); }
  .btn:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  .btn[disabled] { opacity: .55; cursor: default; filter: none; }
  .btn.ghost { background: transparent; color: var(--primary-color, #03a9f4);
    border: 1px solid var(--primary-color, #03a9f4); }

  .quick { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  @media (min-width: 600px) { .quick { grid-template-columns: repeat(4, 1fr); } }
  .quick .btn { flex-direction: column; min-height: 66px; }
  .quick .btn .ml { font-size: .75rem; font-weight: 400; opacity: .9; }

  .freetext { display: flex; gap: 8px; }
  .freetext input {
    flex: 1; min-width: 0; min-height: 48px; padding: 10px 12px; font: inherit;
    border-radius: 12px; border: 1px solid var(--divider-color, rgba(0,0,0,.2));
    background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
  }
  .freetext .btn { flex: none; }

  .tabs { display: flex; gap: 4px; background: var(--secondary-background-color, rgba(0,0,0,.04));
    padding: 4px; border-radius: 12px; }
  .tab { flex: 1; cursor: pointer; border: none; background: transparent; font: inherit;
    color: var(--primary-text-color, #212121); font-weight: 600; padding: 10px 6px;
    min-height: 44px; border-radius: 9px; }
  .tab.active { background: var(--card-background-color, #fff);
    box-shadow: 0 1px 2px rgba(0,0,0,.15); color: var(--primary-color, #03a9f4); }
  .tab:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }

  .person-head { display: flex; align-items: center; gap: 10px; margin: 2px 0 12px;
    font-size: 1.15rem; font-weight: 600; }
  .views { display: flex; flex-direction: column; gap: 12px; }

  .kv { display: flex; justify-content: space-between; gap: 12px; font-size: .95rem; }
  .kv .k { color: var(--secondary-text-color, #727272); }
  .kv .v { font-weight: 600; text-align: right; }

  .status { display: inline-flex; align-items: center; gap: 6px; font-size: .85rem;
    padding: 4px 10px; border-radius: 999px; font-weight: 600; }
  .status.good { color: var(--success-color, #43a047); background: rgba(67,160,71,.14); }
  .status.ok { color: var(--primary-color, #03a9f4); background: rgba(3,169,244,.14); }
  .status.warn { color: var(--warning-color, #ff9800); background: rgba(255,152,0,.16); }
  .status.bad { color: var(--error-color, #db4437); background: rgba(219,68,55,.14); }

  .banner { display: flex; align-items: center; gap: 10px; padding: 10px 12px;
    border-radius: 12px; font-size: .9rem;
    background: var(--secondary-background-color, rgba(0,0,0,.04));
    border-left: 4px solid var(--error-color, #db4437);
    color: var(--error-color, #db4437); font-weight: 600; }
  .banner.info { border-left-color: var(--primary-color, #03a9f4);
    color: var(--primary-text-color, #212121); font-weight: 500; }

  .msg { padding: 14px; border-radius: 12px;
    background: var(--secondary-background-color, rgba(0,0,0,.04));
    color: var(--secondary-text-color, #727272); }
  .msg.error { color: var(--error-color, #db4437); }
  .msg .btn { margin-top: 12px; }

  .bd-row { display: grid; grid-template-columns: 84px 1fr auto; gap: 8px;
    align-items: center; font-size: .88rem; }
  .bd-track { height: 10px; border-radius: 6px; overflow: hidden;
    background: var(--divider-color, rgba(0,0,0,.1)); }
  .bd-fill { height: 100%; background: var(--primary-color, #03a9f4); }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { padding: 5px 10px; border-radius: 999px; font-size: .82rem;
    background: var(--secondary-background-color, rgba(0,0,0,.05)); }

  .bp-head { display: flex; flex-direction: column; gap: 4px; }
  .bp-big { font-size: 2.5rem; font-weight: 700; line-height: 1; }
  .bp-meta { font-size: .9rem; color: var(--secondary-text-color, #727272);
    display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .bp-inputs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
  .field { display: flex; flex-direction: column; gap: 4px; font-size: .8rem;
    color: var(--secondary-text-color, #727272); min-width: 0; }
  .field input, .field select, .field textarea {
    width: 100%; min-height: 48px; padding: 8px 10px; font: inherit;
    border-radius: 10px; border: 1px solid var(--divider-color, rgba(0,0,0,.2));
    background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
  }
  .ts-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; }
  .ts-row .field { flex: 1 1 180px; }
  .ts-quick { display: flex; gap: 8px; }
  .ts-quick .btn { flex: none; }
  .spark { display: flex; align-items: flex-end; gap: 4px; height: 72px; padding-top: 4px; }
  .spark .bar { flex: 1; min-width: 5px; border-radius: 4px 4px 0 0;
    background: var(--primary-color, #03a9f4); }

  .wb-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(64px, 1fr)); gap: 8px; }
  .wb-btn {
    font: inherit; cursor: pointer; min-height: 86px; padding: 8px 2px;
    border-radius: 14px; border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
  }
  .wb-btn:active { transform: scale(.97); }
  .wb-btn:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  .wb-btn .emoji { font-size: 1.9rem; line-height: 1; }
  .wb-btn .wb-img { width: 2.1rem; height: 2.1rem; object-fit: cover; border-radius: 50%; }
  .history-item .wb-img, .tile-row .wb-img { width: 1.4rem; height: 1.4rem; object-fit: cover; border-radius: 50%; }
  .wb-btn .lbl { font-size: .72rem; color: var(--secondary-text-color, #727272); text-align: center; }
  .wb-btn.active { border-color: var(--primary-color, #03a9f4);
    background: var(--secondary-background-color, rgba(3,169,244,.1)); }
  /* Vorgemerkte, noch NICHT übernommene Auswahl (REQ-HOM-114) — bewusst
     anders als der gespeicherte active-Zustand: gestrichelter Rahmen. */
  .wb-btn.pending { border-style: dashed; border-width: 2px;
    border-color: var(--primary-color, #03a9f4);
    background: var(--secondary-background-color, rgba(3,169,244,.04)); }
  .wb-confirm { display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    padding-top: 8px; }
  .wb-confirm .wb-pending-hint { flex: 1 1 auto; font-size: .82rem;
    color: var(--secondary-text-color, #727272); }
  @media (max-width: 400px) { .wb-btn .lbl { display: none; } }

  /* --- Verlauf / Korrekturen (REQ-HOM-115) ------------------------------- */
  .history-head { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
  .history-head .muted { margin-left: auto; }
  .history-filter { display: flex; flex-wrap: wrap; gap: 8px; }
  .history-filter .chip {
    font: inherit; cursor: pointer; min-height: 44px; padding: 8px 12px;
    border: 1px solid var(--divider-color, rgba(0,0,0,.2)); border-radius: 999px;
    background: transparent; color: var(--primary-text-color, #212121);
  }
  .history-filter .chip.active {
    border-color: var(--primary-color, #03a9f4); color: var(--primary-color, #03a9f4);
    background: var(--secondary-background-color, rgba(3,169,244,.1)); font-weight: 600;
  }
  .history-filter .chip:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  .history-list { list-style: none; margin: 0; padding: 0;
    display: flex; flex-direction: column; }
  /* Symptome (REQ-HOM-136): Kachelzeile + Häufigkeitstabelle + Hinweis. */
  .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 8px; margin: 0 0 12px; }
  .kpi { display: flex; flex-direction: column; gap: 2px; padding: 10px 12px;
    border-radius: 10px; background: var(--secondary-background-color, rgba(0,0,0,.04)); }
  .kpi-value { font-size: 1.25rem; font-weight: 700; line-height: 1.2; }
  .kpi-label { font-size: .72rem; color: var(--secondary-text-color, #727272); }
  .data-table { width: 100%; border-collapse: collapse; font-size: .82rem; }
  .data-table th, .data-table td { text-align: left; padding: 6px 8px;
    border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.08)); }
  .data-table th { font-weight: 600; color: var(--secondary-text-color, #727272); }
  .data-table tr:last-child td { border-bottom: none; }
  .disclaimer { margin-bottom: 10px; padding: 8px 10px; border-radius: 8px;
    background: var(--secondary-background-color, rgba(0,0,0,.04)); }
  .small { font-size: .78rem; }
  .symptom-active { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .history-item { display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
    min-width: 0; padding: 8px 0;
    border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.08)); }
  .history-item:last-child { border-bottom: none; }
  .history-main { display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
    min-width: 0; flex: 1 1 220px; font-size: .85rem; }
  .history-main .emoji { font-size: 1.2rem; line-height: 1; flex: none; }
  .history-time { flex: none; font-size: .72rem;
    color: var(--secondary-text-color, #727272); }
  .history-text { min-width: 0; overflow-wrap: anywhere; }
  .history-item.voided .history-time, .history-item.voided .history-text {
    text-decoration: line-through; opacity: .7; }
  .history-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-left: auto; }
  .history-actions .btn { min-height: 44px; padding: 8px 12px; font-size: .8rem; }
  .history-confirm { display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
    font-size: .8rem; }
  .history-confirm .btn { min-height: 44px; padding: 8px 12px; font-size: .8rem; }
  .history-status.ok { color: var(--success-color, #43a047); }
  @media (max-width: 400px) {
    .history-item { align-items: flex-start; }
    .history-actions { margin-left: 0; width: 100%; }
    .history-actions .btn { flex: 1 1 auto; }
  }

  /* --- Blutdruck-Verlauf ------------------------------------------------- */
  .bp-chart { width: 100%; }
  .bp-chart svg { width: 100%; height: auto; display: block; }
  .bp-chart .grid-line { stroke: var(--divider-color, rgba(0,0,0,.12)); stroke-width: 1; }
  .bp-chart .axis-text { fill: var(--secondary-text-color, #727272); font-size: 10px; }
  .bp-chart .bp-line { fill: none; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
  .bp-chart .bp-line.bp-sys { stroke: var(--error-color, #db4437); }
  .bp-chart .bp-line.bp-dia { stroke: var(--primary-color, #03a9f4); }
  .bp-chart .bp-point.bp-sys { fill: var(--error-color, #db4437); }
  .bp-chart .bp-point.bp-dia { fill: var(--primary-color, #03a9f4); }
  .bp-legend { display: flex; gap: 14px; font-size: .78rem; padding-top: 4px; }
  .bp-legend .bp-sys { color: var(--error-color, #db4437); font-weight: 600; }
  .bp-legend .bp-dia { color: var(--primary-color, #03a9f4); font-weight: 600; }

  /* --- Wohlbefinden-Score-Chart (REQ-HOM-112) ---------------------------- */
  .wb-chart { width: 100%; }
  .wb-chart svg { width: 100%; height: auto; display: block; }
  .wb-chart .grid-line { stroke: var(--divider-color, rgba(0,0,0,.12)); stroke-width: 1; }
  .wb-chart .axis-text { fill: var(--secondary-text-color, #727272); font-size: 11px; }
  .wb-chart .axis-extreme { fill: var(--primary-text-color, #212121); font-weight: 700; }
  .wb-chart .area { fill: var(--primary-color, #03a9f4); opacity: .12; }
  .wb-chart .line { fill: none; stroke: var(--primary-color, #03a9f4); stroke-width: 2.5;
    stroke-linecap: round; stroke-linejoin: round; }
  .wb-chart .point { fill: var(--card-background-color, #fff);
    stroke: var(--primary-color, #03a9f4); stroke-width: 2; }
  .wb-chart .point-current { fill: var(--primary-color, #03a9f4);
    stroke: var(--card-background-color, #fff); stroke-width: 2.5; }

  .muted { color: var(--secondary-text-color, #727272); font-size: .85rem; }

  /* --- Admin/Settings (L3, concept 4.5 / §8.4) --------------------------- */
  .settings-form { display: flex; flex-direction: column; gap: 12px; }
  .settings-grid { display: grid; grid-template-columns: 1fr; gap: 10px; }
  @media (min-width: 600px) { .settings-grid { grid-template-columns: repeat(2, 1fr); } }
  .hint { font-size: .75rem; color: var(--secondary-text-color, #727272); line-height: 1.35; }
  .field code, .settings-form code {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: .8rem;
  }
  .field textarea {
    min-height: 190px; resize: vertical; line-height: 1.45;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: .85rem;
  }
  .qd-list { display: flex; flex-direction: column; gap: 10px; }
  .qd-slot {
    display: grid; grid-template-columns: 1fr; gap: 8px; padding: 10px;
    border-radius: 12px; border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    background: var(--secondary-background-color, rgba(0,0,0,.02));
  }
  @media (min-width: 700px) {
    .qd-slot { grid-template-columns: 2fr 1fr 2fr auto; align-items: end; }
  }
  .qd-slot .btn { min-height: 44px; min-width: 44px; padding: 10px 12px; }
  .check { display: flex; align-items: center; gap: 10px; font-size: .95rem; min-height: 48px; }
  .check input { width: 22px; height: 22px; flex: none; }
  .export-row { display: grid; grid-template-columns: 1fr; gap: 10px; }
  @media (min-width: 600px) { .export-row { grid-template-columns: 1fr auto; align-items: end; } }
  .settings-status { border-radius: 12px; padding: 10px 12px; font-size: .9rem; font-weight: 600; }
  .settings-status.ok { color: var(--success-color, #43a047); background: rgba(67,160,71,.14); }
  .settings-status.err { color: var(--error-color, #db4437); background: rgba(219,68,55,.14); }
  .settings-actions { display: flex; flex-wrap: wrap; gap: 10px; }
  .settings-actions .btn { flex: 1 1 190px; }
  .card-title { font-weight: 600; font-size: .95rem; }

  /* --- Person management (D7) -------------------------------------------- */
  .person-list { display: flex; flex-direction: column; gap: 10px; }
  .person-manage {
    display: flex; flex-direction: column; gap: 8px; padding: 10px;
    border-radius: 12px; border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    background: var(--secondary-background-color, rgba(0,0,0,.02));
  }
  .person-manage .kv { align-items: center; }

  /* --- Restore-Verwaltung (REQ-HOM-116 UI) ------------------------------- */
  .restore-row { display: grid; grid-template-columns: 1fr; gap: 10px; }
  @media (min-width: 600px) {
    .restore-row { grid-template-columns: 1fr auto; align-items: end; }
  }
  .restore-datasets { display: flex; flex-wrap: wrap; gap: 4px 16px; }
  .restore-advanced { border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    border-radius: 12px; padding: 8px 12px; }
  .restore-advanced summary { cursor: pointer; min-height: 44px; display: flex;
    align-items: center; font-size: .88rem; font-weight: 600; }
  .restore-advanced .field { margin-top: 8px; }
  .restore-advanced textarea { min-height: 96px; }
  .restore-result { display: flex; flex-direction: column; gap: 6px;
    border-radius: 12px; padding: 10px 12px;
    background: var(--secondary-background-color, rgba(0,0,0,.04)); }
  .restore-result.ok { border-left: 4px solid var(--success-color, #43a047); }
  .restore-result.err { border-left: 4px solid var(--error-color, #db4437); }
  .restore-result ul { margin: 0; padding-left: 18px; font-size: .82rem; }
  .restore-result li { overflow-wrap: anywhere; }

  /* --- Laborwerte (REQ-HOM-122) ------------------------------------------ */
  .labs-disclaimer {
    padding: 8px 10px; border-radius: 8px; font-size: .9rem; margin-bottom: 8px;
    background: var(--warning-color, #ff9800); color: #fff;
  }
  .lab-category-bar { display: flex; align-items: center; gap: 6px;
    overflow-x: auto; padding: 2px 0; scrollbar-width: thin; }
  .lab-category-bar .btn { flex: none; min-width: 44px; min-height: 44px;
    padding: 0 10px; }
  .lab-category {
    flex: none; font: inherit; cursor: pointer; min-height: 44px;
    padding: 8px 14px; border-radius: 999px; font-weight: 600;
    border: 1px solid var(--divider-color, rgba(0,0,0,.2));
    background: transparent; color: var(--primary-text-color, #212121);
    white-space: nowrap;
  }
  .lab-category.active {
    border-color: var(--primary-color, #03a9f4);
    color: var(--primary-color, #03a9f4);
    background: var(--secondary-background-color, rgba(3,169,244,.1));
  }
  .lab-category:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }

  .lab-rows { display: flex; flex-direction: column; gap: 10px; }
  .lab-row {
    display: flex; flex-direction: column; gap: 8px; padding: 12px 14px;
    border-radius: 16px;
    background: var(--card-background-color, var(--ha-card-background, #fff));
    border: 1px solid var(--divider-color, rgba(0,0,0,.08));
  }
  .lab-row-main { display: flex; align-items: baseline; gap: 10px; min-width: 0; }
  .lab-row-name { flex: 1 1 auto; min-width: 0; font-weight: 600;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lab-row-value { flex: none; font-size: 1.05rem; font-weight: 700; }
  .lab-subline { font-size: .78rem; }
  .lab-chart { width: 100%; }

  .lab-entry-form {
    border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    border-radius: 12px; padding: 8px 12px;
    background: var(--secondary-background-color, rgba(0,0,0,.02));
  }
  .lab-entry-form > summary { cursor: pointer; min-height: 44px; display: flex;
    align-items: center; font-size: .9rem; font-weight: 600; }
  .lab-entry-form .field { margin-top: 8px; }

  .lab-report-form { margin-top: 8px; }
  .lab-report-form > summary { cursor: pointer; min-height: 44px; display: flex;
    align-items: center; font-weight: 600; }
  .lab-report-fill { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
  .lab-report-rows { display: flex; flex-direction: column; gap: 8px; margin-top: 8px; }
  .lab-report-row {
    display: grid;
    grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr) auto;
    gap: 8px; align-items: center;
  }
  .lab-report-actions {
    display: flex; justify-content: space-between; gap: 8px;
    margin-top: 8px; flex-wrap: wrap;
  }
  .lab-report-discard { display: flex; justify-content: flex-end; margin: 8px 0; }

  .lab-custom-list { list-style: none; margin: 8px 0 0; padding: 0;
    display: flex; flex-direction: column; gap: 6px; }
  .lab-custom-list li { display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
    padding: 6px 0; font-size: .85rem;
    border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.08)); }
  .lab-custom-list li:last-child { border-bottom: none; }
  .lab-custom-list .btn { margin-left: auto; min-height: 44px; min-width: 44px;
    padding: 8px 12px; }
  /* Anzeige-/Einheiten-Selects der Custom-Marker-Zeile nutzen die volle
   * Zeilenbreite (REQ-HOM-134). */
  .lab-custom-list .settings-grid { flex: 1 1 100%; margin-top: 4px; }

  .lab-ref-table { width: 100%; border-collapse: collapse; font-size: .85rem; }
  .lab-ref-table th, .lab-ref-table td {
    padding: 6px 8px; text-align: left; vertical-align: middle;
    border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.08));
  }
  .lab-ref-table th { color: var(--secondary-text-color, #727272); font-weight: 600; }
  .lab-ref-table td input[type="number"] {
    width: 76px; min-height: 40px; padding: 6px 8px; font: inherit;
    border-radius: 8px; border: 1px solid var(--divider-color, rgba(0,0,0,.2));
    background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
  }
  /* Anzeige-Einheit-Select der Referenztabelle (REQ-HOM-134). */
  .lab-ref-table td select {
    min-height: 40px; padding: 6px 8px; font: inherit; max-width: 100%;
    border-radius: 8px; border: 1px solid var(--divider-color, rgba(0,0,0,.2));
    background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
  }
  .lab-ref-table .btn { min-height: 44px; min-width: 44px; padding: 8px 10px; }
  @media (max-width: 600px) {
    .lab-ref-table { display: block; overflow-x: auto; }
  }
`;

/* --- UI translations (HA-native, see health-o-mat-i18n.js) ----------------- */

/* The translator is injected once by the entry module (`setUiTranslator`).
 * Keeping the hook here means this leaf module stays import-free (Node tests
 * load it directly) while every view can call `t()` without extra imports.
 * Without an injected translator — e.g. in the unit tests — `t()` returns the
 * German fallback embedded at each call site. */
let _uiTranslate = null;
let _uiErrorTranslate = null;
let _uiLanguage = "de";

export function setUiTranslator(fn) {
  _uiTranslate = typeof fn === "function" ? fn : null;
}

/* Error translator (exceptions catalog), injected by the entry module next to
 * `setUiTranslator`. Kept as a separate hook because error objects carry
 * `translation_key`/`translation_placeholders` instead of a `common` key. */
export function setUiErrorTranslator(fn) {
  _uiErrorTranslate = typeof fn === "function" ? fn : null;
}

export function setUiLanguage(language) {
  const raw = language == null ? "" : String(language).trim().toLowerCase();
  _uiLanguage = raw ? raw.split(/[-_]/)[0] || "de" : "de";
}

export function currentLanguage() {
  return _uiLanguage;
}

function interpolateUi(template, vars) {
  let out = template == null ? "" : String(template);
  if (vars && typeof vars === "object") {
    out = out.replace(/\{([A-Za-z0-9_]+)\}/g, (match, name) =>
      Object.prototype.hasOwnProperty.call(vars, name) && vars[name] != null
        ? String(vars[name])
        : match
    );
  }
  return out;
}

/** Translate a flat `common` key; falls back to the German call-site text. */
export function t(key, fallback, vars) {
  if (_uiTranslate) {
    try {
      const value = _uiTranslate(key, fallback, vars);
      if (value != null) return String(value);
    } catch (_error) {
      // A broken translator must never break rendering.
    }
  }
  return interpolateUi(fallback == null ? "" : fallback, vars);
}

/* Locale for Intl formatting; mirrors the active UI language. */
function intlLocale() {
  return _uiLanguage === "de" ? "de-DE" : _uiLanguage || "en";
}

function intlRelative(value, unit) {
  try {
    return new Intl.RelativeTimeFormat(intlLocale(), { numeric: "auto" }).format(value, unit);
  } catch (_error) {
    return "";
  }
}

export function formatNumber(value) {
  const n = toNumber(value, 0);
  try {
    return new Intl.NumberFormat(intlLocale()).format(n);
  } catch (_error) {
    return String(n);
  }
}

/* --- pure helpers --------------------------------------------------------- */

export function escapeHtml(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function toNumber(value, fallback) {
  const n = typeof value === "number" ? value : parseFloat(value);
  return Number.isFinite(n) ? n : fallback;
}

export function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

export function errMsg(err) {
  if (err == null) return t("ui_common_unknown_error", "Unbekannter Fehler.");
  if (typeof err === "string") return err;
  if (err.message) return String(err.message);
  if (err.body && err.body.message) return String(err.body.message);
  try {
    return JSON.stringify(err);
  } catch (_e) {
    return String(err);
  }
}

/* Integer from a form field: "" / garbage -> null, "3,5" -> 4 (rounded). */
export function intOrNull(raw) {
  if (raw == null) return null;
  const s = String(raw).trim().replace(",", ".");
  if (!s) return null;
  const n = Number(s);
  return Number.isFinite(n) ? Math.round(n) : null;
}

/* WS error -> display text.
 *
 * Priority per the error contract: the localized `exceptions` catalog text
 * (injected via `setUiErrorTranslator`) → the neutral server `message` → the
 * code. The old `translation_placeholders` appendix is gone: the placeholders
 * are interpolated into the localized text by `tError`; only `row` is shown as
 * a separate row hint (the catalog texts never contain `{row}`). */
export function tError(err) {
  if (err == null) return "";
  if (typeof err !== "object") return String(err);

  if (_uiErrorTranslate) {
    try {
      const value = _uiErrorTranslate(err);
      if (value != null && String(value).trim() !== "") return String(value);
    } catch (_error) {
      // A broken translator must never break rendering.
    }
  }

  const key = err.translation_key || err.code || "";
  if (err.message != null && String(err.message) !== "") return String(err.message);
  if (key) return String(key);
  return "";
}

/** "Zeile 2"/"Row 2" for row-scoped errors; "" when the error has no row. */
export function rowHint(err) {
  const params = err && (err.params || err.translation_placeholders);
  if (!params || typeof params !== "object") return "";
  const row = params.row;
  if (row == null || row === "") return "";
  return t("ui_panel_lab_report_row_hint", "Zeile {row}", { row: row });
}

/** Append the row hint when a row-scoped error carries one. */
export function withRowHint(text, err) {
  const hint = rowHint(err);
  if (!hint) return text;
  if (String(text).indexOf(hint) !== -1) return text;
  return `${text} (${hint})`;
}

export function wsErrorText(err) {
  return withRowHint(tError(err) || errMsg(err), err);
}

/* Normalised quick-drink list, used for both dirty-checking and payloads. */
export function normalizeQuickDrinks(raw) {
  if (!Array.isArray(raw)) return [];
  return raw
    .slice(0, SETTINGS_LIMITS.maxQuickDrinks)
    .filter((d) => d && typeof d === "object")
    .map((d) => ({
      key: d.key == null ? "" : String(d.key),
      label: String(d.label == null ? "" : d.label).trim(),
      ml: toNumber(d.ml, 0),
      icon: String(d.icon == null ? "" : d.icon),
    }));
}

/* Attribute-safe string (never prints "null"/"undefined" into `value=`). */
export function attrValue(value) {
  return value === null || value === undefined ? "" : escapeHtml(String(value));
}

export function datasetLabel(value) {
  const hit = EXPORT_DATASETS.find((d) => d.value === value);
  if (!hit) return String(value == null ? "" : value);
  return t(hit.labelKey, hit.label);
}

export function relativeTime(iso) {
  const ts = Date.parse(iso);
  if (!Number.isFinite(ts)) return "";
  const diff = Date.now() - ts;
  if (diff < 60000) return intlRelative(0, "minute");
  const min = Math.round(diff / 60000);
  if (min < 60) return intlRelative(-min, "minute");
  const hours = Math.round(min / 60);
  if (hours < 24) return intlRelative(-hours, "hour");
  const days = Math.round(hours / 24);
  return intlRelative(-days, "day");
}

/* `datetime-local`-Wert (lokale Browserzeit, ohne Sekunden/Offset).
 * Leer/null -> leerer String; ungültige Eingaben ebenfalls. */
export function localDateTimeValue(value) {
  const date = value instanceof Date ? value : new Date(value == null ? Date.now() : value);
  if (!Number.isFinite(date.getTime())) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours()
  )}:${pad(date.getMinutes())}`;
}

/* Anzeige-Zeitpunkt (REQ-HOM-120): relativ für frische Einträge (< 24 h),
 * sonst absolutes Datum/Uhrzeit ("24.10.2026 18:30"). */
export function entryTime(iso) {
  const ts = Date.parse(iso);
  if (!Number.isFinite(ts)) return "";
  const diff = Date.now() - ts;
  if (diff >= 0 && diff < 24 * 60 * 60 * 1000) return relativeTime(iso);
  const date = new Date(ts);
  try {
    return new Intl.DateTimeFormat(intlLocale(), {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(date);
  } catch (_error) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${date.getFullYear()} ${pad(
      date.getHours()
    )}:${pad(date.getMinutes())}`;
  }
}

export function fmtMl(value) {
  return `${formatNumber(Math.round(toNumber(value, 0)))} ml`;
}

/* Feature-area normalisation: a missing `areas` object OR a missing key means
 * "enabled" — only an explicit `false` hides an area (mirrors areas.py). */
export function normalizeAreas(raw) {
  // Start from "every known area enabled" so a NEW area (e.g. labs) is active
  // for legacy payloads that never mention it.
  const out = {};
  AREA_KEYS.forEach((key) => {
    out[key] = true;
  });
  if (raw && typeof raw === "object") {
    AREA_KEYS.forEach((key) => {
      if (Object.prototype.hasOwnProperty.call(raw, key)) out[key] = raw[key] !== false;
    });
  }
  return out;
}

/* Areas for one person: prefer the live panel_data block, fall back to the
 * list_persons entry, then to "all enabled". */
export function areasForPerson(person, data) {
  if (data && data.areas && typeof data.areas === "object") return normalizeAreas(data.areas);
  if (person && person.areas && typeof person.areas === "object") {
    return normalizeAreas(person.areas);
  }
  return normalizeAreas(null);
}

/* Tabs whose area is enabled, preserving the fixed TABS order. */
export function enabledTabs(areas) {
  const a = normalizeAreas(areas);
  return TABS.filter((tab) => a[tab.area]);
}

/* Stable page key for a person: the slug (`entry.data["person"]`) — NEVER the
 * display name. Falls back to the entry_id when a slug is missing. */
export function personSlug(person) {
  const slug = person && person.person_slug ? String(person.person_slug) : "";
  if (slug) return slug;
  return person && person.entry_id ? String(person.entry_id) : "";
}

/* Resolve a deep-link value: slug first, then entry_id. Unknown -> null. */
export function resolvePersonByParam(persons, value) {
  const wanted = value == null ? "" : String(value);
  if (!wanted) return null;
  const list = Array.isArray(persons) ? persons : [];
  return (
    list.find((p) => p && p.person_slug && String(p.person_slug) === wanted) ||
    list.find((p) => p && String(p.entry_id) === wanted) ||
    null
  );
}

export function normalizePersons(raw) {
  if (!Array.isArray(raw)) return [];
  return raw
    .filter((p) => p && p.entry_id)
    .map((p) => ({
      entry_id: String(p.entry_id),
      display_name: p.display_name ? String(p.display_name) : String(p.entry_id),
      device_id: p.device_id || null,
      person_slug: p.person_slug == null ? "" : String(p.person_slug),
      areas: normalizeAreas(p.areas),
    }));
}

/* Free-text drink entry: "Kaffee 300ml" -> { ml: 300, type: "Kaffee" }. */
export function parseDrinkText(text) {
  const raw = String(text == null ? "" : text).trim();
  if (!raw) return null;
  const match = raw.match(/(\d+(?:[.,]\d+)?)\s*(ml|milliliter|l|liter|cl)?/i);
  if (!match) return null;
  let amount = parseFloat(match[1].replace(",", "."));
  const unit = (match[2] || "ml").toLowerCase();
  if (unit === "l" || unit === "liter") amount *= 1000;
  else if (unit === "cl") amount *= 10;
  if (!Number.isFinite(amount) || amount <= 0 || amount > 10000) return null;
  const before = raw.slice(0, match.index).trim();
  const after = raw.slice(match.index + match[0].length).trim();
  const type = `${before} ${after}`.trim();
  return { ml: Math.round(amount), type: type.slice(0, 60) };
}

export function ringHtml(percent, opts) {
  const options = opts || {};
  const pct = toNumber(percent, 0);
  const fill = clamp(pct, 0, 100);
  const offset = RING_CIRCUMFERENCE * (1 - fill / 100);
  const done = pct >= 100 ? " done" : "";
  const cls = options.compact ? "ring compact" : "ring";
  const sub = options.sub
    ? `<span class="ring-sub">${escapeHtml(options.sub)}</span>`
    : "";
  return `<div class="${cls}">
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle class="ring-track" cx="50" cy="50" r="${RING_RADIUS}"></circle>
        <circle class="ring-fill${done}" cx="50" cy="50" r="${RING_RADIUS}"
          stroke-dasharray="${RING_CIRCUMFERENCE.toFixed(2)}"
          stroke-dashoffset="${offset.toFixed(2)}"
          transform="rotate(-90 50 50)"></circle>
      </svg>
      <div class="ring-label">
        <span class="ring-pct">${Math.round(pct)}%</span>${sub}
      </div>
    </div>`;
}

export function categoryInfo(key) {
  const k = String(key == null ? "" : key).toLowerCase();
  const hit = BP_CATEGORIES[k];
  if (!hit) return null;
  return { ...hit, label: t(hit.labelKey, hit.label) };
}

/* --- Wohlbefinden-Score-Chart (REQ-HOM-112) -------------------------------- */

/* Score-Skala: 1 = schlechtester … N = bester Wert. Die Länge folgt der
 * Zustandsliste (heute 5 Stufen) — eine neue Stufe schlägt automatisch
 * durch (spiegelt logic.wellbeing_score / const.WELLBEING_STATES). */
export const WELLBEING_SCORE_MIN = 1;
export const WELLBEING_SCORE_MAX = WELLBEING_STATES.length;

/* Chart-Geometrie in ViewBox-Einheiten; das SVG skaliert über `width:100%`
 * (mobil, ohne horizontale Scrollbars, ohne feste Pixelbreiten). */
const CHART_W = 320;
const CHART_H = 180;
const CHART_PAD = { top: 14, right: 14, bottom: 26, left: 26 };

function pad2(value) {
  return String(value).padStart(2, "0");
}

/* "19.10." — kompakte Achsenbeschriftung (mobil lesbar). */
export function formatChartDate(ts) {
  if (ts == null || !Number.isFinite(ts)) return "";
  const date = new Date(ts);
  if (!Number.isFinite(date.getTime())) return "";
  try {
    return new Intl.DateTimeFormat(intlLocale(), {
      day: "2-digit",
      month: "2-digit",
    }).format(date);
  } catch (_error) {
    return `${pad2(date.getDate())}.${pad2(date.getMonth() + 1)}.`;
  }
}

/* "19.10.2026, 14:30" — Zeitpunkt für die Tooltips. */
export function formatChartDateTime(ts) {
  if (ts == null || !Number.isFinite(ts)) return "";
  const date = new Date(ts);
  if (!Number.isFinite(date.getTime())) return "";
  try {
    return new Intl.DateTimeFormat(intlLocale(), {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(date);
  } catch (_error) {
    const day = `${pad2(date.getDate())}.${pad2(date.getMonth() + 1)}.${date.getFullYear()}`;
    return `${day}, ${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }
}

/* Score eines Eintrags — DER SERVER IST DIE WAHRHEIT (REQ-HOM-112).
 *
 * 1. Ist das Feld `score` im Objekt vorhanden (auch bei `null`), gilt der
 *    Server-Wert: `score` verwenden; ist er `null` oder nicht numerisch,
 *    gibt es KEINEN Score (null). Eine clientseitige Ersatzableitung waere
 *    eine zweite Wahrheit — der Server liefert bewusst `null`, wenn der
 *    Zustand nicht auf der kanonischen Skala liegt.
 * 2. FEHLT das Feld `score` komplett (aelterer Server, der das Feld noch
 *    nicht kennt), wird der Score clientseitig aus dem kanonischen Key
 *    abgeleitet — EXAKT (case-sensitiv), wie `logic.wellbeing_score`:
 *    Index + 1 in aufsteigender Qualitaet. Unbekannter Key -> null.
 * 3. Der Score muss im Bereich 1..N liegen; alles andere -> null.
 */
export function wellbeingScore(raw) {
  if (!raw || typeof raw !== "object") return null;
  if ("score" in raw) {
    const direct = toNumber(raw.score, NaN);
    if (!Number.isFinite(direct)) return null;
    const rounded = Math.round(direct);
    if (rounded >= WELLBEING_SCORE_MIN && rounded <= WELLBEING_SCORE_MAX) return rounded;
    return null;
  }
  const key = typeof raw.key === "string" ? raw.key : "";
  const index = WELLBEING_STATES.findIndex((state) => state.key === key);
  return index >= 0 ? index + 1 : null;
}

/* Verlauf -> verwertbare Punkte. Einträge ohne verwertbaren Score (kein
 * `score` und kein bekannter `key`) werden übersprungen; kein Array ->
 * leere Liste (nie ein Absturz, keine NaN-Koordinaten). */
export function wellbeingScorePoints(history) {
  if (!Array.isArray(history)) return [];
  const points = [];
  history.forEach((entry) => {
    if (!entry || typeof entry !== "object") return;
    const score = wellbeingScore(entry);
    if (score == null) return;
    const rawTs = entry.ts == null ? "" : String(entry.ts);
    const parsed = rawTs ? Date.parse(rawTs) : NaN;
    points.push({
      score,
      label: String(entry.label == null ? "" : entry.label),
      emoji: String(entry.emoji == null ? "" : entry.emoji),
      ts: Number.isFinite(parsed) ? parsed : null,
    });
  });
  return points;
}

/* Serie des Score-Verlaufs: Historienpunkte + der AKTUELLE Wert als letzter
 * Punkt.
 *
 * Historie-Semantik (store.set_wellbeing): ein Historieneintrag `{ts, status}`
 * bedeutet "bis zu diesem Zeitpunkt galt `status`" — der aktuelle Zustand steht
 * ausschließlich in `wellbeing` (`status`/`ts`, im WS-Payload `key`/`at`).
 * Der letzte Historienpunkt ist damit der ABGELÖSTE Wert; ohne den aktuellen
 * Punkt würde der Chart den alten Wert als "aktuell" markieren (Kopfzeile und
 * Chart widersprächen sich sichtbar).
 *
 * `current` = {key, label, emoji, score, at}. Der Score folgt der Regel von
 * `wellbeingScore`: vorhandenes `current.score` ist die Wahrheit (der Server
 * liefert `null`, wenn es keinen Score gibt — dann gibt es auch keinen
 * aktuellen Punkt); nur wenn das Feld FEHLT, wird er aus `current.key`
 * abgeleitet (ältere Payloads ohne `score`). Ohne verwertbaren Score bleibt
 * die Serie = Historie.
 *
 * MARKER (der aktuelle Punkt wird EXPLICIT markiert): nur der angehängte
 * aktuelle Punkt trägt `isCurrent: true`; die Historienpunkte tragen das
 * Feld NICHT. Der Chart hebt deshalb genau den Punkt hervor, der den
 * aktuellen Wert darstellt. Ohne aktuellen Wert wird KEIN Punkt
 * hervorgehoben — der letzte Punkt der Serie ist dann ein ABGELÖSTER
 * Historienwert (der Chart behauptet in dem Fall "letzter Wert", nicht
 * "aktuell"; die Kopfzeile zeigt dann ebenfalls keinen Score).
 */
export function wellbeingSeries(history, current) {
  const points = wellbeingScorePoints(history);
  const score = wellbeingScore(current);
  if (score == null) return points;
  const rawTs = current && current.at != null ? String(current.at) : "";
  const parsed = rawTs ? Date.parse(rawTs) : NaN;
  const ts = Number.isFinite(parsed) ? parsed : null;
  const last = points.length ? points[points.length - 1] : null;
  /* Duplikat vermeiden: gleicher Zeitstempel UND gleicher Score -> der
   * aktuelle Wert ist im Verlauf bereits abgebildet (kein doppelter Punkt).
   * Dieser Punkt IST dann der aktuelle Wert -> er wird (und nur er) als
   * `isCurrent` markiert. */
  if (last && last.ts === ts && last.score === score) {
    last.isCurrent = true;
    return points;
  }
  points.push({
    score,
    label: String(current.label == null ? "" : current.label),
    emoji: String(current.emoji == null ? "" : current.emoji),
    ts,
    /* NUR der angehaengte aktuelle Punkt traegt den Marker — die
     * Historienpunkte sind abgeloeste Werte. */
    isCurrent: true,
  });
  return points;
}

/* X-Positionen (0..1): zeitbasiert, wenn ALLE Punkte einen Zeitstempel
 * tragen; sonst indexbasiert (gleichmäßig verteilt). */
function chartPositions(points) {
  const count = points.length;
  if (!count) return [];
  if (count === 1) return [0.5];
  const stamps = points.map((point) => point.ts);
  if (stamps.every((value) => value != null)) {
    let min = stamps[0];
    let max = stamps[0];
    stamps.forEach((value) => {
      if (value < min) min = value;
      if (value > max) max = value;
    });
    const span = max - min;
    return stamps.map((value) => (span > 0 ? (value - min) / span : 0.5));
  }
  return points.map((_, index) => index / (count - 1));
}

/* SVG-Linienchart des Score-Verlaufs (Zeit auf X, Score auf Y).
 *
 * Invariante: der aktuelle Wert ist der Punkt mit `isCurrent === true` (siehe
 * `wellbeingSeries` — dort wird er angehängt und markiert). NUR dieser Punkt
 * trägt `point-current` (und den groesseren Radius); die aria-label nennt
 * seinen Score als "aktuell". Gibt es keinen aktuellen Wert, wird KEIN Punkt
 * hervorgehoben und die aria-label nennt den letzten Serienpunkt als
 * "letzter Wert" — der letzte Punkt ist dann ein abgeloester Historienwert
 * und darf nicht als "aktuell" behauptet werden (die Kopfzeile zeigt in
 * dem Fall ebenfalls keinen Score). */
export function wellbeingChartSvg(points) {
  const list = Array.isArray(points) ? points : [];
  if (!list.length) return "";
  const plotW = CHART_W - CHART_PAD.left - CHART_PAD.right;
  const plotH = CHART_H - CHART_PAD.top - CHART_PAD.bottom;
  const span = Math.max(1, WELLBEING_SCORE_MAX - WELLBEING_SCORE_MIN);
  const positions = chartPositions(list);
  const coords = list.map((point, index) => ({
    x: CHART_PAD.left + positions[index] * plotW,
    y: CHART_PAD.top + ((WELLBEING_SCORE_MAX - point.score) / span) * plotH,
  }));

  /* Gridlines + Y-Beschriftung je Stufe; die Extremwerte 1 und 5 sind
   * hervorgehoben (die Skala 1…5 muss sichtbar transportiert werden). */
  const grid = [];
  for (let score = WELLBEING_SCORE_MIN; score <= WELLBEING_SCORE_MAX; score += 1) {
    const y = CHART_PAD.top + ((WELLBEING_SCORE_MAX - score) / span) * plotH;
    const extreme = score === WELLBEING_SCORE_MIN || score === WELLBEING_SCORE_MAX;
    grid.push(
      `<line class="grid-line" x1="${CHART_PAD.left}" y1="${y.toFixed(1)}" x2="${(CHART_W - CHART_PAD.right).toFixed(1)}" y2="${y.toFixed(1)}"></line>`,
      `<text class="axis-text${extreme ? " axis-extreme" : ""}" x="${CHART_PAD.left - 6}" y="${(y + 4).toFixed(1)}" text-anchor="end">${score}</text>`
    );
  }

  /* Kurve + optionale Fläche. */
  const linePath = coords
    .map((coord, index) => `${index === 0 ? "M" : "L"}${coord.x.toFixed(1)} ${coord.y.toFixed(1)}`)
    .join(" ");
  const baseY = CHART_PAD.top + plotH;
  const areaPath =
    coords.length >= 2
      ? `M${coords[0].x.toFixed(1)} ${baseY.toFixed(1)} ` +
        coords.map((coord) => `L${coord.x.toFixed(1)} ${coord.y.toFixed(1)}`).join(" ") +
        ` L${coords[coords.length - 1].x.toFixed(1)} ${baseY.toFixed(1)} Z`
      : "";

  /* Datenpunkte mit Tooltip (Zeitpunkt + Label + Score); nur der explizit
   * markierte aktuelle Wert (`isCurrent`) ist hervorgehoben — der letzte
   * Punkt der Serie ist ohne aktuellen Wert ein abgeloester Historienwert. */
  const dots = list.map((point, index) => {
    const coord = coords[index];
    const current = point.isCurrent === true;
    const when =
      point.ts != null
        ? formatChartDateTime(point.ts)
        : t("ui_common_no_time", "ohne Zeitangabe");
    const label = point.label || t("ui_common_wellbeing", "Wohlbefinden");
    const title = `${when} \u2013 ${label} (${point.score} / ${WELLBEING_SCORE_MAX})`;
    const cls = current ? "point point-current" : "point";
    const radius = current ? 5 : 3.2;
    return `<circle class="${cls}" cx="${coord.x.toFixed(1)}" cy="${coord.y.toFixed(1)}" r="${radius}"><title>${escapeHtml(title)}</title></circle>`;
  });

  /* X-Achse: erstes und letztes Datum (mobil lesbar). */
  const firstDate = formatChartDate(list[0].ts);
  const lastDate = formatChartDate(list[list.length - 1].ts);
  const xLabels = [];
  if (firstDate) {
    xLabels.push(
      `<text class="axis-text" x="${CHART_PAD.left}" y="${CHART_H - 8}" text-anchor="start">${escapeHtml(firstDate)}</text>`
    );
  }
  if (lastDate && lastDate !== firstDate) {
    xLabels.push(
      `<text class="axis-text" x="${CHART_W - CHART_PAD.right}" y="${CHART_H - 8}" text-anchor="end">${escapeHtml(lastDate)}</text>`
    );
  }

  const last = list[list.length - 1];
  /* Der aktuelle Punkt ist explizit markiert (`isCurrent`). Ohne ihn ist der
   * letzte Punkt ein abgeloester Historienwert — die Aussage lautet dann
   * "letzter Wert" statt "aktuell" (sonst widersprueche der Chart der
   * Kopfzeile, die in dem Fall keinen Score zeigt). */
  const currentPoint = list.find((point) => point && point.isCurrent === true) || null;
  const summary = currentPoint
    ? t("ui_panel_chart_wb_aria_current", "Wohlbefinden-Score-Verlauf: {count} Meldungen, aktuell {score} von {max}", {
        count: list.length,
        score: currentPoint.score,
        max: WELLBEING_SCORE_MAX,
      }) + (currentPoint.label ? ` (${currentPoint.label})` : "")
    : t("ui_panel_chart_wb_aria_last", "Wohlbefinden-Score-Verlauf: {count} Meldungen, letzter Wert {score} von {max}", {
        count: list.length,
        score: last.score,
        max: WELLBEING_SCORE_MAX,
      }) + (last.label ? ` (${last.label})` : "");

  return `<svg viewBox="0 0 ${CHART_W} ${CHART_H}" role="img" aria-label="${escapeHtml(summary)}" preserveAspectRatio="xMidYMid meet">${grid.join("")}${areaPath ? `<path class="area" d="${areaPath}"></path>` : ""}${coords.length >= 2 ? `<path class="line" d="${linePath}"></path>` : ""}${dots.join("")}${xLabels.join("")}</svg>`;
}

/* Chart-Card für den Tab "Wohlbefinden".
 *
 * `opts.current` = aktueller Wohlbefinden-Block ({key, label, emoji, score,
 * at}); er wird als letzter Punkt an die Serie gehängt (siehe
 * `wellbeingSeries`), damit `point-current` und die aria-label den AKTUELLEN
 * Wert nennen und nicht den zuletzt abgelösten Historienpunkt. Ohne
 * `opts.current` (bzw. ohne verwertbaren Score) bleibt die Serie = Historie:
 * dann wird kein Punkt hervorgehoben und die aria-label nennt den letzten
 * Wert ("letzter Wert"), passend zur Kopfzeile ohne Score.
 *
 * Ohne verwertbare Punkte wird ein verständlicher Hinweis statt eines leeren
 * Charts gezeigt. */
export function wellbeingChartHtml(history, opts) {
  const options = opts || {};
  const title = options.title ? String(options.title) : t("ui_panel_chart_wb_title", "Score-Verlauf");
  const head = `<div class="card-title">${escapeHtml(title)}</div>`;
  const points = wellbeingSeries(history, options.current);
  if (!points.length) {
    const empty = options.emptyText
      ? String(options.emptyText)
      : t(
          "ui_panel_chart_wb_empty",
          "Noch keine Wohlbefinden-Meldung \u2013 der Verlauf erscheint nach der ersten Meldung."
        );
    return `<div class="card">${head}${messageHtml(empty, false)}</div>`;
  }
  const scale = Array.isArray(options.scale) && options.scale.length ? options.scale : WELLBEING_STATES;
  const worst = scale[0]
    ? scale[0].label || t(`ui_common_wb_${scale[0].key}`, scale[0].label)
    : t("ui_panel_chart_wb_worst", "schlecht");
  const bestState = scale[scale.length - 1];
  const best = bestState
    ? bestState.label || t(`ui_common_wb_${bestState.key}`, bestState.label)
    : t("ui_panel_chart_wb_best", "gut");
  const hint = `${WELLBEING_SCORE_MIN} = ${worst} \u00B7 ${scale.length} = ${best}`;
  return `<div class="card">${head}<div class="wb-chart">${wellbeingChartSvg(points)}</div><div class="hint">${escapeHtml(hint)}</div></div>`;
}

/* Blutdruck-Verlauf als Doppellinie (sys/dia) über die letzten Messungen.
 * Reine Lese-Anzeige; ohne mindestens zwei gültige Messungen leer. */
export function bpHistoryChartHtml(entries, opts) {
  const options = opts || {};
  const list = (Array.isArray(entries) ? entries : [])
    .filter(
      (r) => r && Number.isFinite(toNumber(r.sys, NaN)) && Number.isFinite(toNumber(r.dia, NaN))
    )
    .slice(-30);
  const title = options.title
    ? String(options.title)
    : t("ui_panel_chart_bp_title", "Blutdruck-Verlauf");
  const head = `<div class="card-title">${escapeHtml(title)}</div>`;
  if (list.length < 2) {
    const empty = t(
      "ui_panel_chart_bp_empty",
      "Noch zu wenige Messungen \u2013 der Verlauf erscheint ab zwei Werten."
    );
    return `<div class="card">${head}${messageHtml(empty, false)}</div>`;
  }
  const width = 320;
  const height = 170;
  const pad = { top: 10, right: 12, bottom: 24, left: 32 };
  const values = [];
  list.forEach((r) => values.push(toNumber(r.sys, 0), toNumber(r.dia, 0)));
  let min = Math.min(...values);
  let max = Math.max(...values);
  min = Math.floor((min - 10) / 10) * 10;
  max = Math.ceil((max + 10) / 10) * 10;
  if (max <= min) max = min + 10;
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const step = list.length > 1 ? plotW / (list.length - 1) : 0;
  const coord = (value, index) => ({
    x: pad.left + index * step,
    y: pad.top + ((max - value) / (max - min)) * plotH,
  });
  const sysCoords = list.map((r, index) => coord(toNumber(r.sys, 0), index));
  const diaCoords = list.map((r, index) => coord(toNumber(r.dia, 0), index));
  const path = (coords) =>
    coords
      .map((c, index) => `${index === 0 ? "M" : "L"}${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
      .join(" ");
  const grid = [min, Math.round((min + max) / 2), max]
    .map((value) => {
      const y = pad.top + ((max - value) / (max - min)) * plotH;
      return `<line class="grid-line" x1="${pad.left}" y1="${y.toFixed(1)}" x2="${width - pad.right}" y2="${y.toFixed(1)}"></line><text class="axis-text" x="${pad.left - 5}" y="${(y + 3).toFixed(1)}" text-anchor="end">${value}</text>`;
    })
    .join("");
  const dots = list
    .map((r, index) => {
      const when = r.ts
        ? formatChartDateTime(Date.parse(r.ts))
        : t("ui_common_no_time", "ohne Zeitangabe");
      const title = `${when} \u2013 ${Math.round(toNumber(r.sys, 0))}/${Math.round(toNumber(r.dia, 0))}`;
      return `<circle class="bp-point bp-sys" cx="${sysCoords[index].x.toFixed(1)}" cy="${sysCoords[index].y.toFixed(1)}" r="2.4"><title>${escapeHtml(title)}</title></circle><circle class="bp-point bp-dia" cx="${diaCoords[index].x.toFixed(1)}" cy="${diaCoords[index].y.toFixed(1)}" r="2.4"><title>${escapeHtml(title)}</title></circle>`;
    })
    .join("");
  const first = list[0].ts ? Date.parse(list[0].ts) : NaN;
  const last = list[list.length - 1].ts ? Date.parse(list[list.length - 1].ts) : NaN;
  const xLabels = [];
  if (Number.isFinite(first)) {
    xLabels.push(
      `<text class="axis-text" x="${pad.left}" y="${height - 6}" text-anchor="start">${escapeHtml(formatChartDate(first))}</text>`
    );
  }
  if (Number.isFinite(last) && last !== first) {
    xLabels.push(
      `<text class="axis-text" x="${width - pad.right}" y="${height - 6}" text-anchor="end">${escapeHtml(formatChartDate(last))}</text>`
    );
  }
  const latest = list[list.length - 1];
  const summary = t(
    "ui_panel_chart_bp_aria",
    "Blutdruck-Verlauf: {count} Messungen, zuletzt {sys}/{dia}",
    {
      count: list.length,
      sys: Math.round(toNumber(latest.sys, 0)),
      dia: Math.round(toNumber(latest.dia, 0)),
    }
  );
  const sysLabel = t("ui_panel_chart_bp_systolic", "Systolisch");
  const diaLabel = t("ui_panel_chart_bp_diastolic", "Diastolisch");
  return `<div class="card">${head}<div class="bp-chart"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(summary)}" preserveAspectRatio="xMidYMid meet">${grid}<path class="bp-line bp-sys" d="${path(sysCoords)}"></path><path class="bp-line bp-dia" d="${path(diaCoords)}"></path>${dots}${xLabels.join("")}</svg></div><div class="bp-legend"><span class="bp-sys">${escapeHtml(sysLabel)}</span><span class="bp-dia">${escapeHtml(diaLabel)}</span></div></div>`;
}

/* ---- Laborwerte (REQ-HOM-122) ---------------------------------------------
 *
 * Reine Rendering-Helfer über den `labs`-Block aus `panel_data` (Task 15):
 * Kategorien inkl. `hidden`-Flag, Marker mit `value`/`unit`/`ref_min`/
 * `ref_max`/`in_range`/`history`. Keine Datenbeschaffung, kein State — die
 * Views (Panel-Tab, Übersicht-Tile, Lovelace-Card) entscheiden, was sie
 * zeigen. */

/* ---- Anzeige-Einheiten (REQ-HOM-134 — Spec `2026-11-05-lab-default-units`) --
 *
 * Der Server speichert und liefert Laborwerte KANONISCH (§4 der Spec: keine
 * Sensor-/Store-/CSV-Änderung). Die Umrechnung in die Anzeige-Einheit passiert
 * ausschließlich hier: `panel_data.labs.markers[*].default_unit` +
 * `alt_units{unit: faktor}` (Faktor gemeldet -> kanonisch, §7.1).
 *
 * Die Karte (health-o-mat-labs-card.js) führt bewusst eine eigene Kopie dieser
 * Helfer — die beiden Modul-Graphen dürfen sich nicht importieren (§6 der
 * Spec). Oracle für beide Kopien ist `logic.lab_display_decimals` /
 * `logic.convert_lab_display_value`. */

/* Superscript-Exponenten VOR `NFKC` (NFKC faltet 10¹² zu 1012), vgl.
 * `logic._SUPERSCRIPT_EXPONENT_RE`. */
const LAB_SUPERSCRIPT_DIGITS = {
  "\u2070": "0",
  "\u00b9": "1",
  "\u00b2": "2",
  "\u00b3": "3",
  "\u2074": "4",
  "\u2075": "5",
  "\u2076": "6",
  "\u2077": "7",
  "\u2078": "8",
  "\u2079": "9",
};
const LAB_SUPERSCRIPT_EXPONENT_RE = /[\u00d7xX]?\s*10([\u2070\u00b9\u00b2\u00b3\u2074-\u2079]+)/g;
/* ASCII-`u` als Mikro-Präfix — nur vor einer bekannten Mikro-Einheit, damit
 * `U/L` (Enzym) nicht zu `µ/L` wird. Ohne Lookbehind (Safari-Kompatibilität):
 * das Zeichen VOR dem `u` wird als Gruppe mitgeschluckt und zurückgegeben. */
const LAB_MICRO_PREFIX_RE = /(^|[^a-z])u(?=(?:mol|kat|g|l)\b)/g;

/* JS-Pendant zu `logic._norm_unit`: NFKC + Case-/Whitespace-/Mikro-Faltung +
 * ASCII-`u` + „Prozent" -> „%". Nur für den VERGLEICH — angezeigt/gesendet
 * wird immer die Katalogschreibweise (§5.3). */
export function labNormalizeUnit(unit) {
  const raw = unit == null ? "" : String(unit).trim();
  if (!raw) return "";
  const withExponent = raw.replace(LAB_SUPERSCRIPT_EXPONENT_RE, (_match, digits) =>
    `10^${String(digits)
      .split("")
      .map((char) => LAB_SUPERSCRIPT_DIGITS[char] || char)
      .join("")}`
  );
  let text = withExponent;
  try {
    text = text.normalize("NFKC");
  } catch (_error) {
    // Kein Unicode-Normalizer (Alt-Browser): Rohform weiterverwenden.
  }
  return text
    .trim()
    .toLowerCase()
    .replace(LAB_MICRO_PREFIX_RE, (_match, prefix) => `${prefix}\u03bc`)
    .replace(/prozent/g, "%");
}

/* Faktor `gemeldet -> kanonisch` aus `alt_units` (§8.1): 1 für die kanonische
 * (oder eine fehlende) Einheit, `null` für eine unbekannte Einheit — dann gilt
 * defensiv die kanonische Zahl (Präzedenz-Stufe 4, §5.3). */
export function labDisplayFactor(marker, unit) {
  const target = unit == null ? "" : String(unit).trim();
  const canonical = marker && marker.unit != null ? String(marker.unit) : "";
  if (!target) return 1;
  if (labNormalizeUnit(target) === labNormalizeUnit(canonical)) return 1;
  const altUnits =
    marker && marker.alt_units && typeof marker.alt_units === "object" ? marker.alt_units : {};
  for (const [altUnit, rawFactor] of Object.entries(altUnits)) {
    if (labNormalizeUnit(altUnit) !== labNormalizeUnit(target)) continue;
    const factor = toNumber(rawFactor, NaN);
    return Number.isFinite(factor) && factor > 0 ? factor : null;
  }
  return null;
}

/* Kanonischer Wert -> Anzeigewert (`anzeige = kanonisch / faktor`, §8.1).
 * `null` wenn der Wert nicht numerisch ist. */
export function labConvertDisplayValue(marker, value, unit) {
  const number = toNumber(value, NaN);
  if (!Number.isFinite(number)) return null;
  const factor = labDisplayFactor(marker, unit);
  return factor == null ? number : number / (factor || 1);
}

/* Anzeigewert eines Markers in der übergebenen Einheit (§8.1). */
export function labDisplayValue(marker, unit) {
  return labConvertDisplayValue(marker, marker && marker.value, unit);
}

/* Dezimal-Policy (§8.2 N2–N4): `base_d` aus dem BETRAG des konvertierten
 * Anzeigewerts, dann EINMAL `d = min(base_d + 1, 3)`. Dieses `d` gilt
 * identisch für Messwert, `ref_min`/`ref_max` und Chart-Band/-Achse (N4) —
 * es gibt keinen zweiten `d+1`-Pfad für Grenzen. Oracle:
 * `logic.lab_display_decimals`. */
export function labDisplayDecimals(value) {
  const number = Math.abs(toNumber(value, NaN));
  if (!Number.isFinite(number)) return 3;
  let base = 3;
  if (number >= 100) base = 0;
  else if (number >= 10) base = 1;
  else if (number >= 1) base = 2;
  return Math.min(base + 1, 3);
}

/* Formatiert einen Anzeigewert mit der gemeinsamen Obergrenze `decimals`
 * (§8.2 N3: `maximumFractionDigits`, keine erfundene Präzision; N3a: für
 * `0 < |v| < 0.1` zwei signifikante Stellen statt „0"). */
export function labFormatDisplayValue(value, decimals) {
  const number = toNumber(value, NaN);
  if (!Number.isFinite(number)) return "";
  const limit = Number.isInteger(decimals) ? clamp(decimals, 0, 3) : labDisplayDecimals(number);
  const formatOptions =
    number !== 0 && Math.abs(number) < 0.1
      ? { maximumSignificantDigits: 2 }
      : { maximumFractionDigits: limit };
  try {
    return new Intl.NumberFormat(intlLocale(), formatOptions).format(number);
  } catch (_error) {
    return String(number);
  }
}

/* Sprachabhängiger Katalog-Name aus dem `labs`-Block (REQ-HOM-122): bei
 * englischer UI `name_en`, sonst `name_de`. `name` bleibt als Rückfall für
 * ältere Payloads bzw. Custom-Marker ohne Sprachvarianten. */
export function labDisplayName(item, fallback) {
  const entry = item && typeof item === "object" ? item : {};
  const de = entry.name_de || entry.name;
  const en = entry.name_en || de;
  const chosen = currentLanguage() === "en" ? en : de;
  if (chosen) return String(chosen);
  return fallback == null ? "" : String(fallback);
}

/* ✓ im Referenzbereich, ⚠ außerhalb, – kein Referenzbereich hinterlegt. */
export function labBadge(inRange) {
  if (inRange === true) return `<span class="status good" aria-hidden="true">✓</span>`;
  if (inRange === false) return `<span class="status bad" aria-hidden="true">⚠️</span>`;
  return `<span class="muted" aria-hidden="true">–</span>`;
}

/* Dezente Subzeile "↷ eingegeben als <reported_value> <reported_unit>" — nur
 * wenn die Eingabe-Einheit von der ANZEIGE-Einheit abweicht (§8.1). Der
 * Vergleich läuft normalisiert (F8): `reported_unit` wird roh gespeichert
 * (`logic.py:1520`, `importer.py`), deshalb würde `===` bei Schreibweisen wie
 * `umol/L` vs. `µmol/L` fälschlich eine Subzeile zeigen. Gleichheit entfällt
 * komplett — kein Rauschen im Normalfall. */
export function labReportedSubline(marker, displayUnit) {
  if (!marker || marker.reported_unit == null) {
    return "";
  }
  const shownUnit = displayUnit != null ? displayUnit : marker.unit;
  if (labNormalizeUnit(marker.reported_unit) === labNormalizeUnit(shownUnit)) {
    return "";
  }
  return `<div class="lab-subline muted">↷ ${escapeHtml(
    t("ui_panel_lab_reported_as", "eingegeben als {value} {unit}", {
      value: marker.reported_value,
      unit: marker.reported_unit,
    })
  )}</div>`;
}

/* Kompakte Sparkline (Card): reine SVG-Polyline über die letzten Werte,
 * dasselbe Berechnungsmuster wie der bestehende Wellbeing-/BD-Chart (kein
 * neues Rendering-Konzept, keine Bibliothek). */
export function labSparklineHtml(history, opts) {
  const options = opts || {};
  const points = (Array.isArray(history) ? history : []).filter((p) =>
    Number.isFinite(toNumber(p && p.value, NaN))
  );
  if (points.length < 2) return `<span class="muted">–</span>`;
  const values = points.map((p) => toNumber(p.value, 0));
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const width = options.width || 60;
  const height = options.height || 20;
  const coords = values
    .map((v, i) => {
      const x = (i / (values.length - 1)) * width;
      const y = height - ((v - min) / span) * height;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  return `<svg class="lab-sparkline" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" width="${width}" height="${height}">
      <polyline points="${coords}" fill="none" stroke="var(--primary-color)" stroke-width="1.5" />
    </svg>`;
}

/* Vollwertiger SVG-Chart (Panel): Referenzbereich als Band + Werte-Linie,
 * analog zum bestehenden BD-Verlaufsgraph (bpHistoryChartHtml) — Y-Achse
 * = Referenzbereich ± Puffer statt Blutdruck-Kategorien.
 *
 * Der Helper bleibt einheitenblind (§8.1): der Aufrufer übergibt bereits
 * konvertierte `history[*].value` SOWIE `refMin`/`refMax` und das gemeinsame
 * `decimals` (§8.2 N4) — Achsen-/Tooltip-Einheitenlabel ist `options.unit`
 * (`default_unit`, F15). Sparkline bleibt relativ und damit unverändert. */
export function labChartHtml(history, opts) {
  const options = opts || {};
  /* Gemeinsames `d` vom Aufrufer (§8.2 N4) — hier nur als Obergrenze für die
   * Referenz-/Achsenbeschriftung; ohne Angabe maximal präzise (3). */
  const decimals = Number.isInteger(options.decimals) ? options.decimals : 3;
  const unitLabel = options.unit ? String(options.unit) : "";
  const points = (Array.isArray(history) ? history : []).filter((p) =>
    Number.isFinite(toNumber(p && p.value, NaN))
  );
  const title = options.title ? String(options.title) : "";
  const head = title ? `<div class="card-title">${escapeHtml(title)}</div>` : "";
  if (points.length < 2) {
    return `<div class="card">${head}${messageHtml(
      t("ui_panel_chart_lab_empty", "Noch zu wenige Werte – der Verlauf erscheint ab zwei Messungen."),
      false
    )}</div>`;
  }
  const values = points.map((p) => toNumber(p.value, 0));
  const refMinRaw = toNumber(options.refMin, NaN);
  const refMaxRaw = toNumber(options.refMax, NaN);
  const refMin = Number.isFinite(refMinRaw) ? refMinRaw : null;
  const refMax = Number.isFinite(refMaxRaw) ? refMaxRaw : null;
  const dataMin = Math.min(...values, refMin != null ? refMin : Infinity);
  const dataMax = Math.max(...values, refMax != null ? refMax : -Infinity);
  const buffer = (dataMax - dataMin || 1) * 0.15;
  const min = dataMin - buffer;
  const max = dataMax + buffer;
  const span = max - min || 1;
  const width = 280;
  const height = 100;
  const toY = (v) => height - ((v - min) / span) * height;
  const coords = values
    .map((v, i) => `${((i / (values.length - 1)) * width).toFixed(1)},${toY(v).toFixed(1)}`)
    .join(" ");
  const band =
    refMin != null && refMax != null
      ? `<rect x="0" y="${toY(refMax).toFixed(1)}" width="${width}" height="${(toY(refMin) - toY(refMax)).toFixed(1)}" fill="var(--primary-color)" opacity="0.1" />`
      : "";
  /* Tooltip + Achsenlabel tragen dasselbe `d` wie der Messwert (N4) und die
   * Anzeige-Einheit (F15). */
  const rangeParts = [];
  if (refMin != null) rangeParts.push(labFormatDisplayValue(refMin, decimals));
  if (refMax != null) rangeParts.push(labFormatDisplayValue(refMax, decimals));
  const rangeText = rangeParts.join("–");
  // Wiederverwendung von `ui_admin_lab_range` („Referenz") statt eines neuen
  // Keys — §11 erlaubt ausdrücklich das Wiederbenutzen bestehender Labels.
  const rangeHint = rangeText
    ? `${t("ui_admin_lab_range", "Referenz")}: ${rangeText}${
        unitLabel ? ` ${unitLabel}` : ""
      }`
    : "";
  const tooltip = rangeHint ? `<title>${escapeHtml(rangeHint)}</title>` : "";
  const axisLabel = unitLabel
    ? `<text x="${width}" y="10" text-anchor="end" font-size="9" fill="var(--secondary-text-color)">${escapeHtml(
        unitLabel
      )}</text>`
    : "";
  return `<div class="card">${head}
      <svg class="lab-chart" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" width="100%" height="${height}">
        ${tooltip}
        ${band}
        <polyline points="${coords}" fill="none" stroke="var(--primary-color)" stroke-width="2" />
        ${axisLabel}
      </svg>
    </div>`;
}

/* <option>-Liste für den Marker-Picker im Eingabe-Block (Card/Panel),
 * alphabetisch nach Marker-Name (der `labs`-Block liefert keine
 * Kategorie-Reihenfolge je Marker mit). */
export function labMarkerOptionsHtml(markers, selectedKey) {
  const entries = Object.entries(markers || {}).sort(([, a], [, b]) =>
    labDisplayName(a, "").localeCompare(labDisplayName(b, ""))
  );
  return entries
    .map(
      ([key, marker]) =>
        `<option value="${escapeHtml(key)}"${key === selectedKey ? " selected" : ""}>${escapeHtml(
          labDisplayName(marker, key)
        )} (${escapeHtml(marker.unit)})</option>`
    )
    .join("");
}

/* Empty-state message block, shared by every view. */
export function messageHtml(text, isError) {
  const retry = isError
    ? `<button class="btn ghost" data-action="retry" type="button">${escapeHtml(
        t("ui_common_retry", "Erneut versuchen")
      )}</button>`
    : "";
  return `<div class="msg${isError ? " error" : ""}">${escapeHtml(text)}${retry}</div>`;
}
