"""The Claude plugin starts the server the way Anthropic's directory accepts."""

import copy
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
from librus_python_api.exceptions import ErrorKind

from librus_mcp.config import AppConfig, load_config
from librus_mcp.server import create_server
from tests_native.test_config import config_data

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
PYPI = {"registry": "https://pypi.org/simple"}
RELEASE = {
    "anyio": {"name": "anyio", "version": "4.0.0", "source": PYPI, "wheels": [{"hash": "a"}]},
}
PINNED = {
    "librus-mcp-plugin": {"name": "librus-mcp-plugin", "version": "1.0.0"},
    "librus-mcp": {
        "name": "librus-mcp",
        "version": "1.0.0",
        "source": PYPI,
        "wheels": [{"hash": "m"}],
    },
    "anyio": {"name": "anyio", "version": "4.0.0", "source": PYPI, "wheels": [{"hash": "a"}]},
}


def _json(relative: str) -> dict:
    return json.loads((PLUGIN / relative).read_text(encoding="utf-8"))


def _toml(path: Path) -> dict:
    with path.open("rb") as file:
        return tomllib.load(file)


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
    options = _json(".claude-plugin/plugin.json")["userConfig"]
    env = _json(".mcp.json")["mcpServers"]["librus"]["env"]
    for value in env.values():
        reference = re.fullmatch(r"\$\{user_config\.(\w+)\}", value)
        if reference:
            assert reference.group(1) in options
    assert env["LIBRUS_USERNAME"] == "${user_config.username}"
    assert env["LIBRUS_PASSWORD"] == "${user_config.password}"
    assert options["username"]["sensitive"] and options["password"]["sensitive"]


@pytest.mark.parametrize("allowed", [False, True])
def test_sending_is_on_only_when_the_plugin_option_is_ticked(allowed, tmp_path, monkeypatch):
    """Claude Code renders a boolean option as true or false inside the env string."""
    option = _json(".claude-plugin/plugin.json")["userConfig"]["allow_sending"]
    assert option["type"] == "boolean" and option["default"] is False
    assert not option.get("sensitive")
    values = {
        "username": "fixture-login",
        "password": "fixture-only",  # pragma: allowlist secret - fixture only
        "alias": "librus",
        "allow_sending": json.dumps(allowed),
    }
    for name in [name for name in os.environ if name.startswith("LIBRUS_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("LIBRUS_CONTEXT_KEY", config_data()["context_key"])
    for name, value in _json(".mcp.json")["mcpServers"]["librus"]["env"].items():
        rendered = re.sub(r"\$\{user_config\.(\w+)\}", lambda key: values[key[1]], value)
        monkeypatch.setenv(name, rendered)
    assert load_config().features.send_message is allowed


def test_plugin_project_pins_one_release_without_tool_tables():
    """The directory refuses `[tool]` and `[build-system]` in a plugin's pyproject.toml."""
    project = _toml(PLUGIN / "pyproject.toml")
    version = _json(".claude-plugin/plugin.json")["version"]
    assert set(project) == {"project"}
    assert f"librus-mcp=={version}" in project["project"]["dependencies"]
    assert project["project"]["requires-python"] == "==3.14.*"


@pytest.fixture
def pinned_plugin(tmp_path):
    """A copy of the plugin; CI fetches the release tag it pins (ci.yml) and reaches PyPI."""
    if not os.environ.get("PLUGIN_TAG_REQUIRED"):
        pytest.skip("needs the release tag and PyPI: set PLUGIN_TAG_REQUIRED=1")
    return Path(shutil.copytree(PLUGIN, tmp_path / "plugin"))


def test_plugin_files_are_what_the_script_writes_for_their_release(pinned_plugin):
    """The escalation policy lets a re-pin merge without the owner because of this check."""
    _build_plugin().check_generated(pinned_plugin)


@pytest.mark.parametrize(
    ("name", "pattern", "replacement"),
    [
        (".claude-plugin/plugin.json", r'"version": ', '"version":  '),
        ("pyproject.toml", r'    "anyio==.*\n', ""),
        ("pyproject.toml", r"\Z", "\n[tool.uv]\n"),
        ("uv.lock", r"^sdist = .*librus_mcp-.*\n", ""),
        ("uv.lock", r"(/librus_mcp-.*\.whl\", hash = \"sha256:)....", r"\g<1>0000"),
        ("uv.lock", r'    \{ name = "librus-python-api" \},\n', ""),
        ("uv.lock", r"https://files\.pythonhosted\.org(/.*/anyio-)", r"https://example.org\1"),
    ],
    ids=["manifest", "pin", "tool-table", "sdist", "own-hash", "dependency", "file-url"],
)
def test_a_hand_edit_in_a_generated_plugin_file_is_refused(
    name, pattern, replacement, pinned_plugin
):
    module = _build_plugin()
    path = pinned_plugin / name
    text, edits = re.subn(
        pattern, replacement, path.read_text(encoding="utf-8"), count=1, flags=re.MULTILINE
    )
    assert edits == 1
    path.write_text(text, encoding="utf-8")
    with pytest.raises(module.PluginError, match=rf"writes: {re.escape(name)}$"):
        module.check_generated(pinned_plugin)


def test_files_uploaded_after_the_release_are_not_compared(pinned_plugin):
    """With our wheel dated 2020, a comparison that sees only older files cannot find it."""
    path = pinned_plugin / "uv.lock"
    text, edits = re.subn(
        r'(/librus_mcp-.*\.whl".*upload-time = ")\d{4}',
        r"\g<1>2020",
        path.read_text(encoding="utf-8"),
    )
    assert edits == 1
    path.write_text(text, encoding="utf-8")
    with pytest.raises(subprocess.CalledProcessError):
        _build_plugin().check_generated(pinned_plugin)


def test_a_qualified_plugin_lock_passes():
    _build_plugin().check_lock("1.0.0", PINNED, RELEASE)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda lock: lock["librus-mcp"].update(version="0.9.0"), "does not pin librus-mcp 1.0.0"),
        (lambda lock: lock["anyio"].update(version="4.1.0"), "anyio 4.1.0 differs"),
        (lambda lock: lock["anyio"]["wheels"].append({"hash": "x"}), "did not qualify"),
        (lambda lock: lock["anyio"].update(wheels=[]), "anyio has no PyPI wheel"),
        (lambda lock: lock["anyio"].update(source={"registry": "https://mirror"}), "no PyPI"),
        (
            lambda lock: lock.update(idna={**lock["anyio"], "name": "idna"}),
            "idna is not in the release lock",
        ),
    ],
)
def test_a_plugin_lock_the_release_did_not_qualify_is_refused(change, reason):
    module = _build_plugin()
    lock = copy.deepcopy(PINNED)
    change(lock)
    with pytest.raises(module.PluginError, match=reason):
        module.check_lock("1.0.0", lock, RELEASE)


def _schema_words(schema, words, *, properties):
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key in {"properties", "$defs"} and isinstance(value, dict) and properties:
                words.update(value)
            elif key == "enum":
                words.update(item for item in value if isinstance(item, str))
            _schema_words(value, words, properties=properties)
    elif isinstance(schema, list):
        for value in schema:
            _schema_words(value, words, properties=properties)
    return words


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "skill", sorted(PLUGIN.glob("skills/*/SKILL.md")), ids=lambda p: p.parent.name
)
async def test_plugin_skills_name_only_tools_inputs_and_fields_the_catalog_has(skill):
    """A renamed tool, input or field would leave a skill steering agents to a call that fails.

    An input is cited as `tool(input)` and checked against that tool's input schema;
    any other name must be a tool, or a field or enum value of a tool the skill cites.
    """
    server = create_server(
        AppConfig.model_validate(config_data() | {"features": {"send_message": True}})
    )
    tools = {tool.name: tool for tool in await server.list_tools()}
    text = skill.read_text(encoding="utf-8")
    frontmatter = re.match(r"---\nname: (?P<name>[a-z-]+)\ndescription: .+\n---\n", text)
    assert frontmatter and frontmatter["name"] == skill.parent.name
    spans = re.findall(r"`([^`]+)`", text)
    inputs = [re.fullmatch(r"(\w+)\(([\w, ]+)\)", span) for span in spans]
    for call in filter(None, inputs):
        assert call[1] in tools, call[0]
        accepted = tools[call[1]].input_schema["properties"]
        assert set(call[2].replace(" ", "").split(",")) <= set(accepted), call[0]
    plain = [span for span, call in zip(spans, inputs, strict=True) if call is None]
    words = {word for span in plain for word in re.findall(r"\b[a-z]+(?:_[a-z]+)*\b", span)}
    cited = (words | {call[1] for call in filter(None, inputs)}) & set(tools)
    assert cited
    known = set(tools)
    for name in cited:
        _schema_words(tools[name].output_schema, known, properties=True)
        _schema_words(tools[name].input_schema, known, properties=False)
    assert words <= known, sorted(words - known)
    codes = {code for span in plain for code in re.findall(r"\b[A-Z]+(?:_[A-Z]+)+\b", span)}
    assert codes <= {kind.name for kind in ErrorKind}, sorted(codes)
