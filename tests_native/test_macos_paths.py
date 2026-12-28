"""Only a change the macOS job cannot test gets its required check without a Mac."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

CI = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
# Why: installed-artifact jobs run a copy of the tests without `.github/`.
pytestmark = pytest.mark.skipif(not CI.exists(), reason="source checkout only")
needs_shell = pytest.mark.skipif(
    sys.platform == "win32" or not (shutil.which("bash") and shutil.which("git")),
    reason="needs bash and git",
)
NO_MAC = "matrix.os == 'macos-latest' && needs.changes.outputs.macos == 'skip'"
NEEDS_MAC = "env.NO_MAC_NEEDED != 'true'"
WINDOWS_ONLY = "runner.os == 'Windows'"
OWN_CONDITIONS = {
    "Exclude workspace and temp folders from Windows Defender": WINDOWS_ONLY,
    "Create a ReFS Dev Drive for the Windows configuration tests": WINDOWS_ONLY,
    "Verify the MCP Bundle installs and starts as a host runs it": (
        f"matrix.os != 'windows-11-arm' && {NEEDS_MAC}"
    ),
}
LISTED = [
    "plugin/uv.lock",
    "plugin/.claude-plugin/plugin.json",
    ".agents/escalation.md",
    "AGENTS.md",
    "DISTRIBUTION.md",
    "NATIVE_TEST_PLAN.md",
    "CHANGELOG.md",
]


def jobs() -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.load(CI.read_text(), Loader=yaml.BaseLoader)["jobs"]
    return loaded


def git(repository: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *arguments],
        cwd=repository,
        env={
            **os.environ,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        },
        check=True,
        capture_output=True,
    )


def write(repository: Path, path: str, text: str) -> None:
    target = repository / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)


@pytest.fixture
def pull_request(tmp_path: Path) -> Path:
    """A repository on a pull request branch, while its base has moved on."""
    repository = tmp_path / "repository"
    repository.mkdir()
    git(repository, "init", "--quiet", "--initial-branch=main")
    write(repository, "src/module.py", "fixture source\n" * 20)
    write(repository, "AGENTS.md", "fixture rules\n")
    git(repository, "add", ".")
    git(repository, "commit", "--quiet", "--message=base")
    git(repository, "switch", "--quiet", "--create=change")
    git(repository, "switch", "--quiet", "main")
    write(repository, "docs/merged_meanwhile.md", "fixture\n")
    git(repository, "add", ".")
    git(repository, "commit", "--quiet", "--message=another change")
    git(repository, "switch", "--quiet", "change")
    return repository


def commit_and_merge(repository: Path) -> None:
    git(repository, "add", "--all")
    git(repository, "commit", "--quiet", "--allow-empty", "--message=change")
    git(repository, "switch", "--quiet", "main")
    git(repository, "merge", "--quiet", "--no-ff", "--message=merge", "change")


def decide(repository: Path) -> str:
    (step,) = [step for step in jobs()["changes"]["steps"] if step.get("id") == "decide"]
    output = repository.parent / "output"
    subprocess.run(
        ["bash", "-c", step["run"]],
        cwd=repository,
        env={**os.environ, "GITHUB_OUTPUT": str(output)},
        check=True,
        capture_output=True,
    )
    return output.read_text()


@needs_shell
@pytest.mark.parametrize(
    ("changed", "decision"),
    [
        pytest.param(LISTED, "skip", id="only-listed-files"),
        *(pytest.param([path], "skip", id=path) for path in LISTED),
        pytest.param([*LISTED, "src/new.py"], "run", id="one-unlisted-file"),
        pytest.param(["README.md", "plugin/uv.lock"], "run", id="unlisted-before-listed"),
        pytest.param(["README.md"], "run", id="unlisted-document"),
        pytest.param(["src/AGENTS.md"], "run", id="listed-name-in-another-folder"),
        pytest.param(["src/plugin/uv.lock"], "run", id="listed-folder-deeper"),
        pytest.param(["plugin.py"], "run", id="listed-folder-as-prefix"),
        pytest.param([], "run", id="no-files"),
    ],
)
def test_only_listed_files_need_no_mac(
    pull_request: Path, changed: list[str], decision: str
) -> None:
    for path in changed:
        write(pull_request, path, "changed fixture\n")
    commit_and_merge(pull_request)
    assert decide(pull_request) == f"macos={decision}\n"


@needs_shell
def test_a_file_renamed_into_a_listed_folder_needs_a_mac(pull_request: Path) -> None:
    (pull_request / "plugin").mkdir()
    git(pull_request, "mv", "src/module.py", "plugin/module.py")
    commit_and_merge(pull_request)
    assert decide(pull_request) == "macos=run\n"


@needs_shell
def test_an_unreadable_list_needs_a_mac(pull_request: Path, tmp_path: Path) -> None:
    write(pull_request, "AGENTS.md", "changed fixture\n")
    commit_and_merge(pull_request)
    shallow = tmp_path / "shallow"
    git(tmp_path, "clone", "--quiet", "--depth=1", pull_request.as_uri(), str(shallow))
    assert decide(shallow) == "macos=run\n"


@needs_shell
def test_a_checkout_that_is_no_merge_commit_needs_a_mac(pull_request: Path) -> None:
    write(pull_request, "AGENTS.md", "changed fixture\n")
    git(pull_request, "commit", "--quiet", "--all", "--message=change")
    assert decide(pull_request) == "macos=run\n"


@needs_shell
def test_a_failing_diff_needs_a_mac(
    pull_request: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(pull_request, "AGENTS.md", "changed fixture\n")
    commit_and_merge(pull_request)
    stub = tmp_path / "bin" / "git"
    stub.parent.mkdir()
    stub.write_text(
        '#!/bin/sh\ncase " $* " in *" diff "*) echo AGENTS.md; exit 128 ;; esac\n'
        f'exec "{shutil.which("git")}" "$@"\n'
    )
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{stub.parent}{os.pathsep}{os.environ['PATH']}")
    assert decide(pull_request) == "macos=run\n"


@needs_shell
def test_the_checkout_is_deep_enough_to_read_the_list(pull_request: Path, tmp_path: Path) -> None:
    write(pull_request, "AGENTS.md", "changed fixture\n")
    commit_and_merge(pull_request)
    checkout = jobs()["changes"]["steps"][0]
    assert checkout["uses"].startswith("actions/checkout@")
    action_default = "1"
    depth = checkout["with"].get("fetch-depth", action_default)
    fetched = tmp_path / "fetched"
    git(tmp_path, "clone", "--quiet", f"--depth={depth}", pull_request.as_uri(), str(fetched))
    assert decide(fetched) == "macos=skip\n"


def test_the_decision_reaches_the_wheel_job() -> None:
    changes = jobs()["changes"]
    assert changes["if"] == "github.event_name == 'pull_request'"
    assert changes["outputs"] == {"macos": "${{ steps.decide.outputs.macos }}"}
    assert jobs()["compatibility"]["needs"] == "changes"


def test_the_required_check_reports_with_or_without_a_mac() -> None:
    wheel = jobs()["compatibility"]
    assert wheel["name"] == "Installed wheel (${{ matrix.os }})"
    assert "macos-latest" in wheel["strategy"]["matrix"]["os"]
    assert wheel["if"] == "${{ !cancelled() }}"
    assert wheel["runs-on"] == f"${{{{ {NO_MAC} && 'ubuntu-latest' || matrix.os }}}}"
    assert wheel["env"]["NO_MAC_NEEDED"] == f"${{{{ {NO_MAC} }}}}"


def test_the_stand_in_tests_nothing_and_says_so() -> None:
    report, *others = jobs()["compatibility"]["steps"]
    assert report["if"] == "env.NO_MAC_NEEDED == 'true'"
    assert "No macOS test ran" in report["run"]
    for step in others:
        assert step["if"] == OWN_CONDITIONS.get(step.get("name"), NEEDS_MAC)
