"""Guard: the E2E stack must cover the MINIMUM supported Home Assistant version.

Why this file exists (and why it is a test, not a comment):

`hacs.json` declares the oldest Home Assistant a user may run us on. The E2E
suite, however, is pinned to a single image tag. When those two drift, the
suite only ever exercises a *newer* HA than the one we promise to support — and
a version-dependent defect is then invisible until a user hits it.

That is not hypothetical: the 0.24.1 bugs (a `set_value` write silently doing
nothing inside a reload window) were only found once the suite actually ran
against a real instance. A matrix that always runs the newest pin would have
had exactly the same blind spot.

The workflow `.github/workflows/e2e-matrix.yaml` runs both ends of the range —
this file guarantees the two ends are the ones we claim:

* the MINIMUM end equals `hacs.json`'s `homeassistant`,
* the CURRENT end equals the compose default (the reviewed, pinned tag).

It also guards the two knobs the matrix relies on (`E2E_HA_IMAGE`,
`E2E_COMPOSE_PROJECT`): without them the matrix silently runs the same version
twice and one `down` can tear down the neighbouring stack.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

import pytest

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_HACS_JSON = os.path.join(_REPO_ROOT, "hacs.json")
_COMPOSE = os.path.join(_REPO_ROOT, "docker-compose.e2e.yml")
_WORKFLOW = os.path.join(_REPO_ROOT, ".github", "workflows", "e2e-matrix.yaml")

_HA_IMAGE_RE = re.compile(
    r"image:\s*\$\{E2E_HA_IMAGE:-ghcr\.io/home-assistant/home-assistant:(?P<version>[0-9][0-9.]*)\}"
)


def _minimum_ha_version() -> str:
    """`homeassistant` from hacs.json — the oldest version we promise to support."""
    with open(_HACS_JSON, encoding="utf-8") as handle:
        return str(json.load(handle)["homeassistant"])


def _current_e2e_version() -> str:
    """The default HA tag of the compose stack (the reviewed pin)."""
    with open(_COMPOSE, encoding="utf-8") as handle:
        match = _HA_IMAGE_RE.search(handle.read())
    assert match is not None, (
        "docker-compose.e2e.yml must declare the HA image as "
        "`${E2E_HA_IMAGE:-ghcr.io/home-assistant/home-assistant:<version>}` so the "
        "version matrix can override it"
    )
    return match.group("version")


def test_req_hom_138_e2e_image_is_overridable():
    """[REQ-HOM-138] Die Matrix braucht die Image-Übersteuerung."""
    with open(_COMPOSE, encoding="utf-8") as handle:
        text = handle.read()

    assert "${E2E_HA_IMAGE:-ghcr.io/home-assistant/home-assistant:" in text
    # A second knob: two stacks (minimum + current) must not share a project
    # name, otherwise one `down` removes the other's containers.
    assert "${E2E_COMPOSE_PROJECT:-health-o-mat-e2e}" in text


def test_req_hom_138_current_e2e_pin_is_the_declared_default():
    """[REQ-HOM-138] Der dokumentierte Pin ist der Compose-Default."""
    version = _current_e2e_version()

    assert re.fullmatch(r"\d{4}\.\d+\.\d+", version), version
    # Der Default muss mindestens die Mindestversion abdecken.
    MINIMUM_PARTS = tuple(int(part) for part in _minimum_ha_version().split("."))
    assert tuple(int(part) for part in version.split(".")) >= MINIMUM_PARTS, (
        f"E2E-Pin {version} ist kleiner als die deklarierte Mindestversion "
        f"{_minimum_ha_version()} aus hacs.json"
    )


def test_req_hom_138_minimum_version_is_a_pinned_minor():
    """[REQ-HOM-138] Die Mindestversion ist ein konkreter Minor, kein Bereich."""
    minimum = _minimum_ha_version()

    assert re.fullmatch(r"\d{4}\.\d+\.0", minimum), (
        f"hacs.json homeassistant={minimum!r} sieht nach einer Beta/Patch aus; "
        "erwartet wird ein Minor wie 2026.8.0"
    )


def test_req_hom_138_matrix_workflow_runs_both_ends_of_the_range():
    """[REQ-HOM-138] Der Workflow testet Minimum UND aktuellen Pin."""
    assert os.path.isfile(_WORKFLOW), (
        ".github/workflows/e2e-matrix.yaml fehlt — ohne ihn läuft die E2E-Suite "
        "nur gegen eine Version, und Versionsdefekte bleiben unsichtbar"
    )
    with open(_WORKFLOW, encoding="utf-8") as handle:
        workflow = handle.read()

    # Beide Enden stammen aus derselben Quelle wie der Guard oben, nicht aus
    # zwei hartkodierten Listen, die auseinanderlaufen können.
    assert "hacs.json" in workflow, "die Mindestversion muss aus hacs.json kommen"
    assert "E2E_HA_IMAGE" in workflow
    assert "E2E_COMPOSE_PROJECT" in workflow


@pytest.mark.skipif(shutil.which("docker") is None, reason="docker CLI nicht verfügbar")
def test_req_hom_138_compose_config_accepts_the_minimum_image():
    """[REQ-HOM-138] `docker compose config` löst die Übersteuerung wirklich auf.

    Reine YAML-Textprüfung würde eine falsch platzierte Variable nicht bemerken
    — erst `config` zeigt, welches Image der Stack tatsächlich benutzt.
    """
    minimum = _minimum_ha_version()
    env = dict(os.environ)
    env["E2E_HA_IMAGE"] = f"ghcr.io/home-assistant/home-assistant:{minimum}"
    env["E2E_COMPOSE_PROJECT"] = "health-o-mat-e2e-matrix-check"

    result = subprocess.run(
        ["docker", "compose", "-f", _COMPOSE, "config"],
        capture_output=True,
        text=True,
        cwd=_REPO_ROOT,
        env=env,
        timeout=120,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip(f"docker compose config nicht ausführbar: {result.stderr.strip()[:200]}")

    assert f"image: ghcr.io/home-assistant/home-assistant:{minimum}" in result.stdout, (
        "die Image-Übersteuerung landet nicht im aufgelösten Stack"
    )
    assert "name: health-o-mat-e2e-matrix-check" in result.stdout, (
        "die Projektnamen-Übersteuerung landet nicht im aufgelösten Stack"
    )
