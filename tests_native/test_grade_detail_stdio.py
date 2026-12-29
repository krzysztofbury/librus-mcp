"""A shortened grade comment and the detail read that gives it whole (librus-python-api#225)."""

import pytest
from mcp.client import ClientSession
from mcp.client.stdio import stdio_client

from tests_native.deadlines import fail_if_hung
from tests_native.errors import closed
from tests_native.published_schema import assert_matches_published_schema
from tests_native.test_native_stdio import server_process
from tests_native.wire import Wire


@pytest.mark.asyncio
async def test_grade_detail_returns_the_comment_the_grades_list_shortened():
    async with Wire().serve() as wire:
        wire.long_comment = True
        wire.descriptive_boxes = True
        with fail_if_hung():
            async with (
                stdio_client(server_process(wire.origin, [("first", "71")])) as streams,
                ClientSession(*streams) as session,
            ):
                await session.initialize()

                async def read(tool, **arguments):
                    result = await session.call_tool(tool, {"account_alias": "first"} | arguments)
                    assert not result.is_error, result
                    await assert_matches_published_schema(session, tool, result)
                    return result.structured_content

                for tool in ("get_grades", "get_grades_window"):
                    items = [
                        item
                        for item in (await read(tool))["items"]
                        if item.get("grade_id") == "303"
                    ]
                    assert [(i["comment"], i["comment_truncated"]) for i in items] == [
                        ("Fixture remark that Librus cuts…", True)
                    ]
                    descriptive = [
                        (item["comment"], item["comment_truncated"])
                        for item in (await read(tool))["items"]
                        if item["record_type"] == "descriptive"
                    ]
                    assert descriptive == [("Fixture remark that Librus cuts…", True)]
                assert not any("/szczegoly/" in path for _, path, _ in wire.calls)

                detail = await read("get_grade_detail", grade_id="303")
                assert detail["data"]["grade_id"] == "303"
                assert detail["data"]["comment"] == (
                    "Fixture remark that Librus cuts\nshort on the grades list."
                )
                assert ["Ocena", "4+"] in detail["data"]["fields"]

                calls = len(wire.calls)
                refused = await session.call_tool(
                    "get_grade_detail", {"account_alias": "first", "grade_id": "../303"}
                )
                assert closed(refused) == {"error": {"code": "INVALID_INPUT"}}
                assert len(wire.calls) == calls
