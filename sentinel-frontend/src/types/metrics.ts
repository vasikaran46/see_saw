export interface StatusResponse {
  status?: 'starting'
  cpu_percent: number | null
  memory_mb: number | null
  p95_latency_ms: number | null
  monitoring_latency_ms: number | null
  is_healthy: boolean
}

export type ConnectionState = 'connecting' | 'connected' | 'disconnected'
