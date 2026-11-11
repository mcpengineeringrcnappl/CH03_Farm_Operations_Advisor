from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AppError(Exception):
    def __init__(self, category: str, message: str, status: int = 400, retryable: bool = False):
        super().__init__(message)
        self.category = category
        self.message = message
        self.status = status
        self.retryable = retryable


class ErrorDetail(Contract):
    category: str
    message: str
    retryable: bool
    correlation_id: str


class ErrorOut(Contract):
    error: ErrorDetail


class RequestInput(Contract):
    workspace_id: Literal["north-acre", "willow-creek"]
    field_id: Literal["north-field-1", "north-field-2", "willow-field-1"]
    question: str = Field(default="", max_length=500)


class Source(Contract):
    provider: Literal["farm-operations"]
    label: str
    uri: str
    updated_at: str
    classification: Literal["synthetic"] = "synthetic"


class FarmField(Contract):
    id: str
    name: str
    workspace_id: str
    crop: str
    crop_cycle_id: str
    area_hectares: float = Field(gt=0)
    soil_moisture_percent: float = Field(ge=0, le=100)
    moisture_target_percent: float = Field(ge=0, le=100)


class Capability(Contract):
    id: str
    name: str
    kind: Literal["tool", "resource", "prompt"]
    description: str
    input_schema: dict[str, object]
    uri: str | None = None
    side_effect: Literal[False] = False
    owner: str
    protocol_version: str


class Recommendation(Contract):
    field: FarmField
    priority: Literal["monitor", "review", "timely-review"]
    recommendation: str
    rationale: list[str]
    moisture_gap_percentage_points: float
    sources: list[Source]
    workflow_steps: list[str]
    protocol_version: str
    template_version: str
    limitations: str


class RequestOut(Contract):
    id: str
    actor: str
    workspace_id: str
    status: Literal["completed", "failed"]
    payload: RequestInput
    result: Recommendation | None = None
    error: dict[str, object] | None = None
    created_at: datetime
    correlation_id: str
    invocations: list[dict[str, object]] = Field(default_factory=list)


class RequestList(Contract):
    requests: list[RequestOut]


class FeedbackInput(Contract):
    workspace_id: Literal["north-acre", "willow-creek"]
    rating: Literal["helpful", "incorrect", "unsafe"]
    reason: str = Field(default="", max_length=500)


class PolicyInput(Contract):
    workspace_id: Literal["north-acre", "willow-creek"]
    enabled: bool


class StatusOut(Contract):
    status: str


class HealthOut(Contract):
    status: Literal["ready"]
    database_engine: Literal["PostgreSQL"]
    protocol_version: str
    mcp_sdk: str
    orchestration: str
    mode: str