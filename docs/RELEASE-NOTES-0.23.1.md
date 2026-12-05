# v0.23.1 — Fix: Frontend-Cache-Buster des 0.23.0-Releases

## Zusammenfassung

Patch-Release, das einen **Auslieferungsfehler** von `0.23.0` behebt: der
Frontend-Cache-Buster war nicht mitgezogen. `manifest.version` stand auf
`0.23.0`, während alle JS-Module weiterhin `?v=0.22.1`, `PANEL_VERSION` =
`0.22.1` und `CARD_VERSION` = `0.22.1` meldeten. Der Browser hat nach dem
Update deshalb die **gecachten 0.22.1-Module** weiterverwendet — die
0.23.0-Änderungen waren im Panel und in den Karten unsichtbar, obwohl die
Integration korrekt installiert war.

Mit `0.23.1` sind Cache-Buster und Versionskonstanten wieder synchron, und die
beiden Guard-Tests, die das erzwingen, sind grün.

## 🐛 Behoben

### Cache-Buster stand auf `0.22.1`

| Datei | Vorher | Jetzt |
|---|---|---|
| `health-o-mat-panel.js` (`?v=`) | `0.22.1` | `0.23.1` |
| `health-o-mat-panel-views.js` (`?v=`) | `0.22.1` | `0.23.1` |
| `health-o-mat-panel-admin.js` (`?v=`) | `0.22.1` | `0.23.1` |
| `PANEL_VERSION` | `0.22.1` | `0.23.1` |
| `CARD_VERSION` (Card + Labs-Card) | `0.22.1` | `0.23.1` |
| `manifest.version` | `0.23.0` | `0.23.1` |

Die betroffenen Guard-Tests:

- `tests/test_panel_js.py::test_every_version_query_matches_manifest_version`
- `tests/test_panel_js.py::test_js_version_constants_match_manifest_version`

### Fehlende Release-Dokumentation für 0.23.0

Der `CHANGELOG.md`-Eintrag und `docs/RELEASE-NOTES-0.23.0.md` wurden
nachgezogen, inklusive Hinweis auf den Cache-Buster-Fehler.

## Kompatibilität & Aktionshinweise

Es gibt **keine Breaking Changes** und **keine Migration**.

### Was unverändert bleibt

- **`unique_id`s, Entity-IDs, `translation_key` und Entity-Menge** —
  unverändert; keine Entity-Registry-Migration.
- **Store-Schema** — `5`; **Config-Entry-Version** — `3`; **`BACKUP_VERSION`** —
  `3`. Kein `async_migrate_entry`-Schritt.
- **Funktionsumfang** — identisch zu `0.23.0`; dieser Patch ändert
  ausschließlich Versionsangaben und Doku.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **1943 passed, 2 skipped** |
| `ruff check` / `ruff format --check` | clean |

## Upgrade

1. Update über HACS auf `0.23.1` installieren.
2. **Home Assistant neu starten** — genau dafür ist dieser Patch da, damit die
   gecachten 0.22.1-Module ersetzt werden. Ein Browser-Reload allein genügt
   nicht, weil die Module serverseitig mit der alten Versions-Query verlinkt
   sind.
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.23.0...v0.23.1
