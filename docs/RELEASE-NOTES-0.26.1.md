# v0.26.1 — Release-Doku bereinigt, 0.23.0-Notes adoptiert

## Zusammenfassung

Reine Dokumentations- und Test-Härtung. **Keine Breaking Changes**, kein
Schema-Update, **kein Produktcode geändert**, nichts zu migrieren.

## Was passiert ist

Der seit gestern offene PR #94 zielte auf ein `0.23.1`. Beim Prüfen stellte sich
heraus: **fünf Releases später** hätte ein Merge `manifest.version` auf `0.23.1`
zurückgeschrieben und alle JS-Cache-Buster mit. Das wäre ein Rückfall gewesen,
kein Fix.

Der PR enthielt aber einen echten Wert: die **Release-Notes für 0.23.0**, die in
`docs/` fehlten. Die habe ich übernommen — nach Prüfung gegen den `v0.23.0`-Tag
(41 Labor-Marker, `get_lab_value` vorhanden, wie in den Notes behauptet).
Alles andere aus dem PR ist überholt und wurde verworfen.

## Was bereinigt wurde

`CHANGELOG.md` führte eine **`0.23.1`**, die nie erschienen ist: kein Tag, kein
GitHub-Release. Der Eintrag ist jetzt als „nie veröffentlicht" gekennzeichnet,
mit dem Hinweis, dass der Fix mit **0.24.0** ausgeliefert wurde.

Die 0.23.0-Notes verwiesen auf „bitte direkt `0.23.1` installieren" — ein
Release, das HACS nie anbieten konnte. Sie zeigen jetzt auf `0.24.0`.

## Neue Guards

`tests/test_release_docs.py` (2 Tests):

| Guard | Prüft |
|---|---|
| Changelog ↔ Tags | jede Changelog-Version ist getaggt **oder** explizit als nicht veröffentlicht markiert |
| Release ↔ Notes | jede dokumentierte Release-Version hat eine `docs/RELEASE-NOTES-<version>.md` |

Beide wurden per Gegentest verifiziert: Entfernt man den Marker an `0.23.1`,
schlägt der Guard fehl. Kaputte Tag-Namen führen zu einer Meldung statt zu einem
`ValueError`-Absturz.

## Warum das zählt

Ein Changelog-Eintrag ohne Release ist für Nutzer eine Sackgasse: HACS verteilt
ausschließlich echte GitHub-Releases. Wer der Doku folgt und nach `0.23.1`
sucht, findet nichts — und weiß nicht, ob er betroffen ist oder nicht.

## Verifikation

| Prüfung | Ergebnis |
|---|---|
| Unit-/JS-Tests | **2105 passed, 3 skipped** |
| `ruff check` / `ruff format --check` | clean |
| Guard-Gegentest | schlägt ohne den Marker fehl (verifiziert) |
| Notes-Inhalt 0.23.0 | gegen `v0.23.0` verifiziert (41 Marker, `get_lab_value`) |

## Upgrade

1. Update über HACS installieren.
2. **Home Assistant neu starten** (Frontend-JS-Cache).
3. Es gibt nichts zu migrieren.

## Vollständiger Changelog

https://github.com/Popoboxxo/ha-health-o-mat/compare/v0.26.0...v0.26.1
