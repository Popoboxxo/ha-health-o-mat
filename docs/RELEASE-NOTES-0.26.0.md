# v0.26.0 — E2E-Matrix: auch die Mindestversion wird getestet

## Zusammenfassung

Kein Produktcode geändert — reine Test- und CI-Härtung. **Keine Breaking
Changes**, kein Schema-Update, **nichts zu migrieren**.

## Warum

`hacs.json` sagt `homeassistant: 2026.8.0` — das ist das Versprechen an Nutzer.
Der E2E-Stack war aber auf **ein** Image gepinnt (`2026.9.1`). Damit wurde
immer nur eine *neuere* Version getestet als die, die wir zusagen. Ein Defekt,
der nur auf der Mindestversion auftritt, blieb unsichtbar, bis ein Nutzer ihn
meldet.

Genau das ist die Lücke, durch die die beiden 0.24.1-Fehler gerutscht sind: sie
waren nicht versionsabhängig, aber sie waren **nur** durch einen echten Lauf
gegen eine echte Instanz zu finden. Eine Matrix, die immer nur den neuesten Pin
fährt, hätte denselben blinden Fleck.

## Was jetzt läuft

| | Version | Quelle |
|---|---|---|
| `minimum` | 2026.8.0 | `hacs.json` (das Versprechen) |
| `current` | 2026.9.1 | Compose-Default (der geprüfte Pin) |

Beide Enden stammen aus dem Repo, nicht aus einer hartkodierten Liste — eine
solche würde still auseinanderlaufen.

**Neue Schalter im Compose-Stack:**

- `E2E_HA_IMAGE` — überschreibt das HA-Image (Default bleibt der Pin)
- `E2E_COMPOSE_PROJECT` — eigener Projektname, damit der Minimum-Stack neben
  dem aktuellen laufen kann, ohne dass ein `down` den anderen mitnimmt

**Wann die Matrix läuft:** manuell, wöchentlich, bei Push auf `main` und Tags
(also bei jedem Release), sowie bei PRs, die Integration, Compose-Stack,
Bootstrap, E2E-Helpers oder `hacs.json` anfassen. Ein voller Lauf dauert ~5 min
pro Version; zweimal pro PR wäre teuer für einen Nutzen, der sich meist nur bei
diesen Pfaden einstellt.

## Guard

`tests/test_e2e_matrix.py` (5 Tests) hält die Kopplung fest:

- das Minimum-Ende **muss** `hacs.json` entsprechen
- das aktuelle Ende **muss** dem Compose-Default entsprechen
- beide Schalter müssen existieren
- der Workflow muss beide Enden fahren
- `docker compose config` muss die Übersteuerung **tatsächlich** auflösen
  (reine YAML-Textprüfung würde eine falsch platzierte Variable nicht bemerken)

Verifiziert: mit einer künstlich auf `2027.1.0` gesetzten Mindestversion schlägt
der Guard fehl.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| E2E gegen **2026.8.0** (Minimum) | **88 passed, 2 skipped** |
| E2E gegen **2026.9.1** (aktuell) | **88 passed, 2 skipped** |
| Unit-Tests | **2103 passed, 3 skipped** (2 davon pre-existing) |
| `ruff check` / `ruff format --check` | clean |
| Guard-Gegentest | schlägt bei falscher Mindestversion fehl |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten.**
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.25.1...v0.26.0
