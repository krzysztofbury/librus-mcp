"""Every place that installs uv pins the minimum version pyproject.toml requires."""

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "pyproject.toml"
WORKFLOWS = ROOT / ".github/workflows"
DOCKERFILE = ROOT / "Dockerfile"


@pytest.fixture
def required_uv():
    if not (PROJECT.exists() and WORKFLOWS.is_dir() and DOCKERFILE.exists()):
        pytest.skip("source checkout only")
    pin = tomllib.loads(PROJECT.read_text(encoding="utf-8"))["tool"]["uv"]["required-version"]
    assert re.fullmatch(r">=\d+\.\d+\.\d+", pin), (
        "required-version must set a lower bound (>=X.Y.Z) so external builders on newer uv work"
    )
    return pin.removeprefix(">=")


def setup_uv_versions():
    yaml = pytest.importorskip("yaml")
    for path in sorted(WORKFLOWS.glob("*.yml")):
        workflow = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        for job_name, job in workflow["jobs"].items():
            for step in job.get("steps", []):
                if step.get("uses", "").startswith("astral-sh/setup-uv@"):
                    version = step.get("with", {}).get("version")
                    yield f"{path.name}:{job_name}:{step.get('name', '')}", version


def test_every_workflow_installs_the_required_uv(required_uv):
    installs = dict(setup_uv_versions())
    assert installs, "no astral-sh/setup-uv step found"
    assert {step: version for step, version in installs.items() if version != required_uv} == {}


def test_the_image_builds_with_the_required_uv(required_uv):
    tags = re.findall(r"ghcr\.io/astral-sh/uv:([^@\s]+)", DOCKERFILE.read_text(encoding="utf-8"))
    assert tags == [required_uv]
