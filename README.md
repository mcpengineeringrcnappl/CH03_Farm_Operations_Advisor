# Farm Operations Advisor

Chapter 3 implementation from the MCP Engineering project PRDs. This isolated learning workbench demonstrates a farm team's path from an authorized request to soil, weather and equipment evidence, then to a bounded irrigation-review advisory.

> Synthetic agriculture sandbox only. Farms, fields, crops, readings, forecasts and equipment statuses are fixtures. The result is not an agronomic prescription or safety inspection. No actuator, pump, schedule or external system can be changed. Do not enter real operationally sensitive information.

## Run with Docker Compose

Prerequisites: Docker Engine/Desktop with Compose v2 and an internet connection for the initial image build. Create a private database password once:

```bash
python3 -c 'import os,secrets; fd=os.open(".env", os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600); f=os.fdopen(fd,"w"); f.write("POSTGRES_PASSWORD="+secrets.token_urlsafe(32)+"\nFARM_SUBNET=10.253.46.0/24\n"); f.close()'
docker compose up --build -d
docker compose ps
```

Keep the ignored `.env` for later restarts. The command refuses to overwrite an existing credential file. Database state persists in the `farm-data` named volume. Services bind to loopback only.

| Surface | URL |
|---|---|
| Farm workbench | <http://localhost:5176> |
| Knowledge Base | <http://localhost:5176/knowledge/about> |
| API Explorer | <http://localhost:5176/api> |
| Swagger UI | <http://localhost:5176/docs> or <http://localhost:8003/docs> |
| OpenAPI JSON | <http://localhost:5176/openapi.json> |
| Backend readiness | <http://localhost:8003/api/v1/health> |

Local demo bearer identities are `demo-farmer`, `demo-agronomist`, `demo-cooperative` and `demo-admin`. These are public fixtures, not passwords or production authentication. Never expose this stack outside loopback.

Useful operations:

```bash
docker compose logs --tail=80 backend
docker compose stop       # keeps database data and .env
docker compose up -d      # resumes the same project
```

## Try the workflow

1. Select the North Acre workspace and a synthetic field.
2. Select **Build field advisory**. The host checks identity and field scope before opening the MCP client.
3. Inspect the returned rule, four source records, workflow trace, protocol version and correlation ID.
4. Open **MCP capabilities** and inspect the server-discovered tools, resource template and crop-calendar prompt.
5. Open **Request history** to inspect PostgreSQL request and audit records.
6. Use **Knowledge Base** for project context, architecture, workflow, code, tools/frameworks, glossary and API concepts.
7. Use **Check My Understanding** for seven questions per Knowledge Base topic.
8. Open **API Explorer** or **Swagger UI** to inspect the live FastAPI contract.

## Implemented technology

| Technology | Role |
|---|---|
| Python 3.13, FastAPI, Pydantic | Typed backend, authentication boundary, generated OpenAPI/Swagger |
| Official MCP Python SDK 2.3.0 | Real stdio client/server session with negotiated protocol `2026-07-28` |
| LangChain 1.x | Read-only tool wrapper, provenance Documents and governed prompt formatting |
| LangGraph 1.x | Fixed, bounded field-context and advisory graph; no external model invocation |
| PostgreSQL 17, Psycopg 3 | Persistent requests, tool invocations, audit, feedback and capability policy |
| OpenTelemetry SDK | Local HTTP/MCP spans, request counters and latency measurements; external export is off |
| React 19, TypeScript, React Router, Vite, Lucide | Responsive advisor, API explorer, Knowledge Base and quizzes |
| pytest, Vitest, Playwright | Domain, API, MCP protocol, frontend and browser acceptance tests |
| Docker Compose, nginx | Isolated PostgreSQL, API and React/static frontend services |

Every dependency is pinned in [backend/requirements.lock](backend/requirements.lock) and [frontend/package-lock.json](frontend/package-lock.json). `LANGSMITH_TRACING` is disabled. User questions are stored as request notes and are not sent to an external model.

## API reference

See [docs/API.md](docs/API.md) for all HTTP routes, security headers, error envelopes and MCP capability contracts. The in-app API Explorer and Swagger both load FastAPI's generated `/openapi.json`; they are not separately maintained copies.

Protected HTTP routes require `Authorization: Bearer <demo-token>`. Mutating requests also require `X-Requested-With: farm-advisor`; recommendation creation requires an `Idempotency-Key`. The selected identity is resolved server-side, and field/workspace scope is rechecked by the MCP server.

## Tests and screenshots

Backend tests, including actual MCP SDK discovery/tool/resource/prompt calls, run against the Compose PostgreSQL service:

```bash
docker compose exec -T backend python -m pytest -q -p no:cacheprovider
```

Frontend checks:

```bash
cd frontend
npm ci
npm test
npm run build
npx playwright install chromium   # only if Playwright's matching browser is absent
npm run test:e2e
npm run screenshots              # requires the running Compose app
```

The [working-project screenshots](docs/screenshots/index.md) are captured from the live Compose UI and linked below. They use synthetic data only.

- [Farm advisor](docs/screenshots/01-farm-advisor.png)
- [MCP capabilities](docs/screenshots/02-mcp-capabilities.png)
- [About this Project](docs/screenshots/03-about-project.png)
- [Explain the Code](docs/screenshots/05-explain-the-code.png)
- [Tools & Frameworks](docs/screenshots/06-tools-and-frameworks.png)
- [Term glossary](docs/screenshots/07-term-glossary.png)
- [Check My Understanding](docs/screenshots/08-check-understanding.png)
- [API Explorer](docs/screenshots/09-api-explorer.png)
- [Swagger UI](docs/screenshots/10-swagger.png)
- [Admin capability and telemetry controls](docs/screenshots/13-admin-observability.png)
- [Mobile layout](docs/screenshots/12-farm-advisor-mobile.png)

## Project boundary

The PRD catalogue contains 45 projects. Chapters 1 and 2 have separate implementations in sibling folders; this directory implements Chapter 3. Later chapter PRDs remain separate work and must not be inferred to be implemented by this project.