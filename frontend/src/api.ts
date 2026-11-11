export interface Workspace { id: string; name: string; region: string }
export interface FarmField {
  id: string; name: string; workspace_id: string; crop: string; crop_cycle_id: string
  area_hectares: number; soil_moisture_percent: number; moisture_target_percent: number
}
export interface Source { provider: string; label: string; uri: string; updated_at: string; classification: string }
export interface Recommendation {
  field: FarmField; priority: 'monitor' | 'review' | 'timely-review'; recommendation: string
  rationale: string[]; moisture_gap_percentage_points: number; sources: Source[]; workflow_steps: string[]
  protocol_version: string; template_version: string; limitations: string
}
export interface AdvisorRequest {
  id: string; actor: string; workspace_id: string; status: 'completed' | 'failed'
  payload: { workspace_id: string; field_id: string; question: string }
  result: Recommendation | null; error: { category: string; message: string; retryable: boolean } | null
  created_at: string; correlation_id: string; invocations: { method: string; outcome: string; duration_ms: number; protocol: string }[]
}
export interface Capability {
  id: string; name: string; kind: 'tool' | 'resource' | 'prompt'; description: string
  input_schema: Record<string, unknown>; uri: string | null; side_effect: boolean; owner: string; protocol_version: string
}
export interface Identity { token: string; id: string; name: string; role: string; workspaces: string[] }

export class ApiError extends Error {
  status: number
  category: string
  correlationId: string
  retryable: boolean
  constructor(status: number, detail: Record<string, unknown>) {
    const body = typeof detail.error === 'object' && detail.error !== null ? detail.error as Record<string, unknown> : detail
    super(typeof body.message === 'string' ? body.message : 'The API request could not be completed.')
    this.status = status
    this.category = typeof body.category === 'string' ? body.category : 'request_failed'
    this.correlationId = typeof body.correlation_id === 'string' ? body.correlation_id : ''
    this.retryable = body.retryable === true
  }
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; headers?: Record<string, string>; signal?: AbortSignal } = {}): Promise<T> {
  const method = options.method ?? 'GET'
  const headers: Record<string, string> = {
    Authorization: `Bearer ${sessionStorage.getItem('farm-demo-token') ?? 'demo-farmer'}`,
    ...options.headers,
  }
  if (method !== 'GET' && method !== 'HEAD') headers['X-Requested-With'] = 'farm-advisor'
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  const response = await fetch(`/api/v1${path}`, {
    method,
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
    signal: options.signal,
    cache: 'no-store',
  })
  const value = await response.json().catch(() => ({})) as Record<string, unknown>
  if (!response.ok) throw new ApiError(response.status, value)
  return value as T
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return `${error.category}: ${error.message}${error.correlationId ? ` (trace ${error.correlationId})` : ''}`
  return error instanceof Error ? error.message : 'Unexpected request failure.'
}