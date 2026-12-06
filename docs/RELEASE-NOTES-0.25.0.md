# v0.25.0 — Entry-Setup entlastet den Bootstrap

## Zusammenfassung

Behebt Issue #89. Ein Kaltstart mit zwei Config-Entries stand ~14 s in HAs
`Waiting for integrations to complete setup`-Liste, weil vier **nicht
setup-kritische** Schritte awaited, sequenziell und **pro Entry** nach dem
Platform-Forward liefen.

Es gibt **keine Breaking Changes**, kein Schema-Update und **nichts zu
migrieren**. Alle vier Schritte waren bereits als „nie setup-kritisch"
dokumentiert und sind idempotent.

## 🔧 Changed

| Schritt | Vorher | Jetzt |
|---|---|---|
| Recorder-Statistik-Migration | awaited, pro Entry | Hintergrund-Task pro Entry |
| WS-API + statischer Pfad | awaited, pro Entry | domain-weit einmal, im Setup (billig, reihenfolgekritisch) |
| Lovelace-Card-Ressourcen | awaited, pro Entry | domain-weit einmal, im Hintergrund |
| Retention (Getränke/BD/Labor) | Store-Schreibzugriff pro Entry im Setup | nach dem Start, danach alle 24 h |
| Reminder-/Bericht-Timer | awaited im Setup | nach dem Start (`async_at_started`) |

**Warum das gefahrlos ist:** `async_setup_entry` ist der Bootstrap-Pfad —
solange es nicht zurückkehrt, wartet HA Core und verzögert Trigger und
Automationen der ganzen Instanz. Genau diese vier Schritte haben dort
gewartet, obwohl keiner von ihnen das Setup scheitern lassen darf (alle vier
sind mit `try/except` gekapselt und idempotent).

**Warum Retention trotzdem sofort läuft:** sie wird nach dem Start einmal
direkt ausgeführt, danach im 24-h-Takt. Ein Neustart räumt also weiterhin
sofort auf, statt bis zum ersten Tick zu warten.

**Warum statischer Pfad und Panel im Setup bleiben:** beide sind reine
In-Memory-Arbeit. Wichtiger: `PANEL_MODULE_URL` zeigt auf den statischen
Pfad. Läuft dessen Registrierung im Hintergrund, gibt es ein Fenster, in dem
die Sidebar das Panel bereits anbietet, die JS-Datei aber noch 404 liefert.
Ein Test sichert diese Reihenfolge ab. Ein kurzes Fenster ohne Panel würde
außerdem einen Reload im falschen Moment einladen, das Panel abzumelden.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **2098 passed, 2 skipped** |
| E2E (Playwright gegen echtes HA 2026.9.1) | siehe unten |
| `ruff check` / `ruff format --check` | clean |
| Regressionstests | 5 neue Tests, **alle schlagen auf dem Stand 0.24.3 fehl** |
| Cache-Buster | gemeinsam auf 0.25.0 |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten**.
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.24.3...v0.25.0
