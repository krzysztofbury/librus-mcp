"""Every published tool schema must compile in real JSON Schema validators."""

import json
import re

import pytest
from jsonschema.validators import validator_for
from librus_python_api.config import agenda_form
from librus_python_api.exceptions import LibrusError

from librus_mcp.config import AppConfig
from librus_mcp.schemas import BehaviourPointsItem
from librus_mcp.server import create_server
from tests_native.test_config import config_data


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("features", "count"),
    [
        (None, 33),  # Why: defaults have notifications and attachments on, sending off
        ({"notifications": False, "attachments": False}, 29),
        ({"send_message": True}, 37),
    ],
)
async def test_every_tool_has_a_title_effect_hints_described_inputs_and_compiling_schemas(
    features, count
):
    data = config_data() | ({} if features is None else {"features": features})
    server = create_server(AppConfig.model_validate(data))
    tools = await server.list_tools()
    assert len(tools) == count
    for tool in tools:
        # Why: clients show the title; an unset destructive hint on a write reads as destructive.
        assert tool.title, tool.name
        assert tool.annotations is not None and tool.annotations.read_only_hint is not None
        if not tool.annotations.read_only_hint:
            assert tool.annotations.destructive_hint is not None, tool.name
        # Why: an undescribed alias type once left account_alias bare on most tools.
        for name, schema in tool.input_schema.get("properties", {}).items():
            assert schema.get("description"), (tool.name, name)
        validator_for(tool.input_schema).check_schema(tool.input_schema)
        assert tool.output_schema is not None
        validator_for(tool.output_schema).check_schema(tool.output_schema)


@pytest.mark.asyncio
async def test_published_schemas_drop_generated_titles_but_keep_title_properties():
    data = config_data() | {"features": {"send_message": True}}
    tools = await create_server(AppConfig.model_validate(data)).list_tools()
    titles = []

    def visit(schema, path):
        if not isinstance(schema, dict):
            return
        for key, value in schema.items():
            if key == "title" and isinstance(value, str):
                titles.append(path)
            elif key in {"properties", "$defs"} and isinstance(value, dict):
                for name, item in value.items():
                    visit(item, f"{path}.{key}.{name}")
            elif isinstance(value, dict):
                visit(value, f"{path}.{key}")
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    visit(item, f"{path}.{key}[{index}]")

    for tool in tools:
        visit(tool.input_schema, f"{tool.name}.input")
        visit(tool.output_schema, f"{tool.name}.output")
    assert titles == []
    agenda = next(tool for tool in tools if tool.name == "get_agenda").output_schema
    assert "title" in agenda["$defs"]["AgendaEventOutput"]["properties"]
    assert "title" in agenda["$defs"]["AgendaEventOutput"]["required"]


def _closed_objects(schema):
    if isinstance(schema, dict):
        return (schema.get("additionalProperties") is False) + sum(
            _closed_objects(value) for value in schema.values()
        )
    if isinstance(schema, list):
        return sum(_closed_objects(value) for value in schema)
    return 0


@pytest.mark.asyncio
async def test_output_schemas_accept_fields_a_later_release_adds():
    # Why: a closed output object made 2.4's new field fail hosts holding the 2.3 catalog.
    data = config_data() | {"features": {"send_message": True}}
    tools = await create_server(AppConfig.model_validate(data)).list_tools()
    assert all(_closed_objects(tool.output_schema) == 0 for tool in tools)
    # Why: closed input schemas let hosts reject wrong arguments.
    assert any(_closed_objects(tool.input_schema) for tool in tools)
    grades = next(tool for tool in tools if tool.name == "get_final_grades").output_schema
    result = {
        "items": [],
        "identity": {"owner": {"id": "1"}, "student": {"id": "2"}},
        "observation": {},
        "added_later": True,
    }
    errors = list(validator_for(grades)(grades).iter_errors(result))
    assert not any("added_later" in error.message for error in errors)


@pytest.mark.asyncio
async def test_behaviour_points_tally_is_the_number_shown_and_nothing_more():
    # Why: whether the tally starts or runs is unknown (#103, librus-python-api#138).
    tools = {
        tool.name: tool
        for tool in await create_server(AppConfig.model_validate(config_data())).list_tools()
    }
    for name in ("get_grades", "get_grades_window"):
        tool = tools[name]
        item = tool.output_schema["$defs"]["BehaviourPointsItem"]
        tally = item["properties"]["tally"]["description"]
        assert "number shown" in tally
        assert "never summed with or checked against the entries" in tally
        assert "tally" not in tool.description
        published = (tool.description + json.dumps(tool.output_schema)).lower()
        for claim in ("starting", "running total", "punkty startowe"):
            assert claim not in published, (name, claim)


@pytest.mark.asyncio
async def test_behaviour_points_without_a_tally_match_the_published_schema():
    # Why: one school's Zachowanie row shows point entries and no tally.
    item = BehaviourPointsItem(semester=1, tally=None, entries=()).model_dump(mode="json")
    assert item == {"semester": 1, "tally": None, "entries": []}
    tools = {
        tool.name: tool
        for tool in await create_server(AppConfig.model_validate(config_data())).list_tools()
    }
    for name in ("get_grades", "get_grades_window"):
        definitions = tools[name].output_schema["$defs"]
        schema = definitions["BehaviourPointsItem"] | {"$defs": definitions}
        validator = validator_for(schema)(schema)
        assert list(validator.iter_errors(item)) == []
        assert list(validator.iter_errors(item | {"tally": "50"}))
        assert list(validator.iter_errors({"semester": 1, "entries": []}))


@pytest.mark.asyncio
async def test_agenda_publishes_the_years_the_api_accepts():
    server = create_server(AppConfig.model_validate(config_data()))
    tools = {tool.name: tool for tool in await server.list_tools()}
    year = tools["get_agenda"].input_schema["properties"]["year"]
    for accepted in (year["minimum"], year["maximum"]):
        assert agenda_form(accepted, 1)["rok"] == str(accepted)
    for refused in (year["minimum"] - 1, year["maximum"] + 1):
        with pytest.raises(LibrusError):
            agenda_form(refused, 1)


@pytest.mark.asyncio
async def test_trimmed_schemas_keep_wall_times_and_the_facts_they_repeated():
    tools = {
        tool.name: tool
        for tool in await create_server(AppConfig.model_validate(config_data())).list_tools()
    }
    # Why: Librus wall times carry no offset, so the pattern must accept them.
    observed_at = tools["get_grades"].output_schema["$defs"]["Observation"]["properties"][
        "observed_at"
    ]["pattern"]
    for wall_time in ("2026-11-14T08:05:00", "2026-11-14T08:05:00.5Z", "2026-11-14T08:05:00+01:00"):
        assert re.fullmatch(observed_at, wall_time), wall_time
    assert not re.fullmatch(observed_at, "2026-11-14 08:05:00")
    # Why: the dropped API docstrings only repeated these tool descriptions.
    final = tools["get_final_grades"]
    assert "description" not in final.output_schema["$defs"]["GradeSummaryValue"]
    assert "unavailable" in final.description and "- raw value" in final.description
    for name in ("get_grades", "get_grades_window"):
        assert "description" not in tools[name].output_schema["$defs"]["FormativeGrade"]
        assert "formative_id" in tools[name].description
