import json
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .domain import CAPABILITY_NAMES, FIELDS, IDENTITIES, PROTOCOL_VERSION, WORKSPACES, authorize
from .farm_agent import FarmAdvisorAgent
from .mcp_adapter import MCPAdapter
from .models import AppError, ErrorOut, FeedbackInput, HealthOut, PolicyInput, RequestInput, RequestOut, StatusOut
from .store import Store
from .telemetry import Telemetry

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
LOGGER = logging.getLogger("farm.api")
BEARER = HTTPBearer(auto_error=False)


def create_app(store=None, adapter=None, agent=None):
    store = store or Store(os.environ.get("DATABASE_URL", "postgresql://farm:farm@localhost/farm"))
    telemetry = Telemetry()
    adapter = adapter or MCPAdapter(store, telemetry)
    agent = agent or FarmAdvisorAgent(adapter)

    @asynccontextmanager
    async def lifespan(_app):
        store.initialize()
        yield
        telemetry.shutdown()

    errors = {
        401: {"model": ErrorOut, "description": "A synthetic bearer identity is required."},
        403: {"model": ErrorOut, "description": "The identity is not authorized for this farm workspace."},
        404: {"model": ErrorOut, "description": "The field or request is unavailable in this scope."},
        409: {"model": ErrorOut, "description": "Idempotency or capability policy conflict."},
        422: {"model": ErrorOut, "description": "Input contract validation failed."},
        502: {"model": ErrorOut, "description": "MCP protocol or provider contract failure."},
        503: {"model": ErrorOut, "description": "PostgreSQL or MCP dependency is unavailable."},
    }
    app = FastAPI(
        title="Farm Operations Advisor API",
        version="1.0.0",
        description=(
            "Chapter 3 synthetic agriculture sandbox. FastAPI hosts a deterministic LangGraph workflow, "
            "LangChain tools/documents and an official MCP stdio server. All farm data is synthetic; "
            "irrigation guidance is advisory and no equipment command is exposed."
        ),
        lifespan=lifespan,
        responses=errors,
    )
    app.state.store = store
    app.state.adapter = adapter
    app.state.agent = agent

    def safe_error(error: AppError, request: Request):
        trace = getattr(request.state, "trace", uuid.uuid4().hex)
        LOGGER.warning("request_error category=%s status=%s trace=%s", error.category, error.status, trace)
        return JSONResponse(
            {"error": {"category": error.category, "message": error.message,
                        "retryable": error.retryable, "correlation_id": trace}},
            status_code=error.status,
            headers={"X-Correlation-ID": trace, "Cache-Control": "no-store"},
        )

    @app.middleware("http")
    async def trace_and_write_policy(request: Request, call_next):
        request.state.trace = uuid.uuid4().hex
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            allowed = {"http://localhost:5176", "http://127.0.0.1:5176", "http://localhost:8003", "http://127.0.0.1:8003"}
            if origin and origin not in allowed:
                return safe_error(AppError("permission_denied", "Unapproved browser origin.", 403), request)
            if request.headers.get("x-requested-with") != "farm-advisor":
                return safe_error(AppError("permission_denied", "The farm-advisor write header is required.", 403), request)
        started = time.monotonic()
        with telemetry.tracer.start_as_current_span("http.request") as span:
            context = span.get_span_context()
            if context.is_valid:
                request.state.trace = f"{context.trace_id:032x}"
            try:
                response = await call_next(request)
            except AppError as error:
                return safe_error(error, request)
            elapsed_ms = round((time.monotonic() - started) * 1000)
            route = getattr(request.scope.get("route"), "path", "unmatched")
            span.set_attributes({"http.request.method": request.method, "http.route": route,
                                 "http.response.status_code": response.status_code})
            telemetry.record_request(route, request.method, response.status_code, elapsed_ms)
            LOGGER.info("http_request method=%s route=%s status=%s duration_ms=%s trace=%s",
                        request.method, route, response.status_code, elapsed_ms, request.state.trace)
            response.headers["X-Correlation-ID"] = request.state.trace
            response.headers["Cache-Control"] = "no-store"
            return response

    @app.exception_handler(AppError)
    async def app_error(request: Request, error: AppError):
        return safe_error(error, request)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _error: RequestValidationError):
        return safe_error(AppError("validation", "Check the field, workspace and request values.", 422), request)

    @app.exception_handler(psycopg.Error)
    async def storage_error(request: Request, error: psycopg.Error):
        LOGGER.error("postgres_failure type=%s trace=%s", type(error).__name__, request.state.trace)
        return safe_error(AppError("storage_unavailable", "PostgreSQL is unavailable. Inspect request history before retrying.", 503, True), request)

    def principal(credentials: HTTPAuthorizationCredentials | None = Depends(BEARER)) -> str:
        token = credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else None
        if token not in IDENTITIES:
            raise AppError("authentication_required", "Select a synthetic farm identity to continue.", 401)
        return token

    def write_header(x_requested_with: str = Header(..., alias="X-Requested-With", description="Required mutation marker. Literal value farm-advisor.")):
        return x_requested_with

    def identity(actor: str = Depends(principal)) -> str:
        return actor

    @app.get("/api/v1/demo-identities", tags=["Identity"], summary="List synthetic demo identities")
    async def demo_identities():
        return {"identities": [{"token": token, **details} for token, details in IDENTITIES.items()],
                "mode": "Local synthetic picker only; not production authentication."}

    @app.get("/api/v1/session", tags=["Identity"], summary="Read the authenticated synthetic identity")
    async def session(actor: str = Depends(identity)):
        return IDENTITIES[actor]

    @app.get("/api/v1/workspaces", tags=["Farm context"], summary="List workspaces authorized for this identity")
    async def workspaces(actor: str = Depends(identity)):
        return {"workspaces": [WORKSPACES[key] for key in IDENTITIES[actor]["workspaces"]]}

    @app.get("/api/v1/fields", tags=["Farm context"], summary="List synthetic fields in an authorized workspace")
    async def fields(workspace_id: str, actor: str = Depends(identity)):
        authorize(actor, workspace_id)
        return {"fields": [{key: value[key] for key in (
            "id", "name", "workspace_id", "crop", "crop_cycle_id", "area_hectares",
            "soil_moisture_percent", "moisture_target_percent",
        )} for value in FIELDS.values() if value["workspace_id"] == workspace_id]}

    @app.get("/api/v1/capabilities", tags=["MCP"], summary="Discover approved tools, resources and prompts from the live MCP server")
    async def capabilities(workspace_id: str, request: Request, actor: str = Depends(identity)):
        authorize(actor, workspace_id)
        return {"capabilities": await adapter.catalogue(actor, workspace_id, request.state.trace)}

    @app.get("/api/v1/resources/fields/{field_id}", tags=["MCP"], summary="Read one scoped field-context MCP resource")
    async def field_resource(field_id: str, workspace_id: str, request: Request, actor: str = Depends(identity)):
        authorize(actor, workspace_id)
        return await adapter.read_context(actor, workspace_id, field_id, request.state.trace)

    @app.post("/api/v1/requests", response_model=RequestOut, tags=["Advisor"], summary="Generate an evidence-backed irrigation review")
    async def create_request(
        body: RequestInput,
        request: Request,
        idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
        actor: str = Depends(identity),
        _write_header: str = Depends(write_header),
    ):
        authorize(actor, body.workspace_id)
        field = FIELDS.get(body.field_id)
        if not field or field["workspace_id"] != body.workspace_id:
            raise AppError("permission_denied", "Selected field is not available in this workspace.", 403)
        request_id, fresh = store.create_request(actor, body.model_dump(mode="json"), idempotency_key, request.state.trace)
        if fresh:
            try:
                recommendation = await agent.run(
                    actor, body.workspace_id, body.field_id, request_id, body.question, request.state.trace,
                )
                store.finish(actor, body.workspace_id, request_id, request.state.trace,
                             result=recommendation.model_dump(mode="json"))
            except AppError as error:
                store.finish(actor, body.workspace_id, request_id, request.state.trace,
                             error={"category": error.category, "message": error.message, "retryable": error.retryable})
                raise
        return store.request(actor, body.workspace_id, request_id)

    @app.get("/api/v1/requests/{request_id}", response_model=RequestOut, tags=["Advisor"], summary="Read a request and its MCP invocation evidence")
    async def request_detail(request_id: str, workspace_id: str, actor: str = Depends(identity)):
        return store.request(actor, workspace_id, request_id)

    @app.get("/api/v1/history", tags=["History"], summary="Read actor-scoped request and audit history")
    async def history(workspace_id: str, actor: str = Depends(identity)):
        return store.history(actor, workspace_id)

    @app.post("/api/v1/requests/{request_id}/feedback", response_model=StatusOut, tags=["Feedback"], summary="Record usefulness or a safety concern")
    async def feedback(request_id: str, body: FeedbackInput, actor: str = Depends(identity),
                       _write_header: str = Depends(write_header)):
        if body.rating != "helpful" and not body.reason.strip():
            raise AppError("validation", "A reason is required for incorrect or unsafe feedback.", 422)
        store.feedback(request_id, actor, body.workspace_id, body.rating, body.reason)
        return {"status": "recorded"}

    @app.get("/api/v1/admin/capabilities", tags=["Administration"], summary="Read capability policy as an administrator")
    async def admin_capabilities(workspace_id: str, actor: str = Depends(identity)):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Capability administration requires the synthetic administrator.", 403)
        authorize(actor, workspace_id)
        return {"capabilities": [{"name": name, "enabled": enabled} for name, enabled in store.capabilities(workspace_id, True).items()]}

    @app.patch("/api/v1/admin/capabilities/{capability_id}", response_model=StatusOut, tags=["Administration"], summary="Enable or disable a workspace capability")
    async def set_capability(capability_id: str, body: PolicyInput, request: Request,
                             actor: str = Depends(identity), _write_header: str = Depends(write_header)):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Capability administration requires the synthetic administrator.", 403)
        workspace_id = body.workspace_id
        enabled = body.enabled
        authorize(actor, workspace_id)
        store.set_capability(workspace_id, capability_id, enabled, actor, request.state.trace)
        return {"status": "updated"}

    @app.get("/api/v1/health", response_model=HealthOut, tags=["Operations"], summary="Check PostgreSQL readiness and runtime versions")
    async def health():
        store.ready()
        return {"status": "ready", "database_engine": "PostgreSQL", "protocol_version": PROTOCOL_VERSION,
                "mcp_sdk": "2.3.0", "orchestration": "LangChain + LangGraph", "mode": "synthetic-local-demo"}

    @app.get("/api/v1/telemetry", tags=["Operations"], summary="Read local OpenTelemetry counters as an administrator")
    async def metrics(actor: str = Depends(identity)):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Telemetry inspection requires the synthetic administrator.", 403)
        return telemetry.snapshot()

    return app


app = create_app()