# v0.25.1 — Statischer Pfad vor dem Panel

## Zusammenfassung

Patch-Release. Behebt ein Wettlauf-Fenster, das 0.25.0 selbst eingeführt hat.
**Keine Breaking Changes**, kein Schema-Update, **nichts zu migrieren**.

## 🐛 Bugfix

### Das Panel konnte angeboten werden, bevor seine JavaScript-Datei existierte

0.25.0 hat die komplette Frontend-Ebene in einen Hintergrund-Task verschoben.
Dabei übersehen: `PANEL_MODULE_URL` zeigt auf den **statischen Pfad**
(`/health_o_mat/health-o-mat-panel.js`). Wird das Panel registriert, bevor
diese Route existiert, bietet die Sidebar ein Panel an, dessen Datei noch 404
liefert.

Die Ebene ist jetzt **nach Kosten** getrennt statt als ein Block behandelt:

| Teil | Kosten | Läuft jetzt |
|---|---|---|
| WS-API + statischer Pfad | reine In-Memory-Registrierung (aiohttp-Router) | im Setup, **vor** dem Panel |
| Lovelace-Card-Ressourcen | Ressourcen-Storage, ggf. `async_load()` = I/O | im Hintergrund |

**Warum das kein Test-Fund aus dem E2E-Lauf war:** der Hintergrund-Task startet
eager genug, dass in der Praxis kein 404 auftrat. Genau deshalb ist die
Reihenfolge jetzt durch einen Test festgenagelt statt dem Timing überlassen.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **2099 passed, 2 skipped** |
| E2E (Playwright gegen echtes HA 2026.9.1) | **88 passed, 2 skipped** |
| Reihenfolge-Test | schlägt ohne den Fix fehl (verifiziert) |
| 404 auf den Panel-Pfad im Container-Log | **0** |
| `Waiting for integrations`-Zeile mit `health_o_mat` | **0** |
| `ruff check` / `ruff format --check` | clean |
| Cache-Buster | gemeinsam auf 0.25.1 |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten**.
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.25.0...v0.25.1
