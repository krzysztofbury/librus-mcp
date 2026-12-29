#!/usr/bin/env python3
"""Pin the Claude plugin to a published librus-mcp release.

Anthropic's directory runs Python plugins only through `uv run --frozen` from a
lock inside the plugin folder, and refuses `[tool]` tables there. So the plugin
project lists librus-mcp and the runtime closure that the release tag's uv.lock
qualified as exact pins, and its own lock must hold those versions and files.
Run it after the release is on PyPI, since the lock needs the published wheel.
"""

import argparse
import json
import re
import subprocess
import tempfile
import tomllib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
MANIFEST = ".claude-plugin/plugin.json"
PYPI = "https://pypi.org/simple"
PYPI_FILES = "https://files.pythonhosted.org/"
OWN = {"librus-mcp", "librus-mcp-plugin"}


class PluginError(RuntimeError):
    """The plugin cannot be pinned from these inputs."""


def _at_tag(version: str, path: str) -> str:
    # Why: `--check` reads the version from a pull request, and git resolves far more than tags.
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise PluginError(f"not a release version: {version!r}")
    shown = subprocess.run(
        ["git", "show", f"v{version}:{path}"], cwd=ROOT, capture_output=True, text=True
    )
    if shown.returncode != 0:
        raise PluginError(f"cannot read {path} at tag v{version}: {shown.stderr.strip()}")
    return shown.stdout


def qualified_lock(version: str) -> dict[str, dict[str, Any]]:
    """The release's uv.lock, not main's, which Dependabot moves between releases."""
    return {
        package["name"]: package
        for package in tomllib.loads(_at_tag(version, "uv.lock"))["package"]
    }


def qualified_pins(version: str) -> list[str]:
    with tempfile.TemporaryDirectory() as temporary:
        stage = Path(temporary)
        for name in ("pyproject.toml", "uv.lock"):
            (stage / name).write_text(_at_tag(version, name), encoding="utf-8")
        exported = subprocess.run(
            ["uv", "export", "--frozen", "--no-dev", "--no-emit-project", "--no-hashes"]
            + ["--no-annotate", "--no-header", "--format", "requirements-txt", "--no-config"],
            cwd=stage,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    return [line.strip() for line in exported.splitlines() if line.strip()]


def plugin_pyproject(version: str, pins: list[str]) -> str:
    dependencies = "".join(f"\n    {json.dumps(pin)}," for pin in [f"librus-mcp=={version}", *pins])
    return f"""[project]
name = "librus-mcp-plugin"
version = {json.dumps(version)}
requires-python = "==3.14.*"
dependencies = [{dependencies}
]
"""


def _files(package: dict[str, Any]) -> list[dict[str, Any]]:
    return [*package.get("wheels", []), *([package["sdist"]] if "sdist" in package else [])]


def _hashes(package: dict[str, Any]) -> set[str]:
    return {file["hash"] for file in _files(package)}


def check_lock(
    version: str, plugin: dict[str, dict[str, Any]], qualified: dict[str, dict[str, Any]]
) -> None:
    if plugin.get("librus-mcp", {}).get("version") != version:
        raise PluginError(f"plugin lock does not pin librus-mcp {version}")
    problems = []
    for name, package in sorted(plugin.items()):
        if name == "librus-mcp-plugin":
            continue
        if package.get("source", {}).get("registry") != PYPI or not package.get("wheels"):
            problems.append(f"{name} has no PyPI wheel")
        if not all(file.get("url", "").startswith(PYPI_FILES) for file in _files(package)):
            problems.append(f"{name} has files outside {PYPI_FILES}")
        if name in OWN:
            continue
        release = qualified.get(name)
        if release is None:
            problems.append(f"{name} is not in the release lock")
        elif release["version"] != package["version"]:
            problems.append(f"{name} {package['version']} differs from {release['version']}")
        elif not _hashes(package) <= _hashes(release):
            problems.append(f"{name} has files the release lock did not qualify")
    if problems:
        raise PluginError("; ".join(problems))


def _packages(lock: str) -> dict[str, dict[str, Any]]:
    return {package["name"]: package for package in tomllib.loads(lock)["package"]}


def _fresh_lock(pyproject: str, uploaded_before: str | None) -> str:
    limit = ["--exclude-newer", uploaded_before] if uploaded_before else []
    with tempfile.TemporaryDirectory() as stage:
        (Path(stage) / "pyproject.toml").write_text(pyproject, encoding="utf-8")
        # Why: CI restores uv's cache from earlier runs, which could have tampered with it.
        subprocess.run(
            ["uv", "lock", "--quiet", "--no-cache", "--no-config", "--no-build"]
            + ["--directory", stage, *limit],
            check=True,
        )
        lock = (Path(stage) / "uv.lock").read_text(encoding="utf-8")
    if uploaded_before:
        lock = re.sub(r"^\[options\]\n(?:.+\n)+\n", "", lock, count=1, flags=re.MULTILINE)
    return lock


def generated_files(
    version: str, manifest: str, uploaded_before: str | None = None
) -> dict[str, str]:
    """The plugin files a pin writes. The lock never starts from the committed one."""
    pyproject = plugin_pyproject(version, qualified_pins(version))
    lock = _fresh_lock(pyproject, uploaded_before)
    check_lock(version, _packages(lock), qualified_lock(version))
    return {
        MANIFEST: json.dumps(
            json.loads(manifest) | {"version": version}, indent=2, ensure_ascii=False
        )
        + "\n",
        "pyproject.toml": pyproject,
        "uv.lock": lock,
    }


def _upload_limit(lock: dict[str, dict[str, Any]]) -> str:
    """An hour after our wheel, so a file PyPI gets later for a pinned version is no difference."""
    uploaded = datetime.fromisoformat(lock["librus-mcp"]["wheels"][0]["upload-time"])
    return (uploaded + timedelta(hours=1)).isoformat()


def check_generated(plugin: Path = PLUGIN) -> None:
    """Refuse plugin files that differ from what `pin` writes for the version they name.

    The manifest's other fields are written by hand, so an edit there is not seen.
    """
    committed = {
        name: (plugin / name).read_text(encoding="utf-8", newline="")
        for name in (MANIFEST, "pyproject.toml", "uv.lock")
    }
    version = json.loads(committed[MANIFEST])["version"]
    lock = _packages(committed["uv.lock"])
    check_lock(version, lock, qualified_lock(version))
    expected = generated_files(version, committed[MANIFEST], _upload_limit(lock))
    edited = [name for name, text in expected.items() if committed[name] != text]
    if edited:
        raise PluginError(f"not what build_plugin.py {version} writes: {', '.join(edited)}")


def pin(version: str) -> None:
    manifest = (PLUGIN / MANIFEST).read_text(encoding="utf-8")
    for name, text in generated_files(version, manifest).items():
        (PLUGIN / name).write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "version", nargs="?", help="a librus-mcp release already tagged and on PyPI"
    )
    action.add_argument(
        "--check", action="store_true", help="compare the committed files and write nothing"
    )
    arguments = parser.parse_args()
    try:
        if arguments.check:
            check_generated(PLUGIN)
            print("plugin files are what this script writes")
            return
        pin(arguments.version)
    except (PluginError, subprocess.CalledProcessError) as error:
        raise SystemExit(
            f"plugin {'check' if arguments.check else 'pin'} failed: {error}"
        ) from None
    print(f"plugin pinned to librus-mcp {arguments.version}")


if __name__ == "__main__":
    main()
