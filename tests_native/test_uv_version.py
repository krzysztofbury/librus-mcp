"""Every place that installs uv pins one version, at or above the pyproject.toml floor."""

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "pyproject.toml"
WORKFLOWS = ROOT / ".github/workflows"
DOCKERFILE = ROOT / "Dockerfile"
# Why: Dependabot locks with its own uv and refuses a floor above it; raise this with its image only.
DEPENDABOT_UV = "0.13.7"


@pytest.fixture
def uv_floor():
    if not (PROJECT.exists() and WORKFLOWS.is_dir() and DOCKERFILE.exists()):
        pytest.skip("source checkout only")
    pin = tomllib.loads(PROJECT.read_text(encoding="utf-8"))["tool"]["uv"]["required-version"]
    assert re.fullmatch(r">=\d+\.\d+\.\d+", pin), (
        "required-version must set a lower bound (>=X.Y.Z) so external builders on newer uv work"
    )
    return parse(pin.removeprefix(">="))


def parse(version):
    return tuple(int(part) for part in version.split("."))


def image_uv():
    [tag] = re.findall(r"ghcr\.io/astral-sh/uv:([^@\s]+)", DOCKERFILE.read_text(encoding="utf-8"))
    return tag


def setup_uv_versions():
    yaml = pytest.importorskip("yaml")
    for path in sorted(WORKFLOWS.glob("*.yml")):
        workflow = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        for job_name, job in workflow["jobs"].items():
            for step in job.get("steps", []):
                if step.get("uses", "").startswith("astral-sh/setup-uv@"):
                    version = step.get("with", {}).get("version")
                    yield f"{path.name}:{job_name}:{step.get('name', '')}", version


@pytest.mark.usefixtures("uv_floor")
def test_every_workflow_installs_the_uv_the_image_builds_with():
    installs = dict(setup_uv_versions())
    assert installs, "no astral-sh/setup-uv step found"
    assert {step: version for step, version in installs.items() if version != image_uv()} == {}


def test_the_pinned_uv_meets_the_required_floor(uv_floor):
    assert parse(image_uv()) >= uv_floor


def test_the_floor_admits_the_uv_dependabot_runs(uv_floor):
    assert uv_floor <= parse(DEPENDABOT_UV)
