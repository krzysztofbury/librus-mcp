"""The Claude plugin starts the server the way Anthropic's directory accepts."""

import importlib.util
import json
import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"

pytestmark = pytest.mark.skipif(not PLUGIN.exists(), reason="source checkout only")

DIRECTORY_UV_RUN = [
    "run",
    "--directory",
    "${CLAUDE_PLUGIN_ROOT}",
    "--project",
    "${CLAUDE_PLUGIN_ROOT}",
    "--frozen",
    "--isolated",
    "--no-dev",
    "--no-build",
    "--no-config",
    "--no-python-downloads",
    "${CLAUDE_PLUGIN_ROOT}/server.py",
]


def _json(relative: str) -> dict:
    return json.loads((PLUGIN / relative).read_text(encoding="utf-8"))


def _toml(path: Path) -> dict:
    with path.open("rb") as file:
        return tomllib.load(file)


def _locked(path: Path) -> dict[str, dict]:
    return {package["name"]: package for package in _toml(path)["package"]}


def _build_plugin():
    spec = importlib.util.spec_from_file_location("build_plugin", ROOT / "scripts/build_plugin.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_server_starts_from_the_plugin_lock_as_the_directory_requires():
    """The directory blocks `uvx` and any other launcher form for Python plugins."""
    server = _json(".mcp.json")["mcpServers"]["librus"]
    assert server["command"] == "uv"
    assert server["args"] == DIRECTORY_UV_RUN
    assert (PLUGIN / "server.py").is_file()


def test_the_login_reaches_the_server_only_from_sensitive_plugin_settings():
    manifest = _json(".claude-plugin/plugin.json")
    env = _json(".mcp.json")["mcpServers"]["librus"]["env"]
    options = manifest["userConfig"]
    referenced = {
        re.fullmatch(r"\$\{user_config\.(\w+)\}", value).group(1) for value in env.values()
    }
    assert referenced <= options.keys()
    assert env["LIBRUS_USERNAME"] == "${user_config.username}"
    assert env["LIBRUS_PASSWORD"] == "${user_config.password}"
    assert options["username"]["sensitive"] and options["password"]["sensitive"]


def test_plugin_project_pins_one_published_release_without_tool_tables():
    """The directory refuses `[tool]` and `[build-system]` in a plugin's pyproject.toml."""
    project = _toml(PLUGIN / "pyproject.toml")
    version = _json(".claude-plugin/plugin.json")["version"]
    assert set(project) == {"project"}
    assert f"librus-mcp=={version}" in project["project"]["dependencies"]
    assert project["project"]["requires-python"] == "==3.14.*"
    locked = _locked(PLUGIN / "uv.lock")
    assert locked["librus-mcp"]["version"] == version
    assert all(
        package.get("wheels") for name, package in locked.items() if name != "librus-mcp-plugin"
    )


def test_plugin_lock_matches_the_qualified_lock_of_its_release():
    """Between a version bump and the post-release re-pin the plugin still names the last release."""
    version = _json(".claude-plugin/plugin.json")["version"]
    if _toml(ROOT / "pyproject.toml")["project"]["version"] != version:
        pytest.skip("plugin is re-pinned after this version reaches PyPI")
    _build_plugin().check_lock(version)


def test_a_drifted_plugin_lock_is_refused(tmp_path, monkeypatch):
    module = _build_plugin()
    (tmp_path / "plugin").mkdir()
    (tmp_path / "uv.lock").write_text('[[package]]\nname = "anyio"\nversion = "4.0.0"\n')
    (tmp_path / "plugin" / "uv.lock").write_text(
        '[[package]]\nname = "librus-mcp"\nversion = "1.0.0"\nwheels = [{ url = "w" }]\n'
        '[[package]]\nname = "anyio"\nversion = "4.1.0"\nwheels = [{ url = "w" }]\n'
    )
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "PLUGIN", tmp_path / "plugin")
    with pytest.raises(module.PluginError, match="anyio"):
        module.check_lock("1.0.0")
