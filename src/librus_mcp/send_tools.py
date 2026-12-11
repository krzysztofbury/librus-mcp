"""Opt-in native durable sending; no consumer hashing, retries or token dictionary."""

import unicodedata
from typing import Annotated, Any

from librus_python_api import MessagingBackend, SendAttempt
from librus_python_api.exceptions import ErrorKind, LibrusError
from mcp.server.elicitation import AcceptedElicitation, ElicitationResult
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.resolve import Elicit, Resolve
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from librus_mcp.message_tools import require_binding
from librus_mcp.read_schemas import AccountAliasInput
from librus_mcp.runtime import Runtime
from librus_mcp.send_schemas import (
    ConfirmationToken,
    LegacyRecipientInput,
    MessagePreviewResult,
    MessageSendResult,
    MessageSubmissionInput,
    ModernRecipientInput,
    SendHistoryResult,
    SendOutcomeResult,
)


def register_send_tools(server: MCPServer[Runtime]) -> None:
    local_write = ToolAnnotations(
        read_only_hint=False, destructive_hint=False, open_world_hint=False
    )
    local_read = ToolAnnotations(read_only_hint=True, open_world_hint=False)
    server.tool(title="Preview message", annotations=local_write)(preview_message)
    server.tool(
        title="Send message",
        annotations=ToolAnnotations(
            read_only_hint=False, destructive_hint=True, open_world_hint=True
        ),
    )(send_message)
    server.tool(title="Send outcome", annotations=local_read)(get_send_outcome)
    server.tool(title="Send history", annotations=local_read)(get_send_history)


class SendApproval(BaseModel):
    send: bool = Field(title="Send it", description="Send this message to the school now.")


def ask_user_to_approve(
    account_alias: str,
    message: MessageSubmissionInput,
    confirm: bool,
    ctx: Context[Runtime, Any],
) -> Elicit[SendApproval] | None:
    """Ask the person, in a form the client shows, when the client can show one."""
    capabilities = ctx.client_capabilities
    elicitation = capabilities.elicitation if capabilities is not None else None
    # Why: a bare elicitation capability means form support; url-only clients cannot show one.
    if (
        not confirm
        or elicitation is None
        or (elicitation.form is None and elicitation.url is not None)
    ):
        return None
    count = len(message.recipients)
    return Elicit(
        f"Send this Librus message from login {account_alias} to "
        f"{count} recipient{'' if count == 1 else 's'}?\n\n"
        f"Subject: {shown(message.subject)}\n\n"
        f"Body ({len(message.body)} characters):\n{shown(message.body)}",
        SendApproval,
    )


def shown(text: str) -> str:
    """Text for the form with nothing a terminal would hide: controls, separators, blank runs."""
    lines = [_visible(line) for line in text.replace("\r\n", "\n").split("\n")]
    out: list[str] = []
    blank = 0
    for line in [*lines, None]:
        if line is not None and _looks_blank(line):
            blank += 1
            continue
        if blank:
            out.append(f"[{blank} blank lines]" if blank > 1 else "")
            blank = 0
        if line is not None:
            out.append(line)
    return "\n".join(out)


def _visible(line: str) -> str:
    return "".join(
        character
        if character == "\t" or unicodedata.category(character) not in _HIDDEN
        else f"\\u{ord(character):04x}"
        for character in line
    )


def _looks_blank(line: str) -> bool:
    return all(
        character.isspace()
        or character in _FILLERS
        or unicodedata.category(character) in {"Mn", "Me"}
        for character in line
    )


_HIDDEN = frozenset({"Cc", "Cf", "Zl", "Zp", "Co", "Cn", "Cs"})
# Why: Hangul and braille fillers are letters and symbols to Unicode but draw as nothing.
_FILLERS = frozenset(chr(code) for code in (0x115F, 0x1160, 0x3164, 0xFFA0, 0x2800))


def prepare(runtime: Runtime, alias: str, message: MessageSubmissionInput) -> SendAttempt:
    runtime.sends()
    backend = runtime.messaging_backend(alias)
    for reference in message.recipients:
        require_binding(runtime, alias, reference.account, reference.context, reference.backend)
    client = runtime.account(alias)
    if backend is MessagingBackend.MODERN:
        modern = tuple(
            reference.native()
            for reference in message.recipients
            if isinstance(reference, ModernRecipientInput)
        )
        if len(modern) != len(message.recipients):
            raise LibrusError(ErrorKind.INVALID_INPUT)
        return client.prepare_modern_send(
            recipients=modern, subject=message.subject, body=message.body
        )
    legacy = tuple(
        reference.native()
        for reference in message.recipients
        if isinstance(reference, LegacyRecipientInput)
    )
    if len(legacy) != len(message.recipients):
        raise LibrusError(ErrorKind.INVALID_INPUT)
    return client.prepare_send(recipients=legacy, subject=message.subject, body=message.body)


async def preview_message(
    account_alias: AccountAliasInput,
    message: Annotated[
        MessageSubmissionInput,
        Field(
            description="Recipients: get_recipients item references, each with that result's context and backend; subject; body."
        ),
    ],
    ctx: Context[Runtime, Any],
) -> MessagePreviewResult:
    """Prepare a message without sending it: store an exact preview for five minutes and return a confirmation_token. Show the preview to the user and get their approval before send_message."""
    runtime = ctx.request_context.lifespan_context
    attempt = prepare(runtime, account_alias, message)
    confirmation = await runtime.sends().preview_send(attempt)
    backend = runtime.messaging_backend(account_alias)
    return MessagePreviewResult(
        account_alias=account_alias,
        backend=backend,
        message=message,
        confirmation_token=confirmation.token,
        expires_at=confirmation.expires_at,
    )


async def send_message(
    account_alias: AccountAliasInput,
    message: Annotated[
        MessageSubmissionInput, Field(description="The exact message given to preview_message.")
    ],
    confirmation_token: Annotated[
        ConfirmationToken, Field(description="Token from preview_message.")
    ],
    ctx: Context[Runtime, Any],
    approval: Annotated[ElicitationResult[SendApproval], Resolve(ask_user_to_approve)],
    confirm: Annotated[
        bool, Field(strict=True, description="Must be true: the user approved this send.")
    ] = False,
) -> MessageSendResult:
    """Send a message once, after the user approved its preview from preview_message. A client that shows forms also asks the user to confirm there. If data.status is unknown or durable.requires_reconciliation is true, never retry; check get_send_outcome."""
    if not confirm:
        raise LibrusError(ErrorKind.INVALID_INPUT)
    if not isinstance(approval, AcceptedElicitation) or (
        approval.data is not None and not approval.data.send
    ):
        raise LibrusError(ErrorKind.CONSENT_REQUIRED)
    runtime = ctx.request_context.lifespan_context
    attempt = prepare(runtime, account_alias, message)
    result = await runtime.sends().execute_send(confirmation_token, attempt, budget=runtime.budget)
    try:
        durable = await runtime.sends().send_outcome(
            confirmation_token, context=runtime.account(account_alias).context
        )
    except LibrusError:
        # Why: execute_send recorded the outcome; a failed reread must not show it as failed.
        durable = None
    return MessageSendResult(data=result, durable=durable)


async def get_send_outcome(
    account_alias: AccountAliasInput,
    confirmation_token: Annotated[
        ConfirmationToken, Field(description="Token from preview_message.")
    ],
    ctx: Context[Runtime, Any],
) -> SendOutcomeResult:
    """Check what happened to a preview or send, from local records only. Use it after an uncertain send instead of retrying; it never permits a resend."""
    runtime = ctx.request_context.lifespan_context
    result = await runtime.sends().send_outcome(
        confirmation_token, context=runtime.account(account_alias).context
    )
    return SendOutcomeResult(data=result)


async def get_send_history(
    account_alias: AccountAliasInput, ctx: Context[Runtime, Any]
) -> SendHistoryResult:
    """List this login's recent previews and sends from local records, including sends whose result is uncertain. Offline."""
    runtime = ctx.request_context.lifespan_context
    client = runtime.account(account_alias)
    return SendHistoryResult(
        items=await runtime.sends().send_history(context=client.context),
        context=client.context.identifier,
    )
