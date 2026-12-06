# v0.24.2 — Katalog je Person: Symptome ausblenden und favorisieren

## Zusammenfassung

Minor-Release. Jede Person kann ihren Symptom-Katalog jetzt selbst kuratieren:
**Symptome ausblenden**, die sie nicht sieht, und **Favoriten** festlegen, die in
der Auswahl oben stehen. Beides ist pro Person einstellbar und überlebt einen
Neustart, ohne dass der Config-Entry neu geladen werden muss.

Es gibt **keine Breaking Changes**, kein Schema-Update und **nichts zu
migrieren**. Bestehende Einträge, Verläufe und Automatisierungen bleiben
unverändert.

## ✨ New features

### Katalog-Kuration je Person

| Einstellung | Wirkung |
|---|---|
| Symptom **ausblenden** | verschwindet aus der Auswahl in Panel, Karte und `select.symptom_picker` |
| Symptom als **Favorit** | steht in der Auswahl oben, mit ★ markiert |

Beides liegt in den Options der Person (`symptom_hidden`, `symptom_favorites`)
und wird in der Admin-Maske im Symptom-Bereich gepflegt.

### Bewusste Entscheidung: Ausblenden ≠ Verbieten

Das ist der wichtigste Punkt dieses Releases. Ausblenden ist eine
**Anzeige-Regel**, keine **Auflösungs-Regel**:

- Ein ausgeblendetes Symptom behält seinen **Namen im Verlauf**. Frühere
  Einträge sehen sonst aus, als wären sie kaputt.
- `add_symptom` akzeptiert es weiterhin. Eine bestehende Automatisierung, die
  „Kopfschmerz" meldet, bricht nicht, nur weil jemand das Symptom aus der
  Auswahl genommen hat.

Wer ein Symptom wirklich sperren will, braucht dafür ein eigenes Konzept — das
ist bewusst nicht Teil dieses Releases.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **2089 passed, 2 skipped** |
| E2E (Playwright gegen echtes HA 2026.9.1) | **88 passed, 2 skipped** (90 gesammelt) |
| `ruff check` / `ruff format --check` | clean |
| i18n-Parität (Master ↔ `de` ↔ `en`) | exakt, 5 neue Keys je Datei |
| Backup-Kompatibilität | alte Backups ohne Kurations-Keys laden unverändert |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten** (Frontend-JS-Cache).
3. Optional: pro Person in der Admin-Maske Symptome ausblenden oder als
   Favorit markieren.
4. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.24.1...v0.24.2
