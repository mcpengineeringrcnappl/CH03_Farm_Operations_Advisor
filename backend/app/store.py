import hashlib
import json
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .domain import CAPABILITY_NAMES, IDENTITIES, WORKSPACES, authorize
from .models import AppError


def now():
    return datetime.now(timezone.utc)


def fingerprint(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


class Store:
    def __init__(self, dsn: str):
        self.dsn = dsn

    @contextmanager
    def connect(self):
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5) as db:
            yield db

    def ready(self):
        with self.connect() as db:
            db.execute("SELECT 1")

    def initialize(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS farm_requests (
                    id TEXT PRIMARY KEY, actor TEXT NOT NULL, workspace_id TEXT NOT NULL,
                    status TEXT NOT NULL, payload JSONB NOT NULL, result JSONB, error JSONB,
                    payload_hash TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL, correlation_id TEXT NOT NULL,
                    UNIQUE(actor, workspace_id, idempotency_key)
                );
                CREATE TABLE IF NOT EXISTS farm_invocations (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES farm_requests(id), actor TEXT NOT NULL,
                    workspace_id TEXT NOT NULL, method TEXT NOT NULL, outcome TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL, protocol TEXT NOT NULL, correlation_id TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS farm_audit_events (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    actor TEXT NOT NULL, workspace_id TEXT NOT NULL, action TEXT NOT NULL,
                    resource TEXT NOT NULL, outcome TEXT NOT NULL, correlation_id TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL
                );
                CREATE TABLE IF NOT EXISTS farm_feedback (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES farm_requests(id), actor TEXT NOT NULL,
                    rating TEXT NOT NULL, reason TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL
                );
                CREATE TABLE IF NOT EXISTS farm_capability_policy (
                    workspace_id TEXT NOT NULL, capability TEXT NOT NULL, enabled BOOLEAN NOT NULL,
                    PRIMARY KEY(workspace_id, capability)
                );
            """)
            with db.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO farm_capability_policy(workspace_id,capability,enabled) VALUES(%s,%s,TRUE) ON CONFLICT DO NOTHING",
                    [(workspace, capability) for workspace in WORKSPACES for capability in CAPABILITY_NAMES],
                )

    def guard(self, actor: str, workspace_id: str, capability: str | None = None):
        authorize(actor, workspace_id)
        if capability:
            with self.connect() as db:
                row = db.execute(
                    "SELECT enabled FROM farm_capability_policy WHERE workspace_id=%s AND capability=%s",
                    (workspace_id, capability),
                ).fetchone()
            if not row or not row["enabled"]:
                raise AppError("capability_disabled", "This farm capability is disabled by workspace policy.", 409)

    def create_request(self, actor: str, payload: dict, key: str, trace: str) -> tuple[str, bool]:
        workspace_id = payload["workspace_id"]
        authorize(actor, workspace_id)
        digest = fingerprint(payload)
        with self.connect() as db:
            previous = db.execute(
                "SELECT id,payload_hash,status FROM farm_requests WHERE actor=%s AND workspace_id=%s AND idempotency_key=%s",
                (actor, workspace_id, key),
            ).fetchone()
            if previous:
                if previous["payload_hash"] != digest:
                    raise AppError("conflict", "Idempotency key is already bound to different input.", 409)
                if previous["status"] == "processing":
                    raise AppError("conflict", "The matching request is still processing. Inspect history before retrying.", 409)
                return previous["id"], False
            request_id = uuid.uuid4().hex
            db.execute(
                "INSERT INTO farm_requests(id,actor,workspace_id,status,payload,payload_hash,idempotency_key,created_at,correlation_id) VALUES(%s,%s,%s,'processing',%s,%s,%s,%s,%s)",
                (request_id, actor, workspace_id, Jsonb(payload), digest, key, now(), trace),
            )
        return request_id, True

    def finish(self, actor: str, workspace_id: str, request_id: str, trace: str, result=None, error=None):
        status = "failed" if error else "completed"
        with self.connect() as db:
            db.execute(
                "UPDATE farm_requests SET status=%s,result=%s,error=%s WHERE id=%s AND actor=%s AND workspace_id=%s",
                (status, Jsonb(result) if result is not None else None, Jsonb(error) if error else None, request_id, actor, workspace_id),
            )
            db.execute(
                "INSERT INTO farm_audit_events(actor,workspace_id,action,resource,outcome,correlation_id,created_at) VALUES(%s,%s,'create_advisory',%s,%s,%s,%s)",
                (actor, workspace_id, request_id, status, trace, now()),
            )

    def request(self, actor: str, workspace_id: str, request_id: str) -> dict:
        self.guard(actor, workspace_id)
        with self.connect() as db:
            row = db.execute(
                "SELECT id,actor,workspace_id,status,payload,result,error,created_at,correlation_id FROM farm_requests WHERE id=%s AND actor=%s AND workspace_id=%s",
                (request_id, actor, workspace_id),
            ).fetchone()
            if not row:
                raise AppError("not_found", "Request is not available in this workspace.", 404)
            row["invocations"] = list(db.execute(
                "SELECT method,outcome,duration_ms,protocol,correlation_id FROM farm_invocations WHERE request_id=%s AND actor=%s AND workspace_id=%s ORDER BY id",
                (request_id, actor, workspace_id),
            ))
            return row

    def record_invocation(self, request_id: str, actor: str, workspace_id: str, method: str,
                          outcome: str, duration_ms: int, protocol: str, trace: str):
        with self.connect() as db:
            db.execute(
                "INSERT INTO farm_invocations(request_id,actor,workspace_id,method,outcome,duration_ms,protocol,correlation_id) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                (request_id, actor, workspace_id, method, outcome, duration_ms, protocol, trace),
            )

    def history(self, actor: str, workspace_id: str) -> dict:
        self.guard(actor, workspace_id)
        with self.connect() as db:
            requests = list(db.execute(
                "SELECT id,status,payload->>'field_id' AS field_id,created_at,correlation_id FROM farm_requests WHERE actor=%s AND workspace_id=%s ORDER BY created_at DESC LIMIT 50",
                (actor, workspace_id),
            ))
            audit = list(db.execute(
                "SELECT action,resource,outcome,correlation_id,created_at FROM farm_audit_events WHERE actor=%s AND workspace_id=%s ORDER BY id DESC LIMIT 50",
                (actor, workspace_id),
            ))
        return {"requests": requests, "audit": audit}

    def feedback(self, request_id: str, actor: str, workspace_id: str, rating: str, reason: str):
        self.request(actor, workspace_id, request_id)
        with self.connect() as db:
            db.execute(
                "INSERT INTO farm_feedback(request_id,actor,rating,reason,created_at) VALUES(%s,%s,%s,%s,%s)",
                (request_id, actor, rating, reason, now()),
            )

    def capabilities(self, workspace_id: str, include_disabled: bool = False) -> dict[str, bool]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT capability,enabled FROM farm_capability_policy WHERE workspace_id=%s", (workspace_id,)
            )
            result = {row["capability"]: row["enabled"] for row in rows}
        return result if include_disabled else {name: enabled for name, enabled in result.items() if enabled}

    def set_capability(self, workspace_id: str, capability: str, enabled: bool, actor: str, trace: str):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Only the synthetic administrator can manage capabilities.", 403)
        if capability not in CAPABILITY_NAMES:
            raise AppError("not_found", "Capability is not registered.", 404)
        with self.connect() as db:
            db.execute(
                "UPDATE farm_capability_policy SET enabled=%s WHERE workspace_id=%s AND capability=%s",
                (enabled, workspace_id, capability),
            )
            db.execute(
                "INSERT INTO farm_audit_events(actor,workspace_id,action,resource,outcome,correlation_id,created_at) VALUES(%s,%s,'capability_policy',%s,%s,%s,%s)",
                (actor, workspace_id, capability, "enabled" if enabled else "disabled", trace, now()),
            )