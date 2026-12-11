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
import subprocess
import tempfile
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
PYPI = "https://pypi.org/simple"
OWN = {"librus-mcp", "librus-mcp-plugin"}


class PluginError(RuntimeError):
    """The plugin cannot be pinned from these inputs."""


def _at_tag(version: str, path: str) -> str:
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
version = "{version}"
requires-python = "==3.14.*"
dependencies = [{dependencies}
]
"""


def _hashes(package: dict[str, Any]) -> set[str]:
    files = [*package.get("wheels", []), *([package["sdist"]] if "sdist" in package else [])]
    return {file["hash"] for file in files}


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


def _locked(path: Path) -> dict[str, dict[str, Any]]:
    with path.open("rb") as file:
        return {package["name"]: package for package in tomllib.load(file)["package"]}


def pin(version: str) -> None:
    manifest_path = PLUGIN / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["version"] = version
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (PLUGIN / "pyproject.toml").write_text(
        plugin_pyproject(version, qualified_pins(version)), encoding="utf-8"
    )
    subprocess.run(["uv", "lock", "--quiet", "--no-config", "--directory", str(PLUGIN)], check=True)
    check_lock(version, _locked(PLUGIN / "uv.lock"), qualified_lock(version))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="a librus-mcp release already tagged and on PyPI")
    arguments = parser.parse_args()
    try:
        pin(arguments.version)
    except (PluginError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"plugin pin failed: {error}") from None
    print(f"plugin pinned to librus-mcp {arguments.version}")


if __name__ == "__main__":
    main()
