import { useEffect, useState } from 'react'
import { Activity, CheckCircle2, ChevronDown, CircleHelp, Code2, FileCode2, History, Leaf, Menu, Network, ShieldCheck, Sprout, X } from 'lucide-react'
import type { FormEvent } from 'react'
import { Link, NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import ApiExplorer from './ApiExplorer'
import { api, errorMessage, type AdvisorRequest, type Capability, type FarmField, type Identity, type Workspace } from './api'
import { KnowledgeBase } from './KnowledgeBase'
import { questions, topics } from './knowledge'

function Navigation({ identity, open, onClose }: { identity: Identity | null; open: boolean; onClose: () => void }) {
  return <>
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <Link to="/" className="brand" onClick={onClose}><span className="brand-mark"><Leaf size={22} /></span><span><strong>Fieldnotes</strong><small>FARM OPERATIONS / 03</small></span></Link>
      <p className="nav-caption">WORKSPACE</p>
      <nav className="primary-nav" aria-label="Main navigation">
        <NavLink to="/" end onClick={onClose}><Sprout size={17} />Field advisor</NavLink>
        <NavLink to="/capabilities" onClick={onClose}><Network size={17} />MCP capabilities</NavLink>
        <NavLink to="/history" onClick={onClose}><History size={17} />Request history</NavLink>
        <NavLink to="/api" onClick={onClose}><FileCode2 size={17} />API Explorer</NavLink>
      </nav>
      <p className="nav-caption kb-caption">KNOWLEDGE BASE</p>
      <nav className="knowledge-nav" aria-label="Knowledge Base">
        {topics.map((topic) => <NavLink to={`/knowledge/${topic.id}`} key={topic.id} onClick={onClose}>{topic.title}</NavLink>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="sidebar-status"><span className="status-lamp" /><span>Local synthetic environment</span></div>
        {identity?.role === 'administrator' && <NavLink className="admin-nav" to="/admin" onClick={onClose}><ShieldCheck size={17} />Capability policy</NavLink>}
        <a className="swagger-link" href="/docs" target="_blank" rel="noreferrer"><FileCode2 size={15} />Swagger UI <span>↗</span></a>
        <NavLink className="quiz-link" to="/quiz" onClick={onClose}><CheckCircle2 size={18} />Check My Understanding</NavLink>
      </div>
    </aside>
    {open && <button aria-label="Close navigation" className="nav-scrim" onClick={onClose} />}
  </>
}

function FlowInfographic() {
  return <ol className="flow-map" aria-label="MCP-backed farm advisory flow">
    {[['01', 'Select a field', 'Identity + workspace scope'], ['02', 'Read farm context', 'Four read-only MCP tools'], ['03', 'Review the evidence', 'Soil · weather · equipment'], ['04', 'Decide with a human', 'No equipment command']].map(([number, title, caption]) => <li key={number}><span>{number}</span><strong>{title}</strong><small>{caption}</small></li>)}
  </ol>
}

function Dashboard({ fields, workspaceId, onCreated }: { fields: FarmField[]; workspaceId: string; onCreated: (record: AdvisorRequest) => void }) {
  const [fieldId, setFieldId] = useState(fields[0]?.id ?? '')
  const [question, setQuestion] = useState('')
  const [record, setRecord] = useState<AdvisorRequest | null>(null)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState('')
  useEffect(() => { if (!fields.some((field) => field.id === fieldId)) setFieldId(fields[0]?.id ?? '') }, [fields, fieldId])
  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true); setFailure('')
    try {
      const value = await api<AdvisorRequest>('/requests', {
        method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() },
        body: { workspace_id: workspaceId, field_id: fieldId, question },
      })
      setRecord(value); onCreated(value)
    } catch (error) { setFailure(errorMessage(error)) }
    finally { setBusy(false) }
  }
  const result = record?.result
  return <section className="page dashboard-page">
    <header className="dashboard-hero"><div><p className="eyebrow">CHAPTER 03 / AGRICULTURE SANDBOX</p><h1>Better context.<br /><em>Thoughtful action.</em></h1><p>Bring field readings, local forecasts and equipment context together before a farm operator makes a decision.</p><span className="synthetic-label"><span /> SYNTHETIC DATA · ADVISORY ONLY</span></div><div className="hero-art" aria-label="Stylized field rows"><div className="sun-disc" /><div className="field-row row-one" /><div className="field-row row-two" /><div className="field-row row-three" /><div className="field-river" /></div></header>
    <FlowInfographic />
    <div className="dashboard-columns">
      <form className="request-panel" onSubmit={(event) => void submit(event)}>
        <div className="section-heading"><div><p className="eyebrow">SCOPED FIELD REQUEST</p><h2>Ask the farm advisor</h2></div><span className="read-only-badge"><ShieldCheck size={15} /> Read only</span></div>
        <label>Field<select aria-label="Select a field" required value={fieldId} onChange={(event) => setFieldId(event.target.value)}>{fields.map((field) => <option value={field.id} key={field.id}>{field.name} · {field.crop}</option>)}</select></label>
        <label>Question <span className="optional">optional</span><textarea rows={3} maxLength={500} value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Example: What conditions should we review before changing the schedule?" /></label>
        <p className="field-note">Question text is retained with the request; it is not interpreted by an external model.</p>
        <button className="primary-button" disabled={busy || !fieldId}>{busy ? 'Reviewing evidence…' : 'Build field advisory'} <ChevronDown size={16} /></button>
        {failure && <div className="error-banner" role="alert">{failure}</div>}
      </form>
      <aside className="principle-panel"><div className="principle-icon"><Activity size={21} /></div><p className="eyebrow">OPERATING PRINCIPLE</p><h2>Evidence before irrigation.</h2><p>Soil sensors, forecasts and equipment status inform a conversation. They do not operate machinery or replace local expertise.</p><ul><li>Every source is labelled synthetic.</li><li>Equipment context is not a safety inspection.</li><li>Recommendation limits stay visible.</li></ul></aside>
    </div>
    {record && result && <section className="result-section" aria-label="Advisory result">
      <div className="result-heading"><div><p className="eyebrow">REQUEST {record.id.slice(0, 12)} / {result.priority.toUpperCase()}</p><h2>{result.field.name}</h2><p>{result.field.crop} · {result.field.area_hectares} ha · moisture gap to review threshold {result.moisture_gap_percentage_points} percentage points</p></div><span className={`priority-chip ${result.priority}`}>{result.priority.replace('-', ' ')}</span></div>
      <div className="result-body"><article className="recommendation-copy"><h3>Advisory</h3><p>{result.recommendation}</p><p className="muted">{result.limitations}</p><h3>What informed this review</h3><ul>{result.rationale.map((item) => <li key={item}>{item}</li>)}</ul></article>
        <article className="source-panel"><h3>Evidence provenance</h3>{result.sources.map((source) => <div className="source-row" key={source.uri}><strong>{source.label}</strong><code>{source.uri}</code><small>{source.provider} · {source.updated_at} · {source.classification}</small></div>)}<details><summary>Actual MCP invocation trace</summary><pre>{JSON.stringify(record.invocations, null, 2)}</pre></details></article></div>
      <div className="trace-line">Correlation <code>{record.correlation_id}</code><span>·</span> Protocol {result.protocol_version}<span>·</span> Prompt {result.template_version}</div>
    </section>}
  </section>
}

function Capabilities({ items }: { items: Capability[] }) {
  return <section className="page"><header className="page-heading"><p className="eyebrow">ACTUAL SDK DISCOVERY</p><h1>Capabilities, not guesses.</h1><p>Tools, resources and prompts discovered from the configured MCP server. These read-only declarations do not grant user authorization.</p></header><div className="capability-stats"><strong>{items.length}</strong><span>approved capabilities discovered in the live session</span><code>protocol {items[0]?.protocol_version ?? 'not connected'}</code></div><div className="capability-grid">{items.map((item) => <article className="capability-card" key={item.id}><span className={`kind-chip ${item.kind}`}>{item.kind}</span><h2>{item.name.replaceAll('_', ' ')}</h2><p>{item.description}</p>{item.uri && <code>{item.uri}</code>}<small>Owner: {item.owner} · {item.side_effect ? 'side effect' : 'read-only'}</small><details><summary>Input schema</summary><pre>{JSON.stringify(item.input_schema, null, 2)}</pre></details></article>)}</div></section>
}

function HistoryPage({ workspaceId, refreshKey }: { workspaceId: string; refreshKey: number }) {
  const [items, setItems] = useState<{ requests: { id: string; status: string; field_id: string; created_at: string; correlation_id: string }[]; audit: { action: string; resource: string; outcome: string; correlation_id: string; created_at: string }[] } | null>(null)
  const [failure, setFailure] = useState('')
  useEffect(() => { let active = true; api<typeof items>(`/history?workspace_id=${encodeURIComponent(workspaceId)}`).then((value) => { if (active) setItems(value) }).catch((error: unknown) => { if (active) setFailure(errorMessage(error)) }); return () => { active = false } }, [workspaceId, refreshKey])
  return <section className="page"><header className="page-heading"><p className="eyebrow">POSTGRESQL / ACTOR-SCOPED</p><h1>Request history</h1><p>Recent advisory runs and their trace-linked audit outcomes for the selected farm workspace.</p></header>{failure && <div className="error-banner" role="alert">{failure}</div>}<article className="history-table-wrap"><table><thead><tr><th>Request</th><th>Field</th><th>Status</th><th>Created</th><th>Correlation</th></tr></thead><tbody>{items?.requests.map((item) => <tr key={item.id}><td><code>{item.id.slice(0, 12)}</code></td><td>{item.field_id}</td><td><span className="status-chip">{item.status}</span></td><td>{new Date(item.created_at).toLocaleString()}</td><td><code>{item.correlation_id}</code></td></tr>)}</tbody></table>{items?.requests.length === 0 && <p className="empty-state">No requests in this workspace yet.</p>}</article><h2 className="section-heading-text">Audit events</h2><div className="audit-list">{items?.audit.map((entry, index) => <article key={`${entry.resource}-${index}`}><span className="audit-dot" /><strong>{entry.action}</strong><code>{entry.resource}</code><span>{entry.outcome}</span><small>{entry.correlation_id}</small></article>)}</div></section>
}

function AdminPage({ workspaceId, capabilities, onChanged }: { workspaceId: string; capabilities: Capability[]; onChanged: () => void }) {
  const [states, setStates] = useState<Record<string, boolean>>({})
  const [message, setMessage] = useState('')
  const [metrics, setMetrics] = useState<{ request_count: number; mcp_tool_call_count: number; exporter: string } | null>(null)
  useEffect(() => { let active = true; Promise.all([api<{ capabilities: { name: string; enabled: boolean }[] }>(`/admin/capabilities?workspace_id=${encodeURIComponent(workspaceId)}`), api<typeof metrics>('/telemetry')]).then(([policy, snapshot]) => { if (active) { setStates(Object.fromEntries(policy.capabilities.map((item) => [item.name, item.enabled]))); setMetrics(snapshot) } }).catch((error: unknown) => { if (active) setMessage(errorMessage(error)) }); return () => { active = false } }, [workspaceId])
  return <section className="page"><header className="page-heading"><p className="eyebrow">ADMIN / WORKSPACE POLICY</p><h1>Capability controls</h1><p>Disable or re-enable registered MCP capabilities for this synthetic workspace. The backend enforces each setting.</p></header>{message && <p role="status">{message}</p>}<div className="metric-strip"><div><strong>{metrics?.request_count ?? '—'}</strong><span>HTTP requests observed</span></div><div><strong>{metrics?.mcp_tool_call_count ?? '—'}</strong><span>MCP tool calls observed</span></div><div><strong>Local</strong><span>{metrics?.exporter ?? 'Telemetry snapshot loading'}</span></div></div><div className="capability-grid">{capabilities.map((item) => <article className="capability-card" key={item.id}><h2>{item.name}</h2><p>{item.description}</p><label className="toggle-row"><input type="checkbox" checked={states[item.name] ?? true} onChange={(event) => { const enabled = event.target.checked; void api(`/admin/capabilities/${item.name}`, { method: 'PATCH', body: { workspace_id: workspaceId, enabled } }).then(() => { setStates((current) => ({ ...current, [item.name]: enabled })); setMessage('Policy updated and audited.'); onChanged() }).catch((error: unknown) => setMessage(errorMessage(error))) }} />Enabled in this workspace</label></article>)}</div></section>
}

function QuizView() {
  const [topicId, setTopicId] = useState(topics[0].id)
  const [answers, setAnswers] = useState<Record<string, number>>({})
  const [graded, setGraded] = useState(false)
  const topic = topics.find((item) => item.id === topicId) ?? topics[0]
  const items = questions(topic)
  const score = items.filter((item) => answers[item.id] === item.answer).length
  return <section className="page quiz-page"><header className="page-heading"><p className="eyebrow">7 TOPICS / 49 QUESTIONS</p><h1>Check My Understanding</h1><p>Seven questions per Knowledge Base topic. Select answers and review each explanation.</p></header><div className="topic-picker" role="group" aria-label="Quiz topic">{topics.map((item) => <button type="button" className={item.id === topicId ? 'selected' : ''} aria-pressed={item.id === topicId} onClick={() => { setTopicId(item.id); setAnswers({}); setGraded(false) }} key={item.id}>{item.title}<small>7 questions</small></button>)}</div><form onSubmit={(event) => { event.preventDefault(); setGraded(true) }}>
    {graded && <div className="score-banner" role="status"><CheckCircle2 size={21} /><strong>{score} / {items.length} correct</strong><span>Read each explanation, then reset to try again.</span></div>}
    {items.map((item, index) => <fieldset className="quiz-question" key={item.id}><legend><span>Q{index + 1}</span>{item.prompt}</legend>{item.options.map((option, optionIndex) => <label className={`quiz-option ${graded && optionIndex === item.answer ? 'correct' : ''} ${graded && answers[item.id] === optionIndex && optionIndex !== item.answer ? 'incorrect' : ''}`} key={`${item.id}-${optionIndex}`}><input type="radio" name={item.id} required checked={answers[item.id] === optionIndex} disabled={graded} onChange={() => setAnswers((current) => ({ ...current, [item.id]: optionIndex }))} />{option}</label>)}{graded && <p className="quiz-explanation"><strong>{answers[item.id] === item.answer ? 'Correct.' : 'Review:'}</strong> {item.explanation}</p>}</fieldset>)}
    {!graded ? <button className="primary-button" disabled={Object.keys(answers).length !== items.length}>Check answers</button> : <button className="quiet-button" type="button" onClick={() => { setAnswers({}); setGraded(false) }}>Reset questions</button>}
  </form></section>
}

export default function App() {
  const [identity, setIdentity] = useState<Identity | null>(null)
  const [identities, setIdentities] = useState<Identity[]>([])
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [workspaceId, setWorkspaceId] = useState('north-acre')
  const [fields, setFields] = useState<FarmField[]>([])
  const [capabilities, setCapabilities] = useState<Capability[]>([])
  const [failure, setFailure] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [menuOpen, setMenuOpen] = useState(false)
  const location = useLocation()

  async function loadIdentity(token: string) {
    sessionStorage.setItem('farm-demo-token', token)
    const person = await api<Identity>(`/session`)
    setIdentity(person)
    const scopes = await api<{ workspaces: Workspace[] }>('/workspaces')
    setWorkspaces(scopes.workspaces)
    const nextWorkspace = scopes.workspaces.some((item) => item.id === workspaceId) ? workspaceId : scopes.workspaces[0]?.id ?? ''
    setWorkspaceId(nextWorkspace)
    const [fieldResponse, capResponse] = await Promise.all([
      api<{ fields: FarmField[] }>(`/fields?workspace_id=${encodeURIComponent(nextWorkspace)}`),
      api<{ capabilities: Capability[] }>(`/capabilities?workspace_id=${encodeURIComponent(nextWorkspace)}`),
    ])
    setFields(fieldResponse.fields)
    setCapabilities(capResponse.capabilities)
  }

  useEffect(() => { void (async () => {
    try {
      const people = await api<{ identities: Identity[] }>('/demo-identities')
      setIdentities(people.identities)
      const token = sessionStorage.getItem('farm-demo-token') ?? 'demo-farmer'
      await loadIdentity(token)
    } catch (error) { setFailure(errorMessage(error)) }
  })() }, [])

  async function selectIdentity(token: string) {
    setFailure('')
    try { await loadIdentity(token) } catch (error) { setFailure(errorMessage(error)) }
  }
  async function selectWorkspace(next: string) {
    setWorkspaceId(next)
    setFailure('')
    try {
      const [fieldResponse, capResponse] = await Promise.all([
        api<{ fields: FarmField[] }>(`/fields?workspace_id=${encodeURIComponent(next)}`),
        api<{ capabilities: Capability[] }>(`/capabilities?workspace_id=${encodeURIComponent(next)}`),
      ])
      setFields(fieldResponse.fields); setCapabilities(capResponse.capabilities)
    } catch (error) { setFailure(errorMessage(error)) }
  }
  useEffect(() => { setMenuOpen(false); window.scrollTo({ top: 0 }) }, [location.pathname])
  const selectedWorkspace = workspaces.find((item) => item.id === workspaceId)

  return <div className="app-shell">
    <Navigation identity={identity} open={menuOpen} onClose={() => setMenuOpen(false)} />
    <main className="main-shell"><header className="topbar"><button className="menu-toggle" aria-label={menuOpen ? 'Close navigation' : 'Open navigation'} onClick={() => setMenuOpen((value) => !value)}>{menuOpen ? <X size={20} /> : <Menu size={20} />}</button><div className="current-context"><span className="eyebrow">CURRENT FARM</span><strong>{selectedWorkspace?.name ?? 'Loading workspace'}</strong></div><div className="context-selectors"><label>Demo identity<select aria-label="Demo identity" value={identity ? identities.find((person) => person.id === identity.id)?.token ?? '' : ''} onChange={(event) => void selectIdentity(event.target.value)}>{identities.map((person) => <option key={person.token} value={person.token}>{person.name} · {person.role}</option>)}</select></label><label>Workspace<select aria-label="Farm workspace" value={workspaceId} onChange={(event) => void selectWorkspace(event.target.value)}>{workspaces.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label></div></header>
      <div className="environment-ribbon"><ShieldCheck size={16} /><span>Fictional farms · synthetic readings · human review required</span><Link to="/knowledge/about">About this project</Link></div>
      {failure && <div className="global-error" role="alert"><CircleHelp size={18} />{failure}<button onClick={() => setFailure('')} aria-label="Dismiss error"><X size={15} /></button></div>}
      <div className="main-content"><Routes>
        <Route path="/" element={<Dashboard fields={fields} workspaceId={workspaceId} onCreated={() => setRefreshKey((value) => value + 1)} />} />
        <Route path="/capabilities" element={<Capabilities items={capabilities} />} />
        <Route path="/history" element={<HistoryPage workspaceId={workspaceId} refreshKey={refreshKey} />} />
        <Route path="/api" element={<ApiExplorer workspaceId={workspaceId} />} />
        <Route path="/knowledge/:topicId" element={<KnowledgeBase />} />
        <Route path="/knowledge" element={<Navigate to="/knowledge/about" replace />} />
        <Route path="/quiz" element={<QuizView />} />
        <Route path="/admin" element={identity?.role === 'administrator' ? <AdminPage workspaceId={workspaceId} capabilities={capabilities} onChanged={() => void selectWorkspace(workspaceId)} /> : <section className="page"><h1>Administrator access required</h1><p>Choose the synthetic administrator identity to view policy controls.</p></section>} />
        <Route path="*" element={<section className="page"><h1>Page not found</h1><Link to="/">Return to the advisor</Link></section>} />
      </Routes></div>
      <footer><span>FARM OPERATIONS ADVISOR / CHAPTER 03</span><span>Advisory only · no equipment control</span><Link to="/api"><Code2 size={15} /> API docs</Link></footer>
    </main>
  </div>
}