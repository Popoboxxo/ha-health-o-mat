# HA Health-O-Mat

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
![Validate](https://github.com/Popoboxxo/ha-health-o-mat/actions/workflows/validate.yml/badge.svg)

**Trinken, Blutdruck, Wohlbefinden & Laborwerte im Blick** — das Gesundheits-Tagebuch für Home Assistant.
Lokal, dauerhaft gespeichert (überlebt jeden Recorder-Purge), alles als native
Entities verfügbar und jederzeit als Excel-taugliche CSV exportierbar.

> ⚠️ Keine medizinische Beratung — Klassifikationen/Warnungen dienen nur der Orientierung.

> 📝 Änderungen: [CHANGELOG.md](CHANGELOG.md) · Releases:
> [GitHub Releases](https://github.com/Popoboxxo/ha-health-o-mat/releases)

## Features

- 💧 **Getränke-Tracking**: „Wie viel habe ich heute getrunken?" — sauberer mL-Sensor,
  Prozent-Gauge, Breakdown nach Getränketyp
- 🔘 **Quick-Drink-Buttons** (Glas Wasser 200 · Flasche 500 · Kaffee 250 · Saft 200)
  + Custom-Menge + **Freitextfeld** mit Parser: `Kaffee 300ml`, `0,5 l wasser`,
  `cola`, `Ingwertee 400` — alles funktioniert
- 🩺 **Blutdruck**: Eingabefelder (sys/dia/puls) + Speichern-Button, Verlaufs-Sensoren,
  7-Tage-Mittelwert, konfigurierbare Warnschwelle (Default 140/90)
- 🤒 **Symptome**: Punkt-Ereignisse mit Intensität 0–10, Katalog (16) + eigene
  Symptome, Gesamtleiste (Tagesbelastung, 7-Tage-Trend, aktive Symptome),
  Häufigkeit je Symptom, automatisches Auslaufen (konfigurierbar) — und
  HA-Langzeitstatistik für Korrelationen mit Trinken, Koffein, Blutdruck und
  Wohlbefinden
- 🧪 **Laborwerte**: 41 Marker in 10 Kategorien (Leber, Niere, Elektrolyte,
  Lipide, Schilddrüse, Blutbild, Entzündung, Verdauung, Medikamentenspiegel,
  Stoffwechsel) mit Referenzbereichen, Einheiten-Umrechnung und je Person
  wählbaren **Anzeige-Einheiten** (Werkseinstellung + Override); dazu eigene
  Marker, Referenz-Overrides und ausgeblendete Kategorien. Ein Sensor je Marker
  und ein Warn-Binary je Kategorie
- 📈 **Abgeleitete Metriken**: WHO-Blutdruck-Kategorie, Trink-Trend (± % vs.
  Vorwochen-Ø), Blutdruck-Trend, Ziel-Serie (Streak), **geschätztes** Koffein
  heute und der **Wohlbefinden-Score (1–10)** — je eine Entity für den
  Entscheidungswert, Details als Attribute
- ↩️ **Verlauf & Korrigieren**: für Getränke, Blutdruck und Wohlbefinden je
  ein Verlauf mit **Löschen (Void)**, **Wiederherstellen (Restore)** und
  **Undo**; Laborwerte lassen sich über `remove_last_lab_value` (Undo des
  zeitlich neuesten Werts eines Markers) korrigieren — kein Hard-Delete in
  der UI, Korrekturen werden auditierbar protokolliert
- 🕒 **Rückdatieren**: Buchungen/Messungen/Meldungen mit Zeitpunkt nachtragen
  (unbegrenzt zurück, nie in die Zukunft); „Jetzt"/„Gestern" als Schnellwahl
- 🌍 **Deutsch/Englisch**: Panel, Hauptkarte, Karten-Editor und Admin folgen der
  HA-Sprache (`hass.language`), mit deutschem Fallback; die Laborwerte-Karte
  nutzt die HA-Sprache für die Katalog-Namen (de/en)
- 🔔 **Erinnerungen & Wochenbericht**: Trink-/BD-/Wohlbefinden-Erinnerungen und
  ein Wochenbericht als Notification (optional per Scheduler), plus importierbare
  Blueprints
- 🧭 **Options-Wizard**: Grundlagen, Getränke, Wohlbefinden, Benachrichtigungen
  und Defaults in optionalen Schritten — eine neue Person ist sofort einsatzbereit
- 📄 **CSV-Export** per Service → `/config/health_o_mat_export/`
  (Semikolon + UTF-8-BOM = Excel-Doppelklick-tauglich; exportiert nur **aktive**
  Einträge, das Archiv bleibt enthalten). Datensätze: Getränke, Blutdruck und
  Laborwerte (`lab_values`); `all` schließt alle ein
- 👥 **Multi-Person**: ein Config-Entry = eine Person = ein Device — beliebig viele
- 🌙 **Tagesgrenze**: einstellbare Reset-Uhrzeit (Options, 0–23 Uhr, Default 0 Uhr);
  neustartfest, weil „heute"/„gestern" on-read aus der Historie berechnet werden
  (kein Reset-Job, DST-fest)
- 🗄️ **Optionale Aufbewahrung**: Historie älter als X Monate wandert beim Start ins
  Archiv (Options „Aufbewahrung", Default aus); Summen/Lebenszähler bleiben
  unverändert, der CSV-Export umfasst das Archiv. Die Aufbewahrung gilt nur für
  Getränke und Blutdruckmessungen — **Laborwerte bleiben vollständig erhalten**

## Installation (HACS)

1. HACS → Custom Repositories → `Popoboxxo/ha-health-o-mat` (Kategorie: Integration)
2. Herunterladen, HA neu starten
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → **HA Health-O-Mat**
4. Person anlegen (pro Person einmal durchlaufen)

## Schnellstart: Person anlegen, Defaults nutzen

Eine neu angelegte Person ist **sofort einsatzbereit**, ohne dass der
Options-Dialog geöffnet werden muss: Die Quick-Drinks (Glas Wasser, Flasche
Wasser, Tasse Kaffee, Glas Saft), das eingebaute Getränke-Lexikon und
ausgeschaltete Erinnerungen greifen automatisch. Eigene Wellbeing-Bilder sind
leer (es erscheinen die Emojis). Anpassen lässt sich alles später unter
Einstellungen → Geräte & Dienste → **HA Health-O-Mat** → *Konfigurieren*.

### Options-Wizard

Der Options-Dialog ist ein **Menü mit optionalen Abschnitten**. Änderungen
werden nur vorgemerkt und erst in der Zusammenfassung gespeichert:

| Abschnitt | Inhalt |
|---|---|
| **Grundlagen** | Tagesziel, Lebenszähler-Startwert, Anzeigename, Tages-Reset, Aufbewahrung (Getränke/BD), Labor-Aufbewahrung, Sidebar-Panel, Bereichs-Toggles (Trinken, Blutdruck, Wohlbefinden, Laborwerte) |
| **Getränke** | Quick-Drinks **und** Getränke-Lexikon in einem Formular (Lexikon mit Zeilen-Validierung) |
| **Wohlbefinden** | Eigene Bilder je Stufe (optional, sonst Emojis) |
| **Benachrichtigungen** | Erinnerungen und Wochenbericht (Standard: aus) |
| **Defaults übernehmen** | Setzt Standard-Quick-Drinks, eingebautes Lexikon, leere Bilder und ausgeschaltete Erinnerungen |
| **Zusammenfassung** | Zeigt die geänderten Schlüssel/Werte; **Speichern** übernimmt sie |

- Jeder **optionale** Abschnitt (Grundlagen, Getränke, Wohlbefinden,
  Benachrichtigungen) hat **„Diesen Schritt überspringen"** — er kehrt dann ohne
  Änderung ins Menü zurück. Die Zusammenfassung ist der Speicherpunkt.
- **Direkte Navigation:** Jeder Menüpunkt ist jederzeit erreichbar; die
  Zusammenfassung ist der einzige Speicherpunkt.
- **Nichts geht verloren:** Optionen, die in diesem Lauf nicht geändert werden
  (u. a. `wellbeing_confirm`, `audit_limit` sowie die genesteten `reminders`- und
  `weekly_report`-Strukturen), bleiben beim Speichern unverändert erhalten.
  Ein Abbruch des Dialogs ändert nichts.
- **Defaults sofort nutzbar:** Eine neu angelegte Person arbeitet ohne
  Options-Dialog mit den Standard-Quick-Drinks, dem eingebauten Lexikon, leeren
  Wohlbefinden-Bildern und ausgeschalteten Erinnerungen. Wer nichts anpassen
  will, überspringt die optionalen Schritte und speichert direkt.

Die benachrichtigungsbezogenen Optionen (Erinnerungen, Wochenbericht) sind im
Abschnitt [Erinnerungen, Wochenbericht & Blueprints](#erinnerungen-wochenbericht--blueprints)
beschrieben.

Die **Labor-Aufbewahrung** (`lab_retention_months`, Default `0` = aus, Bereich
0…120) liegt im Schritt **Grundlagen** direkt neben der Getränke-/BD-Retention.
Bei `> 0` werden beim Setup und nach einer Options-Änderung Laborwerte älter
als N Monate **voidet** (kein Archiv, rückholbar über `restore_entry`) —
Details im Abschnitt
[Laborwerte → Migration & Export](#migration--export).

## Erinnerungen, Wochenbericht & Blueprints

### Erinnerungen (Options-Schritt „Benachrichtigungen")

Erinnerungen sind pro Person **standardmäßig aus** und ändern ohne explizites
Aktivieren nichts am bisherigen Verhalten. Einstellbar sind:

- **Uhrzeit** und **Wochentage** (leer/ungültig = alle Tage)
- **Notify-Service** (jeder `notify.*`-Dienst; `notify.mobile_app_x` und
  `mobile_app_x` werden gleich behandelt)
- **Quiet Hours** (optionales Ruhefenster, auch über Mitternacht)
- **Bedingungen**: Tagesziel noch nicht erreicht, seit X Stunden nichts
  getrunken, seit X Tagen keine Blutdruckmessung, seit X Tagen keine
  Wohlbefinden-Meldung

Die Erinnerungen laufen über einen Scheduler je Config-Entry, werden bei
Options-Änderungen neu aufgesetzt und **pro Tag dedupliziert**. Ausgewertet wird
die aktive Store-Sicht (gelöschte Einträge zählen nicht); es gibt keinen
Reset-Job. Ist kein `notify.*`-Dienst gesetzt oder schlägt die Zustellung fehl,
fällt die Integration auf **`persistent_notification`** zurück; Zustellfehler
sind sichtbar, blockieren aber nie das Setup.

### Wochenbericht

Der Wochenbericht fasst die letzten sieben Tage je Person als
**Markdown-Notification** zusammen — **es wird keine Datei geschrieben**.
Er ist als Service (`health_o_mat.weekly_report`, Abschnitt
[Services](#services)) und optional geplant (Wochentag + Uhrzeit im
Options-Schritt „Benachrichtigungen") verfügbar. Ohne `person` erhält jede
eingerichtete Person einen eigenen Bericht.

### Blueprints

Unter `blueprints/automation/health_o_mat/` liegen vier importierbare
Automationen:

- `evening_reminder.yaml` — Abend-Erinnerung, wenn das Tagesziel noch nicht
  erreicht ist
- `blood_pressure_warning.yaml` — Benachrichtigung bei Blutdruck-Warnung
- `weekly_report.yaml` — ruft den Wochenbericht-Service auf
- `goal_reached.yaml` — Benachrichtigung, sobald das Tagesziel erreicht ist
  (Binärsensor „Tagesziel erreicht" / `…_daily_goal_reached`); meldet einmal pro
  Zustandswechsel `off → on`, ohne zusätzlichen Helfer

**Wichtig:** HACS installiert Blueprints **nicht automatisch**. Die YAML-Dateien
müssen manuell importiert werden (Einstellungen → Automationen & Szenen →
Blueprints → Blueprint importieren, z. B. per GitHub-URL oder Datei-Upload).
Jeder Blueprint hat eine frei wählbare Person bzw. Entity-Auswahl und
zweisprachige Beschreibungen.

## Entities & Benennung (je Person)

**Sprechende englische IDs, lokalisierte Anzeigenamen:** Die Entity-IDs sind
sprachunabhängig auf Englisch und entstehen aus dem englischen Anzeigenamen
(`sensor.health_o_mat_max_drinks_today`), der angezeigte Name folgt der
System-/Profilsprache von Home Assistant (de/en). Pro Person/Device lautet
das ID-Muster:

```
<platform>.health_o_mat_<person-slug>_<name-suffix>
z. B.  sensor.health_o_mat_caro_drinks_today
```

Die Integration **pinnt die Entity-ID-Suffixe auf Englisch** — unabhängig von
der Systemsprache. Das ist wichtig, weil Home Assistant seit 2026.9 für
viele Sprachen (u. a. Deutsch) Entity-IDs in der Systemsprache erzeugt
(„native entity IDs"): Ohne Pinning würde aus „Melden: Sehr schlecht" ein
`button.…_melden_sehr_schlecht`, das mit jedem Sprachwechsel wechseln würde.

| Typ | Entity-ID (Suffix) | Anzeige (de/en) | Zweck |
|---|---|---|---|
| sensor | `drinks_today` | Heute getrunken / Drinks today | **mL heute** (+ count, %, breakdown, gestern) |
| sensor | `daily_goal_progress` | Tagesziel-Fortschritt / Daily goal progress | Gauge-fähig |
| sensor | `drinks_history` | Getränke-Historie / Drinks history | letzte 100 Buchungen als JSON + Gesamtzahl |
| sensor | `lifetime_total` | Gesamtmenge / Lifetime total | kumuliert |
| sensor | `blood_pressure_systolic` / `blood_pressure_diastolic` / `pulse` | Blutdruck systolisch / diastolisch, Puls | letzte Messung (measurement → Graph) |
| sensor | `blood_pressure_history` | Blutdruck-Historie / Blood pressure history | letzte 30 Messungen als JSON |
| sensor | `wellbeing_last_reported` | Wohlbefinden zuletzt gemeldet / Wellbeing last reported | Zeitstempel |
| sensor | `wellbeing_score` | Wohlbefinden-Score / Wellbeing score | numerisches Wohlbefinden 1–10 (rein abgeleitet) |
| sensor | `blood_pressure_category` | Blutdruck-Kategorie / Blood pressure category | WHO-Kategorie der letzten Messung (optimal … hypertensive Krise) |
| sensor | `drinks_trend` | Trink-Trend / Drinks trend | ± % heute vs. Vorwochen-Ø (mL) |
| sensor | `blood_pressure_trend` | Blutdruck-Trend / Blood pressure trend | steigend/fallend/stabil aus 7-Tage-Mitteln |
| sensor | `goal_streak` | Ziel-Serie / Goal streak | Tage in Folge mit erreichtem Tagesziel (+ Bestwert) |
| sensor | `caffeine_today` | Koffein heute / Caffeine today | **geschätzte** mg Koffein heute |
| binary_sensor | `daily_goal_reached` / `blood_pressure_warning` | Tagesziel erreicht, Blutdruck-Warnung | Status |
| sensor | Katalog: `creatinine`, `crp` … (englischer Markername) · eigene Marker: `lab_<key>` (z. B. `lab_vitamin_d`) | Laborwert (z. B. Kreatinin / Creatinine, CRP) | zeitlich neuester aktiver Wert in kanonischer Einheit (+ `ts`, `category`, `ref_min`, `ref_max`, `in_range`) |
| binary_sensor | `binary_lab_warning_<category>` (z. B. `binary_lab_warning_liver`) | Laborwert-Warnung (z. B. Leber / Liver) | `on`, wenn ≥ 1 aktiver Marker der Kategorie außerhalb des Referenzbereichs liegt |
| sensor | `symptoms_today_load` | Symptom-Belastung heute / Symptom load today | Summe der Intensitäten im Tracking-Tag (+ `episodes`, `max_intensity`, `by_symptom`) |
| sensor | `symptoms_active` | Aktive Symptome / Active symptoms | Anzahl gerade aktiver Symptome (+ `active`-Liste inkl. `expires_at`, `active_window_hours`) |
| sensor | `symptoms_trend` | Symptom-Trend / Symptom trend | ± % der 7-Tage-Ø-Belastung vs. Vorwoche (Mindestdaten-Schutz) |
| sensor | `symptoms_frequency` | Symptom-Häufigkeit / Symptom frequency | Episoden der letzten 30 Tage (+ `by_symptom`, `days_affected`) |
| sensor | `symptom_last` | Letztes Symptom / Last symptom | Symptom-Key des jüngsten Eintrags (+ `intensity`, `at`, `symptom_label`) |
| button | `quick_drink_1` … `quick_drink_4` (Label aus der Konfiguration), `book_custom_amount`, `undo_last_drink`, `save_measurement` | Buchen/Void/Speichern | Alltagseingabe |
| button | `symptom_log`, `symptom_clear` | Symptom melden / Symptom beendet | meldet das gewählte Symptom bzw. beendet es (Intensität 0) |
| button | `report_very_bad` … `report_excellent` | Melden: … / Report: … | Wohlbefinden (zehn Stufen) |
| select | `wellbeing` | Wohlbefinden / Wellbeing | Optionen werden ebenfalls übersetzt |
| select | `symptom_picker` | Symptom / Symptom | Katalog + eigene Symptome; Auswahl ist neustart-fest |
| number | `symptom_intensity` | Symptom-Intensität / Symptom intensity | Entwurf 0–10 für die Schnell-Eingabe (schreibt erst über die Buttons) |
| text | `log_drink_free_text` | Getränk buchen (Freitext) | „Kaffee 300ml" → Enter = buchen |
| text | `symptom_freetext` | Symptom buchen (Freitext) / Log symptom (free text) | „Kopfschmerzen 7" → Enter = buchen |
| text | `measurement_note` | Mess-Notiz / Measurement note | Notiz zur **nächsten** Blutdruckmessung (`unique_id` `text_measurement_note`) — wird beim Speichern übernommen und danach geleert |
| number | `daily_goal`, `custom_drink_amount`, `systolic/diastolic_warning_threshold`, `new_reading_*`, `wellbeing_input` | Tagesziel (mL), Eigenmenge (mL), Warnschwellen, BP-Eingabe, Wohlbefinden-Zahl | Runtime-Einstellungen und Scores |

Beispiel-Entity-IDs: `sensor.health_o_mat_caro_creatinine`,
`sensor.health_o_mat_caro_crp` und
`binary_sensor.health_o_mat_caro_liver_warning`. Die Laborwerte sind im
Abschnitt [Laborwerte (Blutwerte)](#laborwerte-blutwerte) ausführlich
beschrieben.

### Entities im Detail

**Sensoren**

- `sensor.…_drinks_today` — getrunkene Menge des heutigen Tagesfensters in mL
  (`device_class: volume`, `state_class: total` mit `last_reset` = Beginn des
  laufenden Tagesfensters). Attribute: `drinks_count` (Buchungen heute),
  `percent_of_goal` (Fortschritt), `breakdown_by_type` (JSON: mL je Getränketyp),
  `last_drink_at`, `yesterday_ml` (Vortag, gleiche Tagesgrenze).
- `sensor.…_daily_goal_progress` — Prozent des Tagesziels (0–100), für
  Gauge-/Bar-Karten; `state_class: measurement` → Verlaufsgraph.
- `sensor.…_drinks_history` — Zustand = Anzahl Buchungen heute; Attribut
  `entries_json` = die **letzten 100** Buchungen als JSON (Zeitstempel, mL, Typ,
  Quelle) und `total_count` = Gesamtzahl aller Buchungen. Der Cap hält das
  State-Objekt/den Recorder klein; der Vollbestand bleibt im Store und im
  CSV-Export. Für Automatisierungen und Backup-Zwecke.
- `sensor.…_lifetime_total` — kumulierte Gesamtmenge in mL seit Start
  (`device_class: volume`, `state_class: total_increasing` → Langzeitstatistik
  ohne Zähler-Rücksetzungen). Startwert beim Integration-Setup eintragbar (z. B.
  Migration vom alten Wasser-Zähler).
- `sensor.…_blood_pressure_systolic` / `_diastolic` / `_pulse` — die letzte
  gemessene Messung (sys/dia mmHg mit `device_class: pressure`, Puls BPM,
  `state_class: measurement` → HA-Historie zeichnet automatisch auf). Attribute:
  `measured_at`, `avg_7d` (Mittelwert über ein echtes rollierendes
  7-Tage-Fenster), `readings_total`.
- `sensor.…_blood_pressure_history` — Zustand = Gesamtzahl der Messungen;
  Attribut `history_json` = die letzten 30 Messungen als JSON.
- `sensor.…_wellbeing_last_reported` — Zeitstempel der letzten
  Wohlbefinden-Meldung (`device_class: timestamp`).

**Abgeleitete Metriken**

- `sensor.…_blood_pressure_category` — WHO-Kategorie der letzten Messung
  (`optimal`, `normal`, `high_normal`, `grade_1`, `grade_2`, `grade_3`,
  `crisis`; de/en übersetzt). Es zählt die höhere der beiden Achsen (sys/dia);
  die hypertensive Krise greift bei sys > 180 **und** dia > 120. Ohne Messung →
  `unknown`. Attribute: `measured_at`, `systolic`, `diastolic`.
- `sensor.…_drinks_trend` — Prozentänderung der heutigen Menge gegenüber dem
  Tages-Ø der sieben vollständigen Vorwochentage (`%`, `state_class: measurement`;
  das Ø wird immer durch 7 geteilt, buchungsfreie Tage zählen als 0). Ohne
  Vorwochendaten (Ø = 0) → `unknown`. Attribute: `today_ml`, `prev_week_avg_ml`.
- `sensor.…_blood_pressure_trend` — Richtung des Blutdrucks aus zwei
  aneinandergrenzenden 7-Tage-Mitteln (`rising` / `falling` / `stable`, de/en
  übersetzt); „stabil" unter 2 mmHg Delta. Weniger als 3 gültige Messungen
  (sys **und** dia) → `unknown`. Attribute: `sys_delta`, `dia_delta`,
  `sys_avg_recent`, `sys_avg_previous`.
- `sensor.…_goal_streak` — Anzahl Tage in Folge mit erreichtem Tagesziel
  (on-read, dieselbe Tagesgrenze wie „heute"; der laufende Tag zählt nur mit,
  wenn das Ziel bereits erreicht ist). Einheit Tage (`d`). Attribut
  `best_streak` = längste Serie der gesamten Historie.
- `sensor.…_caffeine_today` — **grobe Schätzung** der Koffeinzufuhr des
  laufenden Tages in mg (`state_class: measurement`) anhand einer mg/100-mL-Tabelle
  je Getränketyp (`const.py`); unbekannte Typen und „Eigen" zählen als 0 mg.
  Attribut `caffeine_by_type_mg` = JSON mit mg je koffeinhaltigem Getränketyp.
  Reale Werte schwanken stark — **keine medizinische Aussage**.
- `sensor.…_wellbeing_score` — **numerische Darstellung des Wohlbefindens auf
  der Skala 1 … 10**: 1 = „Sehr schlecht" (schlechtester Wert) … 10 =
  „Ausgezeichnet" (bester Wert). Die Skala ist **reihenfolgetreu aus den zehn
  Wohlbefinden-Zuständen abgeleitet** (Position in der Zustandsliste + 1).
  `state_class: measurement` (→ HA-Statistik/Graph nutzbar), **ohne Einheit
  und ohne `device_class`** (der Score ist dimensionslos). Ohne Meldung ist der
  Zustand `unknown` — **nie 0** (0 wäre der schlechteste Wert und würde den
  Verlauf verfälschen). Attribute: `reported_at` (Zeitpunkt der Meldung) und
  `scale_max` (10). Der Wert ist **rein abgeleitet**.

**Wohlbefinden-Score: die Skala 1 … 10**

| Score | Key | Emoji | Zustand |
|---|---|---|---|
| 1 | `very_bad` | 😭 | Sehr schlecht |
| 2 | `awful` | 😖 | Elend |
| 3 | `bad` | 🙁 | Schlecht |
| 4 | `poor` | 😔 | Mäßig |
| 5 | `okay` | 😐 | Okay |
| 6 | `mixed` | 😕 | Durchwachsen |
| 7 | `good` | 🙂 | Gut |
| 8 | `very_good` | 😊 | Sehr gut |
| 9 | `great` | 😄 | Großartig |
| 10 | `excellent` | 🤩 | Ausgezeichnet |

Die bestehenden Keys (`very_bad`, `bad`, `okay`, `good`, `great`) bleiben
erhalten und liegen auf den ungeraden Stufen 1/3/5/7/9 — alte Messwerte bleiben
lesbar. Score und Attribut `scale_max` stammen aus derselben Quelle und können
deshalb nicht auseinanderlaufen.

> ℹ️ Der Score ist **rein abgeleitet**: Es gibt **keine eigene Datenhaltung**
> (kein eigener Store, keine Migration des Datenbestands). Der Wert wird
> jederzeit on-read aus der letzten Wohlbefinden-Meldung berechnet und ist zu
> 100 % an die Rohdaten gekoppelt — wird die Rohmeldung geändert oder gelöscht,
> ändert sich der Score automatisch mit.

**Eigene Bilder je Wohlbefinden-Stufe (optional)**

In den Integrations-Optionen (Schritt „Wohlbefinden-Bilder") **oder im
Admin-Bereich des Panels** (Einstellungen → Wohlbefinden-Bilder) kann je Key ein
eigenes PNG/JPG/WebP hinterlegt werden. Akzeptiert werden:

- eine Datei unter `/config/www/` als reiner Dateiname (`stufe1.png` → `/local/stufe1.png`),
- ein absoluter Pfad (`/local/wellbeing/stufe1.png`),
- eine HTTP(S)-URL,
- ein Base64-Data-URI für PNG/JPEG/WebP.

Karte und Panel zeigen das Bild automatisch statt des Emojis; ohne Bild bleibt
das Emoji. Ungültige Pfade/Endungen werden serverseitig verworfen.

**Binary-Sensoren**

- `binary_sensor.…_daily_goal_reached` — `on`, sobald das Tagesziel erreicht
  ist (ideal für Benachrichtigungen: „triggern auf on").
- `binary_sensor.…_blood_pressure_warning` — `on`, wenn die letzte Messung
  über den konfigurierbaren Warnschwellen liegt (Defaults 140/90 mmHg,
  änderbar über die Number-Entities `…_systolic_warning_threshold` /
  `…_diastolic_warning_threshold`).
- `binary_sensor.…_<category>_warning` — Laborwert-Warnung je Kategorie
  (`liver`, `kidney`, `electrolytes`, `lipids`, `thyroid`, `blood_count`,
  `inflammation`, `digestion`, `drug_levels`; nicht „Sonstige"), `on`, sobald
  mindestens ein aktiver Marker der Kategorie außerhalb seines
  Referenzbereichs liegt (`device_class: problem`).

**Buttons**

- **Quick-Drinks** — je konfiguriertem Quick-Drink ein Button (Label, mL und
  Icon kommen aus der Integration-Konfiguration; der **Anzeigename** ist
  nutzerdefiniert, die **Entity-ID** dagegen slot-basiert und stabil:
  `button.…_quick_drink_1` … `…_quick_drink_4`).
- `button.…_book_custom_amount` — bucht die unter `number.…_custom_drink_amount`
  eingetragene Menge.
- `button.…_undo_last_drink` — **voidet** die letzte aktive Getränkebuchung
  (Undo). Der Eintrag bleibt im Verlauf erhalten und ist dort wiederherstellbar;
  für Blutdruck und Wohlbefinden stehen Undo/Verlauf im Panel bzw. in der Karte
  bereit.
- `button.…_save_measurement` — übernimmt die drei Number-Eingaben
  (`new_reading_systolic/diastolic/pulse`) als neue Blutdruckmessung, hängt die
  Mess-Notiz (`text.…_measurement_note`) an die Messung und leert die
  Eingabefelder.
- `button.…_report_very_bad` … `report_excellent` — Wohlbefinden-Meldung: setzt
  den Select auf den Status und den Zeitstempel-Sensor (zehn Stufen).

**Select: kontinuierlicher Gesundheitszustand**

- `select.…_wellbeing` — „Wohlbefinden" mit 10 Stufen (Sehr schlecht → Ausgezeichnet).
  Das ist die kontinuierliche Darstellung des Gesundheitszustands: Der
  HA-Verlaufsgraph zeigt ihn als Balken-/Timeline-Darstellung, mushroom
  bietet `custom:mushroom-select-card`. Attribute: `emoji`, `reported_at`,
  `history_json` (letzte 10 Meldungen), `score` und `scale_max` (10).
  Service-Aufrufe nutzen die Roh-Keys
  (`very_bad`, `awful`, `bad`, `poor`, `okay`, `mixed`, `good`, `very_good`,
  `great`, `excellent`) oder `score: 1…10`. Für die direkte Zahleneingabe
  ohne UI gibt es zusätzlich `number.…_wellbeing_input` (1–10).

**Text: Freitext-Buchung**

- `text.…_log_drink_free_text` — Freitexteingabe wie „Kaffee 300ml",
  „0,5 l wasser", „cola", „Ingwertee 400", „350". Der Parser zieht die Menge
  per Regex (ml/mL/l, auch Dezimal mit Komma/Punkt) und ordnet die restlichen
  Wörter über ein Lexikon (Default: wasser/water, kaffee/coffee, tee/tea,
  bier/beer, wein/wine, milch/milk, cola, limo, saft/juice, sekt …) einem
  Getränketyp zu; unbekannte Typen werden wörtlich übernommen. Das Lexikon ist
  über den Options-Dialog vollständig anpassbar (Schritt „Getränke-Lexikon",
  ein Wort/Zeile im Format `wort=Typ,ml`).
  **Gespeichert wird nur das strukturierte Ergebnis** (Zeitstempel, `ml`, Typ,
  Quelle `freetext`) — der Rohtext landet **nicht** in der Historie; er bleibt
  kurzlebig in den Entity-Attributen (`last_input`, `drink_type`,
  `amount_ml`) und wird beim nächsten Setzen überschrieben. Nicht erkennbare
  Eingaben erzeugen einen Entity-Fehler mit Lösungsbeispielen, statt
  stillschweigend etwas zu buchen.

**Text: Mess-Notiz**

- `text.…_measurement_note` — Notiz zur **nächsten** Blutdruckmessung
  (max. 255 Zeichen). Der Wert liegt im bereits persistierten Eingabe-Dict der
  Person und überlebt damit einen Neustart. Beim Speichern gilt die Rangfolge
  **explizit übergebene Notiz > angefangene Notiz dieser Entity**: Service
  `add_blood_pressure` und WS-Kommando `health_o_mat/save_measurement` lösen
  das identisch auf (`resolve_reading_note`), der `save_measurement`-Button
  übergibt die angefangene Notiz explizit. Die Notiz wird an die Messung
  gehängt, das Feld danach geleert.
  Die Notiz erscheint in `sensor.…_blood_pressure_history` (`history_json`) und
  in der Blutdruck-CSV in der Spalte `notiz`. Die Entity existiert nur bei
  aktivem Bereich **Blutdruck**; Wohlbefinden hat bewusst keinen Notiz-Parameter.

**Numbers (Laufzeit-Einstellungen)**

- `number.…_daily_goal` — Tagesziel in mL (sofort wirksam, persistiert via
  Options-Flow).
- `number.…_custom_drink_amount` — Eigenmenge in mL für den
  „Eigenen Betrag buchen"-Button.
- `number.…_systolic_warning_threshold` / `_diastolic_warning_threshold` —
  Warnschwellen für den Blutdruck-Warn-Binary-Sensor.
- `number.…_new_reading_systolic` / `_diastolic` / `_pulse` — Eingabefelder
  für die nächste Blutdruckmessung (mit `save_measurement`-Button übernehmen).
- `number.…_wellbeing_input` — Wohlbefinden als Zahl **1–10** (1 = sehr
  schlecht … 10 = ausgezeichnet). Eine Eingabe meldet denselben Status wie
  Select und Melden-Buttons, sodass Verlauf und `wellbeing_score` konsistent
  bleiben.

Die beiden Mengen-Entities melden die Einheit **mL** — die HA-kanonische
Schreibweise, konsistent zu den Volumen-Sensoren (`device_class: volume`).
Intern bleiben die Datenfeld-Namen unverändert: `daily_goal_ml` (Tagesziel,
persistiert in den Config-Entry-Options) und `custom_amount_ml` (Eigenmenge,
Runtime-Speicher) — das sind Datenfelder, keine Einheiten.

### Migration (Entity-IDs & Konfiguration)

> ### ⚠️ Entity-IDs ab 0.17.0 (bewusst als MINOR veröffentlicht)
>
> Quick-Drink-Buttons und eigene Laborwert-Marker bekommen **neue, sprachunabhängige
> Entity-IDs**. Die Migration läuft beim ersten Start nach dem Update automatisch,
> verlustfrei und ohne Zutun; `unique_id`, Anzeigename, Gerätezuordnung, Messdaten und
> Verlauf bleiben erhalten.
>
> | vorher (Beispiel) | nachher |
> |---|---|
> | `button.…_glas_wasser` | `button.…_quick_drink_1` |
> | `button.…_flasche_wasser` | `button.…_quick_drink_2` |
> | `button.…_tasse_kaffee` | `button.…_quick_drink_3` |
> | `button.…_glas_saft` | `button.…_quick_drink_4` |
> | `sensor.…_vitamin_d` (eigener Marker) | `sensor.…_lab_vitamin_d` |
>
> **Was du anpassen musst:** Automationen, Skripte, Dashboards, Szenen, Helfer und
> Template-Sensoren, die die alten IDs referenzieren — Home Assistant benennt sie **nicht**
> automatisch um. Die Regel ist mechanisch: Quick-Drink-Slot *n* (in der
> Options-Reihenfolge, ab 1) → `…_quick_drink_n`; eigene Laborwert-Marker → `…_lab_<key>`
> (der `key` ist ein ASCII-Slug, z. B. `h_moglobin`).
>
> **Was nicht bricht:** `unique_id`, Anzeigename (`original_name`), Gerätezuordnung und
> Messdaten bleiben unverändert; Verlauf und Langzeitstatistik laufen unter der neuen
> `entity_id` weiter (Home Assistant schreibt die Recorder-Metadaten um, nicht die
> historischen Messwerte). Der Store-Inhalt ist unverändert.
>
> **Bei einer ID-Kollision** (z. B. eine manuell umbenannte Entity belegt die Ziel-ID)
> wird die Person nicht geladen und das Log nennt die Paare (Quelle, `unique_id`, Ziel,
> Grund). Auflösung: kollidierende Entity umbenennen oder entfernen, dann Home Assistant
> **vollständig neu starten** (Reload genügt nicht, der Eintrag gilt als nicht
> wiederherstellbar). Durch die Härtung der Marker-Kategorien können außerdem verwaiste
> Warn-Entities für früher frei wählbare Kategorien übrig bleiben — in der Geräteansicht
> prüfen und löschen (nie die `unique_id` ändern).
>
> Das ist eine **bewusste MINOR-Veröffentlichung** (0.17.0) trotz Bruch — der Grund steht
> in den vollständigen Migrationshinweisen: an erster Stelle in
> [CHANGELOG.md](CHANGELOG.md) und in `docs/RELEASE-NOTES-0.17.0.md`.

- **Update von v0.2.0 oder älter:** betroffene Entities registrieren sich
  beim ersten Start **neu mit englischen IDs**; alte Registry-Einträge
  erscheinen verwaist und können gelöscht werden.
- **Update von v0.3.0 auf einem deutschen HA:** v0.3.0 hatte noch keine
  Englisch-Pinning — dort können Entity-IDs in Deutsch erzeugt worden sein
  (z. B. `…_melden_sehr_schlecht`). Ab v0.4.0 werden neue Registrierungen
  immer englisch benannt. Um bestehende deutsche IDs zu ersetzen: alle
  health-o-mat-Entities der Person im Entity-Registry löschen (Einstellungen
  → Geräte & Dienste → Device → Entitäten löschen) und HA neu starten — die
  Entities kommen mit englischen IDs zurück. Getränke-/Messdaten bleiben
  erhalten (sie hängen am Config-Entry, nicht an der Entity-ID).
- **Update auf v0.5.0 (Quick-Drinks nach Options):** Quick-Drink-Buttons sind
  jetzt über den Options-Dialog der Integration editierbar (vorher fest in der
  Einrichtung verankert). Die Migration läuft beim Start automatisch
  (Config-Entry v1 → v2) — bestehende Buttons und Daten bleiben unverändert.
- **Update auf v0.6.0 (Getränke-Lexikon + Reset-Uhrzeit nach Options):** zwei
  neue Options-Schritte (Getränke-Lexikon, Reset-Uhrzeit im Schritt „Tagesziel
  & mehr"). Keine Breaking Changes, keine Migration nötig — beide Optionen
  haben sinnvolle Defaults (eingebautes Lexikon, Reset-Uhrzeit 0 Uhr) und
  wirken sich erst nach expliziter Änderung im Options-Dialog aus.
- **Optionale Aufbewahrung (Retention):** neue Options-Option „Aufbewahrung"
  (Monate, Default aus = 0). Aktiviert verschiebt ein Startlauf Einträge älter
  als die gewählte Monatszahl in einen Archiv-Store (Store-Schema v3, Migration
  automatisch); Summen und Lebenszähler bleiben unverändert, der CSV-Export
  umfasst weiterhin die volle Historie.
- **Alt-Installationen: Recorder-Statistik-Einheit „ml" → „mL" (automatisch
  behoben):** Ältere Stände der Integration haben die Volumen-Sensoren mit der
  Einheit „ml" gemeldet — die Recorder-Metadaten der betroffenen Statistiken
  tragen deshalb bis heute „ml" (ohne `unit_class`). Die Sensoren melden
  inzwischen die HA-kanonische Einheit „mL", und Home Assistant verweigert
  deshalb die Fortsetzung der Langzeitstatistik komplett:
  *„The unit of … (mL) cannot be converted to the unit of previously compiled
  statistics (ml). Generation of long term statistics will be suppressed"*.
  Der HA-Kern heilt das nicht von allein (er migriert nur bei einer Änderung
  der `entity_id`), deshalb zieht die Integration die Metadaten **selbst beim
  Setup des Config-Entries** nach — betroffen sind je Person nur die beiden
  Volumen-Sensoren `…_drinks_today` und `…_lifetime_total`.
  - **Verlustfrei:** „ml" und „mL" sind dieselbe physikalische Größe — die
    historischen Werte bleiben gültig, es wird nichts gelöscht und nichts
    umgerechnet.
  - **Idempotent:** Ein zweiter Lauf findet die kanonische Einheit vor und tut
    nichts mehr.
  - **Recorder nicht eingerichtet (deaktiviert):** Die Migration wird dann
    übersprungen und beim nächsten Setup (HA-Neustart oder Reload des
    Config-Entries) nachgeholt — ebenfalls idempotent und verlustfrei.
  - **Log:** Die Meldung wird mit Level **INFO** geloggt
    („Recorder-Statistik-Metadaten migriert (ml → mL)"). Home Assistant loggt
    standardmäßig auf `WARNING` — die Zeile erscheint also nur, wenn das
    Log-Level für `custom_components.health_o_mat` auf `info` steht, z. B. per
    `configuration.yaml`:
    ```yaml
    logger:
      logs:
        custom_components.health_o_mat: info
    ```
  - **Bewusst kein Lösch-Service:** Die Integration bietet **keinen** Service
    an, um betroffene Statistiken zu löschen oder aufzuräumen — die
    Metadaten-Migration ist verlustfrei, und Home Assistant bietet
    „Statistiken löschen" bereits in der UI an.
- **Update auf v0.14.0 (Verlauf/Void/Restore, Audit-Log, Backup v2, i18n,
  Erinnerungen, Options-Wizard, Rückdatieren):** Der Store wird beim Start
  automatisch auf **Schema v4** migriert (`id`, `created_at`, `voided_at`/
  `voided_by`/`void_reason`, `audit_log`, `wellbeing_entries`). Bestehende
  Getränke-/Messwerte und die Wohlbefinden-Historie bleiben erhalten; die
  Migration ist idempotent. **Backups** werden als **v2** geschrieben (inkl.
  Retention-Archiv und Zählern); **v1-Backups bleiben lesbar** und werden beim
  Restore migriert. **Löschen ist jetzt Void:** Einträge werden markiert, nicht
  entfernt, und bleiben wiederherstellbar. `remove_last_entry` **voidet**
  (kein Hard-Delete mehr). Der CSV-Export enthält für Getränke und Blutdruck
  standardmäßig nur aktive Einträge (das Lab-CSV enthält zusätzlich voidete
  Zeilen). **Keine Änderung an `unique_id`s, Entity-IDs oder Config-Entry-`data`.**
  Die Recorder-Langzeitstatistik wird bei Korrekturen **nicht rückwirkend**
  angepasst (dokumentierte Grenze); die Integration schreibt bei Änderungen
  keine alten Statistikwerte um.

## Symptome

Symptome werden als **Punkt-Ereignisse** erfasst: Zeitpunkt, Intensität **0–10**
und optional eine Notiz. Keine Start/Ende-Schätzung, keine Lücken.

### Gesamtleiste

| Kennzahl | Bedeutung |
|---|---|
| **Belastung heute** | Summe der Intensitäten im laufenden Tracking-Tag (respektiert `daily_reset_hour`) |
| **Episoden** | Einträge mit Intensität > 0 — ein „beendet"-Eintrag zählt nicht |
| **7-Tage-Trend** | Ø-Belastung der letzten 7 Tage gegen die 7 davor; ohne mindestens drei belastete Vergleichstage `unknown` |
| **Aktive Symptome** | je Symptom der letzte Eintrag, sofern aktiv |
| **Häufigkeit** | Episoden und betroffene Kalendertage je Symptom (30 Tage) |

„Belastungspunkte" sind eine Summe von Intensitäten — **kein medizinischer
Score**. Vergleiche sind nur innerhalb derselben Person sinnvoll.

### Ein Symptom beenden — beides zugleich

| Fall | Wirkung |
|---|---|
| Eintrag mit Intensität > 0 | Symptom ist ab `ts` aktiv |
| Eintrag mit Intensität **0** | beendet **sofort** (explizit) |
| kein neuer Eintrag für `symptom_active_hours` | gilt **automatisch** als beendet |

Das automatische Auslaufen ist eine **reine Leseregel**: es wird nichts in den
Store geschrieben, die Historie bleibt unverändert, und die UI zeigt „aktiv bis
…". Das Fenster ist pro Person einstellbar (Default **12 h**, Bereich **1–72 h**)
— in der Admin-Maske oder im Options-Flow, ohne Reload.

### Erfassung

- **Panel-Tab „Symptome"** — Picker, Intensität, Notiz, rückdatierbarer Zeitpunkt.
- **Karte** — `show_symptoms` (Gesamtleiste) und `show_symptom_input`
  (Schnell-Eingabe), beide Default `true`; `symptoms: [headache, nausea]`
  begrenzt den Katalog.
- **Service** `health_o_mat.add_symptom` (`person`, `symptom`, `intensity`,
  `note`, `ts`) und `health_o_mat.remove_last_symptom`.
- **Freitext** — `"Kopfschmerzen 7"`, `"Übelkeit 4 nach dem Essen"`,
  `"Schwindel"` (Default 5), `"kopfschmerz 0"` (beendet).
- **Entities** — Select, Number, zwei Buttons und ein Textfeld (siehe Tabelle
  oben).

### Katalog und eigene Symptome

Der Katalog enthält 16 Symptome (Kopfschmerz, Übelkeit, Schwindel, Erschöpfung,
Schmerz, Krämpfe, Herzstolpern, Atemnot, Fieber, Halsschmerzen, Husten,
Hautausschlag, Juckreiz, Schlafstörung, Unruhe, Stimmungstief). Eigene Symptome
lassen sich pro Person anlegen; sie bekommen stabile Slugs mit
Kollisions-Suffix (`_2`, `_3`) und können einen Katalog-Key nie überschreiben.
Eigene Symptom-Namen sind Nutzertext und werden nicht übersetzt.

### Korrelation mit anderen Themen

Die Aggregate sind `measurement`-Sensoren und laufen damit in die
**HA-Langzeitstatistik**:

| Frage | Vergleich |
|---|---|
| Trinken ↔ Symptome | `sensor.…_drinks_today` vs. `sensor.…_symptoms_today_load` |
| Koffein ↔ Symptome | `sensor.…_caffeine_today` vs. `sensor.…_symptoms_today_load` |
| Blutdruck ↔ Symptome | `sensor.…_blood_pressure_systolic` vs. `sensor.…_symptoms_active` |
| Wohlbefinden ↔ Symptome | `sensor.…_wellbeing_score` vs. `sensor.…_symptoms_today_load` |

Ein fertiges Beispiel liegt unter `examples/dashboard-symptoms.yaml`
(`history-graph` für Tagesvergleiche, `statistics-graph` für Wochenmittel).
Für Excel/R/pandas exportiert `export_csv` das Dataset `symptoms`.
Aussagekräftig sind Korrelationen erst über mehrere Wochen — ein einzelner Tag
ist Rauschen.

> ⚠️ **Keine medizinische Beratung.** Symptome werden gezählt und gewichtet,
> nicht interpretiert. Der Hinweis steht im Symptom-Tab und lässt sich in der
> Admin-Maske abschalten.

## Laborwerte (Blutwerte)

Die vierte Datendomäne neben Trinken, Blutdruck und Wohlbefinden: **Laborwerte**
aus Blut- und Urinbefunden — strukturiert, mit Referenzbereichen und ohne
manuelle Entity-Pflege. Der Katalog umfasst **41 Marker in 10 Kategorien**:

| Kategorie | Marker (Auswahl) |
|---|---|
| Leber | ALT (GPT), AST (GOT), GGT, Bilirubin gesamt, Gesamteiweiß, Albumin, Alkalische Phosphatase (AP) |
| Niere | Kreatinin, eGFR, Harnstoff, Protein/Kreatinin-Quotient (Urin), Harnsäure |
| Elektrolyte | Natrium, Kalium, Calcium gesamt, Magnesium, Chlorid, Phosphat |
| Lipide | Gesamtcholesterin, LDL, HDL, Triglyceride |
| Schilddrüse | TSH, fT4, fT3 |
| Blutbild | Hämoglobin, Leukozyten, Thrombozyten, MCH, Erythrozyten, Hämatokrit, MCHC, MCV |
| Entzündung/Immunsystem | CRP, BSG |
| Verdauung | Lipase, Amylase |
| Medikamentenspiegel | Tacrolimus, Ciclosporin, Everolimus (jeweils Talspiegel; Ciclosporin/Everolimus ohne feste Referenz) |
| Stoffwechsel | HbA1c (mmol/mol) |

Zusätzlich gibt es die Kategorie **„Sonstige"** für **eigene Marker**. Die legt
man pro Person im **Admin-Bereich des Panels** an (Name, Einheit, Kategorie,
Referenzbereich, optional mehrere alternative Einheiten mit Umrechnungsfaktor);
dort lassen sich auch die Referenzbereiche der Katalog-Marker überschreiben und
einzelne Kategorien ausblenden.

Werte werden intern in der **kanonischen Einheit** des Markers gespeichert.
Wird ein Wert in einer bekannten Alternativ-Einheit erfasst, rechnet die
Integration um (z. B. `mg/dL` → `µmol/L`); der eingegebene Wert bleibt als
`reported_value`/`reported_unit` nachvollziehbar. Bei Markern, bei denen eine
fehlende Einheit eine falsche Gesundheitszahl ergäbe (z. B.
Protein/Kreatinin-Quotient: `g/g` vs. `mg/g`, Hämatokrit `%` vs. `L/L`, HbA1c
`%` vs. `mmol/mol`), ist `unit` **Pflicht** — der Service meldet sonst
`unit_required`. Die Schreibweise wird tolerant verglichen (`umol/L` ≡ `µmol/L`
≡ `μmol/L`, `10¹²/L` ≡ `10^12/L`, `Prozent` ≡ `%`); `U/l` bleibt dabei die
Enzym-Einheit und wird nie zu `µ/l`. Für HbA1c ist `%` (DCCT) nicht linear
umrechenbar und wird als `unsupported_unit` abgelehnt. Ein optionales `report_ref` (Link oder externe ID des
Laborberichts, **max. 500 Zeichen**) verweist auf den Befund — die Integration
ruft die Referenz **nie selbst auf**.

> ⚠️ Die Integration klassifiziert nicht medizinisch und diagnostiziert nicht —
> Referenzbereiche sind typische Erwachsenen-Richtwerte, keine klinische Norm.
> Bitte individuell in den Settings anpassen.

### Anzeige-Einheiten (Werkseinstellung + pro Person)

Laborwerte werden **kanonisch gespeichert**, aber in einer **wählbaren
Anzeige-Einheit** dargestellt. Für typische Alltagseinheiten gilt eine
Werkseinstellung; pro Person lässt sie sich je Marker übersteuern — im
**Admin-Bereich des Panels** in der Spalte **„Anzeige"** (Katalog-Marker) bzw.
in der Liste der eigenen Marker. Die Option **„Standard (…)"** setzt die
Werkseinstellung zurück; ein leerer Wert bedeutet ebenfalls „Werkseinstellung".

| Marker | Kanonisch | Anzeige (Werkseinstellung) |
|---|---|---|
| Bilirubin gesamt, Kreatinin | µmol/L | **mg/dL** |
| Gesamtcholesterin, LDL, HDL | mmol/L | **mg/dL** |
| Triglyceride | mmol/L | **mg/dL** |
| fT4 | pmol/L | **ng/dL** |
| fT3 | pmol/L | **pg/mL** |
| Hämoglobin, Albumin | g/L | **g/dL** |
| Hämatokrit | L/L | **%** |
| Harnstoff | mmol/L | **mmol/L** (kanonisch) |

Alle übrigen Marker — auch eigene Marker ohne alternative Einheit — werden in
ihrer kanonischen Einheit angezeigt. Die Overrides liegen pro Person in den
Options (`lab_default_units`).

- **Eingabe = Anzeige:** Das Einheiten-Feld der Erfassung (Einzelwert und
  Berichtszeile) ist ein **Dropdown**, vorausgewählt mit der Anzeige-Einheit des
  Markers. Der Wert wird in genau dieser Einheit eingegeben und **immer mit
  Einheit** an den Server gesendet; die Integration rechnet wie bisher in die
  kanonische Einheit um. Die Services bleiben unverändert: ohne `unit` gilt
  weiterhin die kanonische Einheit.
- **„Andere …":** Für Einheiten außerhalb der Liste gibt es den Freitext-Zweig.
  Ein **leeres** Freitextfeld blockiert das Speichern mit „Einheit erforderlich"
  — es wird nie eine einheitenlose Zahl gesendet.
- **Eigene Marker:** Im Admin-Formular lassen sich **mehrere** alternative
  Einheiten mit je einem Umrechnungsfaktor hinterlegen (bis zu 4 Zeilen,
  „Weitere Einheit hinzufügen"). Gespeichert wird die Map `alt_units`; die alte
  Einzelform `alt_unit` bleibt lesbar.
- **Nur Anzeige:** Sensor-Zustand und `native_unit_of_measurement`, Store, CSV
  und alle `unique_id`s bleiben **kanonisch und unverändert**. Umrechnung und
  Rundung finden ausschließlich in der Oberfläche statt — keine
  Statistik-Migration.
- **Restore (v1):** Das Backup enthält `lab_default_units`, der Restore spielt
  die Anzeige-Einheiten aber **nicht** zurück — nach einem Restore gilt weiterhin
  die lokale Einstellung bzw. die Werkseinstellung.

### Laborwert-Entities

- **Ein Sensor je Katalog- und Custom-Marker** — Entity-ID-Suffix aus dem
  englischen Markernamen (Katalog), z. B.
  `sensor.…_creatinine` oder `sensor.…_crp`; eigene Marker registrieren
  sprachunabhängig als `sensor.…_lab_<key>` (z. B.
  `sensor.…_lab_vitamin_d`), mit
  `state_class: measurement`; Zustand = zeitlich neuester aktiver Wert in der
  kanonischen Einheit. Attribute: `ts`, `category`, `ref_min`, `ref_max`, `in_range`.
  Gelöschte (voided) Werte erscheinen nicht als Zustand; der stabile
  `unique_id`-Suffix lautet `lab_<marker>`.
  Entfernt oder umbenannt man einen **Custom-Marker**, bleibt dessen
  Entity-Registry-Eintrag bestehen und wird als `unavailable` angezeigt — Home
  Assistant löscht Entities nicht automatisch; der Eintrag muss bei Bedarf
  manuell in der Entity-Registry entfernt werden.
- **Ein Warn-Binary je Kategorie** — `binary_sensor.…_<category>_warning`
  (z. B. `…_liver_warning`, `…_kidney_warning`; ohne „Sonstige"),
  `device_class: problem`: `on`, sobald mindestens ein aktiver Marker der
  Kategorie außerhalb seines Referenzbereichs liegt.

### Services: Laborwerte erfassen und korrigieren

```yaml
action: health_o_mat.add_lab_value
data:
  person: "Caro"            # optional — ohne Angabe die einzige konfigurierte Person
  marker: "alt"             # Katalog-Key oder eigener Marker-Key
  value: 32.0
  unit: "U/L"               # optional — Default ist die kanonische Einheit
  ts: "2026-10-31T08:00:00" # optional — leer = jetzt
  report_ref: "https://example.com/laborbericht/123"  # optional, max. 500 Zeichen
```

- `marker` akzeptiert deutsche Laborsynonyme (`gpt` → `alt`, `got` → `ast`,
  `gamma_gt` → `ggt`). Unbekannte Marker werden mit
  `ServiceValidationError` abgelehnt und **nie** automatisch als Custom-Marker
  angelegt.
- `ts` folgt derselben Regel wie die übrigen Schreib-Services (ISO 8601, leer =
  jetzt, höchstens 5 Minuten in der Zukunft).

Einen **ganzen Laborbericht** erfasst `add_lab_report` in einem Vorgang —
gemeinsamer Zeitpunkt, gemeinsame Berichts-Referenz, **alles-oder-nichts**:

```yaml
action: health_o_mat.add_lab_report
data:
  person: "Caro"                                   # optional — einzige Person, wenn leer
  ts: "2026-11-01T09:15:00+01:00"                  # ein Zeitpunkt für den ganzen Bericht
  report_ref: "https://example.com/laborbericht/123"
  values:
    - {marker: alt, value: 32, unit: U/L}
    - {marker: creatinine, value: 1.1, unit: mg/dL}
    - {marker: crp, value: 4.8, unit: mg/L}
    - {marker: tsh, value: 1.9}                    # ohne unit = kanonische Einheit
```

- `add_lab_report` erfasst **einen Bericht als einen Vorgang**: ein Zeitpunkt, eine
  Berichts-Referenz, **alles-oder-nichts** (eine ungültige Zeile lehnt den gesamten
  Bericht ab), genau ein Store-Write und **ein** Audit-Eintrag (`lab_values_added`).
- Leere Zeilen werden ignoriert; höchstens **200** befüllte Zeilen pro Aufruf (der Dialog
  hat einen UI-Soft-Cap von **60**); derselbe Marker darf im selben Bericht nur einmal
  vorkommen (Alias-Kollision zählt: `gpt` + `alt` → `duplicate_marker`).
- Fehler nennen Code **und** Originalzeile, z. B.
  `Zeile 3 (kreatinin): unknown_marker` (Leerzeilen zählen mit). Die WS-Antwort liefert
  dasselbe strukturiert als `{"ok": false, "error": {code, params, message}}`.
- Der Aufruf ist **nicht** idempotent: zweimal gesendet = zweimal gespeichert. Vor einem
  Retry `panel_data.labs.last_report` prüfen; einen versehentlich doppelten Bericht
  entfernt `remove_lab_report` in einem Schritt.

```yaml
action: health_o_mat.remove_last_lab_value
data:
  person: "Caro"   # optional — ohne Angabe die einzige konfigurierte Person
  marker: "alt"    # entfernt den zeitlich neuesten aktiven Wert dieses Markers
```

`remove_last_lab_value` **voidet** den **zeitlich neuesten** aktiven Wert des
Markers (kein Hard-Delete) — also den Eintrag mit dem größten `ts`, **nicht
zwingend den zuletzt eingegebenen**. Das ist der bewusste Unterschied zu einem
Eingabe-Undo: nachgetragene alte Befunde (rückdatierter `ts`) verändern den
aktuellen Wert nicht und werden von diesem Service deshalb auch nicht
entfernt. Der voidete Eintrag bleibt im Verlauf erhalten und ist über
`restore_entry` wiederherstellbar.

```yaml
action: health_o_mat.remove_lab_report
data:
  person: "Caro"                                   # optional
  ts: "2026-11-01T09:15:00+01:00"                  # Pflicht — z. B. aus last_report.ts
  report_ref: "https://example.com/laborbericht/123"   # optional: nur dieser Bericht
```

- Verwirft **alle aktiven** Werte dieses Zeitpunkts (mit `report_ref`: nur Einträge mit
  exakt diesem Tag). Ohne Treffer: `no_active_report`; ungültiges `ts`: `invalid_ts`.
- Das Verwerfen **voidet** (kein Hard-Delete) mit `void_reason = "report_discarded"`;
  einzeln wiederherstellbar über `restore_entry` (`kind: lab_values`). Die UI bietet
  „Diesen Bericht verwerfen" mit Sicherheitsabfrage, sichtbar nur bei aktivem
  `labs.last_report`.

### Laborwerte-Karte (Custom Card)

Die Integration liefert eine eigene Lovelace-Karte mit:

- Kategorie-Reiter mit allen sichtbaren Kategorien,
- je Marker Wert + Einheit, **In-Range-Badge**, optional eine Sparkline (Trend)
  und der Zeitpunkt der letzten Erfassung,
- Bericht-Link aus `report_ref`,
- ein Eingabeformular (Marker, Wert, Einheit, Zeitpunkt, Bericht-Link/ID) —
  zusätzlich ein **Mehrzeilen-Dialog** für einen ganzen Laborbericht mit
  Hybrid-Füllung („Alle sichtbaren Marker anlegen", „Zuletzt verwendete Marker
  anlegen"), Einheiten-Dropdown je Zeile (vorausgewählt mit der Anzeige-Einheit;
  kanonisch + Alt-Einheiten + Freitext)
  und „Diesen Bericht verwerfen" (Sicherheitsabfrage) für den zuletzt
  erfassten Bericht,
- einen Medizin-Hinweis, der der Karten-/HA-Sprache folgt
  (`ui_card_lab_disclaimer`).

```yaml
type: custom:health-o-mat-labs-card
entry_id: <config-entry-id>   # optional — ohne Angabe erscheint eine Personenauswahl
```

Die Karte wird beim Setup automatisch als Lovelace-Ressource registriert
(idempotent) — kein manuelles Hinzufügen nötig. Alle Schlüssel sind optional:
`person_mode` (`fixed` | `selector`), `person_filter`, `default_person`,
`show_categories` (Auswahl/Reihenfolge der Kategorien), `show_trend`,
`allow_manual_entry` und `show_disclaimer`; ohne Angabe sind Trend, Eingabe und
Disclaimer aktiv. Die Karte ist unabhängig vom Panel; das Panel zeigt die
Laborwerte als vierten Tab (mit Kategorie-Wischgeste).

Ein vollständiges Beispiel-Dashboard mit beiden Ansichten liegt unter
[`examples/dashboard-labs-card.yaml`](examples/dashboard-labs-card.yaml).

### Migration & Export

- **Store-Schema v4 → v5:** Beim Update ergänzt die Migration je Person die
  Liste `lab_readings` — automatisch und idempotent, bestehende Daten bleiben
  unverändert. Ein manueller Schritt ist nicht nötig.
- **Backup v3** enthält Laborwerte und die Labor-Optionen (eigene Marker,
  Referenz-Overrides, ausgeblendete Kategorien, `lab_default_units`,
  `lab_retention_months`, `lab_hide_panel_disclaimer`); ältere Backups bleiben
  lesbar.
- **CSV-Export/-Import:** Datensatz `lab_values` (Datei
  `health_o_mat_labvalues_<Person>_<YYYYMMDD-HHMM>.csv`). `all` schließt
  Laborwerte mit ein. Das Lab-CSV enthält **auch voidete Zeilen** inkl.
  `voided_at`/`void_reason`; `drinks.csv` und die Blutdruck-CSV bleiben
  „nur aktive". Beim Re-Import werden voidete Zeilen **übersprungen** und als
  `skipped` gezählt (keine Wiederbelebung, unabhängig vom Bestand) — erkannt
  header-basiert an der Spalte `voided_at`; Altdateien ohne die Spalten
  importieren unverändert nach der Positions-Konvention.
- **Aufbewahrung (Retention):** Laborwerte haben eine **eigene** Option
  `lab_retention_months` (0 = aus, 0…120), unabhängig von der Getränke-/BD-Retention.
  Bei `> 0` werden beim Setup und nach einer Options-Änderung Laborwerte älter als
  N Monate **voidet** (`void_reason = "retention"`, ein Audit `lab_values_retention`) —
  **kein Archiv**,
  keine Listenkürzung, über `restore_entry` rückholbar. Die Einstellung
  „Aufbewahrung" für Getränke und Blutdruckmessungen bleibt davon unberührt.
- **Restore:** Ein unbekannter Marker wird mit einer Warnung **übersprungen**
  (der betroffene Record zählt als Fehler, der Restore läuft weiter — kein
  Abbruch des gesamten Vorgangs). Definieren mehrere Quellen denselben
  Custom-Marker-Key unterschiedlich (z. B. abweichende `unit`/`alt_units`), gilt
  **first-wins**: die erste Definition gewinnt, spätere werden ignoriert.
- **Anzeige-Einheiten beim Restore:** `lab_default_units` wird im Backup
  mitgeführt, in v1 aber **nicht** angewendet (wie `lab_ref_overrides` und
  `lab_hidden_categories`) — die lokale Personen-Einstellung bleibt bestehen.

## Services

Alle Schreib-Services (`add_drink`, `add_blood_pressure`, `set_wellbeing`,
`add_lab_value`) akzeptieren ein optionales **`ts`** (ISO 8601, z. B.
`2026-10-24T18:30` oder mit Offset). Leer = jetzt. Werte höchstens 5 Minuten in
der Zukunft und nicht vor 1900 werden akzeptiert; naive Zeitstempel gelten als
lokale Zeit. Ohne `person` wird die einzige konfigurierte Person verwendet.

```yaml
action: health_o_mat.add_drink
data:
  person: "Caro"
  amount_ml: 250
  drink_type: "Kaffee"
  ts: "2026-10-24T18:30:00+02:00"   # optional; leer = jetzt

action: health_o_mat.add_blood_pressure
data:
  person: "Caro"
  systolic: 124
  diastolic: 82
  pulse: 64
  ts: "2026-10-24T08:15:00"          # optional

action: health_o_mat.set_wellbeing
data:
  person: "Caro"
  status: "good"   # very_bad | awful | bad | poor | okay | mixed | good | very_good | great | excellent
  # ODER: score: 7  (1–10)
  # optional: ts

# Undo: voidet die letzte aktive Buchung (kein Hard-Delete)
action: health_o_mat.remove_last_entry
data:
  person: "Caro"
  kind: "drinks"   # drinks (Default) | blood_pressure | wellbeing

# Einzelnen Eintrag voiden/wiederherstellen (ID aus dem Verlauf)
action: health_o_mat.void_entry
data: { person: "Caro", kind: "drinks", id: "3f2b8c1e-0a4d-4f5e-9a76-1b2c3d4e5f60" }

action: health_o_mat.restore_entry
data: { person: "Caro", kind: "drinks", id: "3f2b8c1e-0a4d-4f5e-9a76-1b2c3d4e5f60" }

# nur Admin
action: health_o_mat.export_csv
data: { person: "Caro", dataset: "all" }   # drinks | blood_pressure | lab_values | all

action: health_o_mat.import_csv
data: { person: "Caro", filename: "health_o_mat_drinks_Caro_20261014-1200.csv" }
# optional: dataset: drinks | blood_pressure | lab_values | all (default: all = auto-detect)

action: health_o_mat.backup

# Backup kontrolliert zurückspielen (Admin-only; vorher Dry-Run)
action: health_o_mat.restore_backup
data:
  filename: "health_o_mat_backup_20261024-120000.json"
  mode: "merge"        # merge (Default) | replace
  dry_run: true

action: health_o_mat.weekly_report
data: { person: "Caro" }   # leer = jede Person erhält einen Bericht
```

`remove_last_entry` behält seinen Namen als **Kompatibilitäts-Alias**, hat aber
**Void-Semantik**: Der Eintrag wird markiert und bleibt im Verlauf
wiederherstellbar. `void_entry`/`restore_entry` benötigen `kind` und die `id`
aus dem Panel-Verlauf (WS `health_o_mat/list_history`). `set_wellbeing` ist im
Abschnitt [Wohlbefinden melden (Service)](#wohlbefinden-melden-service)
ausführlich beschrieben — Karten-Buttons und Service nutzen denselben
Store-/Refresh-Pfad wie das Panel. Die Laborwert-Services `add_lab_value` und
`remove_last_lab_value` sind im Abschnitt
[Laborwerte](#laborwerte-blutwerte) beschrieben.

### Fehler & Meldungen (de/en)

Fehlermeldungen sind **lokalisiert und maschinenlesbar**: Fachliche Service- und
WebSocket-Fehler liefern einen stabilen, sprachunabhängigen **Code** (z. B.
`amount_out_of_range`) plus strukturierte Parameter (`min`, `max`, `marker`, …).
Home Assistant erhält den übersetzten Text in der Systemsprache (de/en) aus dem
`exceptions`-Katalog der Integration; die mitgelieferten Karten und das Panel
zeigen ihn über `translation_key` an. Der sprachneutrale `message`-Text bleibt
nur als **Fallback** erhalten (z. B. in Logs).

**Für Automatisierungen und eigene Clients:** auf den **Code** reagieren
(`translation_key` im Fehlerobjekt bzw. `code` im Labor-Batch), **nicht** auf den
`message`-Text — der wechselt mit der Systemsprache. Der vollständige Vertrag
steht in
[`docs/SERVICE-RESPONSES.md`](docs/SERVICE-RESPONSES.md#fehler-req-hom-127).

## Import & Backup

### CSV-Import

Importiert eine zuvor exportierte CSV (oder eine Datei im gleichen Format) in
die Historie einer Person — **nur für Administratoren** (Service **und**
WebSocket-Kommando):

1. Datei nach `/config/health_o_mat_import/` kopieren (Ordner bei Bedarf
   anlegen) — oder direkt eine Datei aus dem privaten Export-Ordner
   `/config/health_o_mat_export/` verwenden (kein Umkopieren nötig).
2. Service aufrufen:

```yaml
action: health_o_mat.import_csv
data: { person: "Caro", filename: "health_o_mat_drinks_Caro_20261014-1200.csv" }
```

**Format (bewusst streng):** ausschließlich Semikolon (`;`) als Trennzeichen
und UTF-8 (mit oder ohne BOM). Es gibt **keine** automatische Erkennung: eine
Komma-getrennte Datei wird als ungültig (`rejected`) gemeldet und eine
`cp1252`-Datei mit einer klaren Meldung abgelehnt — nichts wird still
uminterpretiert. `#`-Kommentarzeilen und eine fehlende/abweichende Kopfzeile
werden weiterhin toleriert.

Bestehende Einträge werden als Duplikate erkannt und übersprungen (Getränke über
Zeitstempel + Menge, Blutdruck über Zeitstempel + systolisch + diastolisch,
**Laborwerte über Zeitstempel + Marker** — ein abweichender Wert zum selben
Zeitpunkt/Marker ist ein Duplikat und überschreibt den Befund nicht). Unlesbare
Zeilen werden abgelehnt. Ein Laborbericht wird atomar geschrieben (nie halb)
und ein Labor-Dataset in genau einem Speichervorgang; ein zweiter Import
derselben Datei ergänzt nur fehlende Zeilen.

#### CSV-Upload über die WebSocket-API

Das Kommando `health_o_mat/import_csv` (Admin-only) importiert wahlweise eine
Datei (`filename`, Whitelist: Import- oder Export-Ordner) **oder** einen
direkt übermittelten Text (`content`, UTF-8, max. 2 MiB, wird nie auf die Platte
geschrieben) — genau eine der beiden Quellen. Der Inhalt wird vor dem Parsen auf
die Größe geprüft; zu große Uploads werden mit `content_too_large` abgelehnt,
nicht abgeschnitten. Die Antwort entspricht dem Service-Response
`{imported, skipped, rejected, errors}` (`errors` ist auf 20 Texte gedeckelt,
die Zähler bleiben maßgeblich). Fehlertexte nennen nur Zeilennummer und Grund
(`Zeile 2: ungültiger Laborwert`) — keine Zellinhalte, keine Messwerte.

### Service-Antworten (optional)

`export_csv`, `import_csv`, `backup`, `restore_backup` und `weekly_report`
registrieren `SupportsResponse.OPTIONAL`: Aufrufe **ohne** `return_response`
(Automationen, Skripte) verhalten sich unverändert; mit
`return_response: true` liefern sie einen flachen, snake_case-Antwortkontrakt
(Details: [`docs/SERVICE-RESPONSES.md`](docs/SERVICE-RESPONSES.md)). Antworten
enthalten nur Zähler und Dateinamen, nie Messwerte.

### Backup (JSON-Voll-Export)

```yaml
action: health_o_mat.backup
```

Schreibt ein versioniertes JSON-Backup **aller Personen und Datensätze** (alle
Zeiträume) nach `/config/health_o_mat_export/` mit Zeitstempel-Dateinamen
(`health_o_mat_backup_<YYYYMMDD-HHMMSS>.json`). **Format v3** enthält zusätzlich
das **Retention-Archiv**, die Schema-Stufe, Personen-Namen, Zähler
(gesamt/aktiv/gelöscht) sowie **Laborwerte und Labor-Optionen** (eigene Marker,
Referenz-Overrides, ausgeblendete Kategorien). **v1- und v2-Backups bleiben
lesbar** und werden beim Restore migriert; neuere/unbekannte Versionen werden
mit klarer Meldung abgelehnt.
Der Service ist **nur für HA-Administratoren** verfügbar.

### Restore (Backup zurückspielen)

Der Restore ist **verfügbar** und bewusst kontrolliert:

1. Backup-Datei nach `/config/health_o_mat_import/` kopieren oder eine
   bereits geschriebene Backup-/Pre-Restore-Datei aus
   `/config/health_o_mat_export/` verwenden (kein Browser-Upload).
2. **Dry-Run** ausführen — er plant nur und schreibt nichts (auch für Replace
   ohne Bestätigung).
3. Bei Bedarf **Merge** (Default) oder **Replace** wählen und anwenden.

```yaml
# 1) Probelauf: zeigt added/updated/skipped/conflicts/errors/persons
action: health_o_mat.restore_backup
data:
  filename: "health_o_mat_backup_20261024-120000.json"
  mode: "merge"
  dry_run: true

# 2) Merge: ergänzt Einträge, Duplikate werden übersprungen
action: health_o_mat.restore_backup
data:
  filename: "health_o_mat_backup_20261024-120000.json"
  mode: "merge"

# 3) Replace: leert zuerst den gewählten Scope — Bestätigung "REPLACE" Pflicht
action: health_o_mat.restore_backup
data:
  filename: "health_o_mat_backup_20261024-120000.json"
  mode: "replace"
  confirm: "REPLACE"
```

- **Teil-Restore:** `persons` (Quell-Slug, Quell-Entry-ID oder Ziel-Entry-ID),
  `datasets` (`drinks` / `blood_pressure` / `wellbeing` / `lab_values`),
  `from`/`to` (ISO, inklusiv auf `ts`; naive Werte gelten als lokale
  HA-Zeitzone).
- **Mehrere Quellen → ein Ziel:** `person_map` darf mehrere Backup-Personen
  auf denselben Ziel-Entry abbilden. Replace sammelt dann alle Quell-Records,
  dedupliziert sie und leert den Ziel-Scope genau einmal (kein Datenverlust).
- **Personen-Mapping:** `person_map: {<Quelle>: <Ziel-Entry-ID>}`. Unbekannte
  Personen werden **nie automatisch angelegt** — ohne eindeutige Zuordnung
  bricht der Restore mit einer Meldung ab.
- **Sicherheitsbackup:** Vor jedem echten Restore entsteht automatisch ein
  Pre-Restore-Backup im Export-Ordner. Der Restore ist atomar (ein Save,
  In-Memory-Rollback bei Fehler).
- **Admin-only:** Service und WebSocket-Kommando sind serverseitig auf
  HA-Administratoren beschränkt; das Panel bietet eine Admin-Restore-Karte mit
  Dateiauswahl, Modus, Filtern, Dry-Run und Bestätigung.
- **Audit:** Importierte Audit-Historie wird standardmäßig **nicht** übernommen;
  stattdessen werden neue `restore_backup`-Ereignisse geschrieben
  (`restore_audit: true` nur für Experten).

### Dateien & Datenschutz

Beide Richtungen nutzen ausschließlich private Verzeichnisse:

- `/config/health_o_mat_import/` — Import-/Restore-Quelle
- `/config/health_o_mat_export/` — CSV-Exporte, JSON-Backups und
  Pre-Restore-Sicherheitsbackups

Dateien werden **nie** nach `/config/www/` geschrieben (dort wären sie über den
HA-Webserver öffentlich erreichbar). Diese Ordner aus jedem öffentlichen Share
heraushalten.

## Löschen, Audit & Datenschutz

**Bewusst kein Hard-Delete in der UI.** Löschen bedeutet immer **Void**: Der
Eintrag wird mit `voided_at`/`voided_by`/`void_reason` markiert, zählt nicht
mehr in Auswertungen (heute/gestern, Trends, Streak, BD-Ø, Koffein, Lifetime,
Sensoren, CSV) und bleibt über **Restore** wiederherstellbar. Auch
`remove_last_entry` voidet nur.

- **Audit-Log:** Add, Void, Restore, Import und Restore-Backup erzeugen ein
  append-only-Ereignis mit Zeit, Aktion, Ziel und Actor
  (HA-User-ID, bei Automationen leer). Es enthält **keine vollen
  Gesundheitswerte**, nur Metadaten. Default-Cap: **1000 Ereignisse pro Person**;
  im Panel-Admin ist `0` = **unbegrenzt** (bzw. ein positiver Wert) einstellbar.
  Beim Kappen bleibt ein `audit_pruned`-Summary-Ereignis nachvollziehbar.
- **Vollständige Entfernung:** Nur **manuell außerhalb der UI** über die
  Store-Datei bzw. die Integration (z. B. Entry löschen und Store-Datei
  entfernen). Das Panel bietet dafür keinen Knopf.
- **DSGVO-Hinweis/Restrisiko:** Void/Restore + Audit-Log sind die bewusste
  Datenschutz-Abwägung. Gelöschte (voided) Einträge wachsen ohne Hard-Delete und
  bleiben im Backup erhalten; die vollständige Datenentfernung ist ein
  dokumentierter manueller Vorgang. Vor einer öffentlichen 1.0 wird das erneut
  bewertet.
- **Recorder:** Die HA-Langzeitstatistik wird bei Korrekturen **nicht
  rückwirkend** angepasst — sie bleibt eine dokumentierte Grenze. Der CSV-Export
  enthält für Getränke und Blutdruck standardmäßig nur aktive Einträge; das
  Lab-CSV enthält voidete Zeilen inkl. `voided_at`/`void_reason`. Das Backup
  enthält Audit- und voided-Einträge.

## Dashboard-Beispiele

- [`examples/dashboard.yaml`](examples/dashboard.yaml) — **nur Standard-Karten**
  von Home Assistant (drei Ansichten für Trinken, Blutdruck und Wohlbefinden);
  Laborwerte zeigt die separate Laborwerte-Karte bzw. der Laborwerte-Tab im Panel
- [`examples/dashboard-mini.yaml`](examples/dashboard-mini.yaml) — Kompaktblock
  (Standard-Karten) zum Einbauen in ein bestehendes Dashboard
- [`examples/dashboard-mushroom.yaml`](examples/dashboard-mushroom.yaml) —
  **Mushroom-Variante** (benötigt HACS-Plugin [Mushroom](https://github.com/piitaya/lovelace-mushroom))
- [`examples/dashboard-card.yaml`](examples/dashboard-card.yaml) — zeigt die
  **mitgelieferte Karte** (`custom:health-o-mat-card`) in drei Konfigurationen
  (kompakt, nur Anzeige, mit Eingaben); nutzt die Karten-Konfiguration aus dem
  Abschnitt [Mitgelieferte Karte](#mitgelieferte-karte-custom-card)
- [`examples/dashboard-labs-card.yaml`](examples/dashboard-labs-card.yaml) — zeigt die
  **Laborwerte-Karte** (`custom:health-o-mat-labs-card`) in zwei Ansichten (alle Defaults,
  reine Anzeige mit Personen-Dropdown); Personenfilter anpassen oder entfernen — ohne
  Filter zeigt die Karte alle Personen

Import: Einstellungen → Dashboards → **Dashboard hinzufügen** →
„Neues Dashboard aus YAML" (Personennamen in den Entity-IDs anpassen).
Alle Varianten zeigen den Gesundheitszustand kontinuierlich: als Gauge/
Bar (`daily_goal_progress`, `wellbeing`-Select im Verlaufsgraph), als
mushroom-Select mit Emoji oder als konfigurierbare Karte.

Die Laborwerte sind in diesen Standard-Dashboards nicht enthalten; dafür gibt
es die eigenständige Karte `custom:health-o-mat-labs-card` (Abschnitt
[Laborwerte-Karte](#laborwerte-karte-custom-card)) und den Laborwerte-Tab im
Panel.

Alle Beispiel-Dashboards werden **kontinuierlich getestet**: ein
Unit-Test (`tests/test_dashboards.py`) prüft YAML-Struktur und
Entity-Referenzen, und im geteilten HA-Testsystem (`/home/hermes/ha-test`)
verifiziert `bin/check-dashboards examples/*.yaml`, dass jede referenzierte
Entity in der laufenden Instanz tatsächlich existiert.

## Mitgelieferte Karte (Custom Card)

Die Integration liefert eine eigene Lovelace-Karte mit — eine kompakte
Dashboard-Kachel, ohne zusätzliche HACS-Frontend-Abhängigkeit:

> ℹ️ Daneben gibt es die eigenständige Karte `custom:health-o-mat-labs-card`
> für Laborwerte (Kategorie-Reiter, Referenz-Badges, Sparkline,
> Erfassungsformular) — Details im Abschnitt
> [Laborwerte-Karte (Custom Card)](#laborwerte-karte-custom-card). Beide Karten
> werden beim Setup automatisch als Lovelace-Ressource registriert.

- 💧 **Hydration-Ring** — heutige Menge vs. Tagesziel (Prozent + mL), dazu
  Buchungen, der gestrige Wert, ein **Pace-Badge** (auf Kurs / voraus / hinten /
  Ziel erreicht), die **Serie** (`goal_streak` Tage) und optional **Koffein**
  (`caffeine_today` in mg)
- 🩺 **Blutdruck** — letzte Messung (sys/dia/Puls) mit **WHO-Kategorie** und
  Warnhinweis, wenn sie über den konfigurierten Schwellen liegt
- 🙂 **Wohlbefinden** — letzte Meldung mit Emoji und Zeitpunkt, dazu der
  **Wohlbefinden-Score** als Badge (z. B. „4 / 10") und eine **kleine Sparkline**
  der letzten 14 Meldungen. Die Karte bleibt damit eine einbettbare
  Kompaktanzeige — **kein** Panel-Ersatz
- ↩️ **Quick-Drink-Buttons + Undo** — feste Menge buchen oder die letzte
  Buchung **voiden**; Undo gibt es für Getränke, Blutdruck **und** Wohlbefinden
- 🕒 **Rückdatieren** — Getränke-, Blutdruck- und Wohlbefinden-Eingaben haben
  ein Zeitpunktfeld (`datetime-local`); **leer = jetzt**
- 📜 **Optionaler Verlauf** — pro Typ die letzten **5** Einträge, inkl.
  Inline-Löschen mit Bestätigung und Wiederherstellen (`show_history`, Default
  **aus**). Die vollständige Ansicht bleibt das Panel

Über den **Karten-Editor** lassen sich die Person (statt die Config-Entry-ID von
Hand einzutragen) und alle Anzeige-/Eingabe-Blöcke einstellen. Bereiche, die per
Integrations-Feature-Toggle abgeschaltet sind (siehe unten), bleiben auch in der
Karte ausgeblendet.

### Karten-Konfiguration

Alle Schlüssel sind **optional**. Die Anzeige-Blöcke bleiben per Default
unverändert; die **Eingabe-Blöcke** (manuelle Mengen, Blutdruck-Eingabe,
Wohlbefinden-Eingabe) sind standardmäßig **aktiv** — bestehende Karten erhalten
sie beim Update. Das ist eine bewusste neue Funktion (seit **v0.10.0**).
Unbekannte Werte fallen auf den Default zurück (kein Render-Fehler).

| Schlüssel | Typ | Default | Bedeutung |
|---|---|---|---|
| `entry_id` | string | – | Person fest binden (Config-Entry-ID). Ohne Angabe wählt die Karte die erste Person bzw. zeigt eine Auswahl. |
| `person` | string | – | Optionaler Service-Anker für Schreibaufrufe (Name aus dem Config-Entry). |
| `show_person` | bool | `true` | Personen-Dropdown im Kopf. `false` ohne `entry_id` → erste Person, keine Auswahl. |
| `show_hydration` | bool | `true` | Hydration-Ring, Tageswerte, Pace, Serie, Koffein. |
| `show_blood_pressure` | bool | `true` | Letzte Blutdruckmessung inkl. WHO-Kategorie und Warnung. |
| `show_wellbeing` | bool | `true` | Letztes Wohlbefinden, Score und Sparkline. |
| `show_drinks` | bool | `true` | Quick-Drink-Buttons. |
| `show_manual_amounts` | bool | `true` | Preset-Buttons für ml-Mengen (und ggf. freies Feld). |
| `show_blood_pressure_input` | bool | `true` (folgt `show_blood_pressure`) | Eingabe Systolisch/Diastolisch/Puls inkl. Notiz. |
| `show_wellbeing_input` | bool | `true` | Die zehn Wohlbefinden-Buttons. |
| `show_wellbeing_numeric` | bool | `true` | Zusätzliches Zahlenfeld (1–10) neben den Smileys. |
| `wellbeing_confirm` | bool | `false` | Wohlbefinden-Auswahl erst nach Klick auf **Übernehmen** melden (unabhängig von der Panel-/Server-Option `wellbeing_confirm`). |
| `show_blood_pressure_history` | bool | `true` | Blutdruck-Verlaufsgraph (systolisch/diastolisch, letzte 30 Messungen). |
| `show_history` | bool | **`false`** | Kompakter Verlauf je Typ (letzte **5** Einträge, inkl. gelöschter, damit Wiederherstellen erreichbar bleibt) mit Inline-Löschen (Void, mit Bestätigung) und Wiederherstellen. Die vollständige Historie zeigt das Panel. |
| `show_undo` | bool | `true` | Undo für Getränke, Blutdruck und Wohlbefinden (voidet den letzten aktiven Eintrag). |
| `drinks` | list[str] | alle | Keys der Quick-Drinks aus der Integration (`panel_data.quick_drinks`); unbekannte Keys werden ignoriert, leer/fehlend = alle. |
| `manual_amounts` | list[int] | `[200, 500]` | ml-Presets (1…10000); leer/fehlend = Default. |
| `allow_custom_amount` | bool | `true` | Zusätzliches freies Zahlenfeld mit Buchen-Button. |
| `quick_drinks` | list[object] | – | Legacy-Override (`[{label, ml, emoji}]`); gewinnt gegenüber `drinks` und der Integrationsliste. |

**Semantik:** `show_*=false` blendet den Block samt zugehöriger Eingaben aus.
Ein **explizit** gesetztes `show_blood_pressure_input: true` hat Vorrang vor
`show_blood_pressure: false` (die Eingabe bleibt sichtbar). Sind alle Blöcke aus,
zeigt die Karte einen lesbaren Hinweis statt einer leeren Fläche. Die
Zeitpunktfelder senden `ts` an dieselben Services wie das Panel; leere Felder
bedeuten „jetzt", die Zukunft wird abgelehnt. `show_history` ist bewusst **aus**
und lädt nur bei Bedarf die letzten 5 Einträge (inkl. gelöschter).

**Beispiele**

Minimal (alle Defaults):

```yaml
type: custom:health-o-mat-card
entry_id: <config-entry-id>
```

Nur Anzeige, ohne Eingaben und Aktionen:

```yaml
type: custom:health-o-mat-card
entry_id: <config-entry-id>
show_person: false
show_drinks: false
show_manual_amounts: false
show_blood_pressure_input: false
show_wellbeing_input: false
show_undo: false
```

Mit Eingaben, Getränkeauswahl und eigenen Mengen:

```yaml
type: custom:health-o-mat-card
entry_id: <config-entry-id>
person: Caro
drinks: ["slot_0", "kaffee"]
manual_amounts: [200, 330, 500]
allow_custom_amount: true
show_blood_pressure_input: true
show_wellbeing_input: true
```

### Wohlbefinden melden (Service)

Die Wohlbefinden-Buttons der Karte schreiben über den öffentlichen Service:

```yaml
action: health_o_mat.set_wellbeing
data:
  person: "Caro"   # optional — ohne Angabe die einzige konfigurierte Person
  status: "good"   # very_bad | awful | bad | poor | okay | mixed | good | very_good | great | excellent
  # ODER numerisch:
  # score: 7
```

Ein unbekannter `status` wird mit `ServiceValidationError` abgelehnt. Die
bestehenden `button.*_report_*`-Entities bleiben unverändert und nutzen
denselben Store-/Refresh-Pfad.

Die Karte wird unter `/health_o_mat/health-o-mat-card.js` ausgeliefert, die
Laborwerte-Karte unter `/health_o_mat/health-o-mat-labs-card.js`. Beide werden
beim Setup automatisch als Lovelace-Ressource registriert (idempotent) — die
Ressourcen müssen **nicht** von Hand hinzugefügt werden. Eine zusätzliche
Frontend-Abhängigkeit (z. B. Mushroom) ist **nicht** nötig.

Einbindung in eine Dashboard-Ansicht per YAML:

```yaml
type: custom:health-o-mat-card
entry_id: <config-entry-id>   # optional — ohne Angabe erscheint eine Personenauswahl
```

Ohne `entry_id` (bzw. bei mehreren Personen) zeigt die Karte automatisch eine
Personenauswahl.

Beide Karten liefert die Integration immer mit — unabhängig vom unten
beschriebenen Panel.

## Sidebar-Panel (optional)

Optional liefert die Integration ein **Sidebar-Panel** `health-o-mat-panel` —
eine app-artige Vollbild-Ansicht, die sich als eigener Menüpunkt in die
HA-Seitenleiste einklinkt:

- 👥 **Mehr-Personen-Übersicht** — eine Kachel je Person (Hydration-Ring, letzte
  Blutdruckwerte, Wohlbefinden, Laborwert-Warnzeile), inklusive Status
- 📑 **Person-Detail mit Tabs** — Trinken · Blutdruck · Wohlbefinden · Laborwerte;
  Buchen, Messen, Melden und das Erfassen von Laborwerten funktionieren direkt
  aus dem Panel. Bereiche, die per Feature-Toggle abgeschaltet sind, werden
  ausgeblendet
- 🕒 **Rückdatieren** — jedes Eingabeformular hat ein Zeitpunktfeld
  (`datetime-local`) plus Schnellwahl **„Jetzt"** und **„Gestern"**; **leer =
  jetzt**, die Zukunft wird abgelehnt
- 📜 **Verlauf je Tab (Trinken, Blutdruck, Wohlbefinden)** — neueste zuerst, mit
  Filter **„Nur aktive"** / **„Auch gelöscht"**, Inline-**Löschen mit
  Bestätigung** (Void) und **Wiederherstellen**. Gelöschte Einträge sind
  sichtbar markiert und zählen nicht in den Auswertungen
- 🧪 **Laborwerte-Tab** — Kategorie-Reiter mit Wischgeste, je Marker Wert,
  Einheit, Referenz-Badge, Verlaufsgraph und Zeitpunkt sowie ein Formular zum
  Erfassen neuer Werte (Marker, Wert, Einheit, Bericht-Link/ID) und ein
  Mehrzeilen-Dialog für ganze Berichte (Hybrid-Füllung, Einheiten-Dropdown,
  „Diesen Bericht verwerfen" mit Sicherheitsabfrage). Oberhalb der
  Kategorie-Leiste steht ein **Medizin-Hinweis** für alle Nutzer (Default
  sichtbar, Admin kann ihn ausblenden); sind alle Kategorien ausgeblendet,
  lautet der Leerzustand „Alle Kategorien ausgeblendet"
- ↩️ **Undo für Getränke, Blutdruck und Wohlbefinden** — Laborwerte werden über
  den Service `remove_last_lab_value` korrigiert (Undo des zeitlich neuesten
  Werts eines Markers)
- 📈 **Wohlbefinden-Score-Chart** — im Tab „Wohlbefinden" zeigt das Panel den
  **vollständigen Verlaufs-Chart** des Scores: Zeit auf der X-Achse, Score 1–10
  auf der Y-Achse (Extremwerte 1 und 10 hervorgehoben), Zeitachse und der
  aktuelle Wert als hervorgehobener Marker. Chart **ohne externe Bibliothek**
  (Vanilla-SVG), Farben ausschließlich über HA-CSS-Variablen → light/dark-fähig
- 🔗 **Deep-Link pro Person** — die Person-Ansicht ist direkt verlinkbar über
  `?person=<slug>`, z. B. `/health-o-mat?person=caro`. Als Kennung dient der
  **stabile** Personen-Schlüssel (nie der Anzeigename), sodass ein Link eine
  Umbenennung übersteht
- 🔄 **Live-Aktualisierung** — Schreibvorgänge und externe Änderungen landen ohne
  Neuladen im Panel (WebSocket-Refresh statt Polling)
- 🙋 **Per-User-Auswahl** — das Panel merkt sich je HA-Nutzer die zuletzt gewählte
  Person (nur ein UI-Zustand, **keine** Gesundheitsdaten)

**Das Panel ist opt-in (Default aus).** Ein-/ausgeschaltet wird es pro Person im
Options-Dialog der Integration über den Schalter **„Sidebar-Panel anzeigen"**
(`enable_sidebar_panel`): Einstellungen → Geräte & Dienste → **HA Health-O-Mat**
→ *Konfigurieren* → Optionen → Schalter setzen. Sobald **eine** Person das Panel
aktiviert, teilen sich alle Personen **ein** gemeinsames Sidebar-Panel
(„Health-O-Mat"); ohne gesetzte Option bleibt die Seitenleiste unverändert.

### Admin-/Settings-Ansicht (L3, nur für HA-Administratoren)

Ist der angemeldete HA-Nutzer **Administrator**, zeigt das Panel zusätzlich eine
**⚙️ Settings-Ansicht**. Dort lassen sich die Einstellungen einer Person an
**einem** Ort verwalten — inklusive der Schlüssel, die der Options-Wizard nicht
zeigt (`wellbeing_confirm`, `audit_limit`), als eine scrollbare Maske statt
verschachtelter Options-Schritte:

- 🎯 **Tagesziel** (mL) und **Reset-Uhrzeit** (0–23 Uhr)
- 🏷️ **Anzeigename** der Person
- 🥤 **Quick-Drink-Slots** (4, je Label/Icon/mL)
- 📖 **Getränke-Lexikon** — eine Zeile je Wort im Format `wort=Typ,ml`, mit
  Zeilen-Validierung (die Fehlermeldung nennt die betroffene Zeile)
- 🩺 **Blutdruck-Warnschwellen** (sys/dia) — wirken zur Laufzeit sofort auf den
  Blutdruck-Warn-Binary-Sensor
- 🧪 **Laborwerte** — Referenzbereiche der Katalog-Marker überschreiben
  („Auf Katalog-Default zurücksetzen" inklusive), Kategorien ausblenden und
  eigene Marker anlegen (Name, Einheit, Kategorie, Referenzbereich, optional
  eine alternative Einheit mit Umrechnungsfaktor). Die Katalog-Tabelle zeigt
  die **Umrechnungs-Spalte** (z. B. `mg/dL × 88,4 → µmol/L`, Faktor
  sprachabhängig formatiert) und bei Markern mit Verwechslungsgefahr das Badge
  **„Einheit Pflicht"**; die Checkbox **„Medizin-Hinweis im Panel ausblenden"**
  (`lab_hide_panel_disclaimer`, Default aus = Hinweis sichtbar) schaltet den
  Hinweis im Panel-Lab-Tab ab
- 🗄️ **Aufbewahrung** (Retention in Monaten) und **`audit_limit`**
  (Audit-Log-Cap; Default **1000** Ereignisse/Person, `0` = **unbegrenzt**)
- 🧩 **Feature-Toggles pro Person** — **Trinken · Blutdruck · Wohlbefinden ·
  Laborwerte** einzeln an/aus. Ein abgeschalteter Bereich erzeugt **keine**
  Entities mehr (sie werden beim Reload entladen); `unique_id` und Historie
  bleiben **unverändert**, ein Wieder-Einschalten erzeugt dieselbe `entity_id`
  wieder. Fehlt die Auswahl (Alt-Entry), sind alle Bereiche aktiv
- ✅ **Wohlbefinden: Bestätigung vor Übernahme** (`wellbeing_confirm`, Default
  aus) — pro Person in der Panel-Admin-Ansicht (Karte „Wohlbefinden") pflegbar;
  gespeichert wird sie über denselben Einstellungs-Pfad wie die übrigen
  Optionen. Aktiv merkt sich ein Klick auf eine Stufe nur die Auswahl;
  gesendet wird sie erst mit **Übernehmen**. Die Karte hat dafür einen eigenen,
  unabhängigen Schalter gleichen Namens
- 📌 **Sidebar-Panel-Schalter** (Opt-in)
- ♻️ **Restore-Karte** — Backup-Datei aus `/config/health_o_mat_import/`
  auswählen, Modus **Merge/Replace**, Datensätze und Zeitraum filtern,
  **Dry-Run** ausführen, bei Replace `REPLACE` bestätigen und anwenden.
  Personen-Mapping ist möglich; vor dem echten Restore wird automatisch ein
  Sicherheitsbackup geschrieben
- 📄 **CSV-Export** direkt aus dem Panel anstoßen
  (`drinks` / `blood_pressure` / `lab_values` / `all`, geschrieben nach
  `/config/health_o_mat_export/`)
- 💾 **Backup** direkt aus dem Panel auslösen (ruft den `health_o_mat.backup`-Service)
- ➕ **Person anlegen** — öffnet den Standard-HA-Config-Flow (kein eigener Dialog)
- 🗑️ **Person löschen** — nur Admin, mit **Doppelbestätigung** (die Bestätigung
  muss dem Personen-Schlüssel entsprechen). **Achtung:** Das entfernt die
  Integration samt Entities und ist **kein Hard-Delete der Gesundheitsdaten** —
  der Store wird nicht aufgeräumt. Ein Backup lässt sich inzwischen über die
  Restore-Karte zurückspielen; für vollständige Datenentfernung siehe
  [Löschen, Audit & Datenschutz](#löschen-audit--datenschutz)

**Schreibrechte:** Die **Alltagseingaben bleiben für alle HA-Nutzer offen** —
Buchen, Messen, Melden und Undo funktionieren unabhängig von Admin-Rechten. Nur
die **Settings-Ansicht, der Export, das Backup sowie Anlegen/Löschen von
Personen sind auf HA-Administratoren beschränkt** und serverseitig hart
abgesichert; Nicht-Admins erhalten einen sauberen Fehler statt Zugriff.

### Feature-Toggles & Entities

Die Pro-Person-Toggles (REQ-HOM-009) sind auch über den regulären Options-Dialog
erreichbar (Schalter „Trinken erfassen" / „Blutdruck erfassen" / „Wohlbefinden
erfassen" / „Laborwerte erfassen") und wirken identisch. Das Abschalten
**löscht** keine Daten: Es werden lediglich die Entities des Bereichs nicht mehr
geladen. Deaktivierte Entities erscheinen in Home Assistant als `unavailable`
(bzw. sind nach einem Neustart nicht mehr vorhanden); ihre Registry-Einträge und
`unique_id`s bleiben bestehen.

Die oben beschriebenen Lovelace-Karten (`custom:health-o-mat-card` und
`custom:health-o-mat-labs-card`) bleiben davon unberührt und funktionieren
unabhängig vom Panel.

## Sprache & Internationalisierung (de/en)

Panel, Hauptkarte (`custom:health-o-mat-card`), deren Karten-Editor und die
Admin-Ansicht folgen der **HA-Sprache** (`hass.language`) — **Deutsch und
Englisch** vollständig. Ein Sprachwechsel zur Laufzeit rendert die Oberfläche
neu, ohne Reload. Die Laborwerte-Karte nutzt die HA-Sprache für die
Katalog-Namen (de/en).

- **HA-nativ statt eigenem Framework:** Die UI-Texte liegen als flache Schlüssel
  im erlaubten `common`-Bereich (`component.health_o_mat.common.*`) und werden
  im Frontend über `frontend/get_translations` (`category: "common"`,
  `integration: ["health_o_mat"]`) geladen und pro Sprache gecacht.
- **Sauberer Fallback:** Eine eingebettete de/en-Fallback-Map fängt fehlende
  Übersetzungen ab; rohe `ui_…`-Keys werden **nie** angezeigt.
- **Zahlen/Datum/relative Zeit** laufen über `Intl`/`hass.locale`.
- **Entity- und Service-Übersetzungen** bleiben unverändert HA-nativ
  (`translations/de.json` / `en.json`).
- Übersetzungsbeiträge betreffen nur die `translations/*.json` — keine Logik.

## E2E-Tests (Playwright)

**Aktueller Stand:** **90 E2E-Tests** (realer HA-Docker-Stack; ohne erreichbare
Compose-Instanz wird das Blueprint-Modul übersprungen) und **2103 Unit-Tests**
(`pytest -q` → 2103 passed, 1 skipped; CI fährt dieselbe Suite); `ruff check .`
und `ruff format --check .` sind clean.

Die Suite läuft gegen **zwei HA-Versionen**: den gepinnten aktuellen Stand
(`docker-compose.e2e.yml`) und die **deklarierte Mindestversion** aus
`hacs.json`. Beide Enden werden in CI gefahren
(`.github/workflows/e2e-matrix.yaml`); `tests/test_e2e_matrix.py` hält die beiden
Versionen an dem fest, was das Repo verspricht. Der
Deep-Link des Panels (`?person=<slug>`) ist als **echter Browser-Test**
abgesichert: `tests_e2e/` fährt eine **reale Home-Assistant-Instanz** mit
**Chromium** (Playwright) an. Das Panel ist ein bundler-freies Vanilla-JS-Web-
Component ohne Python-Testfläche — ein realer Browser ist die einzige
Möglichkeit, sein Verhalten (URL-Zustand, Historie, Tabs) wirklich zu prüfen.

Abgedeckt (`tests_e2e/test_panel_deeplink_e2e.py`, REQ-HOM-012):

- Panel mountet unter `/health-o-mat` (genau ein `health-o-mat-panel`)
- `?person=<slug>` öffnet **direkt** die Person-Detailansicht samt Tabs
- Klick auf eine Personen-Kachel setzt `?person=<slug>` per
  `history.pushState`
- **Browser-Zurück** stellt die Übersicht wieder her und entfernt den
  Parameter (`popstate`)
- Unbekannter/ungültiger Parameter → sichere Übersicht, kein Fehlerzustand
- Ein per Feature-Toggle abgeschalteter Bereich blendet seinen Tab aus

Zusätzlich (`tests_e2e/test_wellbeing_confirm_e2e.py`, REQ-HOM-114):

- Karten-Option `wellbeing_confirm`: Klick merkt die Stufe nur vor, der
  Bestätigungsbutton erscheint, erst dessen Klick schreibt den Wert
- Panel-Admin-Option pro Person: Checkbox speichert, der Detail-Tab meldet erst
  nach dem Bestätigungsbutton

Zusätzlich (`tests_e2e/test_history_e2e.py`, REQ-HOM-115/120):

- **Rückdatieren** über das Zeitpunktfeld: der Eintrag landet am gewählten Tag
  (z. B. „Gestern"), nicht in „Heute"
- **Void im Verlauf:** gelöschter Eintrag verschwindet aus „Heute" und ist im
  Filter **„Auch gelöscht"** sichtbar
- **Restore:** Wiederherstellen stellt den Vorher-Wert wieder her

Zusätzlich (`tests_e2e/test_i18n_e2e.py`, REQ-HOM-117):

- Panel rendert bei **en-US** englische Labels (kein roher `ui_…`-Key)
- Karte rendert bei **en-US** englische Labels

Zusätzlich (`tests_e2e/test_lab_values_e2e.py`, REQ-HOM-122):

- Eigenen Marker im Admin-Bereich anlegen und einen Katalog-Referenzbereich
  überschreiben
- Wert über den Laborwerte-Tab erfassen und Wert samt In-Range-Badge prüfen
- Warnzeile der Personen-Kachel und die neu erzeugte Marker-Entity prüfen

Zusätzlich (`tests_e2e/test_entity_ids_e2e.py`, REQ-HOM-130/A-4):

- Eine frisch angelegte Person bekommt bei deutscher Systemsprache
  sprachunabhängige, englische Entity-IDs — Quick-Drink-Buttons
  `…_quick_drink_1` … `…_quick_drink_4`, Custom-Marker `…_lab_<key>`

Die Karten-Konfiguration ist außerdem in `tests_e2e/test_card_config_e2e.py`
abgesichert (Sichtbarkeit der Blöcke, explizite BD-Eingabe, Wellbeing-Eingabe,
Resave der Konfiguration).

**Nicht Teil der Unit-Suite:** `pytest` im Repo-Root sammelt weiterhin nur
`tests/` ein. Die Browser-Suite hat eine eigene Konfiguration
(`tests_e2e/pytest.ini`) und läuft nur bei explizitem Aufruf.

### Lokal ausführen

Vollständiger Stack (HA-Container + Playwright-Runner-Image, wie in CI):

```bash
docker compose -f docker-compose.e2e.yml up --build \
    --abort-on-container-exit --exit-code-from e2e
docker compose -f docker-compose.e2e.yml down -v
```

Gegen die **Mindestversion** (was `hacs.json` als unterstützt zusichert) —
eigene Projekt-ID und eigener Port, damit der Stack neben dem aktuellen laufen
kann:

```bash
E2E_HA_IMAGE=ghcr.io/home-assistant/home-assistant:2026.8.0 \
E2E_COMPOSE_PROJECT=health-o-mat-e2e-min E2E_HA_PORT=8126 \
docker compose -f docker-compose.e2e.yml up --build \
    --abort-on-container-exit --exit-code-from e2e
```

Leichtgewichtig (HA im Container, Playwright lokal — spart das Browser-Image;
der HA-Port ist per `E2E_HA_PORT` einstellbar, Default **8124**, damit eine
parallel laufende HA-Instanz auf 8123 nicht kollidiert):

```bash
pip install -r requirements_e2e.txt && playwright install chromium
docker compose -f docker-compose.e2e.yml up -d homeassistant
HASS_BASE_URL=http://localhost:8124 pytest tests_e2e/ -v
docker compose -f docker-compose.e2e.yml down
```

Gegen eine bereits laufende Instanz (auch das geteilte Testsystem
`/home/hermes/ha-test`) — Zugangsdaten per Env, sonst werden die
Standard-E2E-Zugangsdaten verwendet:

```bash
HASS_BASE_URL=http://localhost:8123 \
HASS_USERNAME=healthbot HASS_PASSWORD=<Passwort> \
pytest tests_e2e/ -v
```

`scripts/e2e_bootstrap.py` bereitet die Instanz **idempotent** vor: Onboarding
(alle vier Schritte) bzw. Login auf einer bereits eingerichteten Instanz,
Zugriffstoken und zwei eigene Test-Personen (`E2E-Deep` mit allen Bereichen,
`E2E-Tab` mit abgeschaltetem Blutdruck-Bereich) samt Optionen — angelegt über
den echten Config- bzw. Options-Flow, inklusive `enable_sidebar_panel` (ohne
die Option gäbe es das Panel gar nicht). Fremde Personen/Config-Entries werden
nur gelesen, nie verändert; fehlen die Test-Personen, werden sie angelegt,
sonst wiederverwendet. Das CLI gibt den Zustand als JSON aus
(`python scripts/e2e_bootstrap.py --base-url http://localhost:8124`).

Hinweis: `docker/ha_config_e2e/` ist ein Host-Bind-Mount — `down -v` setzt den
HA-Zustand darin **nicht** zurück (`.storage/`, Recorder-DB, Onboarding-Flag).
Für einen bewusst frischen Lauf vorher löschen (siehe
`.github/workflows/e2e.yaml`, dort passiert genau das). Das Artefakt-Verzeichnis
`test-results/` wird von Playwright zu Beginn **jedes** pytest-Laufs geleert
(Screenshots/Traces also nur pro Lauf frisch); es ist nicht versioniert.

In CI läuft die Suite **nicht** bei jedem Push: `.github/workflows/e2e.yaml`
startet bei `workflow_dispatch`, wöchentlich per `schedule` und bei Pull
Requests, die `custom_components/health_o_mat/**`, `tests_e2e/**`,
`docker-compose.e2e.yml`, `Dockerfile.e2e`, `docker/ha_config_e2e/**` oder
`scripts/e2e_bootstrap.py` berühren.

## Lizenz

MIT — siehe [LICENSE](LICENSE).
