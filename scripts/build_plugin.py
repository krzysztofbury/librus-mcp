#!/usr/bin/env python3
"""Pin the Claude plugin to a published librus-mcp release.

Anthropic's directory runs Python plugins only through `uv run --frozen` from a
lock inside the plugin folder, and refuses `[tool]` tables there. So the plugin
project lists librus-mcp and the qualified runtime closure from uv.lock as
exact pins, and its own lock must resolve to those same versions. Run it after
the release is on PyPI, since the lock needs the published wheel.
"""

import argparse
import json
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"


class PluginError(RuntimeError):
    """The plugin cannot be pinned from these inputs."""


def qualified_pins() -> list[str]:
    exported = subprocess.run(
        ["uv", "export", "--frozen", "--no-dev", "--no-emit-project", "--no-hashes"]
        + ["--no-annotate", "--no-header", "--format", "requirements-txt"],
        cwd=ROOT,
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


def locked(lock_file: Path) -> dict[str, dict]:
    with lock_file.open("rb") as file:
        return {package["name"]: package for package in tomllib.load(file)["package"]}


def check_lock(version: str) -> None:
    project = locked(ROOT / "uv.lock")
    plugin = locked(PLUGIN / "uv.lock")
    if plugin.get("librus-mcp", {}).get("version") != version:
        raise PluginError(f"plugin lock does not pin librus-mcp {version}")
    drift = sorted(
        name
        for name, package in plugin.items()
        if name in project and project[name]["version"] != package["version"]
    )
    if drift:
        raise PluginError("plugin lock differs from uv.lock for " + ", ".join(drift))
    no_wheel = sorted(
        name
        for name, package in plugin.items()
        if name != "librus-mcp-plugin" and not package.get("wheels")
    )
    if no_wheel:
        raise PluginError("no PyPI wheel locked for " + ", ".join(no_wheel))


def pin(version: str) -> None:
    with (ROOT / "pyproject.toml").open("rb") as file:
        project_version = tomllib.load(file)["project"]["version"]
    if project_version != version:
        raise PluginError(f"uv.lock qualifies {project_version}, not {version}")
    manifest_path = PLUGIN / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["version"] = version
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (PLUGIN / "pyproject.toml").write_text(plugin_pyproject(version, qualified_pins()))
    subprocess.run(["uv", "lock", "--quiet", "--no-config", "--directory", str(PLUGIN)], check=True)
    check_lock(version)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="a librus-mcp version already published on PyPI")
    arguments = parser.parse_args()
    try:
        pin(arguments.version)
    except (PluginError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"plugin pin failed: {error}") from None
    print(f"plugin pinned to librus-mcp {arguments.version}")


if __name__ == "__main__":
    main()
