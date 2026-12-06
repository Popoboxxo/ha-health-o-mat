"""Guard: the release documentation must not claim releases that never happened.

Why this exists (concrete incident):

`CHANGELOG.md` carried a `## [0.23.1]` entry describing a fix for the stale
frontend cache buster of 0.23.0. That release was never tagged and never
published — the fix actually shipped in 0.24.0. For a while the repository
therefore documented a version users could not install, and its release notes
pointed them at it ("Bitte direkt 0.23.1 installieren"). HACS only distributes
real GitHub releases, so such a pointer is a dead end.

Two things are guarded here:

1. Every `## [x.y.z]` heading in `CHANGELOG.md` must either be a released tag
   or be explicitly marked as not released. A silent third state
   ("documented as if shipped") is what caused the confusion.
2. Every published release should have release notes in `docs/`.
"""

from __future__ import annotations

import os
import re
import subprocess

import pytest

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_CHANGELOG = os.path.join(_REPO_ROOT, "CHANGELOG.md")
_NOTES_DIR = os.path.join(_REPO_ROOT, "docs")

_HEADING_RE = re.compile(r"^## \[(?P<version>[0-9][0-9.]*)\](?P<rest>.*)$", re.M)

# A heading that is a plan, not a shipped release, must SAY so. Case-insensitive
# German/English markers, matched against the heading's own tail.
_NOT_RELEASED_MARKERS = (
    # The heading tail carries the state, e.g. "— nie veröffentlicht".
    # Substring match on purpose: the wording may gain a date or a reason.
    "nie veröffentlicht",
    "nicht veröffentlicht",
    "nicht veroeffentlicht",
    "unveröffentlicht",
    "nie veroeffentlicht",
    "not released",
    "unreleased",
    "geplant",
)


def _parse_version(value: str) -> tuple[int, ...] | None:
    """`x.y[.z]` -> Tupel, oder None für einen nicht vergleichbaren Tag-Namen."""
    parts = value.split(".")
    if not all(part.isdigit() for part in parts) or not parts:
        return None
    return tuple(int(part) for part in parts)


def _version_key_safe(value: str) -> tuple[int, ...]:
    """Sortierschlüssel, der kaputte Tags ans Ende legt statt zu werfen."""
    parsed = _parse_version(value)
    return parsed if parsed is not None else (9999,)


def _changelog_headings() -> list[tuple[str, str]]:
    """(version, heading tail) for every version heading in the changelog."""
    with open(_CHANGELOG, encoding="utf-8") as handle:
        text = handle.read()
    return [(match.group("version"), match.group("rest")) for match in _HEADING_RE.finditer(text)]


def _git_tags() -> set[str]:
    """All tags of this repository (empty set when git is unavailable)."""
    try:
        result = subprocess.run(
            ["git", "tag", "--list", "v*"],
            capture_output=True,
            text=True,
            cwd=_REPO_ROOT,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):  # pragma: no cover - git fehlt
        return set()
    if result.returncode != 0:  # pragma: no cover - kein Repo
        return set()
    return {line.strip().lstrip("v") for line in result.stdout.split() if line.strip()}


def test_req_hom_139_every_changelog_version_is_tagged_or_marked_unreleased():
    """[REQ-HOM-139] Kein Changelog-Eintrag, der ein nie erschienenes Release vorgibt."""
    tags = _git_tags()
    if not tags:
        pytest.skip("keine Tags verfügbar (kein Git-Checkout)")

    unbacked = []
    for version, heading_tail in _changelog_headings():
        if version in tags:
            continue
        if any(marker in heading_tail.lower() for marker in _NOT_RELEASED_MARKERS):
            continue
        unbacked.append(version)

    assert not unbacked, (
        "Diese Changelog-Versionen haben keinen Tag und sind nicht als "
        f"'nicht veröffentlicht' gekennzeichnet: {unbacked}. Entweder taggen "
        "oder die Überschrift explizit markieren — HACS verteilt nur echte "
        "Releases, ein Eintrag ohne Release ist für Nutzer eine Sackgasse."
    )


def test_req_hom_139_published_releases_have_release_notes():
    """[REQ-HOM-139] Jedes getaggte Release hat eine Notes-Datei.

    Geprüft wird nur, was auch als Release dokumentiert ist: ein Tag, den der
    Changelog nicht als Release führt, ist kein Release. So bleibt der Test
    unabhängig von zufälligen lokalen Tags und prüft den echten Vertrag.

    Ausnahme sind Releases vor Einführung der Konvention (vor 0.23.0).

    Grenze: „getaggt" wird lokal geprüft, „veröffentlicht" über den Changelog.
    Ein Tag ohne GitHub-Release fällt hier also nicht auf — dafür gibt es die
    Gegenprobe auf der anderen Seite (Changelog-Eintrag ohne Tag).
    """
    tags = _git_tags()
    if not tags:
        pytest.skip("keine Tags verfügbar (kein Git-Checkout)")

    documented_versions = {version for version, _ in _changelog_headings()}
    missing = []
    for version in sorted(tags, key=_version_key_safe):
        parts = _parse_version(version)
        if parts is None:
            # A tag that is not x.y.z cannot be compared and must not abort the
            # guard with a ValueError; report it so a typo'd tag is visible.
            missing.append(f"{version} (kein x.y.z-Tag)")
            continue
        if parts < (0, 23, 0):  # Konvention erst ab 0.23.0
            continue
        if version not in documented_versions:
            continue
        if not os.path.isfile(os.path.join(_NOTES_DIR, f"RELEASE-NOTES-{version}.md")):
            missing.append(version)

    assert not missing, f"Releases ohne docs/RELEASE-NOTES-<version>.md: {missing}"
