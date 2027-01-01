"""Self-hosted streamable HTTP: bearer token on every request, real runtime behind it."""

import json
import os
import sys

import anyio
import httpx2
import pytest
from mcp.client import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import ElicitResult

from librus_mcp.cli import main
from librus_mcp.config import ConfigError
from librus_mcp.http_transport import BearerTokenMiddleware, load_token
from tests_native.deadlines import HANG_SECONDS, fail_if_hung
from tests_native.errors import closed
from tests_native.test_native_stdio import REPOSITORY, server_process
from tests_native.test_send_stdio import call_answering, discover_message
from tests_native.wire import Wire

TOKEN = "fixture-token-" + "x" * 32  # pragma: allowlist secret - fixture only
ACCEPT = {"Accept": "application/json, text/event-stream"}
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "fixture", "version": "1"},
    },
}
DISCOVER = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "server/discover",
    "params": {
        "_meta": {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "fixture", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {},
        }
    },
}
MODERN = {"MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "server/discover"}
# Why: mcp checks headers in three places: handshake POST, 2026-07-28 POST and other methods.
REQUESTS = {
    "initialize": ("POST", {}, INITIALIZE, 200),
    "discover": ("POST", MODERN, DISCOVER, 200),
    "get": ("GET", {}, None, 405),
}
REACHED = None
# Why: mcp alone refuses most of these, so an update of it could stop without notice (#241).
LOOPBACK_CASES = [
    (REACHED, []),
    (REACHED, [("Host", "localhost:8000"), ("Origin", "http://localhost:8000")]),
    (401, [("Authorization", None)]),
    (421, [("Host", "evil.test")]),
    (421, [("Host", "evil.test:8000")]),
    (421, [("Host", "localhost.evil.test:8000")]),
    (421, [("Host", "evil-localhost:8000")]),
    (421, [("Host", "localhost:8000x")]),
    (403, [("Origin", "http://evil.test")]),
    (403, [("Origin", "http://localhost.evil.test:8000")]),
    (403, [("Origin", "http://localhost:8000x")]),
    (403, [("Origin", "null")]),
    (403, [("Origin", "http://localhost:8000")] * 2),
]
ALLOWED_HOST_CASES = [
    (REACHED, []),
    (401, [("Authorization", None)]),
    (421, [("Host", "evil.test")]),
    (421, [("Host", "localhost:8000")]),
    (421, [("Host", "librus.test.evil.test")]),
    (421, [("Host", "evil-librus.test")]),
    (421, [("Host", "evil.librus.test")]),
    (421, [("Host", "librus.test:8000x")]),
    (403, [("Origin", "http://evil.test")]),
    (403, [("Origin", "http://localhost:8000")]),
    (403, [("Origin", "http://librus.test")]),
    (403, [("Origin", "http://librus.test:8000")]),
    (403, [("Origin", "https://librus.test")]),
    (403, [("Origin", "https://librus.test:8000")]),
    (403, [("Origin", "null")]),
    # Why: no origin is allowed here, so only an empty one shows a second header going unread.
    (403, [("Origin", "")] * 2),
]


@pytest.fixture(autouse=True)
def no_token_environment(monkeypatch):
    for name in ("LIBRUS_MCP_TOKEN", "LIBRUS_MCP_TOKEN_FILE"):
        monkeypatch.delenv(name, raising=False)


async def call(middleware, scope):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    await middleware(scope, receive, send)
    return sent


@pytest.mark.parametrize(
    ("headers", "allowed"),
    [
        ([], False),
        ([(b"authorization", b"Bearer wrong")], False),
        ([(b"authorization", TOKEN.encode())], False),
        ([(b"authorization", b"Basic " + TOKEN.encode())], False),
        ([(b"authorization", "Bearer żółw".encode())], False),
        ([(b"authorization", b"Bearer " + TOKEN.encode())] * 2, False),
        ([(b"authorization", b"Bearer " + TOKEN.encode())], True),
        ([(b"Authorization", b"bearer " + TOKEN.encode())], True),
    ],
)
@pytest.mark.parametrize("method", ["POST", "GET", "OPTIONS"])
@pytest.mark.asyncio
async def test_only_one_matching_bearer_token_reaches_the_server(headers, allowed, method):
    reached = []

    async def app(scope, receive, send):
        reached.append(scope["type"])

    middleware = BearerTokenMiddleware(app, TOKEN.encode())
    sent = await call(middleware, {"type": "http", "method": method, "headers": headers})
    assert reached == (["http"] if allowed else [])
    if not allowed:
        start, body = sent
        assert start["status"] == 401 and (b"www-authenticate", b"Bearer") in start["headers"]
        assert TOKEN.encode() not in body["body"]
    await call(middleware, {"type": "lifespan"})
    assert reached[-1] == "lifespan"


@pytest.mark.asyncio
async def test_websocket_scopes_are_closed_without_reaching_the_server():
    reached = []

    async def app(scope, receive, send):
        reached.append(scope["type"])

    sent = await call(BearerTokenMiddleware(app, TOKEN.encode()), {"type": "websocket"})
    assert reached == [] and sent == [{"type": "websocket.close", "code": 1008}]


@pytest.mark.parametrize(
    ("environment", "message"),
    [
        ({}, "requires LIBRUS_MCP_TOKEN"),
        ({"LIBRUS_MCP_TOKEN": "short"}, "32 to 512"),
        ({"LIBRUS_MCP_TOKEN": TOKEN[:20] + " " + TOKEN[20:]}, "without spaces"),
        ({"LIBRUS_MCP_TOKEN": TOKEN + "ż"}, "printable ASCII"),
        ({"LIBRUS_MCP_TOKEN": TOKEN, "LIBRUS_MCP_TOKEN_FILE": "token"}, "not both"),
    ],
)
def test_http_token_fails_closed(environment, message, monkeypatch):
    for name, value in environment.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ConfigError, match=message):
        load_token()


def test_http_token_file_is_private_and_ignores_a_trailing_newline(tmp_path, monkeypatch):
    path = tmp_path / "token"
    # Why: text mode writes CRLF on Windows, as Notepad does.
    path.write_text(TOKEN + "\n")
    path.chmod(0o600)
    if os.name == "nt":
        from tests_native.test_config import set_windows_acl

        set_windows_acl(path)
    monkeypatch.setenv("LIBRUS_MCP_TOKEN_FILE", str(path))
    assert load_token() == TOKEN.encode()
    path.unlink()
    with pytest.raises(ConfigError, match="LIBRUS_MCP_TOKEN_FILE: cannot read token file"):
        load_token()


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--host", "0.0.0.0"], "--host, --port and --allowed-host require --transport http"),
        (["--port", "8000"], "--host, --port and --allowed-host require --transport http"),
        (
            ["--allowed-host", "mcp.example"],
            "--host, --port and --allowed-host require --transport http",
        ),
        (["--transport", "http", "--port", "0"], "--port must be between 1 and 65535"),
        (["--transport", "http", "--port", "65536"], "--port must be between 1 and 65535"),
        (["--check-config", "--transport", "http"], "transport options apply only to serving"),
        (["--doctor", "--transport", "http"], "transport options apply only to serving"),
        (
            ["--transport", "http", "notification-state", "--account-alias", "a", "--status"],
            "transport options apply only to serving",
        ),
        (["--check-config", "--host", "0.0.0.0"], "transport options apply only to serving"),
        (
            ["--generate-token", "--transport", "http"],
            "--generate-token cannot be combined with other options",
        ),
        (
            ["--generate-token", "--host", "0.0.0.0"],
            "--generate-token cannot be combined with other options",
        ),
        (
            ["--generate-token", "--generate-context-key"],
            "--generate-context-key cannot be combined with other options",
        ),
    ],
)
def test_wrong_serving_options_name_the_fix_instead_of_running(
    arguments, message, monkeypatch, tmp_path, capsys
):
    monkeypatch.setenv("LIBRUS_USERNAME", "fixture-login")
    monkeypatch.setenv("LIBRUS_PASSWORD", "fixture-only")  # pragma: allowlist secret
    monkeypatch.setenv("LIBRUS_STATE_DIR", str(tmp_path / "state"))
    # Why: without a token a dropped refusal exits 1 instead of starting a server.
    monkeypatch.delenv("LIBRUS_MCP_TOKEN", raising=False)
    with pytest.raises(SystemExit) as error:
        main(arguments)
    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.err.splitlines()[-1] == f"librus-mcp: error: {message}"
    assert captured.out == ""
    assert not (tmp_path / "state").exists()


def test_http_serving_refuses_to_start_without_a_token(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("LIBRUS_USERNAME", "fixture-login")
    monkeypatch.setenv("LIBRUS_PASSWORD", "fixture-only")  # pragma: allowlist secret
    monkeypatch.setenv("LIBRUS_STATE_DIR", str(tmp_path / "state"))
    with pytest.raises(SystemExit) as error:
        main(["--transport", "http"])
    assert error.value.code == 1
    assert "requires LIBRUS_MCP_TOKEN" in capsys.readouterr().err
    assert not (tmp_path / "state").exists()


# Why: the server binds port 0 and reports it, so no process takes it between (#135).
REPORT_PORT = """import os, pathlib, uvicorn
_startup = uvicorn.Server.startup
async def _reporting_startup(self, sockets=None):
    await _startup(self, sockets=sockets)
    if self.started:
        port_file = pathlib.Path({port_file!r})
        partial = port_file.with_suffix(".partial")
        partial.write_text(str(self.servers[0].sockets[0].getsockname()[1]))
        os.replace(partial, port_file)
uvicorn.Server.startup = _reporting_startup
"""


async def bound_port(process, port_file) -> int:
    """The port the server reports once it listens; fails if it exits first."""
    while not port_file.exists():
        if process.returncode is not None:
            pytest.fail(f"server exited with {process.returncode} before listening")
        await anyio.sleep(0.05)
    return int(port_file.read_text())


@pytest.mark.asyncio
async def test_http_serves_every_login_with_the_token_and_nothing_without(tmp_path):
    accounts = [("first", "login-1"), ("second", "login-2")]
    port_file = tmp_path / "port"
    async with Wire().serve() as wire:
        parameters = server_process(
            wire.origin,
            accounts,
            state_dir=tmp_path / "state",
            serve=REPORT_PORT.format(port_file=str(port_file))
            + "from librus_mcp.http_transport import serve_http\n"
            "serve_http(server, load_config(), host='127.0.0.1', port=0, "
            f"token={TOKEN.encode()!r}, allowed_hosts=['127.0.0.1:*', 'librus.test:*'])",
        )
        script = parameters.args[1]
        async with await anyio.open_process(
            [sys.executable, "-c", script], cwd=REPOSITORY, env=parameters.env
        ) as process:
            try:
                with fail_if_hung():
                    url = f"http://127.0.0.1:{await bound_port(process, port_file)}/mcp"
                    # Why: the consumer suite points proxy variables at a dead port.
                    async with httpx2.AsyncClient(timeout=HANG_SECONDS, trust_env=False) as probe:
                        while True:
                            try:
                                refused = await probe.post(url, json={})
                                break
                            except httpx2.TransportError:
                                await anyio.sleep(0.1)
                        assert refused.status_code == 401
                        authorized = {"Authorization": f"Bearer {TOKEN}"} | ACCEPT
                        # Why: a proxy forwarding the HTTPS name sends no port; HOST:* allows it.
                        for host, status in (("librus.test", 200), ("evil.test", 421)):
                            response = await probe.post(
                                url, json=INITIALIZE, headers=authorized | {"Host": host}
                            )
                            assert response.status_code == status, host
                        oversized = await probe.post(
                            url, content=b" " * (1024 * 1024 + 1), headers=authorized
                        )
                        assert oversized.status_code == 413
                assert wire.calls == []
                client = httpx2.AsyncClient(
                    headers={"Authorization": f"Bearer {TOKEN}"},
                    timeout=HANG_SECONDS,
                    trust_env=False,
                )
                with fail_if_hung():
                    async with (
                        client,
                        streamable_http_client(url, http_client=client) as streams,
                        ClientSession(*streams[:2]) as session,
                    ):
                        await session.initialize()
                        assert len((await session.list_tools()).tools) == 33
                        listed = await session.call_tool("list_accounts", {})
                        assert listed.structured_content == {
                            "items": [{"account_alias": alias} for alias, _ in accounts]
                        }
                        for alias, login in accounts:
                            grades = await session.call_tool(
                                "get_grades", {"account_alias": alias, "scope": "week"}
                            )
                            assert not grades.is_error, grades
                            assert grades.structured_content["items"][0]["raw"] == "4+"
                assert wire.logins == {login: 1 for _, login in accounts}
            finally:
                process.terminate()


# Why: the real CLI picks the checks; only the port and the Librus origin are replaced.
SERVE_CLI = """import uvicorn, librus_mcp.server
_run = uvicorn.run
uvicorn.run = lambda app, **options: _run(app, **(options | {{"port": 0}}))
librus_mcp.server.create_server = lambda config: server
from librus_mcp.cli import main
main({arguments!r})
"""


@pytest.mark.parametrize(
    ("options", "host", "cases"),
    [
        ([], None, LOOPBACK_CASES),
        (["--allowed-host", "librus.test:*"], "librus.test", ALLOWED_HOST_CASES),
    ],
    ids=["loopback-default", "allowed-host"],
)
@pytest.mark.asyncio
async def test_http_refuses_foreign_hosts_and_origins_and_a_missing_token(
    options, host, cases, tmp_path
):
    port_file = tmp_path / "port"
    async with Wire().serve() as wire:
        parameters = server_process(
            wire.origin,
            [("first", "login-1")],
            state_dir=tmp_path / "state",
            download_dir=tmp_path / "downloads",
            serve=REPORT_PORT.format(port_file=str(port_file))
            + SERVE_CLI.format(arguments=["--transport", "http", *options]),
        )
        # Why: each refusal logs a warning, and an unread pipe would fill and block the server.
        async with await anyio.open_process(
            [sys.executable, "-c", parameters.args[1]],
            cwd=REPOSITORY,
            env=parameters.env | {"LIBRUS_MCP_TOKEN": TOKEN},
            stderr=None,
        ) as process:
            try:
                answered, expected = {}, {}
                with fail_if_hung():
                    url = f"http://127.0.0.1:{await bound_port(process, port_file)}/mcp"
                    async with httpx2.AsyncClient(timeout=HANG_SECONDS, trust_env=False) as probe:
                        for name, (method, era, body, reached) in REQUESTS.items():
                            usual = {"Authorization": f"Bearer {TOKEN}"} | ACCEPT | era
                            if host is not None:
                                usual["Host"] = host
                            for status, changes in cases:
                                changed = {header for header, _ in changes}
                                headers = [
                                    item for item in usual.items() if item[0] not in changed
                                ] + [item for item in changes if item[1] is not None]
                                case = f"{name} {changes}"
                                # Why: a GET let through may open a stream that never ends.
                                async with probe.stream(
                                    method, url, headers=headers, json=body
                                ) as response:
                                    answered[case] = response.status_code
                                expected[case] = reached if status is REACHED else status
                assert answered == expected
                assert wire.calls == []
            finally:
                process.terminate()


# Why: stubs make uvicorn's "auto" see the optional packages that CI does not install.
OTHER_PACKAGES = """import asyncio, sys, types
def _stub(name, **members):
    sys.modules[name] = types.ModuleType(name)
    sys.modules[name].__dict__.update(members)
class _Parser(asyncio.Protocol): pass
class _Loop(asyncio.SelectorEventLoop): pass
for _name in ("zttp", "httptools", "zuvloop", "uvloop", "websockets", "wsproto"):
    _stub(_name)
_stub("uvicorn.protocols.http.zttp_impl", ZttpProtocol=_Parser)
_stub("uvicorn.protocols.http.httptools_impl", HttpToolsProtocol=_Parser)
_stub("uvicorn.loops.zuvloop", zuvloop_loop_factory=lambda use_subprocess: _Loop)
_stub("uvicorn.loops.uvloop", uvloop_loop_factory=lambda use_subprocess: _Loop)
_stub("uvicorn.protocols.websockets.websockets_sansio_impl", WebSocketsSansIOProtocol=_Parser)
"""

# Why: applied before REPORT_PORT, so the choices are on disk when the port appears.
REPORT_CHOICES = """import asyncio, json, pathlib, uvicorn
_plain_startup = uvicorn.Server.startup
async def _recording_startup(self, sockets=None):
    await _plain_startup(self, sockets=sockets)
    ws = self.config.ws_protocol_class
    pathlib.Path({choices_file!r}).write_text(json.dumps([
        self.config.http_protocol_class.__name__,
        type(asyncio.get_running_loop()).__module__.split(".")[0],
        None if ws is None else ws.__name__,
    ]))
uvicorn.Server.startup = _recording_startup
"""


@pytest.mark.asyncio
async def test_http_ignores_other_installed_parsers_loops_and_websocket_libraries(tmp_path):
    port_file = tmp_path / "port"
    choices_file = tmp_path / "choices"
    async with Wire().serve() as wire:
        parameters = server_process(
            wire.origin,
            [("first", "login-1")],
            state_dir=tmp_path / "state",
            serve=OTHER_PACKAGES
            + REPORT_CHOICES.format(choices_file=str(choices_file))
            + REPORT_PORT.format(port_file=str(port_file))
            + "from librus_mcp.http_transport import serve_http\n"
            "serve_http(server, load_config(), host='127.0.0.1', port=0, "
            f"token={TOKEN.encode()!r})",
        )
        async with await anyio.open_process(
            [sys.executable, "-c", parameters.args[1]], cwd=REPOSITORY, env=parameters.env
        ) as process:
            try:
                with fail_if_hung():
                    await bound_port(process, port_file)
                assert json.loads(choices_file.read_text()) == ["H11Protocol", "asyncio", None]
            finally:
                process.terminate()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("handshake", "asked"),
    [("initialize", False), ("discover", True)],
)
async def test_over_http_only_a_2026_07_28_client_is_asked_to_approve_a_send(
    tmp_path, handshake, asked
):
    """Stateless HTTP keeps no 2025-11-25 capabilities, so that client keeps confirm=true."""
    questions = []

    async def person(context, params):
        questions.append(params)
        return ElicitResult(action="decline")

    port_file = tmp_path / "port"
    async with Wire().serve() as wire:
        parameters = server_process(
            wire.origin,
            [("sender", "71", "modern")],
            features={"send_message": True},
            state_dir=tmp_path / "state",
            serve=REPORT_PORT.format(port_file=str(port_file))
            + "from librus_mcp.http_transport import serve_http\n"
            "serve_http(server, load_config(), host='127.0.0.1', port=0, "
            f"token={TOKEN.encode()!r}, allowed_hosts=['127.0.0.1:*'])",
        )
        async with await anyio.open_process(
            [sys.executable, "-c", parameters.args[1]], cwd=REPOSITORY, env=parameters.env
        ) as process:
            try:
                with fail_if_hung():
                    url = f"http://127.0.0.1:{await bound_port(process, port_file)}/mcp"
                    client = httpx2.AsyncClient(
                        headers={"Authorization": f"Bearer {TOKEN}"},
                        timeout=HANG_SECONDS,
                        trust_env=False,
                    )
                    async with (
                        client,
                        streamable_http_client(url, http_client=client) as streams,
                        ClientSession(*streams[:2], elicitation_callback=person) as session,
                    ):
                        await getattr(session, handshake)()
                        message = await discover_message(session)
                        arguments = {"account_alias": "sender", "message": message}
                        preview = await session.call_tool("preview_message", arguments)
                        token = preview.structured_content["confirmation_token"]
                        result = await call_answering(
                            session,
                            person,
                            "send_message",
                            arguments | {"confirmation_token": token, "confirm": True},
                        )
                assert bool(questions) is asked
                if asked:
                    assert closed(result) == {"error": {"code": "CONSENT_REQUIRED"}}
                    assert wire.sent_payloads == []
                else:
                    assert result.structured_content["data"]["status"] == "accepted"
                    assert len(wire.sent_payloads) == 1
            finally:
                process.terminate()
