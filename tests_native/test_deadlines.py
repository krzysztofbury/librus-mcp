"""A slow machine may take minutes; a server that never answers still fails its test."""

import pytest
from mcp.client import ClientSession
from mcp.client.stdio import stdio_client

from tests_native import deadlines
from tests_native.test_native_stdio import server_process


@pytest.mark.asyncio
@pytest.mark.parametrize("handshake", ["initialize", "discover"])
async def test_a_server_that_never_answers_fails_at_the_hang_limit(monkeypatch, handshake):
    monkeypatch.setattr(deadlines, "HANG_SECONDS", 2)
    hung = server_process("http://127.0.0.1:1", [("a", "1")], serve="import time; time.sleep(600)")
    with pytest.raises(TimeoutError), deadlines.fail_if_hung():
        async with stdio_client(hung) as streams, ClientSession(*streams) as session:
            await getattr(session, handshake)()


def test_the_hang_limit_ends_a_test_before_the_per_test_timer_does(request):
    timer = request.node.get_closest_marker("timeout")
    assert timer.args[0] > deadlines.HANG_SECONDS


@pytest.mark.asyncio
async def test_discover_waits_for_a_server_slower_than_the_sdk_allows():
    slow = server_process(
        "http://127.0.0.1:1",
        [("a", "1")],
        serve='import time; time.sleep(11); server.run(transport="stdio")',
    )
    with deadlines.fail_if_hung():
        async with stdio_client(slow) as streams, ClientSession(*streams) as session:
            await session.discover()
            listed = await session.call_tool("list_accounts", {})
    assert listed.structured_content == {"items": [{"account_alias": "a"}]}
