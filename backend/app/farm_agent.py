from typing import TypedDict

from langchain.tools import tool
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from pydantic import JsonValue, ValidationError

from .domain import PROTOCOL_VERSION, as_field, get_field
from .mcp_adapter import MCPAdapter
from .models import AppError, Recommendation


class AdvisorState(TypedDict):
    evidence: dict[str, dict[str, JsonValue]]
    steps: list[str]
    result: dict[str, JsonValue]


class FarmAdvisorAgent:
    """A deterministic LangGraph host; no external model or equipment command is used."""

    def __init__(self, adapter: MCPAdapter):
        self.adapter = adapter

    async def run(self, actor: str, workspace_id: str, field_id: str, request_id: str,
                  question: str, trace: str) -> Recommendation:
        async with self.adapter.connect(actor, workspace_id, trace) as client:
            crop = get_field(field_id, workspace_id)["crop"]
            await client.get_prompt("crop_calendar", {"crop": crop})

            @tool
            async def farm_tool(name: str, arguments: dict[str, JsonValue]) -> dict[str, JsonValue]:
                """Call one approved read-only tool from the scoped farm MCP server."""
                return await self.adapter.invoke(client, actor, workspace_id, request_id, name, arguments, trace)

            steps = [
                ("soil_context", "field_conditions"),
                ("weather_context", "weather_forecast"),
                ("equipment_context", "equipment_status"),
                ("advisory_rule", "irrigation_recommendation"),
            ]
            graph = StateGraph(AdvisorState)
            previous = START
            for node_name, tool_name in steps:
                async def execute(state, current=node_name, capability=tool_name):
                    result = await farm_tool.ainvoke({"name": capability, "arguments": {"field_id": field_id}})
                    return {"evidence": {**state["evidence"], capability: result},
                            "steps": [*state["steps"], current]}
                graph.add_node(node_name, execute)
                graph.add_edge(previous, node_name)
                previous = node_name

            def compose(state):
                evidence = state["evidence"]
                context_docs = [
                    Document(page_content=str(value), metadata={"source": value.get("source", {})})
                    for value in evidence.values()
                ]
                template = ChatPromptTemplate.from_messages([
                    ("system", "Explain only synthetic farm evidence. Give advisory review, never a command or prescription."),
                    ("human", "Describe the evidence-backed irrigation review for field {field_id}. Question note: {question}"),
                ])
                formatted = template.invoke({"field_id": field_id, "question": question})
                if len(formatted.to_messages()) != 2 or len(context_docs) != 4:
                    raise AppError("provider_contract", "The governed farm composition context is incomplete.", 502)
                source_rows = []
                for value in evidence.values():
                    src = value.get("source")
                    if isinstance(src, dict) and src not in source_rows:
                        source_rows.append(src)
                if len(source_rows) != 4:
                    raise AppError("provider_contract", "Farm evidence provenance is incomplete.", 502)
                field = as_field(field_id, workspace_id).model_dump(mode="json")
                rule = evidence["irrigation_recommendation"]
                result = {
                    "field": field,
                    "priority": rule["priority"],
                    "recommendation": rule["recommendation"],
                    "rationale": rule["rationale"],
                    "moisture_gap_percentage_points": rule["moisture_gap_percentage_points"],
                    "sources": source_rows,
                    "workflow_steps": [*state["steps"], "compose_advisory"],
                    "protocol_version": PROTOCOL_VERSION,
                    "template_version": "1.0",
                    "limitations": rule["disclaimer"],
                }
                try:
                    validated = Recommendation.model_validate(result)
                except ValidationError as error:
                    raise AppError("provider_contract", "Farm outputs failed the recommendation contract.", 502) from error
                return {"result": validated.model_dump(mode="json"), "steps": result["workflow_steps"]}

            graph.add_node("compose_advisory", compose)
            graph.add_edge(previous, "compose_advisory")
            graph.add_edge("compose_advisory", END)
            with tracing_context(enabled=False):
                output = await graph.compile().ainvoke(
                    {"evidence": {}, "steps": [], "result": {}},
                    config={"recursion_limit": 8},
                )
            return Recommendation.model_validate(output["result"])