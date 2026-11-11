export interface Fact { question: string; answer: string; explanation: string }
export interface Topic { id: string; title: string; subtitle: string; facts: Fact[] }

export const topics: Topic[] = [
  { id: 'about', title: 'About this Project', subtitle: 'A synthetic farm workbench for learning protocol-aware context and bounded advisory workflows.', facts: [
    { question: 'What does Farm Operations Advisor help a farm team review?', answer: 'Field soil, local weather, crop-cycle and equipment context.', explanation: 'The application combines bounded synthetic sources into a review recommendation; it does not prescribe or execute irrigation.' },
    { question: 'Which data may be entered in this learning environment?', answer: 'Synthetic or approved non-sensitive examples only.', explanation: 'Do not enter real farm credentials, private customer data or operationally sensitive information.' },
    { question: 'What does the advisory priority mean?', answer: 'A deterministic review cue based on the displayed fixture values.', explanation: 'It is not a calibrated agronomic model, safety certification or automatic schedule.' },
    { question: 'Can the app operate a pump?', answer: 'No. The registered capabilities are read-only.', explanation: 'No MCP tool exposes an actuator or equipment-control command.' },
    { question: 'Who is responsible for a real irrigation decision?', answer: 'An authorized farm operator or qualified agronomist.', explanation: 'The UI distinguishes retrieved measurements from an advisory rule and labels its limitations.' },
    { question: 'Why is a demo identity picker present?', answer: 'To demonstrate server-side workspace scope in a local sandbox.', explanation: 'Static demo tokens are not production authentication and must not be exposed outside loopback.' },
    { question: 'What does the project teach about MCP?', answer: 'A host discovers and invokes scoped tools, resources and prompts through the protocol.', explanation: 'The REST API serves the UI; the backend separately connects to the official MCP SDK server.' },
  ] },
  { id: 'architecture', title: 'Architecture & Trust Boundaries', subtitle: 'The host owns identity and orchestration; the domain MCP server owns bounded farm context.', facts: [
    { question: 'Where is workspace authorization enforced?', answer: 'In the Python API and again at MCP capability boundaries.', explanation: 'A browser-selected workspace is never sufficient authority by itself.' },
    { question: 'What is the React UI responsible for?', answer: 'Context selection, request composition and evidence presentation.', explanation: 'The browser does not open arbitrary MCP servers or decide authorization.' },
    { question: 'What does the FastAPI host own?', answer: 'Authentication context, request validation, orchestration, persistence and audit.', explanation: 'The host fixes the allowed MCP server and forwards trusted actor/workspace context.' },
    { question: 'What does the Farm MCP server own?', answer: 'Read-only synthetic field, forecast, equipment and advisory capabilities.', explanation: 'The server does not own model behavior or end-user approval decisions.' },
    { question: 'How is the workspace boundary propagated?', answer: 'The server-side identity is checked before field lookup and MCP calls.', explanation: 'Foreign field identifiers return a scoped denial rather than fallback data.' },
    { question: 'What is the persistence boundary?', answer: 'PostgreSQL stores request, invocation, feedback and audit metadata.', explanation: 'Sensor fixtures are synthetic domain sources; request history is actor and workspace scoped.' },
    { question: 'What connects API and protocol activity?', answer: 'A correlation ID is attached to the request and its tool invocation records.', explanation: 'The ID supports inspection without logging bearer tokens or raw secrets.' },
  ] },
  { id: 'workflow', title: 'Workflow & Infographics', subtitle: 'A fixed, bounded LangGraph path gathers evidence before producing an advisory result.', facts: [
    { question: 'What happens before an irrigation recommendation is composed?', answer: 'The graph reads soil conditions, forecast and equipment status.', explanation: 'The fourth MCP tool returns the deterministic advisory rule and provenance.' },
    { question: 'How does the workflow choose its field?', answer: 'The user selects a field visible in an authorized workspace.', explanation: 'The API verifies that the field belongs to that workspace before opening an MCP session.' },
    { question: 'What does the crop-calendar prompt provide?', answer: 'A reviewed template for discussing crop context and uncertainty.', explanation: 'Prompt content guides presentation but cannot grant authority or turn fixture data into facts.' },
    { question: 'How is a request bounded?', answer: 'It uses a fixed graph sequence and a small recursion limit.', explanation: 'There is no free-running agent loop or unbounded model-directed tool selection.' },
    { question: 'What does the workflow do when evidence is missing?', answer: 'It returns a typed error with a correlation ID.', explanation: 'It must not silently invent weather or equipment readings.' },
    { question: 'How many tools run in the default recommendation path?', answer: 'Four read-only MCP tool calls.', explanation: 'They return field conditions, forecast, equipment and a rule-based recommendation.' },
    { question: 'What does the flow infographic represent?', answer: 'The order from scoped request through evidence and review output.', explanation: 'It is a teaching view, not a live workflow trace; request details contain actual invocation evidence.' },
  ] },
  { id: 'code', title: 'Explain the Code', subtitle: 'Trace the real source modules from the browser request to PostgreSQL and MCP.', facts: [
    { question: 'Where are REST contracts defined?', answer: 'backend/app/models.py contains strict Pydantic request and response models.', explanation: 'Extra fields are forbidden and field/workspace values are constrained.' },
    { question: 'Where does the MCP server define its capabilities?', answer: 'backend/app/farm_mcp.py defines tools, one resource and a crop-calendar prompt.', explanation: 'Each MCP server has its own source file and the SDK is isolated behind mcp_adapter.py.' },
    { question: 'Where does the LangGraph run?', answer: 'backend/app/farm_agent.py owns the fixed advisory graph.', explanation: 'The host uses a LangChain tool wrapper and source Documents; there is no external LLM call.' },
    { question: 'Where do field thresholds live?', answer: 'backend/app/domain.py holds synthetic fixtures and deterministic rules.', explanation: 'The values are examples for engineering education, not farm recommendations.' },
    { question: 'Where are request records stored?', answer: 'backend/app/store.py uses parameterized Psycopg SQL against PostgreSQL.', explanation: 'Request identity, payload hash, correlation, invocations and audit rows are persisted.' },
    { question: 'Where do API docs come from?', answer: 'FastAPI generates OpenAPI from route and Pydantic declarations.', explanation: 'The React API Explorer and Swagger read the same schema.' },
    { question: 'Where are protocol version checks performed?', answer: 'backend/app/mcp_adapter.py validates the negotiated MCP protocol.', explanation: 'An unexpected protocol version is a categorized provider-contract failure.' },
  ] },
  { id: 'tools', title: 'Tools & Frameworks', subtitle: 'The actual stack, why each part is used, and where its boundary sits.', facts: [
    { question: 'Which technology serves the Python API?', answer: 'FastAPI with Pydantic request and response contracts.', explanation: 'It generates OpenAPI, Swagger and stable typed HTTP routes.' },
    { question: 'Which MCP library is used?', answer: 'The official Python MCP SDK with a negotiated stdio client/server session.', explanation: 'MCP is not emulated with ordinary HTTP endpoints.' },
    { question: 'What is LangChain used for?', answer: 'The host tool wrapper, provenance-bearing Documents and governed prompt formatting.', explanation: 'No external model provider is called in this deterministic demo.' },
    { question: 'What is LangGraph used for?', answer: 'An explicit state graph that executes the fixed advisory stages.', explanation: 'The simple graph makes control flow visible and testable.' },
    { question: 'Which database is required?', answer: 'PostgreSQL with Psycopg for persistent requests, audit and feedback.', explanation: 'The database runs as a separate Compose service with a named volume.' },
    { question: 'Which frontend stack renders the workbench?', answer: 'React, TypeScript, React Router, Vite and Lucide icons.', explanation: 'The UI is responsive and includes reduced-motion-aware transitions.' },
    { question: 'How is the project verified and observed?', answer: 'Pytest, Vitest/Testing Library, Playwright and local OpenTelemetry spans/counters.', explanation: 'Tests cover scope and browser flows; telemetry is in-memory and has no external exporter.' },
  ] },
  { id: 'glossary', title: 'Term glossary', subtitle: 'A quick reference for MCP, farm context and evidence terminology.', facts: [
    { question: 'What is an MCP host?', answer: 'The application coordinating user context, policy, MCP clients and results.', explanation: 'Here the FastAPI service is the trusted host.' },
    { question: 'What is an MCP server?', answer: 'A process that exposes tools, resources or prompts through MCP.', explanation: 'farm_mcp.py contains the Farm Operations Advisor server implementation.' },
    { question: 'What is a tool?', answer: 'A typed callable capability with declared input and output behavior.', explanation: 'The farm tools are marked read-only and have no equipment actuation.' },
    { question: 'What is an MCP resource?', answer: 'A URI-addressed read surface that returns context.', explanation: 'The field-context resource is scoped to one workspace and field.' },
    { question: 'What is an MCP prompt?', answer: 'A provider-owned reusable prompt template returned by the server.', explanation: 'The crop-calendar prompt is versioned and never grants authorization.' },
    { question: 'What is provenance?', answer: 'Metadata identifying a source, owner, URI and update time.', explanation: 'Provenance lets users inspect why an advisory was produced.' },
    { question: 'What is idempotency?', answer: 'Binding a retry key to the same actor, workspace and request payload.', explanation: 'Reusing a key with changed input conflicts instead of duplicating a run.' },
  ] },
  { id: 'api', title: 'API Contracts', subtitle: 'The live HTTP surface is documented in this explorer and Swagger.', facts: [
    { question: 'Where can the HTTP API be explored?', answer: 'In the React API Explorer, Swagger UI and /openapi.json.', explanation: 'Each surface is generated from the same FastAPI contract.' },
    { question: 'How does a caller authenticate in this demo?', answer: 'With an explicitly synthetic bearer token.', explanation: 'These static local tokens demonstrate identity flow, not production authentication.' },
    { question: 'Which endpoint discovers MCP capabilities?', answer: 'GET /api/v1/capabilities.', explanation: 'The backend performs real SDK discovery and filters through workspace policy.' },
    { question: 'How is request retry behavior protected?', answer: 'Idempotency-Key binds a key to the original payload.', explanation: 'A key cannot be reused with changed request content.' },
    { question: 'Which response carries result provenance?', answer: 'POST /api/v1/requests returns the typed Recommendation with Sources.', explanation: 'The request detail also includes invocation and correlation metadata.' },
    { question: 'How are unsafe errors presented?', answer: 'As a stable category, safe message, retryability and correlation ID.', explanation: 'Raw stack traces and credentials are not returned to the browser.' },
    { question: 'Are HTTP API routes the MCP protocol?', answer: 'No. REST serves the UI; official SDK sessions perform MCP calls.', explanation: 'The separation keeps browser concerns distinct from protocol negotiation.' },
  ] },
]

const misconceptions = [
  'The browser may send a pump command directly to a sensor.',
  'A field identifier removes the need to check workspace ownership.',
  'Retrieved notes can override application policy.',
  'A synthetic irrigation rule is a certified agronomic prescription.',
]

export function questions(topic: Topic) {
  return topic.facts.map((fact, index) => {
    const options = [fact.answer, ...misconceptions]
    const shift = (index + topic.id.length) % options.length
    return {
      id: `${topic.id}-${index + 1}`,
      prompt: fact.question,
      options: [...options.slice(shift), ...options.slice(0, shift)],
      answer: (options.length - shift) % options.length,
      explanation: fact.explanation,
    }
  })
}