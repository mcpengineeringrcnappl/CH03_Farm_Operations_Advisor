from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api import create_app
from app.domain import PROTOCOL_VERSION
from app.models import Recommendation


class MemoryStore:
    dsn = "test"

    def __init__(self):
        self.requests = {}
        self.policies = {}

    def initialize(self):
        pass

    def guard(self, actor, workspace_id, capability=None):
        from app.domain import authorize
        authorize(actor, workspace_id)

    def create_request(self, actor, payload, key, trace):
        request_id = "request-test"
        if request_id in self.requests:
            return request_id, False
        self.requests[request_id] = {
            "id": request_id, "actor": actor, "workspace_id": payload["workspace_id"],
            "status": "processing", "payload": payload, "result": None, "error": None,
            "created_at": datetime.now(timezone.utc), "correlation_id": trace, "invocations": [],
        }
        return request_id, True

    def finish(self, actor, workspace_id, request_id, trace, result=None, error=None):
        self.requests[request_id].update(status="failed" if error else "completed", result=result, error=error)

    def request(self, actor, workspace_id, request_id):
        return self.requests[request_id]

    def history(self, actor, workspace_id):
        return {"requests": [], "audit": []}

    def feedback(self, request_id, actor, workspace_id, rating, reason):
        return None

    def capabilities(self, workspace_id, include_disabled=False):
        return {"farm_catalogue": True}

    def set_capability(self, workspace_id, capability_id, enabled, actor, trace):
        self.policies[capability_id] = enabled

    def ready(self):
        return None


class FakeAdapter:
    async def catalogue(self, actor, workspace_id, trace):
        return [{"name": "field_conditions", "kind": "tool", "side_effect": False}]


class FakeAgent:
    async def run(self, actor, workspace_id, field_id, request_id, question, trace):
        return Recommendation(
            field={"id": field_id, "name": "River Bend / Field 01", "workspace_id": workspace_id,
                   "crop": "Sweet corn", "crop_cycle_id": "cycle-corn-26", "area_hectares": 18.4,
                   "soil_moisture_percent": 21, "moisture_target_percent": 34},
            priority="review", recommendation="Ask an agronomist to review the synthetic data.",
            rationale=["Synthetic fixture"], moisture_gap_percentage_points=13,
            sources=[{"provider": "farm-operations", "label": "sample", "uri": "farm://north-acre/sample", "updated_at": "2026-11-07T06:00:00Z"}],
            workflow_steps=["soil_context", "compose_advisory"], protocol_version=PROTOCOL_VERSION,
            template_version="1.0", limitations="Synthetic advisory only.",
        )


def client():
    return TestClient(create_app(MemoryStore(), FakeAdapter(), FakeAgent()))


def test_openapi_documents_operations_and_swagger():
    with client() as app:
        schema = app.get("/openapi.json").json()
        assert "/api/v1/requests" in schema["paths"]
        assert "/api/v1/capabilities" in schema["paths"]
        request_parameters = schema["paths"]["/api/v1/requests"]["post"]["parameters"]
        assert {item["name"] for item in request_parameters} >= {"Idempotency-Key", "X-Requested-With"}
        assert app.get("/docs").status_code == 200


def test_workspace_requires_identity_and_enforces_scope():
    with client() as app:
        assert app.get("/api/v1/workspaces").status_code == 401
        response = app.get("/api/v1/workspaces", headers={"Authorization": "Bearer demo-farmer"})
        assert [item["id"] for item in response.json()["workspaces"]] == ["north-acre"]
        denied = app.get("/api/v1/fields?workspace_id=willow-creek", headers={"Authorization": "Bearer demo-farmer"})
        assert denied.status_code == 403


def test_request_returns_advisory_and_correlation_id():
    with client() as app:
        response = app.post("/api/v1/requests", headers={
            "Authorization": "Bearer demo-farmer", "X-Requested-With": "farm-advisor", "Idempotency-Key": "request-key-0001",
        }, json={"workspace_id": "north-acre", "field_id": "north-field-1", "question": "Should we review irrigation?"})
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["status"] == "completed"
        assert payload["result"]["protocol_version"] == PROTOCOL_VERSION
        assert payload["result"]["sources"]
        assert response.headers["x-correlation-id"] == payload["correlation_id"]


def test_mutations_require_app_header_and_field_scope_is_checked():
    with client() as app:
        headers = {"Authorization": "Bearer demo-farmer", "Idempotency-Key": "request-key-0002"}
        missing_header = app.post("/api/v1/requests", headers=headers,
                                  json={"workspace_id": "north-acre", "field_id": "north-field-1"})
        assert missing_header.status_code == 403
        headers["X-Requested-With"] = "farm-advisor"
        foreign = app.post("/api/v1/requests", headers=headers,
                           json={"workspace_id": "north-acre", "field_id": "willow-field-1"})
        assert foreign.status_code == 403


def test_telemetry_is_admin_only_and_counts_requests():
    with client() as app:
        app.get("/api/v1/workspaces", headers={"Authorization": "Bearer demo-farmer"})
        denied = app.get("/api/v1/telemetry", headers={"Authorization": "Bearer demo-farmer"})
        assert denied.status_code == 403
        response = app.get("/api/v1/telemetry", headers={"Authorization": "Bearer demo-admin"})
        assert response.status_code == 200
        assert response.json()["request_count"] >= 2