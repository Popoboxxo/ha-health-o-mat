# v0.24.3 — Picker-Vertrag und Katalog-Icons

## Zusammenfassung

Patch-Release. Behebt zwei Fehler in der Katalog-Kuration aus 0.24.2 und
vereinheitlicht zwei doppelte Katalog-Icons. **Keine Breaking Changes**, kein
Schema-Update, **nichts zu migrieren**.

## 🐛 Bugfixes

### Der Picker meldete einen Wert, den er nicht anbot

Home Assistant schreibt für Select-Entities vor, dass `current_option` in
`options` enthalten sein muss — die Plattform validiert das selbst.

In 0.24.2 wurde der gespeicherte Symptom-Key gegen den **vollen** Katalog
aufgelöst, während `options` nur die **kuratierte** Sicht lieferte. Sobald ein
gespeichertes Symptom ausgeblendet wurde, meldete die Entity also einen Wert,
den sie gar nicht anbot.

`current_option` löst jetzt gegen die angebotene Sicht auf und fällt auf den
ersten sichtbaren Eintrag zurück.

### Alle Symptome ausblenden ergab ein unbedienbares Select

Eine leere Optionsliste ist per Definition nicht bedienbar und macht jede
`current_option` ungültig. Wer alles ausblendet, bekommt jetzt wieder den
vollen Katalog in Katalog-Reihenfolge statt einer leeren Auswahl.

## 🔧 Changed

Zwei Katalog-Symptome teilten sich jeweils ein Icon und waren in Auswahl und
Karte kaum zu unterscheiden:

| Symptom | Icon vorher | Icon jetzt |
|---|---|---|
| `cough` (Husten) | `mdi:account-voice` (wie Halsschmerzen) | `mdi:weather-windy` |
| `itching` (Juckreiz) | `mdi:hand-back-left` (wie Hautausschlag) | `mdi:gesture-tap` |

Ein Test sichert jetzt die Eindeutigkeit aller Katalog-Icons. Beide neuen Icons
wurden gegen die MaterialDesign-Quelle geprüft (nicht geraten).

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **2092 passed, 2 skipped** |
| E2E (Playwright gegen echtes HA 2026.9.1) | **88 passed, 2 skipped** |
| `ruff check` / `ruff format --check` | clean |
| Cache-Buster | `manifest.version`, `PANEL_VERSION`, `CARD_VERSION`, alle `?v=` gemeinsam auf 0.24.3 |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten** (Frontend-JS-Cache).
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.24.2...v0.24.3
