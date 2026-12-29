"""Real MCP durable claims over native SQLite/HTTP, including process restart."""

from types import SimpleNamespace

import anyio
import pytest
from mcp.client import ClientSession
from mcp.client.stdio import stdio_client
from mcp.types import (
    ClientCapabilities,
    ElicitationCapability,
    ElicitResult,
    FormElicitationCapability,
    InputRequiredResult,
    UrlElicitationCapability,
)

from librus_mcp.send_tools import ask_user_to_approve
from tests_native.deadlines import fail_if_hung
from tests_native.errors import closed
from tests_native.test_native_stdio import server_process
from tests_native.wire import Wire


async def discover_message(session):
    types = await session.call_tool("get_recipient_types", {"account_alias": "sender"})
    assert not types.is_error
    recipients = await session.call_tool(
        "get_recipients",
        {
            "account_alias": "sender",
            "recipient_type": types.structured_content["items"][0]["reference"],
        },
    )
    assert not recipients.is_error
    data = recipients.structured_content
    return {
        "recipients": [
            data["items"][0]["reference"]
            | {
                "backend": data["backend"],
                "context": data["context"],
            }
        ],
        "subject": "Fixture subject",
        "body": "Fixture plain body",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["modern", "legacy"])
@pytest.mark.parametrize("outcome", ["accepted", "unknown", "rejected", "disconnect"])
async def test_preview_binding_claim_outcome_and_restart_never_replays_send(
    tmp_path, outcome, backend
):
    async with Wire().serve() as wire:
        wire.send_unknown = outcome == "unknown"
        wire.send_rejected = outcome == "rejected"
        wire.send_disconnect = outcome == "disconnect"
        expected = "unknown" if outcome == "disconnect" else outcome
        unknown = expected == "unknown"
        process = server_process(
            wire.origin,
            [("sender", "71", backend), ("other", "72", backend)],
            features={"send_message": True},
            state_dir=tmp_path / "state",
        )
        with fail_if_hung():
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                message = await discover_message(session)
                arguments = {"account_alias": "sender", "message": message}
                calls = len(wire.calls)
                preview = await session.call_tool("preview_message", arguments)
                assert not preview.is_error
                assert preview.structured_content["message"] == message
                assert len(wire.calls) == calls
                token = preview.structured_content["confirmation_token"]
                no_consent = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token}
                )
                assert no_consent.is_error and closed(no_consent) == {
                    "error": {"code": "INVALID_INPUT"}
                }
                assert len(wire.calls) == calls
                changed = await session.call_tool(
                    "send_message",
                    arguments
                    | {
                        "message": message | {"body": "Changed body"},
                        "confirmation_token": token,
                        "confirm": True,
                    },
                )
                assert changed.is_error and closed(changed) == {"error": {"code": "INVALID_INPUT"}}
                assert len(wire.calls) == calls
                invalidated = await session.call_tool(
                    "get_send_outcome", {"account_alias": "sender", "confirmation_token": token}
                )
                assert invalidated.structured_content["data"]["phase"] == "invalidated"
                preview = await session.call_tool("preview_message", arguments)
                assert not preview.is_error
                token = preview.structured_content["confirmation_token"]
            # Why: a new process rebuilds the attempt from references, not memory or a body.
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                sent = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token, "confirm": True}
                )
                assert not sent.is_error
                assert sent.structured_content["data"]["status"] == expected
                assert sent.structured_content["durable"]["requires_reconciliation"] is unknown
                assert len(wire.sent_payloads) == 1
                calls = len(wire.calls)
                replay = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token, "confirm": True}
                )
                assert replay.is_error and closed(replay) == {"error": {"code": "INVALID_INPUT"}}
                duplicate = await session.call_tool("preview_message", arguments)
                if expected == "rejected":
                    assert not duplicate.is_error
                else:
                    assert duplicate.is_error and closed(duplicate) == {
                        "error": {"code": "UNKNOWN_DELIVERY"}
                    }
                assert len(wire.calls) == calls
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                calls = len(wire.calls)
                outcome = await session.call_tool(
                    "get_send_outcome", {"account_alias": "sender", "confirmation_token": token}
                )
                assert (
                    not outcome.is_error and outcome.structured_content["data"]["phase"] == expected
                )
                history = await session.call_tool("get_send_history", {"account_alias": "sender"})
                assert history.structured_content["pagination"]["truncated"] is False
                assert {
                    item["outcome"]["phase"] for item in history.structured_content["items"]
                } == (
                    {"invalidated", expected, "pending"}
                    if expected == "rejected"
                    else {"invalidated", expected}
                )
                foreign = await session.call_tool(
                    "get_send_outcome", {"account_alias": "other", "confirmation_token": token}
                )
                assert foreign.is_error and closed(foreign) == {"error": {"code": "INVALID_INPUT"}}
                assert len(wire.calls) == calls
                assert len(wire.sent_payloads) == 1
        # Why: raw bytes prove no plaintext at rest without depending on SQL layout.
        for path in (tmp_path / "state" / "native-v2").iterdir():
            if path.is_file():
                body = path.read_bytes()
                assert token.encode() not in body
                assert b"Fixture plain body" not in body


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["modern", "legacy"])
async def test_cancel_after_send_dispatch_keeps_uncertainty_and_never_resubmits(tmp_path, backend):
    async with Wire().serve() as wire:
        process = server_process(
            wire.origin,
            [("sender", "71", backend)],
            features={"send_message": True},
            state_dir=tmp_path / "state",
        )
        with fail_if_hung():
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                arguments = {"account_alias": "sender", "message": await discover_message(session)}
                preview = await session.call_tool("preview_message", arguments)
                token = preview.structured_content["confirmation_token"]
                wire.send_release.clear()
                async with anyio.create_task_group() as tasks:
                    tasks.start_soon(
                        session.call_tool,
                        "send_message",
                        arguments | {"confirmation_token": token, "confirm": True},
                    )
                    await wire.send_started.wait()
                    tasks.cancel_scope.cancel()
                # Why: the cancellation must cross stdio before the peer acknowledges the write.
                result = await session.call_tool(
                    "get_send_outcome", {"account_alias": "sender", "confirmation_token": token}
                )
                assert result.structured_content["data"]["requires_reconciliation"] is True
                wire.send_release.set()
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                result = await session.call_tool(
                    "get_send_outcome", {"account_alias": "sender", "confirmation_token": token}
                )
                assert result.structured_content["data"]["phase"] in {"claimed", "unknown"}
                replay = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token, "confirm": True}
                )
                assert replay.is_error
                assert len(wire.sent_payloads) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("after_execution", [False, True])
async def test_native_storage_error_is_closed_and_never_causes_consumer_send_retry(
    tmp_path, after_execution
):
    setup = f"""from librus_python_api.persistence import PersistenceStore
from librus_python_api.exceptions import LibrusError, ErrorKind
original = PersistenceStore.execute_send
async def unavailable(self, token, attempt, *, budget=None):
    if {after_execution!r}:
        await original(self, token, attempt, budget=budget)
    raise LibrusError(ErrorKind.STORAGE)
PersistenceStore.execute_send = unavailable
"""
    async with Wire().serve() as wire:
        process = server_process(
            wire.origin,
            [("sender", "71")],
            features={"send_message": True},
            state_dir=tmp_path / "state",
            setup_script=setup,
        )
        with fail_if_hung():
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                arguments = {"account_alias": "sender", "message": await discover_message(session)}
                preview = await session.call_tool("preview_message", arguments)
                token = preview.structured_content["confirmation_token"]
                result = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token, "confirm": True}
                )
                assert result.is_error and closed(result) == {"error": {"code": "STORAGE"}}
                history = await session.call_tool(
                    "get_send_outcome", {"account_alias": "sender", "confirmation_token": token}
                )
                assert history.structured_content["data"]["phase"] == (
                    "accepted" if after_execution else "pending"
                )
                assert len(wire.sent_payloads) == int(after_execution)


@pytest.mark.asyncio
async def test_failed_outcome_read_after_send_still_reports_delivery(tmp_path):
    setup = """from librus_python_api.persistence import PersistenceStore
from librus_python_api.exceptions import LibrusError, ErrorKind
original = PersistenceStore.send_outcome
failures = [1]
async def flaky(self, token, *, context):
    if failures:
        failures.pop()
        raise LibrusError(ErrorKind.STORAGE)
    return await original(self, token, context=context)
PersistenceStore.send_outcome = flaky
"""
    async with Wire().serve() as wire:
        process = server_process(
            wire.origin,
            [("sender", "71")],
            features={"send_message": True},
            state_dir=tmp_path / "state",
            setup_script=setup,
        )
        with fail_if_hung():
            async with stdio_client(process) as streams, ClientSession(*streams) as session:
                await session.initialize()
                arguments = {"account_alias": "sender", "message": await discover_message(session)}
                preview = await session.call_tool("preview_message", arguments)
                token = preview.structured_content["confirmation_token"]
                result = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token, "confirm": True}
                )
                assert not result.is_error
                assert result.structured_content["durable"] is None
                assert len(wire.sent_payloads) == 1
                outcome = await session.call_tool(
                    "get_send_outcome", {"account_alias": "sender", "confirmation_token": token}
                )
                assert outcome.structured_content["data"]["phase"] == "accepted"


async def call_answering(session, person, name, arguments):
    """Answer each input_required round the way a 2026-07-28 client does."""
    result = await session.call_tool(name, arguments, allow_input_required=True)
    while isinstance(result, InputRequiredResult):
        responses = {
            key: await person(None, request.params)
            for key, request in (result.input_requests or {}).items()
        }
        result = await session.call_tool(
            name,
            arguments,
            input_responses=responses,
            request_state=result.request_state,
            allow_input_required=True,
        )
    return result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answer", "sends"),
    [
        (ElicitResult(action="accept", content={"send": True}), True),
        (ElicitResult(action="accept", content={"send": False}), False),
        (ElicitResult(action="decline"), False),
        (ElicitResult(action="cancel"), False),
    ],
    ids=["approved", "unticked", "declined", "cancelled"],
)
# Why: 2025-11-25 asks mid-call; 2026-07-28 returns input_required and the client calls again.
@pytest.mark.parametrize("handshake", ["initialize", "discover"])
async def test_a_client_with_forms_sends_only_what_the_person_approves_there(
    tmp_path, answer, sends, handshake
):
    asked = []
    answers = [answer]

    async def person(context, params):
        asked.append(params)
        return answers[-1]

    async with Wire().serve() as wire:
        process = server_process(
            wire.origin,
            [("sender", "71", "modern")],
            features={"send_message": True},
            state_dir=tmp_path / "state",
        )
        with fail_if_hung():
            async with (
                stdio_client(process) as streams,
                ClientSession(*streams, elicitation_callback=person) as session,
            ):
                await getattr(session, handshake)()
                message = await discover_message(session)
                arguments = {"account_alias": "sender", "message": message}
                preview = await session.call_tool("preview_message", arguments)
                token = preview.structured_content["confirmation_token"]
                unconfirmed = await session.call_tool(
                    "send_message", arguments | {"confirmation_token": token}
                )
                assert closed(unconfirmed) == {"error": {"code": "INVALID_INPUT"}}
                assert asked == []
                result = await call_answering(
                    session,
                    person,
                    "send_message",
                    arguments | {"confirmation_token": token, "confirm": True},
                )
                question = asked[0]
                assert "Fixture subject" in question.message
                assert "Fixture plain body" in question.message
                assert "1 recipient?" in question.message
                if sends:
                    assert not result.is_error
                    assert result.structured_content["data"]["status"] == "accepted"
                    assert len(wire.sent_payloads) == 1
                else:
                    assert closed(result) == {"error": {"code": "CONSENT_REQUIRED"}}
                    assert wire.sent_payloads == []
                    pending = await session.call_tool(
                        "get_send_outcome",
                        {"account_alias": "sender", "confirmation_token": token},
                    )
                    assert pending.structured_content["data"]["phase"] == "pending"
                    answers.append(ElicitResult(action="accept", content={"send": True}))
                    approved = await call_answering(
                        session,
                        person,
                        "send_message",
                        arguments | {"confirmation_token": token, "confirm": True},
                    )
                    assert not approved.is_error
                    assert len(wire.sent_payloads) == 1


FORM = ElicitationCapability(form=FormElicitationCapability())


@pytest.mark.parametrize(
    ("capabilities", "asks"),
    [
        (None, False),
        (ClientCapabilities(), False),
        (ClientCapabilities(elicitation=ElicitationCapability()), True),
        (ClientCapabilities(elicitation=FORM), True),
        (
            ClientCapabilities(elicitation=ElicitationCapability(url=UrlElicitationCapability())),
            False,
        ),
        (
            ClientCapabilities(
                elicitation=ElicitationCapability(
                    form=FormElicitationCapability(), url=UrlElicitationCapability()
                )
            ),
            True,
        ),
    ],
    ids=["none", "no-elicitation", "bare", "form", "url-only", "form-and-url"],
)
def test_the_form_is_asked_exactly_when_the_client_can_show_one(capabilities, asks):
    """A bare elicitation capability means forms; a url-only client keeps confirm=true."""
    context = SimpleNamespace(client_capabilities=capabilities)
    message = SimpleNamespace(recipients=("r",), subject="Subject", body="Body")
    assert (ask_user_to_approve("sender", message, True, context) is not None) is asks


def test_the_form_shows_what_a_terminal_would_hide():
    """The person approves the text Librus will show, not what a terminal renders."""
    context = SimpleNamespace(client_capabilities=ClientCapabilities(elicitation=FORM))
    body = "Dear" + chr(0x202E) + "teacher" + chr(0x1B) + "[2K" + chr(13) + chr(10) + "line"
    body += chr(10) * 6 + "hidden tail"
    subject = "Sub" + chr(0x200B) + "ject"
    message = SimpleNamespace(recipients=("a", "b"), subject=subject, body=body)
    question = ask_user_to_approve("sender", message, True, context).message
    escaped = "\\" + "u"
    assert "2 recipients?" in question
    assert f"Sub{escaped}200bject" in question
    shown_body = f"Dear{escaped}202eteacher{escaped}001b[2K" + chr(10) + "line" + chr(10)
    assert shown_body + "[5 blank lines]" + chr(10) + "hidden tail" in question
    assert f"Body ({len(body)} characters)" in question


@pytest.mark.parametrize(
    "filler",
    [" ", chr(9), chr(0xA0), chr(0x3164), chr(0x2800), " " + chr(0x2800), chr(0x34F), chr(0xFE0F)],
)
def test_lines_that_only_look_blank_are_counted_too(filler):
    context = SimpleNamespace(client_capabilities=ClientCapabilities(elicitation=FORM))
    body = "Hi" + (chr(10) + filler) * 7 + chr(10) + "tail"
    message = SimpleNamespace(recipients=("a",), subject="S", body=body)
    question = ask_user_to_approve("sender", message, True, context).message
    assert "Hi" + chr(10) + "[7 blank lines]" + chr(10) + "tail" in question


def test_line_and_paragraph_separators_are_shown_escaped():
    context = SimpleNamespace(client_capabilities=ClientCapabilities(elicitation=FORM))
    body = "Hi" + chr(0x2028) * 20 + chr(0x2029) + "tail"
    message = SimpleNamespace(recipients=("a",), subject="S", body=body)
    question = ask_user_to_approve("sender", message, True, context).message
    escaped = "\\" + "u"
    assert "Hi" + f"{escaped}2028" * 20 + f"{escaped}2029tail" in question
