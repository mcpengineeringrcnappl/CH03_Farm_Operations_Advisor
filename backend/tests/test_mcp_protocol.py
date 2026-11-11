import os
import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from app.domain import PROTOCOL_VERSION


@pytest.mark.asyncio
async def test_official_sdk_discovers_and_invokes_scoped_farm_capabilities():
    params = StdioServerParameters(
        command=sys.executable,
        cwd=Path(__file__).resolve().parents[1],
        args=["-m", "app.farm_mcp", "--actor", "demo-farmer", "--workspace", "north-acre", "--trace", "test-trace"],
        env={"DATABASE_URL": os.environ["DATABASE_URL"], "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1"},
    )
    async with Client(params, read_timeout_seconds=5) as client:
        assert client.protocol_version == PROTOCOL_VERSION
        tools = (await client.list_tools()).tools
        assert {tool.name for tool in tools} == {
            "farm_catalogue", "field_conditions", "weather_forecast", "equipment_status", "irrigation_recommendation",
        }
        assert all(tool.annotations.read_only_hint for tool in tools)
        resource_templates = (await client.list_resource_templates()).resource_templates
        assert any(item.name == "field_context" for item in resource_templates)
        prompts = (await client.list_prompts()).prompts
        assert any(item.name == "crop_calendar" for item in prompts)
        result = await client.call_tool("field_conditions", {"field_id": "north-field-1"})
        assert result.is_error is False
        assert result.structured_content["soil_moisture_percent"] == 21
        assert result.structured_content["source"]["classification"] == "synthetic"
        resource = await client.read_resource("farm://north-acre/fields/north-field-1/context")
        assert '"id": "north-field-1"' in resource.contents[0].text


@pytest.mark.asyncio
async def test_mcp_server_denies_a_field_outside_its_workspace():
    params = StdioServerParameters(
        command=sys.executable,
        cwd=Path(__file__).resolve().parents[1],
        args=["-m", "app.farm_mcp", "--actor", "demo-farmer", "--workspace", "north-acre", "--trace", "scope-test"],
        env={"DATABASE_URL": os.environ["DATABASE_URL"], "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1"},
    )
    async with Client(params, read_timeout_seconds=5) as client:
        result = await client.call_tool("field_conditions", {"field_id": "willow-field-1"})
        assert result.is_error is True