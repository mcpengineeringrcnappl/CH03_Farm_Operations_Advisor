import json
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.shared.exceptions import MCPError

from .domain import CAPABILITY_NAMES, PROTOCOL_VERSION
from .models import AppError
from .store import Store

OUTPUTS = {"farm_catalogue", "field_conditions", "weather_forecast", "equipment_status", "irrigation_recommendation"}


class MCPAdapter:
    def __init__(self, store: Store, telemetry=None):
        self.store = store
        self.telemetry = telemetry

    @asynccontextmanager
    async def connect(self, actor: str, workspace_id: str, trace: str):
        self.store.guard(actor, workspace_id)
        params = StdioServerParameters(
            command=sys.executable,
            cwd=Path(__file__).resolve().parent.parent,
            args=["-m", "app.farm_mcp", "--actor", actor, "--workspace", workspace_id, "--trace", trace],
            env={"DATABASE_URL": self.store.dsn, "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
                 "LANGSMITH_TRACING": "false", "LANGCHAIN_TRACING_V2": "false"},
        )
        try:
            async with Client(params, read_timeout_seconds=5) as client:
                if client.protocol_version != PROTOCOL_VERSION:
                    raise AppError("protocol_mismatch", "MCP server negotiated an unsupported protocol version.", 502)
                yield client
        except (TimeoutError, OSError, MCPError) as error:
            raise AppError("dependency_unavailable", "The farm context server is unavailable; inspect history before retrying.", 503, True) from error

    async def invoke(self, client, actor: str, workspace_id: str, request_id: str,
                     name: str, arguments: dict, trace: str) -> dict:
        if name not in OUTPUTS or name not in CAPABILITY_NAMES:
            raise AppError("permission_denied", "The host only invokes its approved read-only farm tools.", 403)
        self.store.guard(actor, workspace_id, name)
        started = time.monotonic()
        outcome = "failed"
        try:
            if self.telemetry:
                with self.telemetry.tracer.start_as_current_span(f"mcp.{name}") as span:
                    span.set_attribute("mcp.tool.name", name)
                    response = await client.call_tool(name, arguments)
            else:
                response = await client.call_tool(name, arguments)
            if response.is_error:
                detail = "\n".join(item.text for item in response.content if item.type == "text")
                raise AppError("provider_error", detail[:240] or "Farm capability returned an error.", 502)
            if not isinstance(response.structured_content, dict):
                raise AppError("provider_contract", "Farm capability returned no structured result.", 502)
            outcome = "completed"
            return response.structured_content
        finally:
            duration_ms = round((time.monotonic() - started) * 1000)
            self.store.record_invocation(request_id, actor, workspace_id, name, outcome, duration_ms, PROTOCOL_VERSION, trace)
            if self.telemetry:
                self.telemetry.record_tool(name, outcome, duration_ms)

    async def catalogue(self, actor: str, workspace_id: str, trace: str) -> list[dict]:
        self.store.guard(actor, workspace_id)
        async with self.connect(actor, workspace_id, trace) as client:
            tools = (await client.list_tools()).tools
            templates = (await client.list_resource_templates()).resource_templates
            prompts = (await client.list_prompts()).prompts
            discovered = [
                {"name": item.name, "kind": "tool", "description": item.description or "",
                 "input_schema": item.input_schema, "uri": None} for item in tools
            ]
            discovered += [
                {"name": item.name, "kind": "resource", "description": item.description or "",
                 "input_schema": {}, "uri": str(item.uri_template)} for item in templates
            ]
            discovered += [
                {"name": item.name, "kind": "prompt", "description": item.description or "",
                 "input_schema": {arg.name: "string" for arg in item.arguments or []}, "uri": None} for item in prompts
            ]
            policies = self.store.capabilities(workspace_id)
            output = []
            for item in discovered:
                if item["name"] not in CAPABILITY_NAMES:
                    raise AppError("provider_contract", "The server advertised an unregistered capability.", 502)
                if policies.get(item["name"], False):
                    output.append({**item, "id": item["name"], "side_effect": False,
                                   "owner": "Farm operations data team", "protocol_version": client.protocol_version})
            if len(discovered) != len(CAPABILITY_NAMES):
                raise AppError("provider_contract", "MCP discovery does not match the approved capability catalogue.", 502)
            return output

    async def read_context(self, actor: str, workspace_id: str, field_id: str, trace: str) -> dict:
        self.store.guard(actor, workspace_id, "field_context")
        uri = f"farm://{workspace_id}/fields/{field_id}/context"
        async with self.connect(actor, workspace_id, trace) as client:
            response = await client.read_resource(uri)
            if len(response.contents) != 1 or not hasattr(response.contents[0], "text"):
                raise AppError("provider_contract", "Field resource had an invalid representation.", 502)
            try:
                value = json.loads(response.contents[0].text)
            except json.JSONDecodeError as error:
                raise AppError("provider_contract", "Field resource returned invalid JSON.", 502) from error
            if value.get("field", {}).get("workspace_id") != workspace_id or value.get("field", {}).get("id") != field_id:
                raise AppError("provider_contract", "Field resource scope did not match the request.", 502)
            return value