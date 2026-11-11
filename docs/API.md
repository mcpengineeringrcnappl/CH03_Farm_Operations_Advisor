# Farm Operations Advisor HTTP API

The authoritative contract is generated from FastAPI. Use the in-app [API Explorer](http://localhost:5176/api), [Swagger UI](http://localhost:5176/docs), or [OpenAPI JSON](http://localhost:5176/openapi.json). The direct backend is available at `http://localhost:8003`.

All protected routes require `Authorization: Bearer <demo-token>`. The only tokens are local synthetic identities: `demo-farmer`, `demo-agronomist`, `demo-cooperative`, and `demo-admin`. Mutating routes also require `X-Requested-With: farm-advisor`. These values are not production authentication or CSRF protection.

## HTTP operations

| Method | Path | Purpose | Access |
|---|---|---|---|
| GET | `/api/v1/health` | PostgreSQL readiness and runtime/protocol metadata | Public local health |
| GET | `/api/v1/telemetry` | Read local HTTP/MCP counters | Synthetic administrator |
| GET | `/api/v1/demo-identities` | List synthetic identity labels and permitted workspace IDs | Public local demo |
| GET | `/api/v1/session` | Resolve the current bearer identity | Authenticated |
| GET | `/api/v1/workspaces` | List workspaces allowed for the identity | Authenticated |
| GET | `/api/v1/fields?workspace_id=...` | List synthetic fields within an authorized workspace | Authenticated, scoped |
| GET | `/api/v1/capabilities?workspace_id=...` | Discover enabled MCP tools, resources and prompts from the real server | Authenticated, scoped |
| GET | `/api/v1/resources/fields/{field_id}?workspace_id=...` | Read the matching MCP field-context resource | Authenticated, scoped |
| POST | `/api/v1/requests` | Run the bounded LangGraph field advisory | Authenticated, scoped, idempotency key |
| GET | `/api/v1/requests/{request_id}?workspace_id=...` | Read request, result, MCP invocations and correlation ID | Request owner and workspace |
| GET | `/api/v1/history?workspace_id=...` | Read request and audit history | Authenticated, scoped |
| POST | `/api/v1/requests/{request_id}/feedback` | Record helpful, incorrect or unsafe feedback | Request owner and workspace |
| GET | `/api/v1/admin/capabilities?workspace_id=...` | Inspect capability policy | Synthetic administrator |
| PATCH | `/api/v1/admin/capabilities/{capability_id}` | Enable/disable a registered workspace capability | Synthetic administrator |

### Create an advisory

`POST /api/v1/requests` requires the `Idempotency-Key` header (8-100 characters) and the `X-Requested-With: farm-advisor` header.

```json
{
  "workspace_id": "north-acre",
  "field_id": "north-field-1",
  "question": "What conditions should we review before changing the schedule?"
}
```

The response contains the typed `Recommendation`, provenance-bearing `sources`, `workflow_steps`, protocol/template versions, persisted `invocations`, and `correlation_id`. Reusing an idempotency key with changed input returns `409`. A request still being processed is not silently replayed.

### Stable errors

Errors use `{ "error": { "category", "message", "retryable", "correlation_id" } }`. Common categories include `authentication_required`, `permission_denied`, `not_found`, `capability_disabled`, `conflict`, `validation`, `provider_contract`, and `storage_unavailable`. Internal stack traces, bearer tokens and environment values are not returned.

## MCP capabilities

MCP is a distinct protocol connection using the official Python SDK over stdio. The React browser does not call MCP directly. `backend/app/farm_mcp.py` is the single domain server module.

| Name | Type | Access | Behavior |
|---|---|---|---|
| `farm_catalogue` | Tool | Read-only | List fields in the server-scoped workspace |
| `field_conditions` | Tool | Read-only | Read synthetic soil moisture, pH and sensor provenance |
| `weather_forecast` | Tool | Read-only | Read synthetic local forecast and freshness |
| `equipment_status` | Tool | Read-only | Read synthetic registry status; never operates equipment |
| `irrigation_recommendation` | Tool | Read-only | Calculate a deterministic advisory review cue |
| `farm://{workspace_id}/fields/{field_id}/context` | Resource | Read-only | Return one workspace-scoped context bundle |
| `crop_calendar` | Prompt | Reviewed template | Provide a versioned crop-calendar discussion guide |

The REST API documentation does not replace MCP protocol discovery. Protocol version is negotiated and checked at connection time; capability descriptors include input schemas, owner and read/write classification.