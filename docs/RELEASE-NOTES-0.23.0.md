# v0.23.0 — Multi-Unit-Lese-Pfad für Laborwerte, Validierungs-Härtung

## Zusammenfassung

Minor-Release mit einem neuen Lese-Pfad für Laborwerte (REQ-HOM-135): das
WebSocket-Kommando `health_o_mat/get_lab_value` liest den aktuellen aktiven Wert
eines Markers und rechnet ihn **on read** in eine angeforderte bzw. aufgelöste
Zieleinheit um. Dazu kommen einheitliche Validierungsgrenzen für
`daily_goal_ml`, neue Längenlimits für Freitextfelder und ein deutlich
erweitertes Testfundament (Labor-Oracle über alle 41 Marker, Parität der
Wohlbefinden-Spiegel). Der Release ist **rein additiv und ohne Breaking
Changes**: keine neue Entity, kein Store-Schema-Bump, keine Migration.

> ⚠️ **Bekanntes Problem dieses Releases — in `0.24.0` behoben.** Der
> Frontend-Cache-Buster blieb auf `0.22.1` stehen, während
> `manifest.version` bereits `0.23.0` war. Der Browser lieferte deshalb nach
> dem Update weiter die gecachten 0.22.1-Module aus; die Änderungen waren nicht
> sichtbar. **Bitte direkt `0.24.0` (oder neuer) installieren.**
>
> _Hinweis zur Historie:_ dieser Text kündigte ursprünglich ein `0.23.1` an.
> Dieses Release wurde nie veröffentlicht — der Fix ging mit `0.24.0` raus.
> `0.23.1` existiert weder als Tag noch als GitHub-Release, und der
> `CHANGELOG.md`-Eintrag dazu ist als überholt gekennzeichnet.

## ✨ New features

### Produktiver Multi-Unit-Lese-Pfad — REQ-HOM-135

`health_o_mat/get_lab_value` liefert zu `entry_id` + `marker` den **aktuellen
aktiven** Laborwert und rechnet ihn in eine Zieleinheit um:

| Parameter | Verhalten |
|---|---|
| `target_unit` angegeben | muss zu den für den Marker erlaubten Einheiten gehören (case-/whitespace-insensitiv); sonst `unsupported_unit` |
| `target_unit` fehlt | Panel-Präzedenz: Personen-Override > Werkseinstellung > kanonisch |
| kein aktiver Messwert | `no_active_value` |
| unbekannter Marker | bestehender Resolver-Fehler |

Die Umrechnung nutzt ausschließlich die bereits für die Anzeige verwendeten
Funktionen `logic.convert_lab_display_value()` und
`logic.lab_display_decimals()` — kein neuer Konvertierungscode, kein neues
Store-Feld. Die Antwort enthält den Anzeigewert (`value`/`unit`/`decimals`)
**und** die Herkunft (`canonical_value`/`canonical_unit`/`reported_value`/
`reported_unit`/`ts`).

### Einheitliche `daily_goal_ml`-Grenzen

Die Grenzen (`MIN_DAILY_GOAL_ML`, `MAX_DAILY_GOAL_ML`) stammen jetzt aus einer
einzigen Quelle in `const.py` statt aus drei divergenten Literalen in
Config-Flow, Number-Entity und WebSocket-Settings.

### Längenlimits für Freitextfelder

Neue Obergrenzen für Freitexteingaben (u. a. Anzeigename, Quick-Drink-Key/-Label,
Berichtsreferenz), damit ein einzelner Tippfehler kein unbegrenztes Feld
erzeugt.

## 🧪 Tests

- **Labor-Oracle über alle 41 Marker:** JS- und Python-Implementierung der
  Anzeige-Konvertierung werden gegeneinander geprüft.
- **Wohlbefinden-Spiegel-Parität:** die Erwartungswerte werden aus `logic.py`
  gesourct, damit Test und Implementierung nicht auseinanderdriften.

## Kompatibilität & Aktionshinweise

Es gibt **keine Breaking Changes** und **keine Migration**.

### Was unverändert bleibt

- **Sensoren, Store und CSV bleiben kanonisch:** `native_unit_of_measurement`,
  Entity-State, Langzeitstatistik sowie CSV-Export/-Import sind unberührt; die
  Konvertierung des neuen Lese-Pfads ist reine Antwort-Aufbereitung.
- **`unique_id`s, Entity-IDs, `translation_key` und Entity-Menge** — unverändert;
  keine Entity-Registry-Migration, keine neue Entity.
- **Store-Schema** — `5`; **Config-Entry-Version** — `3`; **`BACKUP_VERSION`** —
  `3`. Kein `async_migrate_entry`-Schritt.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests (`pytest`) | **1941 passed, 2 failed** — die zwei roten Guards sind der Cache-Buster-Fund, behoben ab `0.24.0` |
| `ruff check` / `ruff format --check` | clean |

## Upgrade

1. Update über HACS installieren — **empfohlen: direkt `0.24.0` oder neuer**.
2. Home Assistant neu starten (Frontend-JS-Cache).
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.22.1...v0.23.0
