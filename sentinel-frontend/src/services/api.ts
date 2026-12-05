import axios from 'axios'
import type {
  AuditEvent,
  Incident,
  Investigation,
  InvestigationRunResult,
  MetricRecord,
  RecentLogs,
  RecoveryItem,
  SentinelSettings,
  ServiceStatus,
  StatusResponse,
} from '../types/metrics'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 8000,
})

export const getStatus = () => api.get<StatusResponse>('/status').then(({ data }) => data)
export const getServices = () => api.get<ServiceStatus[]>('/services').then(({ data }) => data)
export const getMetrics = (limit = 100) => api.get<MetricRecord[]>('/metrics', { params: { limit } }).then(({ data }) => data)
export const getLogs = (limit = 50) => api.get<RecentLogs>('/logs', { params: { limit } }).then(({ data }) => data)
export const getIncidents = (limit = 100) => api.get<Incident[]>('/incidents', { params: { limit } }).then(({ data }) => data)
export const getInvestigations = (incidentId: string) => api.get<Investigation[]>(`/incidents/${encodeURIComponent(incidentId)}/investigations`).then(({ data }) => data)
export const investigateIncident = (incidentId: string) => api.post<InvestigationRunResult>(`/incidents/${encodeURIComponent(incidentId)}/investigate`).then(({ data }) => data)
export const getAudit = (limit = 100) => api.get<AuditEvent[]>('/audit', { params: { limit } }).then(({ data }) => data)
export const getRecovery = (limit = 100) => api.get<RecoveryItem[]>('/recovery', { params: { limit } }).then(({ data }) => data)
export const getSettings = () => api.get<SentinelSettings>('/settings').then(({ data }) => data)
