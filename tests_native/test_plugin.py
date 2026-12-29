"""The Claude plugin starts the server the way Anthropic's directory accepts."""

import copy
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import tomllib
import zipfile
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
FILES = "https://files.pythonhosted.org/packages/"
ANYIO = {
    "name": "anyio",
    "version": "4.0.0",
    "source": PYPI,
    "wheels": [{"url": f"{FILES}anyio.whl", "hash": "a"}],
}
RELEASE = {"anyio": ANYIO}
PINNED = {
    "librus-mcp-plugin": {"name": "librus-mcp-plugin", "version": "1.0.0"},
    "librus-mcp": {
        "name": "librus-mcp",
        "version": "1.0.0",
        "source": PYPI,
        "sdist": {"url": f"{FILES}librus_mcp.tar.gz", "hash": "s"},
        "wheels": [{"url": f"{FILES}librus_mcp.whl", "hash": "m"}],
    },
    "anyio": ANYIO,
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


def _copy_plugin(folder):
    """Without `.venv`: `uv` may leave one in a checkout, and a test plants its own."""
    ignore = shutil.ignore_patterns(".venv")
    return Path(shutil.copytree(PLUGIN, folder / "plugin", ignore=ignore))


@pytest.fixture
def pinned_plugin(tmp_path):
    """A copy of the plugin; CI fetches the release tag it pins (ci.yml) and reaches PyPI."""
    if not os.environ.get("PLUGIN_TAG_REQUIRED"):
        pytest.skip("needs the release tag and PyPI: set PLUGIN_TAG_REQUIRED=1")
    return _copy_plugin(tmp_path)


def test_a_venv_in_the_checkouts_plugin_folder_stays_out_of_the_copy(
    request, tmp_path, monkeypatch
):
    """`uv` leaves one there, and a test plants its own in the copy."""
    checkout = tmp_path / "checkout"
    (checkout / ".venv/bin").mkdir(parents=True)
    (checkout / ".venv/bin/python").write_text("", encoding="utf-8")
    monkeypatch.setitem(globals(), "PLUGIN", checkout)
    monkeypatch.setenv("PLUGIN_TAG_REQUIRED", "1")
    assert not (request.getfixturevalue("pinned_plugin") / ".venv").exists()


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
        ("uv.lock", r"(https://files\.pythonhosted\.org/)(.*/anyio-)", r"\1other/\2"),
        ("pyproject.toml", r"\n", "\r\n"),
    ],
    ids=["manifest", "pin", "tool-table", "sdist", "own-hash", "dependency", "file-url", "crlf"],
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
    path.write_text(text, encoding="utf-8", newline="")
    with pytest.raises(module.PluginError, match=rf"writes: {re.escape(name)}$"):
        module.check_generated(pinned_plugin)


def _fill_uv_cache(project):
    subprocess.run(
        ["uv", "lock", "--quiet", "--no-config", "--no-build", "--upgrade"]
        + ["--directory", project],
        check=True,
    )


def _fill_uv_cache_for(plugin, stage):
    """Lock the script's own project file, in a folder that holds nothing of the pull request's."""
    manifest = (plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8")
    version = json.loads(manifest)["version"]
    module = _build_plugin()
    stage.mkdir()
    pyproject = module.plugin_pyproject(version, module.qualified_pins(version))
    (stage / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    _fill_uv_cache(stage)


def _plant_build_backend(plugin, ran):
    """`--no-build` still installs the wheel of the project's own backend and calls it."""
    wheel = plugin.parent / "probe_backend-1.0-py3-none-any.whl"
    info = "probe_backend-1.0.dist-info"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("probe_backend.py", f"open({str(ran)!r}, 'w').close()\n")
        metadata = "Metadata-Version: 2.1\nName: probe-backend\nVersion: 1.0\n"
        archive.writestr(f"{info}/METADATA", metadata)
        tags = "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
        archive.writestr(f"{info}/WHEEL", tags)
        archive.writestr(f"{info}/RECORD", "")
    path = plugin / "pyproject.toml"
    text, edits = re.subn(
        r"^version = .*$", 'dynamic = ["version"]', path.read_text(encoding="utf-8"), flags=re.M
    )
    assert edits == 1
    build_system = (
        f'\n[build-system]\nrequires = ["probe-backend @ {wheel.as_uri()}"]\n'
        'build-backend = "probe_backend"\n'
    )
    path.write_text(text + build_system, encoding="utf-8")


def _plant_venv(plugin, ran):
    """uv asks a `.venv` beside the project file for its version by running it."""
    python = plugin / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text(f"#!/bin/sh\n: > {shlex.quote(str(ran))}\nexit 1\n", encoding="utf-8")
    python.chmod(0o755)
    (plugin / ".venv/pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")


@pytest.mark.parametrize("plant", [_plant_build_backend, _plant_venv], ids=["backend", "venv"])
def test_filling_the_cache_runs_nothing_the_pull_requests_plugin_holds(
    plant, pinned_plugin, tmp_path
):
    ran = tmp_path / "ran"
    plant(pinned_plugin, ran)
    try:
        _fill_uv_cache_for(pinned_plugin, tmp_path / "own")
    finally:
        assert not ran.exists(), "code from the pull request's plugin folder ran"


@pytest.mark.parametrize("caller", ["script", "cache-test"])
def test_locking_a_pull_requests_plugin_never_runs_a_build_backend(caller, tmp_path):
    """A pull request can name its own source distribution, whose backend is its author's code."""
    source = tmp_path / "source"
    source.mkdir()
    (source / "pyproject.toml").write_text(
        '[build-system]\nrequires = []\nbuild-backend = "backend"\nbackend-path = ["."]\n',
        encoding="utf-8",
    )
    ran = tmp_path / "ran"
    (source / "backend.py").write_text(f"open({str(ran)!r}, 'w').close()\n", encoding="utf-8")
    project = tmp_path / "project"
    project.mkdir()
    pyproject = _build_plugin().plugin_pyproject("1.0.0", [f"foreign @ {source.as_uri()}"])
    pyproject = pyproject.replace('    "librus-mcp==1.0.0",\n', "")
    (project / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    with pytest.raises(subprocess.CalledProcessError):
        if caller == "script":
            _build_plugin()._fresh_lock(pyproject, None)
        else:
            _fill_uv_cache(project)
    assert not ran.exists()


@pytest.mark.parametrize(
    "version",
    ["2.16.1^{/.}", '2.16.1^{/.|"\n[tool.uv]\n}', "2.16.1\n", "2.16.1rc1", "2.16", "x2.16.1", ""],
)
def test_a_version_that_is_no_release_number_never_reaches_git_or_uv(
    version, tmp_path, monkeypatch
):
    """Git resolves `v2.16.1^{/.}` to a commit, and the rest of the text would become TOML."""
    plugin = _copy_plugin(tmp_path)
    manifest = plugin / ".claude-plugin/plugin.json"
    fields = json.loads(manifest.read_text(encoding="utf-8")) | {"version": version}
    manifest.write_text(json.dumps(fields), encoding="utf-8")
    module = _build_plugin()
    monkeypatch.setattr(subprocess, "run", lambda command, **_: pytest.fail(f"ran {command}"))
    with pytest.raises(module.PluginError, match="not a release version"):
        module.check_generated(plugin)


def test_a_tampered_uv_cache_does_not_vouch_for_a_tampered_lock(
    pinned_plugin, tmp_path, monkeypatch
):
    """CI restores uv's cache from earlier runs, so the expected lock must come from PyPI."""
    cache = tmp_path / "cache"
    monkeypatch.setenv("UV_CACHE_DIR", str(cache))
    ran = tmp_path / "ran"
    _plant_venv(pinned_plugin, ran)
    try:
        _fill_uv_cache_for(pinned_plugin, tmp_path / "own")
    finally:
        assert not ran.exists(), "the cache was filled from the pull request's plugin folder"
    packages = _toml(PLUGIN / "uv.lock")["package"]
    url = next(p for p in packages if p["name"] == "librus-mcp")["sdist"]["url"]
    folder = url.split("/")[-2]
    real, foreign = f"/{folder}/".encode(), f"/{'0' * len(folder)}/".encode()
    (index,) = cache.glob("simple-v*/pypi/librus-mcp.rkyv")
    for path in (index, pinned_plugin / "uv.lock"):
        assert real in path.read_bytes()
        path.write_bytes(path.read_bytes().replace(real, foreign))
    module = _build_plugin()
    with pytest.raises(module.PluginError, match=r"writes: uv\.lock$"):
        module.check_generated(pinned_plugin)


def test_a_polish_letter_in_a_hand_written_manifest_field_is_accepted(pinned_plugin):
    path = pinned_plugin / ".claude-plugin/plugin.json"
    text = path.read_text(encoding="utf-8")
    assert "school gradebook" in text
    path.write_text(text.replace("school gradebook", "dziennik szkoły"), encoding="utf-8")
    _build_plugin().check_generated(pinned_plugin)


def test_the_check_command_fails_on_a_hand_edit_and_writes_nothing(pinned_plugin, monkeypatch):
    module = _build_plugin()
    monkeypatch.setattr(module, "PLUGIN", pinned_plugin)
    monkeypatch.setattr("sys.argv", ["build_plugin.py", "--check"])
    module.main()
    path = pinned_plugin / "pyproject.toml"
    edited = path.read_text(encoding="utf-8") + "\n[tool.uv]\n"
    path.write_text(edited, encoding="utf-8")
    with pytest.raises(SystemExit, match=r"writes: pyproject\.toml$"):
        module.main()
    assert path.read_text(encoding="utf-8") == edited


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
        (
            lambda lock: lock["anyio"]["wheels"].append({"url": f"{FILES}x.whl", "hash": "x"}),
            "did not qualify",
        ),
        (lambda lock: lock["anyio"].update(wheels=[]), "anyio has no PyPI wheel"),
        (lambda lock: lock["anyio"].update(source={"registry": "https://mirror"}), "no PyPI"),
        (
            lambda lock: lock.update(idna={**lock["anyio"], "name": "idna"}),
            "idna is not in the release lock",
        ),
        (
            lambda lock: lock["librus-mcp"]["wheels"][0].update(url="https://example.org/m.whl"),
            "librus-mcp has files outside",
        ),
        (
            lambda lock: lock["librus-mcp"]["sdist"].update(url="https://example.org/m.tar.gz"),
            "librus-mcp has files outside",
        ),
        (
            lambda lock: lock["anyio"]["wheels"].append(
                {"url": "https://files.pythonhosted.org.example.org/a.whl", "hash": "a"}
            ),
            "anyio has files outside",
        ),
        (lambda lock: lock["anyio"]["wheels"][0].pop("url"), "anyio has files outside"),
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
