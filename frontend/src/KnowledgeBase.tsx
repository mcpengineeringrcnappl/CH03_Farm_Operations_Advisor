import { Activity, BookOpen, Braces, Code2, Database, Leaf, Network, ShieldCheck, Sprout, Workflow } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { topics } from './knowledge'

const stack = [
  { icon: Sprout, step: '01 / Context', name: 'React + TypeScript', note: 'Farm workspace and evidence UI', tone: 'mint' },
  { icon: Braces, step: '02 / Host', name: 'FastAPI + Pydantic', note: 'Typed REST, policy and OpenAPI', tone: 'sun' },
  { icon: Network, step: '03 / Protocol', name: 'Official MCP SDK', note: 'Scoped tools, resource and prompt', tone: 'blue' },
  { icon: Workflow, step: '04 / Orchestration', name: 'LangChain + LangGraph', note: 'Bounded evidence and advisory flow', tone: 'coral' },
  { icon: Database, step: '05 / Persistence', name: 'PostgreSQL', note: 'Requests, audit and feedback', tone: 'green' },
  { icon: Activity, step: '06 / Observability', name: 'OpenTelemetry SDK', note: 'Local HTTP/MCP spans and metrics', tone: 'blue' },
]

function ArchitectureMap() {
  return <ol className="architecture-map" aria-label="Farm advisor request flow">
    {stack.map(({ icon: Icon, step, name, note, tone }) => <li className={`architecture-node ${tone}`} key={step}>
      <span className="architecture-icon"><Icon size={20} aria-hidden /></span><small>{step}</small><strong>{name}</strong><span>{note}</span>
    </li>)}
  </ol>
}

export function KnowledgeBase() {
  const { topicId = 'about' } = useParams()
  const topic = topics.find((item) => item.id === topicId)
  if (!topic) return <section className="page"><h1>Topic not found</h1><Link to="/knowledge/about">About this Project</Link></section>
  return <section className="page knowledge-page">
    <header className="page-heading"><p className="eyebrow">KNOWLEDGE BASE / CHAPTER 03</p><h1>{topic.title}</h1><p>{topic.subtitle}</p></header>
    <nav className="knowledge-tabs" aria-label="Knowledge Base topics">
      {topics.map((item) => <Link className={item.id === topic.id ? 'selected' : ''} key={item.id} to={`/knowledge/${item.id}`}>{item.title}</Link>)}
    </nav>
    {topic.id === 'about' && <>
      <div className="about-banner"><div><span className="eyebrow">FIELD CONTEXT / HUMAN REVIEW</span><h2>Read the land.<br /><em>Keep decisions human.</em></h2><p>A practical learning project for evidence-first agriculture workflows using official MCP capabilities.</p></div><div className="field-illustration" aria-label="Illustration of field rows and irrigation lines"><span /><span /><span /><span /><span /></div></div>
      <div className="metric-strip"><div><strong>45</strong><span>chapter PRDs in the collection</span></div><div><strong>4</strong><span>read tools in the advisory path</span></div><div><strong>0</strong><span>equipment commands exposed</span></div></div>
    </>}
    {topic.id === 'architecture' && <>
      <div className="callout"><ShieldCheck size={20} /><p><strong>Trust boundary:</strong> verified demo identity and workspace scope travel from the host to one configured MCP server. Retrieved text and tool metadata remain untrusted data.</p></div>
      <ArchitectureMap />
    </>}
    {topic.id === 'workflow' && <div className="workflow-infographic" aria-label="Four MCP reads flow into a bounded irrigation advisory">
      {['Soil conditions', 'Weather forecast', 'Equipment status', 'Irrigation rule'].map((step, index) => <div className="workflow-step" key={step}><span>0{index + 1}</span><strong>{step}</strong><small>{index === 3 ? 'Deterministic review cue' : 'Read-only MCP evidence'}</small></div>)}
      <div className="workflow-output"><Leaf size={19} /><strong>Evidence-backed review</strong><span>No schedule change or equipment action</span></div>
    </div>}
    {topic.id === 'code' && <div className="code-map">
      <div className="code-flow"><span>React request</span><b>→</b><span>api.py</span><b>→</b><span>farm_agent.py</span><b>→</b><span>mcp_adapter.py</span><b>→</b><span>farm_mcp.py</span><b>→</b><span>domain.py</span></div>
      <article className="code-note"><Code2 size={20} /><p><strong>Actual source map.</strong> The host validates identity and workspace, invokes only approved read tools, validates the response, and stores the result and audit evidence in PostgreSQL. There is no model-generated actuator call.</p></article>
    </div>}
    {topic.id === 'tools' && <>
      <ArchitectureMap />
      <div className="tool-version"><Database size={18} /><span>Exact Python pins: <code>backend/requirements.lock</code></span><span>React pins: <code>frontend/package-lock.json</code></span><span>Compose services: PostgreSQL · API · React/nginx</span></div>
    </>}
    {topic.id === 'glossary' && <div className="glossary-banner"><BookOpen size={24} /><div><strong>MCP terms in field context</strong><p>Tools are callable operations, resources are URI-addressed context, and prompts are reusable provider templates. None of those surfaces grants user permission.</p></div></div>}
    {topic.id === 'api' && <div className="callout"><Braces size={20} /><p>The API Explorer and Swagger render the same live OpenAPI schema. REST serves the React client; backend MCP connections use the official protocol SDK.</p><Link className="inline-link" to="/api">Open API Explorer</Link><a className="inline-link" href="/docs" target="_blank" rel="noreferrer">Open Swagger UI</a></div>}
    <div className={topic.id === 'glossary' ? 'glossary-grid' : 'fact-grid'}>
      {topic.facts.map((fact, index) => <article className="fact-item" key={fact.question}>
        <span className="fact-index">{String(index + 1).padStart(2, '0')}</span><div><h2>{fact.question}</h2><p><strong>{fact.answer}</strong></p><p className="muted">{fact.explanation}</p></div>
      </article>)}
    </div>
    {topic.id === 'code' && <article className="source-boundary"><h2>Per-agent and per-MCP ownership</h2><p>The chapter demonstration uses one host agent in <code>backend/app/farm_agent.py</code> and one MCP server in <code>backend/app/farm_mcp.py</code>. Protocol and domain responsibilities stay in separate modules.</p></article>}
    <Link className="quiz-cta" to="/quiz">Check My Understanding <span>7 questions for this topic →</span></Link>
  </section>
}

export function Quiz() {
  return <section className="page quiz-page"><p className="eyebrow">7 TOPICS / 49 QUESTIONS</p><h1>Check My Understanding</h1><p className="page-intro">Choose a topic, answer all seven questions, then review the explanations.</p><Link className="inline-link" to={`/knowledge/${topics[0].id}`}>Return to About this Project</Link></section>
}