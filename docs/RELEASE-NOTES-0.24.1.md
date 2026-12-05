# v0.24.1 — Symptom-Tracking: zwei Auswertungsfehler behoben

## Zusammenfassung

Patch-Release. Behebt zwei Fehler in der Symptom-Auswertung, die beide nur bei
bestimmten Datenkonstellationen sichtbar werden. Es gibt **keine Breaking
Changes**, keine Schema-Änderung und **nichts zu migrieren** — der Store bleibt
auf v6, bestehende Daten bleiben unverändert.

## 🐛 Bugfixes

### Betroffene Tage wurden doppelt gezählt

Der Sensor `symptoms_frequency` zählt neben den Episoden auch die **betroffenen
Kalendertage**. Diese Gruppierung nutzte `timestamp.date()` — also die
Zeitzone, mit der ein Eintrag *geschrieben* wurde, nicht die des Lesers.

Wurden zwei Einträge mit unterschiedlichem Offset gespeichert, zählte derselbe
lokale Tag doppelt:

| Eintrag | Rohwert | Lokal (Europe/Berlin) |
|---|---|---|
| A | `2026-12-04T23:30:00Z` | 05.12. 00:30 |
| B | `2026-12-05T00:30:00+01:00` | 05.12. 00:30 |

Beide gehören auf den **5. Dezember**, wurden aber als zwei Tage gemeldet
(`days: 2`). Die Gruppierung läuft jetzt über den lokalen Kalendertag des
Lesers.

### Ein Zukunfts-Symptom zählte als „aktiv", bevor es passierte

Die Schreibpfade weisen Zeitstempel ab, die mehr als 5 Minuten in der Zukunft
liegen (`ENTRY_TS_FUTURE_TOLERANCE`). Ein **importiertes oder
wiederhergestelltes Backup** umgeht diese Prüfung jedoch. In der Auswertung war
`now - ts` dann negativ, der Auslauf-Test `now - ts > window` bestand und das
Symptom erschien als aktiv — obwohl der Zeitpunkt noch gar nicht erreicht war.

Die Lese-Regel wendet jetzt dieselbe Toleranz an: ein Eintrag jenseits von
`now + 5 min` wird nicht als „aktiv seit" gewertet.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **2072 passed, 2 skipped** |
| `ruff check` / `ruff format --check` | clean |
| Regressionstests | beide neuen Tests schlagen auf dem Stand 0.24.0 fehl und sind mit dem Fix grün |
| Cache-Buster | `manifest.version`, `PANEL_VERSION`, `CARD_VERSION` und alle `?v=` gemeinsam auf 0.24.1 |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten** (Frontend-JS-Cache).
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.24.0...v0.24.1
