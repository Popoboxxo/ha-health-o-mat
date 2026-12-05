# Design: Symptom-Tracking — Zeitpunkt, Häufigkeit, Tagesbelastung (MINOR 0.24.0)

**Status:** ENTWURF (zur Abnahme) · **Datum:** 2026-12-05 · **Branch:** `feat/symptom-tracking`
**Bezug:** `docs/IDEATION-VISION.md` §5.1 („Symptome/Schmerz, Krankheitsepisoden,
Temperatur, SpO₂"), §5.2 („Korrelationen"), REQ-HOM-009 (Pro-Person-Areas),
REQ-HOM-115 (Void/Restore/Audit), REQ-HOM-120 (Rückdatieren), REQ-HOM-122 (Laborwerte
als Muster für Katalog + Custom), REQ-HOM-127 (Fehlerkatalog), REQ-HOM-117 (i18n).
**Gate:** Dieses Dokument ist ein Konzept-/Design-Beitrag. Es enthält **keinen**
Task-Plan, keine `pipeline_stages` und keine Implementierung.
**Umsetzungsplan:** `docs/superpowers/plans/2026-12-05-symptom-tracking.md` (Wave 1–11).

---

## 1. Kontext & Ziel

Die Integration erfasst heute Trinken, Blutdruck, Wohlbefinden und Laborwerte. Ein
Symptom-Tagebuch fehlt — obwohl die Vision es als nächste Ausbaustufe führt.

**Ziel:** Symptome sollen **sinnvoll und effizient** erfassbar sein mit
**Zeitpunkt**, **Häufigkeit** und einer **Gesamtleiste** (Tagesbelastung, 7-Tage-Trend,
gerade aktive Symptome). Die Daten müssen anschließend **zeitlich mit anderen Themen in
Beziehung setzbar** sein — Trinken, Koffein, Blutdruck, Wohlbefinden, Schlaf.

**Leitentscheidungen (mit dem Nutzer abgestimmt, gelten als gesetzt):**

| # | Entscheidung |
|---|---|
| D1 | **Katalog + eigene Symptome** pro Person (analog `LAB_MARKERS` + `lab_custom_markers`) |
| D2 | **Punkt-Ereignis mit Zeitstempel** (kein Start/Ende-Modell) |
| D3 | **Intensität 0–10** (konsistent mit dem Wohlbefinden-Score) |
| D4 | Gesamtleiste = **Tagesbelastung + 7-Tage-Trend + aktive Symptome** |
| D5 | Korrelation **HA-nativ**: Entities + Attribute; Auswertung im Dashboard |
| D6 | Kanäle: **Panel-Tab + Karte + Service + Freitext-Parser + Entities** |
| D7 | **Beides:** ein Symptom endet **explizit** (`intensity: 0`) **oder automatisch** nach einer **konfigurierbaren** Aktivitätsdauer (Default 12 h) |
| D8 | **Eine gemeinsame Retention** (`retention_months`) für alle Datensätze — kein eigener Symptom-Regler |

**Bewusste Abgrenzung (Vision §4.2 / §8):** keine Diagnose, keine medizinische
Klassifikation, keine Therapieempfehlung. Symptome werden **gezählt und gewichtet**,
nicht interpretiert. Der Disclaimer bleibt sichtbar (Muster: REQ-HOM-125).

---

## 2. Datenmodell

### 2.1 Store: Schema v6 (`symptom_entries[]` je Person)

Neue Liste **neben** `drinks`/`readings`/`wellbeing_entries`/`lab_readings`, mit exakt
demselben Eintrags-Shape wie die bestehenden v4-Listen — dadurch greifen Void/Restore,
Audit, History und Retention ohne Sonderweg:

```python
{
  "id": "<uuid4>",              # stabil
  "ts": "2026-12-05T08:12:00+01:00",   # Symptom-Zeitpunkt (rückdatierbar)
  "created_at": "2026-12-05T08:14:31+01:00",  # Erfassungszeitpunkt
  "symptom_key": "headache",     # Katalog-Key oder Custom-Key
  "intensity": 7,                # 0..10 (0 = Ereignis ohne Beschwerde, z. B. „nur Notiz")
  "note": "pulsierend links",    # optional, max. 255 Zeichen
  "src": "panel",                # panel|card|service|freetext|entity|import
  "voided_at": None,
  "voided_by": None,
  "void_reason": None,
}
```

**`STORE_SCHEMA_VERSION` 5 → 6** mit idempotentem Migrator `_migrate_v6(entry)`:
`entry.setdefault("symptom_entries", [])`. Kein Umbau bestehender Listen, kein
Datenverlust, Alt-JSON v1–v5 lädt unverändert (Migrationskette §`store._MIGRATIONS`).

**Warum kein `ended_at`:** D2 ist entschieden. Ein laufendes Symptom wird durch einen
zweiten Eintrag mit **gleichem `symptom_key` und `intensity: 0`** beendet — das ist
dieselbe Semantik wie „Intensität sinkt auf 0" und bleibt aggregierbar, ohne ein
zweites Datenmodell. Die UI bietet dafür einen expliziten „Beendet"-Knopf an.

**Zusätzlich automatisches Auslaufen (D7, beides):** Unabhängig vom expliziten
„Beendet"-Eintrag gilt ein Symptom nach `symptom_active_hours` (Option je Person,
Default **12**, Bereich **1…72**) ohne neuen Eintrag als **nicht mehr aktiv**. Das ist
eine reine **Ableitung beim Lesen** — es wird **nichts** in den Store geschrieben, kein
Zweit-Eintrag erzeugt, keine Historie verfälscht. Damit sind beide Wege gleichzeitig
vorhanden:

| Fall | Wirkung |
|---|---|
| Eintrag mit `intensity > 0` | Symptom gilt ab `ts` als aktiv |
| Eintrag mit `intensity: 0` | Symptom endet **sofort**, unabhängig vom Fenster |
| kein neuer Eintrag, `now - ts > symptom_active_hours` | Symptom gilt als **automatisch beendet** (kein Schreibzugriff) |

Die Option liegt in `entry.options[OPTION_SYMPTOM_ACTIVE_HOURS]` und ist über
Admin-Maske (`get_settings`/`set_settings`) **und** Options-Flow pflegbar —
`SETTINGS_KEYS`/`SETTINGS_SCHEMA`/`build_settings` mit strikter Ganzzahl-Prüfung
(Muster `audit_limit`). `panel_data.symptoms.active_window_hours` liefert den
effektiven Wert, damit Panel und Karte dieselbe Grenze anzeigen.

### 2.2 Symptom-Katalog (`const.SYMPTOMS`)

Kuratierte Liste, ~16 Einträge, Struktur wie `WELLBEING_STATES`/`LAB_MARKERS`:

```python
SYMPTOMS: list[dict] = [
    {"key": "headache",  "name_de": "Kopfschmerz",   "name_en": "Headache",    "icon": "mdi:head"},
    {"key": "nausea",    "name_de": "Übelkeit",      "name_en": "Nausea",      "icon": "mdi:stomach"},
    {"key": "dizziness", "name_de": "Schwindel",     "name_en": "Dizziness",   "icon": "mdi:rotate-3d-variant"},
    {"key": "fatigue",   "name_de": "Erschöpfung",   "name_en": "Fatigue",     "icon": "mdi:sleep"},
    {"key": "pain",      "name_de": "Schmerz",       "name_en": "Pain",        "icon": "mdi:flash"},
    {"key": "cramps",    "name_de": "Krämpfe",       "name_en": "Cramps",      "icon": "mdi:arm-flex"},
    {"key": "palpitations", "name_de": "Herzstolpern", "name_en": "Palpitations", "icon": "mdi:heart-pulse"},
    {"key": "shortness_of_breath", "name_de": "Atemnot", "name_en": "Shortness of breath", "icon": "mdi:lungs"},
    {"key": "fever",     "name_de": "Fieber",        "name_en": "Fever",       "icon": "mdi:thermometer"},
    {"key": "sore_throat","name_de": "Halsschmerzen", "name_en": "Sore throat","icon": "mdi:account-voice"},
    {"key": "cough",     "name_de": "Husten",        "name_en": "Cough",       "icon": "mdi:account-voice"},
    {"key": "rash",      "name_de": "Hautausschlag", "name_en": "Rash",        "icon": "mdi:hand-back-left"},
    {"key": "itching",   "name_de": "Juckreiz",      "name_en": "Itching",     "icon": "mdi:hand-back-left"},
    {"key": "insomnia",  "name_de": "Schlafstörung", "name_en": "Insomnia",    "icon": "mdi:bed-empty"},
    {"key": "anxiety",   "name_de": "Unruhe",        "name_en": "Anxiety",     "icon": "mdi:emoticon-neutral-outline"},
    {"key": "mood_swing","name_de": "Stimmungstief", "name_en": "Low mood",    "icon": "mdi:weather-rainy"},
]
```

**Verbindliche Regeln (aus REQ-HOM-122/133 gelernt):**

- **Keys sind stabil** und nie nachträglich umbenennen (sie landen in `unique_id`s).
- **Anzeigenamen kommen aus Übersetzungen** — `name_de`/`name_en` dienen nur dem
  Server-Payload (wie `LAB_MARKERS`), die Entity-Namen laufen über `translation_key`.
  Es wird **kein** hartkodiertes Namens-Literal in Entities geschrieben.
- **Position ist semantisch:** Index 0–15 ist nur Reihenfolge im Picker, **keine
  Skala** — anders als `WELLBEING_STATES`. Das wird im Code kommentiert, damit niemand
  später „Index = Score" annimmt.

### 2.3 Eigene Symptome pro Person

`entry.options["symptom_custom"]` = Liste, normalisiert durch
`logic.normalize_symptom_custom(raw, previous)`. Bewusst **dieselbe Mechanik** wie
`normalize_lab_custom_markers`:

- `key` = Slugs aus dem Namen; Kollision mit Katalog oder früherem Custom → `_2`, `_3`.
- `previous` schützt den `key` gegen Client-Drift (REQ-HOM-130, A-2).
- `name` ist Pflicht; `icon` optional (Default `mdi:circle-outline`).
- Keine eigenen Kategorien (anders als Labor — Symptome brauchen keine Taxonomie).

`logic.effective_symptoms(custom)` merged Katalog + Custom zu einer Lookup-Map mit
`is_custom`-Flag — exakt das Muster von `effective_lab_markers`.

---

## 3. Aggregation (HA-frei, `logic.py`)

Alle Funktionen sind reine Logik ohne `homeassistant`-Import und on-read — kein
Reset-Job, neustart- und DST-fest (bestehendes Prinzip).

### 3.1 `symptom_day_load(entries, now, hour=0, minute=0)`

**Tagesbelastung** als gewichtete Summe im laufenden Tracking-Tag:

```
load = Σ intensity(e)   für alle aktiven e im Fenster [day_start, now)
```

Rückgabe: `{"load": int, "episodes": int, "max_intensity": int, "by_symptom": {key: load}}`.

- `load` ohne Einheit („Belastungspunkte") = Summe der Intensitäten. Bewusst **keine**
  Schein-Präzision wie „Intensität × Minuten", weil D2 keine Dauer erfasst.
- `episodes` = Anzahl Einträge mit `intensity > 0`.
- `by_symptom` ist die Basis für „welches Symptom drückt heute am meisten".

### 3.2 `symptom_trend(entries, now, days=7)`

7-Tage-Trend nach dem Muster von `logic.drinks_trend`/`bp_trend`:

- Ø Tagesbelastung der letzten `days` Tage **vs.** Ø der `days` Tage davor.
- Rückgabe `{"percent", "avg_recent", "avg_previous"}` oder `None`, wenn der
  Vorzeitraum 0 ist (Prozentänderung gegenüber 0 ist undefiniert — gleiche Regel wie
  `drinks_trend`).
- **Mindestdaten-Schutz** (Muster `bp_trend` `min_readings`): < 3 belastete Tage im
  Vergleichszeitraum → `None` → Sensor `unknown`. Verhindert Scheinaussagen aus einem
  einzigen Eintrag.

### 3.3 `symptom_active(entries, now, window_hours=12)`

**Aktive Symptome**: je `symptom_key` der **letzte** aktive Eintrag; „aktiv" iff
`intensity > 0` **und** `now - ts <= window_hours`. Ein Eintrag mit `intensity: 0`
beendet das Symptom sofort (unabhängig vom Fenster). `window_hours` ist der effektive
Wert aus `OPTION_SYMPTOM_ACTIVE_HOURS` (Default 12, Bereich 1…72).

Das automatische Auslaufen (D7) ist damit **eine reine Leseregel** — der Store bleibt
unverändert, es entstehen keine künstlichen „Beendet"-Einträge. Rückgabe sortiert nach
Intensität absteigend:

```python
[{"key": "headache", "intensity": 7, "since": "<ts>", "note": "...", "expires_at": "<ts+window>"}]
```

`expires_at` macht das Auslaufen in der UI erklärbar („aktiv bis 20:12") und ist
zugleich der Testanker für die Grenzziehung.

### 3.4 `symptom_frequency(entries, now, days=30)`

Häufigkeit je Symptom im Zeitraum: `{key: {"episodes": n, "days": m}}` — `episodes` =
Einträge mit `intensity > 0`, `days` = betroffene Kalendertage. Das ist die direkte
Antwort auf „Häufigkeit" aus der Anforderung.

---

## 4. Entities (HA-nativ, D5)

Alle Entities hängen an der bestehenden `HealthOMatEntity`-Basis (`unique_id` =
`{entry_id}_{key}`, `device_info`, `has_entity_name`, englisches `suggested_object_id`).
**Kein `_attr_name`-Literal** — Anzeigenamen ausschließlich über `translation_key`.

### 4.1 Sensoren

| Entity (Suffix) | State | `state_class` | Attribute |
|---|---|---|---|
| `sensor_symptoms_today_load` | Tagesbelastung (int) | `measurement` | `episodes`, `max_intensity`, `by_symptom` |
| `sensor_symptoms_active` | Anzahl aktiver Symptome | `measurement` | `active` (Liste aus §3.3 inkl. `expires_at`), `active_window_hours` |
| `sensor_symptoms_trend` | 7-Tage-Trend in % | `measurement` | `avg_recent`, `avg_previous` |
| `sensor_symptoms_frequency` | Episoden der letzten 30 Tage | `measurement` | `days_affected`, `by_symptom`, `window_days` |
| `sensor_symptom_last` | letzter Symptom-Key (String) | — | `intensity`, `at`, `note`, `symptom_label` |

`sensor_symptom_last` ist bewusst ein **String-Sensor ohne `state_class`**: er ist für
Automationen/Templates gedacht („welches Symptom zuletzt?"), nicht für Statistik.

**Warum keine Entity pro Symptom?** 16 Katalog- + n Custom-Symptome pro Person würden
die Entity-Liste fluten und bei jedem Custom-Symptom neue Entities erzeugen (Registry-
Wachstum, RENAME-Risiko). Die Auswertung je Symptom liegt in `by_symptom` (Attribute)
und im Panel — dieselbe Entscheidung wie bei `drinks_history` (Cap statt Entity-Flut).

### 4.2 Number-Entity (schnelle Eingabe)

`sensor`-analog: `number_symptom_intensity` — „Symptom-Intensität 0–10" für ein per
**Select** gewähltes Symptom. Damit ist die Kombination „Symptom wählen + Zahl setzen"
ohne Panel möglich (z. B. auf einem Dashboard oder per Sprachassistent).

- `select_symptom_picker`: Options = alle effektiven Symptome (Katalog + Custom).
- `number_symptom_intensity`: 0–10, `step=1`, `mode=BOX`. Ein Setzen auf `> 0` schreibt
  einen Eintrag mit dem aktuell gewählten Symptom; ein Setzen auf `0` schreibt den
  „beendet"-Eintrag (§2.1).
- Beide Entities sind **zustandslos bzgl. Picker-Auswahl**: der gewählte Key liegt in
  `store.inputs["symptom_picker"]` (bestehendes `inputs`-Muster, **kein** Schema-Bump
  dafür) — Neustart-fest wie die BP-Eingabefelder (REQ-HOM-104).

### 4.3 Buttons

Pro **häufig genutztem** Symptom ein Quick-Button ist verlockend, aber bei 16 Symptomen
unübersichtlich. Stattdessen: `button_symptom_log` (schreibt den Picker-Wert mit der
aktuellen Number-Intensität) und `button_symptom_clear` (schreibt den
„beendet"-Eintrag für das gewählte Symptom). Das hält die Entity-Zahl konstant —
dieselbe Begründung wie oben.

### 4.4 Area-Gate

Neuer Bereich `AREA_SYMPTOMS = "symptoms"` in `areas.py` (`AREAS`, `DEFAULT_AREAS`,
`_normalize`). **Fehlender Schlüssel = aktiv** (bestehende Migrations-Bindung
REQ-HOM-009): Alt-Entries bekommen den Bereich automatisch aktiv, ohne Migration.

> ⚠️ **Folge für Bestandsnutzer:** nach dem Update erscheinen neue Entities. Das ist
> additiv, aber im Release als Aktionshinweis zu nennen (Muster REQ-HOM-133/0.19.0).

---

## 5. Eingabekanäle

### 5.1 Service `health_o_mat/add_symptom`

```yaml
add_symptom:
  fields:
    person:      # optional, leer = einzige Person
    symptom:     # Pflicht: Katalog-Key, Custom-Key oder Name (Resolver wie Labor)
    intensity:   # Pflicht: 0–10
    note:        # optional, max. 255
    ts:          # optional ISO 8601, leer = jetzt, max. +5 min, nicht vor 1900
```

Zusätzlich `health_o_mat/remove_last_symptom` (Undo) — symmetrisch zu
`remove_last_lab_value`. Die Aufnahme in `_SERVICE_NAMES` ist Pflicht, sonst
registriert ein Reload den Service nicht.

**Fehlervertrag:** ausschließlich bestehende Codes aus `errors.ERROR_SPECS`
(REQ-HOM-127) — `unknown_symptom`, `invalid_intensity`, `invalid_ts`,
`person_not_found`, `person_ambiguous`, `no_person_configured`. **Neue Codes** werden
katalogisiert (Code = `translation_key`, de/en-Texte, `params`), nie als Prosa.

### 5.2 Freitext-Parser (`symptom_parser.py`, HA-frei) — auch im Panel

Der Parser läuft **serverseitig**; das Panel schickt den Rohtext über
`health_o_mat/add_symptom_text`. Ein zweiter Parser im Frontend würde still
auseinanderdriften (dieselbe Begründung wie bei den Labor-Einheiten).

Analog `parser.py` für Getränke. Grammatik: `<symptom> [<intensität>] [notiz]`.

```
"kopfschmerzen 7"          → headache, 7
"übelkeit 4 nach dem essen" → nausea, 4, note="nach dem essen"
"schwindel"                → dizziness, Default-Intensität (5)
"kopfschmerz 0"            → headache, beendet
```

Eigenschaften:

- **Reine Logik, unit-testbar** ohne HA (Workflow-Schritt 3 der HACS-Regel).
- Symptom-Auflösung case-/umlaut-tolerant über `effective_symptoms` (Katalog-Namen,
  Keys, Custom-Namen; `ä/ae`, `ü/ue`, `ö/oe`, `ß/ss` normalisiert).
- Zahl am Ende **oder** direkt nach dem Symptom, 0–10; außerhalb → Fehler mit Code
  (kein stilles Klemmen).
- Mehrdeutiger Name (zwei Custom-Symptome mit gleichem Slug) → Fehler
  `symptom_ambiguous` statt willkürlicher Wahl.
- Ein Ambiguitäts-/Fehlerfall schreibt **nichts**.

Entity `text_symptom_freetext` (Setzen = buchen, wie `text_freetext` für Getränke,
inkl. `async_write_ha_state()` nach dem Schreiben — der bei REQ-HOM-010 gefundene
Defekt).

### 5.3 WS-Kommandos

- `health_o_mat/add_symptom` (Panel/Karte, strukturiert)
- `health_o_mat/add_symptom_text` (Panel-Freitext — der Server parst mit
  `symptom_parser`, damit es **eine** Grammatik gibt)
- `health_o_mat/undo_symptom`
- `health_o_mat/void_entry` / `restore_entry` / `list_history` mit
  `kind: "symptoms"` — **additiv** über die bestehenden Maps
  (`HISTORY_KINDS`, `HISTORY_LIST_BY_KIND`, `VOID_METHOD_BY_KIND`,
  `RESTORE_METHOD_BY_KIND`, `REMOVE_LAST_METHOD_BY_KIND`, `_KIND_ALIASES`).

`panel_data` erhält einen additiven Block:

```json
"symptoms": {
  "scale_max": 10,
  "active_window_hours": 12,
  "catalog": [{"key": "...", "name": "...", "icon": "..."}],
  "today": {"load": 12, "episodes": 3, "max_intensity": 7, "by_symptom": {...}},
  "trend": {"percent": -18.0, "avg_recent": 9.4, "avg_previous": 11.5},
  "active": [...],
  "frequency": {...},
  "history": [...]
}
```

Bestehende Keys bleiben unverändert; ältere Karten ignorieren den Block.

---

## 6. Panel & Karte

### 6.1 Panel-Tab „Symptome"

Neuer Tab in `TABS` (`health-o-mat-panel-base.js`), Area `symptoms`, Position **nach
Wohlbefinden, vor Laborwerten** (subjektive Empfindung gehört zu Wohlbefinden, nicht zu
Messwerten).

Inhalt:

1. **Gesamtleiste** (D4): Tagesbelastung, Episoden, 7-Tage-Trend mit Pfeil, Anzahl
   aktiver Symptome — als kompakte Kachelzeile.
2. **Schnell-Eingabe**: Symptom-Picker (Katalog + Custom), Intensitäts-Slider 0–10,
   optionales Notizfeld, Zeitfeld (rückdatierbar, Muster `tsFieldHtml`), „Melden" und
   „Beendet".
3. **Aktive Symptome**: Liste aus §3.3 mit „Beendet"-Knopf je Zeile.
4. **Verlauf**: die bestehende `historySection(panel, entryId, "symptoms")` — keine
   zweite Verlaufsquelle (Lehre aus REQ-HOM-112).
5. **Häufigkeit**: kleine Tabelle „Symptom / Episoden / betroffene Tage" der letzten 30
   Tage.
6. **Korrelations-Hinweis**: kurzer, statischer Text plus Deep-Links auf
   `history-graph`-Karten-Vorschläge (siehe §7).

### 6.2 Karte

Additive Karten-Optionen im bestehenden flachen Schema:

- `show_symptoms` (Default `true`): zeigt Belastung/Trend/aktive Symptome.
- `show_symptom_input` (Default `true`): zeigt die Schnell-Eingabe.
- `symptoms` (Default `[]` = alle): Filter auf bestimmte Symptom-Keys.

Der Editor erhält die Felder in der Gruppe „Eingabe & Aktionen" bzw. „Anzeige"
(Muster REQ-HOM-113). Alle Defaults sind additiv — bestehende Karten funktionieren
unverändert.

---

## 7. Korrelation (D5 — HA-nativ)

**Kein eigener Statistik-Motor.** Die Korrelation passiert mit HA-Bordmitteln:

### 7.1 Attribute als Korrelations-Anker

Die Sensoren aus §4.1 liefern genau die Werte, die Apex-Charts/`history-graph` als
Serien brauchen:

| Frage | Vergleich |
|---|---|
| Trinken ↔ Symptome | `sensor.drinks_today` vs. `sensor.symptoms_today_load` |
| Koffein ↔ Symptome | `sensor.caffeine_today` vs. `sensor.symptoms_today_load` |
| Blutdruck ↔ Symptome | `sensor.blood_pressure_systolic` vs. `sensor.symptoms_active` |
| Wohlbefinden ↔ Symptome | `sensor.wellbeing_score` vs. `sensor.symptoms_today_load` |
| Schlaf ↔ Symptome | beliebiger Schlafsensor vs. `sensor.symptoms_today_load` |

Weil die Werte **on-read tagesbezogen** berechnet werden und `measurement` sind, laufen
sie automatisch in die HA-Langzeitstatistik → Korrelationen über Monate ohne Zusatzcode.

### 7.2 Beispiel-Dashboard

`examples/dashboard-symptoms.yaml` mit einer `history-graph`-Karte (Belastung vs.
Trinken vs. Wohlbefinden, 14 Tage) und einer `statistics-graph`-Karte (Wochenmittel).
Das ist Dokumentation, kein Runtime-Feature.

### 7.3 CSV-Export

Neues Dataset `symptoms` in `export_csv` (`EXPORT_DATASETS` um `"symptoms"` erweitern),
Spalten:

```
zeitstempel;person;symptom;intensitaet;notiz;erfasst_am;voided_at;void_reason
```

Damit ist die Korrelation auch in Excel/R/pandas möglich (D5 bleibt HA-nativ für die
tägliche Nutzung, CSV für externe Auswertung). **Aktive Zeilen** wie Getränke/BP
(voided ausgeschlossen) — Labor bleibt die dokumentierte Ausnahme.

---

## 8. Panel-Disclaimer (Vision §4.2)

Der Symptom-Tab trägt einen kontextbezogenen Hinweis („Symptome werden gezählt, nicht
bewertet. Keine medizinische Beratung.") mit demselben Abschalt-Muster wie
`OPTION_LAB_HIDE_PANEL_DISCLAIMER` → neue Option `OPTION_SYMPTOM_HIDE_DISCLAIMER`
(Default `false`), in `SETTINGS_KEYS`/`SETTINGS_SCHEMA`/`build_settings`.

Zusätzlich ist `OPTION_SYMPTOM_ACTIVE_HOURS` (`symptom_active_hours`, Default **12**,
Bereich **1…72**, strikte Ganzzahl ohne Coerce) in Admin-Maske, Options-Flow und
`SETTINGS_*` pflegbar. Die Änderung ist reine Anzeige-/Ableitungslogik und darf
**keinen** Config-Entry-Reload auslösen (Muster `lab_default_units`); Panel und Karte
lesen den effektiven Wert aus `panel_data.symptoms.active_window_hours`.

---

## 9. Backup, Restore, Diagnostics

| Bereich | Verhalten |
|---|---|
| Backup | `symptom_entries` liegt in `entries` → automatisch enthalten. `counts[entry_id]["symptom_entries"]` additiv in `_entry_counts` (Muster `lab_readings`). `BACKUP_VERSION` bleibt **3** (additiv, alte Backups lesbar). |
| Restore | `symptom_entries` fällt unter den bestehenden Datensatz-Selektor; Aufnahme in `plan_restore`/`apply_restore` als eigener Datensatz `symptoms` (Merge/Replace wie die übrigen). Kein neues Format. |
| Custom-Symptome | `symptom_custom` liegt in `entry.options` → wie `lab_custom_markers` in `lab_options`-Sektion des Backups, Restore-Merge analog. |
| Diagnostics | **nur Zähler** (`{"total", "active", "voided"}`) und `{"count": n}` für Custom-Symptome — **keine** Symptom-Keys, keine Notizen (Gesundheitsdaten, REQ-HOM-105). |
| Retention | **Eine gemeinsame Retention** (D8): Symptome wandern mit der allgemeinen `retention_months`-Option ins Archiv — kein eigener Regler. Export/Restore führen Haupt- und Archivbestand zusammen (Muster REQ-HOM-109). |

---

## 10. i18n

Pflicht in `strings.json` (Master, en) **und** `translations/de.json`/`en.json`:

- `entity.sensor.*` für die fünf Sensoren, `entity.number.symptom_intensity`,
  `entity.select.symptom_picker`, `entity.button.symptom_log`/`symptom_clear`,
  `entity.text.symptom_freetext`.
- `entity.select.symptom_picker.state.<key>` für **alle** Katalog-Keys (Muster
  `entity.select.wellbeing.state.*`).
- `services.add_symptom.*` + `services.remove_last_symptom.*` (Name/Beschreibung/Felder).
- `exceptions.<neue Codes>.message` de/en mit identischen Platzhalter-Sets.
- `ui_panel_*`-Keys für Tab, Gesamtleiste, Disclaimer, Häufigkeitstabelle.
- Custom-Symptome bleiben **unübersetzt** (Nutzertext) — dokumentiert wie bei
  Custom-Lab-Markern.

Ein Paritätstest (strings ↔ de ↔ en) existiert bereits und deckt die neuen Keys ab.

---

## 11. Nicht-Ziele (verbindlich)

| Nicht-Ziel | Begründung |
|---|---|
| Kein Start/Ende-/Dauer-Modell | D2 entschieden; Beenden explizit über `intensity: 0` **oder** automatisch über `symptom_active_hours` (reine Leseregel, kein Store-Schreibzugriff) |
| Keine Entity pro Symptom | Entity-Flut + Registry-Wachstum bei Custom-Symptomen |
| Kein eigener Korrelations-/Statistik-Motor | D5; HA-Langzeitstatistik + CSV genügen |
| Keine eigene Symptom-Retention | D8: gemeinsame `retention_months` für alle Datensätze |
| Keine medizinische Klassifikation/Schweregrad-Label | Vision §4.2/§8 |
| Keine Symptom-Kategorien/Taxonomie | Anders als Labor: kein Nutzen, mehr Pflege |
| Keine Änderung an `unique_id`s bestehender Entities | HACS-eiserne Regel |
| Kein Hard-Delete | REQ-HOM-115: Void/Restore mit Audit |
| Keine Umlaute/Sonderzeichen in `symptom_key` | Slugs nur `[a-z0-9_]`, stabil über Sprachen |

---

## 12. Testpflichten (Definition of Done)

**HA-frei (`tests/test_logic.py`, neuer Abschnitt):**

- `symptom_day_load`: Fenster-Grenzen, Tagesgrenze `daily_reset_hour`, DST-Fall,
  voided ausgeschlossen, `intensity: 0` zählt nicht als Episode, leerer Bestand.
- `symptom_trend`: Prozent korrekt, `None` bei Vorzeitraum 0, `None` unter
  Mindestdaten.
- `symptom_active`: `intensity: 0` beendet sofort, Fenstergrenze inklusiv,
  **automatisches Auslaufen** exakt an `ts + window_hours` (einen Tick davor = aktiv,
  danach = inaktiv), `expires_at` korrekt, `window_hours`-Grenzen 1 und 72, Sortierung.
- `symptom_frequency`: Episoden vs. betroffene Tage (mehrere Einträge/Tag).
- `normalize_symptom_custom`: Slug, Kollisionen (`_2`), `previous`-Vererbung,
  Katalog-Key-Kollision, kaputte Einträge.
- `effective_symptoms`: Merge, `is_custom`, kein Überschreiben von Katalog-Keys.

**Parser (`tests/test_symptom_parser.py`):**

- Alle Grammatik-Varianten inkl. Umlaut-/case-Normalisierung, Default-Intensität,
  `0` = beendet, Zahl außerhalb 0–10, unbekanntes Symptom, Ambiguität, Notiz-Trennung.

**Store (`tests/test_store.py`):**

- v5 → v6 idempotent, Alt-JSON v1–v5 lädt, `add_symptom`/`void`/`restore`/
  `remove_last_symptom`, Audit-Eintrag, Save-Fehler rollt In-Memory zurück.

**Entities (`tests/test_sensor.py`, `test_number.py`, `test_select.py`, `test_button.py`,
`test_text.py`):**

- State/Attribute je Sensor, `area_symptoms: false` erzeugt keine Entities,
  `unique_id`-Stabilität, Reaktivierung erzeugt dieselbe Entity,
  englisches `suggested_object_id`.
- Freitext-Entity stößt den State nach dem Schreiben an (REQ-HOM-010-Regression).

**WS/Services (`tests/test_ws_api.py`, `test_symptom_services.py`):**

- `panel_data.symptoms`-Block vollständig und additiv.
- Alle Fehlercodes inkl. `params` und Lokalisierung de/en.
- `history`/`void`/`restore` mit `kind: "symptoms"` über die Maps.
- Batch-/Einzelpfad schreibt nichts bei Fehler.

**Frontend (`tests/test_panel_js.py`, `test_card_js.py`):**

- Tab erscheint nur bei aktivem Bereich, Position korrekt, Fallback wenn deaktiviert.
- Gesamtleiste rendert Trend-Pfeil und Leerfälle.
- Karten-Flags und Defaults; ältere Konfigurationen bleiben unverändert.
- Kuratierte JS-Key-Liste ist per Mirror-Pinning gegen `const.SYMPTOMS` gebunden
  (Key + Reihenfolge + Anzahl) — sonst driftet die UI still.

**i18n (`tests/test_translations.py`):**

- Key-Parität strings/de/en; keine unübersetzten `ui_panel_*`-Keys; Platzhalter-Sets
  identisch.

**E2E (`tests_e2e/test_symptoms_e2e.py`, Pre-Release):**

- Service-Pfad schreibt Eintrag und erzeugt Sensor-Update.
- Freitext-Pfad bucht korrekt, Fehlerfall schreibt nichts.
- CSV-Export enthält die Zeile.
- `area_symptoms: false` → keine Entities; Reaktivierung → dieselbe `entity_id`.
- Backup → Restore → Symptome unverändert.

---

## 13. Entschiedene Punkte (mit dem Nutzer abgestimmt)

| # | Frage | Entscheidung |
|---|---|---|
| O1 | Soll „Beendet" (`intensity: 0`) in `episodes`/`load` unsichtbar sein — und endet ein Symptom automatisch? | **Beides:** expliziter Eintrag mit `intensity: 0` beendet sofort (zählt weder als Episode noch als Belastung, nur im Verlauf sichtbar); zusätzlich **automatisches Auslaufen** nach `symptom_active_hours` (Default 12, konfigurierbar 1…72) als reine Leseregel, ohne Store-Schreibzugriff. |
| O2 | Default-Intensität im Freitext ohne Zahl | **`5`** (Skalenmitte), dokumentiert. |
| O3 | Quick-Buttons je Symptom | **Später** als Opt-in (`symptom_quick_buttons`), nicht im ersten Schritt. |
| O4 | Eigene Retention für Symptome | **Nein — eine gemeinsame Retention** (`retention_months`) für alle Datensätze. |
| O5 | Notiz im State-Attribut sichtbar? | **Ja, gecappt** (`HISTORY_ATTRIBUTE_LIMIT`, 100 Einträge), damit der Recorder nicht wächst. |

---

## 14. Risiken

| Risiko | Schwere | Gegenmaßnahme |
|---|---|---|
| Neue Entities erscheinen bei Bestandsnutzern | 🟡 | Additiv, im Release als Aktionshinweis; `area_symptoms` erlaubt Abschalten |
| `symptom_key`-Drift bricht `unique_id`s | 🔴 | Keine Entity pro Symptom; Keys nur in Daten, nicht in `unique_id` |
| Custom-Slug-Kollision Katalog ↔ Custom | 🟡 | Normalizer mit Kollisions-Suffix + Test |
| Aggregat suggeriert medizinische Aussage | 🟡 | „Belastungspunkte" statt Score, Disclaimer, keine Klassifikation |
| State-Attribut wächst unbegrenzt | 🟡 | Caps wie `HISTORY_ATTRIBUTE_LIMIT`, „aktive" Fenster begrenzt |
| Schema-Bump ohne Migrator | 🔴 | `_migrations[6]` + v1→v6-Kettentest + idempotenter Doppellauf |
| Frontend-Cache-Buster beim Release vergessen | 🟡 | Genau der Fund aus 0.23.0 → Guard-Tests sind Pflicht und laufen in CI |
