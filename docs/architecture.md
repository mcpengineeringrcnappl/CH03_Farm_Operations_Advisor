# Architecture and Trust Boundaries

```mermaid
flowchart LR
  U[Farm user] --> UI[React + TypeScript]
  UI --> API[FastAPI host / BFF]
  API --> AUTH[Demo identity + workspace policy]
  API --> GRAPH[LangGraph bounded workflow]
  GRAPH --> LC[LangChain tool wrapper + source Documents]
  LC --> CLIENT[Official MCP stdio client]
  CLIENT --> SERVER[Farm MCP server]
  SERVER --> DOMAIN[Farm domain rules + synthetic sources]
  API --> DB[(PostgreSQL requests / audit / feedback)]
  GRAPH --> OUT[Typed recommendation + provenance]
  OUT --> UI
```

## Runtime boundaries

- The React UI selects a synthetic identity/workspace and presents typed results; it is not an authorization authority.
- FastAPI authenticates the local demo bearer, checks workspace scope, validates field ownership, applies idempotency, and persists request/audit records.
- The LangGraph host executes a fixed sequence: soil context, weather context, equipment context, advisory rule, and typed composition. There is no open-ended agent loop or external model call.
- The MCP adapter launches the configured server with a server-side actor/workspace context, negotiates the pinned protocol version, and allows only registered read-only tool names.
- One MCP server module (`app/farm_mcp.py`) owns the domain capability declarations. Its tools, resource and prompt cannot control pumps or alter schedules.
- PostgreSQL persists request, tool invocation, feedback, and audit metadata. Demo identities and farm/sensor/weather/equipment fixtures are synthetic.

## Data and decision limits

Soil thresholds, weather forecasts, equipment status, crop labels and the recommendation rule are educational fixtures. A `timely-review` result is a deterministic UI cue, not a calibrated model, irrigation prescription or equipment safety check. A qualified operator must use locally validated sources and procedures for real decisions.

The demo bearer values are public local fixtures, not production credentials. Before production use, replace them with a verified identity provider, scoped short-lived credentials, secret management, database migrations, backup/retention policies, threat review, operational SLOs and independent agriculture-domain validation.