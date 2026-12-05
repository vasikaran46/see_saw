export interface StatusResponse {
  status?: 'starting' | 'running'
  service_name?: string
  collected_at?: string
  monitoring_error?: string
  cpu_percent: number | null
  memory_mb: number | null
  p95_latency_ms: number | null
  monitoring_latency_ms: number | null
  is_healthy: boolean
}

export type ConnectionState = 'connecting' | 'connected' | 'disconnected'

export interface MetricRecord extends StatusResponse {
  id: string | number
  service_name: string
  recorded_at: string
}

export interface Incident {
  id: string
  incident_type: string
  severity: string
  description: string
  status: string
  service_name: string
  created_at: string
  resolved_at?: string | null
}

export interface InvestigationReport {
  summary?: string
  root_cause?: string
  confidence?: number | null
  severity?: string
  evidence?: Array<{ source: string; observation: string; relevance?: string }>
  hypotheses?: string[]
  recommended_action?: { action?: string; reason?: string; risk?: string; requires_approval?: boolean }
  limitations?: string[]
  decision?: { allowed: boolean; requires_approval: boolean; status?: string; reason?: string }
  [key: string]: unknown
}

export interface Investigation {
  id: string
  incident_id: string
  model_used?: string
  summary?: string
  root_cause?: string
  confidence?: number | null
  report: InvestigationReport
  created_at: string
}

export interface InvestigationRunResult {
  status: string
  incident_id: string
  investigation: InvestigationReport
  decision: {
    allowed: boolean
    requires_approval: boolean
    status?: string
    reason?: string
  }
  saved: boolean
}

export interface ServiceStatus {
  service_name: string
  status: 'healthy' | 'unhealthy'
  checked_at?: string
  health: {
    http_status?: number
    is_healthy?: boolean
    response?: string
    error?: string
  }
  metrics: StatusResponse
}

export interface LogEntry {
  endpoint?: string
  error?: string | null
  kind?: string
  latency_ms?: number
  method?: string
  request_id?: string
  status?: number
  ts?: string
  event_type?: string
  detail?: unknown
}

export interface RecentLogs {
  count?: number
  events?: LogEntry[]
  items?: LogEntry[]
  requests?: LogEntry[]
  error?: string
}

export interface AuditEvent {
  id: string
  event_type: string
  occurred_at?: string
  description?: string
  service_name?: string
  severity?: string
  incident_id?: string
  model_used?: string
}

export interface RecoveryItem {
  id: string
  incident_id: string
  created_at?: string
  summary?: string
  recommended_action: {
    action?: string
    reason?: string
    risk?: string
    requires_approval?: boolean
  }
  decision: {
    allowed: boolean
    requires_approval: boolean
    status?: string
    reason?: string
  }
  execution_status: 'not_executed'
}

export interface SentinelSettings {
  service_name: string
  monitoring_interval_seconds: number
  target_configured: boolean
  llm_configured: boolean
  storage_backend: 'supabase' | 'sqlite'
  primary_model: string
  fallback_model: string
  thresholds: {
    cpu_warning: number
    cpu_critical: number
    latency_warning_ms: number
    latency_critical_ms: number
  }
}
