# v0.24.0 — Symptom-Tracking: Zeitpunkt, Häufigkeit, Tagesbelastung

## Zusammenfassung

Minor-Release mit einer fünften Datendomäne: **Symptome** lassen sich als
Punkt-Ereignisse mit Zeitstempel, Intensität **0–10** und optionaler Notiz
erfassen. Ein kuratierter Katalog mit **16 Symptomen** ist eingebaut, eigene
Symptome sind pro Person ergänzbar. Die **Gesamtleiste** zeigt Tagesbelastung,
Episodenzahl, den 7-Tage-Trend und die gerade aktiven Symptome; dazu kommt eine
Häufigkeitsauswertung der letzten 30 Tage. Der Release ist **additiv und ohne
Breaking Changes** für bestehende Entities — aber die Store-Schema-Stufe steigt
auf **v6** (mit registriertem, idempotentem Migrator).

> ⚠️ **Handlungshinweis — bitte vor dem Update lesen.** Nach dem Update erscheinen
> pro Person **neue Entities** (fünf Sensoren, ein Select, ein Number, ein
> Textfeld, zwei Buttons). Das ist gewollt und erfordert **keine Migration**.
> Wer keine Symptome tracken will, schaltet den Bereich `symptoms` in der
> Admin-Maske oder im Options-Flow ab.

## ✨ New features

### Symptom-Tracking — REQ-HOM-136

**Erfassung** als Punkt-Ereignis mit Zeitstempel, also **nicht** als Start/Ende-
Modell. Damit ist die Auswertung ehrlich: keine geschätzten Dauern, keine
Lücken, keine künstlichen Endzeitpunkte.

| Kanal | Verhalten |
|---|---|
| Panel-Tab „Symptome" | Picker, Intensität, Notiz, rückdatierbarer Zeitpunkt, „Melden"/„Beendet" |
| Karte | optionaler Block mit Belastung/Trend/aktiven Symptomen + Schnell-Eingabe |
| Service `add_symptom` | `person`, `symptom`, `intensity`, `note`, `ts` |
| WebSocket `add_symptom` | derselbe Vertrag für Panel/Karte |
| Freitext | `"Kopfschmerzen 7"`, `"Übelkeit 4 nach dem Essen"`, `"Schwindel"` |
| Entities | Select (Symptom), Number (Intensität), Button (Melden/Beendet), Text |

**Katalog + eigene Symptome.** Der Katalog (Kopfschmerz, Übelkeit, Schwindel,
Erschöpfung, Schmerz, Krämpfe, Herzstolpern, Atemnot, Fieber, Halsschmerzen,
Husten, Hautausschlag, Juckreiz, Schlafstörung, Unruhe, Stimmungstief) ist fest
verdrahtet; eigene Symptome bekommen stabile Slugs mit Kollisions-Suffix
(`_2`, `_3`), genau wie die Labor-Marker. Ein Katalog-Key kann nie überschrieben
werden.

**Beenden — beides zugleich:**

| Fall | Wirkung |
|---|---|
| Eintrag mit Intensität > 0 | Symptom ist ab `ts` aktiv |
| Eintrag mit Intensität **0** | beendet **sofort** (explizit) |
| kein neuer Eintrag für `symptom_active_hours` | gilt **automatisch** als beendet |

Wichtig: Das automatische Auslaufen ist eine **reine Leseregel**. Es wird
**nichts** in den Store geschrieben, die Historie bleibt unverfälscht, und die
UI zeigt „aktiv bis 20:12" (`expires_at`). Das Fenster ist pro Person
konfigurierbar: **Default 12 Stunden**, Bereich **1–72** (Admin-Maske und
Options-Flow, ohne Entry-Reload).

### Gesamtleiste

- **Tagesbelastung** = Summe der Intensitäten im laufenden Tracking-Tag
  (respektiert `daily_reset_hour`). Bewusst „Belastungspunkte" statt Schein-
  präzision wie „Intensität × Minuten" — Punkt-Ereignisse haben keine Dauer.
- **Episoden** = Einträge mit Intensität > 0 (das explizite „beendet" zählt
  nicht).
- **7-Tage-Trend** = Ø-Belastung der letzten 7 Tage gegen die 7 Tage davor, mit
  **Mindestdaten-Schutz**: ohne mindestens drei belastete Vergleichstage liefert
  der Sensor `unknown` statt einer Aussage aus einem einzigen Eintrag.
- **Aktive Symptome** = je Symptom der letzte Eintrag, sofern aktiv.
- **Häufigkeit** = Episoden und betroffene Kalendertage je Symptom (30 Tage).

### Korrelation mit Home Assistant

Die Sensoren sind `measurement` und laufen damit in die
**HA-Langzeitstatistik**:

| Frage | Vergleich |
|---|---|
| Trinken ↔ Symptome | `sensor.drinks_today` vs. `sensor.symptoms_today_load` |
| Koffein ↔ Symptome | `sensor.caffeine_today` vs. `sensor.symptoms_today_load` |
| Blutdruck ↔ Symptome | `sensor.blood_pressure_systolic` vs. `sensor.symptoms_active` |
| Wohlbefinden ↔ Symptome | `sensor.wellbeing_score` vs. `sensor.symptoms_today_load` |
| Schlaf ↔ Symptome | beliebiger Schlafsensor vs. `sensor.symptoms_today_load` |

Für externe Auswertung gibt es das CSV-Dataset `symptoms`
(`zeitstempel;person;symptom;intensitaet;notiz;erfasst_am;voided_at;void_reason`).
Ein Beispiel-Dashboard liegt unter `examples/dashboard-symptoms.yaml`.

## Kompatibilität & Aktionshinweise

**Keine Breaking Changes** an bestehenden Entities: keine `unique_id`-, Entity-ID-
oder `translation_key`-Änderung, keine Entity-Registry-Migration.

### Was sich ändert

- **Store-Schema 5 → 6** mit registriertem `async_migrate_entry`-Pfad
  (idempotent, additiv: `symptom_entries: []` je Person). Bestandsdaten bleiben
  unberührt.
- **`BACKUP_VERSION` bleibt `3`** — die neue Sektion `symptom_options` ist
  additiv, alte Backups bleiben lesbar.
- **Neue Entities pro Person** (additiv, siehe Handlungshinweis oben).
- **Cache-Buster**, `PANEL_VERSION` und `CARD_VERSION` sind auf `0.24.0` gezogen.

### Datenschutz

- **Diagnostics** zählen Symptome nur (`total`/`active`/`voided`) und geben
  eigene Symptom-Namen ausschließlich als `{"count": n}` aus — keine Keys, keine
  Notizen.
- **Kein Export nach `/config/www`**; CSV und Backup landen wie bisher in
  `/config/health_o_mat_export/`.

### Keine medizinische Beratung

Symptome werden **gezählt und gewichtet**, nicht interpretiert. Es gibt keine
Klassifikation, keinen Schweregrad und keine Empfehlung. Der Hinweis steht im
Symptom-Tab und ist in der Admin-Maske abschaltbar.

## Behoben während der Verifikation

Zwei Fehler, die erst im echten E2E-Lauf gegen Home Assistant sichtbar wurden
(Unit- und Markup-Tests konnten sie nicht sehen) und vor diesem Release behoben
sind:

- **Panel-Symptom-Tab schrieb nichts.** Die WebSocket-Kommandos
  `add_symptom`, `add_symptom_text` und `undo_symptom` fehlten in der geteilten
  Kommando-Map des Panels; gesendet wurde `type: undefined`. Der Tab rendert
  vollständig, aber „Melden"/„Beendet" liefen ins Leere. Ein Guard-Test prüft
  jetzt jedes benutzte `WS.<key>` gegen die Definition.
- **Restore scheiterte an nicht ausgewählten Personen.** Der `persons`-Filter
  griff erst nach der Personen-Auflösung; eine fremde, mehrdeutige Person im
  Backup ließ den ganzen Plan scheitern, obwohl sie nicht ausgewählt war.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **2069 passed, 2 skipped** |
| E2E (Playwright gegen echtes HA 2026.9.1) | **87 passed, 2 skipped** |
| `ruff check` / `ruff format --check` | clean |
| Migrationskette | v1 → v6 und v5 → v6 idempotent |

> Hinweis: Der reale **HACS-Update-Test** und der **Post-Release-Orphan-Cleanup**
> sind **manuell**. Da keine Entity-Identität geändert wurde, sind keine
> verwaisten Entities zu erwarten — es kommen nur neue hinzu.

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten** (Frontend-JS-Cache).
3. Optional: Bereich „Symptome" pro Person prüfen, Aktivitätsfenster setzen,
   eigene Symptome anlegen.
4. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.23.1...v0.24.0
