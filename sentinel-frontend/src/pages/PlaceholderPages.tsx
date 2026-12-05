import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  Activity, AlertTriangle, Boxes, ChartNoAxesCombined, Check, CircleAlert,
  ClipboardList, Clock3, ExternalLink, LoaderCircle, RefreshCw,
  Search, Settings as SettingsIcon, ShieldCheck, Siren, TerminalSquare,
} from 'lucide-react'
import {
  CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import {
  getAudit, getIncidents, getInvestigations, getLogs, getMetrics, getRecovery,
  getServices, getSettings, investigateIncident,
} from '../services/api'
import type {
  Incident, Investigation, InvestigationRunResult, LogEntry, RecentLogs,
  RecoveryItem,
} from '../types/metrics'

function usePolling<T>(load: () => Promise<T>, interval = 15000) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    try {
      const result = await load()
      setData(result)
      setError(null)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to load data')
    } finally {
      setLoading(false)
    }
  }, [load])

  useEffect(() => {
    void refresh()
    if (!interval) return
    const timer = window.setInterval(() => void refresh(), interval)
    return () => window.clearInterval(timer)
  }, [interval, refresh])

  return { data, loading, error, refresh }
}

function PageHeader({ eyebrow, title, description, onRefresh, refreshing }: {
  eyebrow: string
  title: string
  description: string
  onRefresh?: () => void
  refreshing?: boolean
}) {
  return <div className="page-title-row">
    <div><span className="eyebrow">{eyebrow}</span><h2>{title}</h2><p>{description}</p></div>
    {onRefresh && <button className="action-button secondary" type="button" onClick={onRefresh} disabled={refreshing}>
      <RefreshCw size={14} className={refreshing ? 'spinning' : ''} /> Refresh
    </button>}
  </div>
}

function DataState({ loading, error, empty, emptyText }: {
  loading: boolean
  error: string | null
  empty: boolean
  emptyText: string
}) {
  if (loading) return <div className="state-card"><LoaderCircle className="spinning" size={18} /> Loading live data…</div>
  if (error) return <div className="state-card error-state" role="alert"><CircleAlert size={18} /><span>{error}</span></div>
  if (empty) return <div className="state-card"><Activity size={18} /><span>{emptyText}</span></div>
  return null
}

function formatTime(value?: string) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

function getLogRows(data: RecentLogs | null): LogEntry[] {
  return data?.items ?? data?.requests ?? data?.events ?? []
}

function logSummary(entry: LogEntry) {
  const status = entry.status ? `HTTP ${entry.status}` : entry.event_type
  return [entry.method, entry.endpoint, status].filter(Boolean).join(' · ') || entry.detail || entry.kind || 'Application event'
}

function severityClass(value: string) {
  return `severity-pill ${value.toLowerCase()}`
}

export function Services() {
  const load = useCallback(() => getServices(), [])
  const { data, loading, error, refresh } = usePolling(load, 15000)
  const services = data ?? []

  return <div className="page-content">
    <PageHeader eyebrow="Services" title="Service inventory" description="Live health checks and the latest collected metrics for monitored services." onRefresh={() => void refresh()} refreshing={loading} />
    <DataState loading={loading} error={error} empty={!services.length} emptyText="No monitored services were returned." />
    <div className="service-grid">{services.map((service) => (
      <article className="panel service-card" key={service.service_name}>
        <div className="panel-header"><div className="service-title"><span className={`status-dot ${service.status === 'healthy' ? 'good' : 'disconnected'}`} /><div><span className="eyebrow">Monitored target</span><h3>{service.service_name}</h3></div></div><span className={`state-badge ${service.status}`}>{service.status}</span></div>
        <div className="service-metrics">
          <div><span>CPU</span><strong>{service.metrics.cpu_percent == null ? '—' : `${service.metrics.cpu_percent.toFixed(1)}%`}</strong></div>
          <div><span>Memory</span><strong>{service.metrics.memory_mb == null ? '—' : `${service.metrics.memory_mb.toFixed(1)} MB`}</strong></div>
          <div><span>P95 latency</span><strong>{service.metrics.p95_latency_ms == null ? '—' : `${service.metrics.p95_latency_ms.toFixed(1)} ms`}</strong></div>
        </div>
        <div className="service-health"><strong>Health endpoint</strong><span>{service.health.error ?? service.health.response ?? `HTTP ${service.health.http_status ?? '—'}`}</span></div>
        <div className="panel-foot">Last sample: {formatTime(service.metrics.collected_at ?? service.checked_at)}</div>
      </article>
    ))}</div>
  </div>
}

export function Metrics() {
  const load = useCallback(() => getMetrics(150), [])
  const { data, loading, error, refresh } = usePolling(load, 15000)
  const records = data ?? []
  const chartData = useMemo(() => [...records].reverse().map((record) => ({
    ...record,
    time: new Date(record.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  })), [records])

  return <div className="page-content">
    <PageHeader eyebrow="Metrics" title="Metrics history" description="Persisted monitoring samples from the configured target application." onRefresh={() => void refresh()} refreshing={loading} />
    <DataState loading={loading} error={error} empty={!records.length} emptyText="No metric samples are stored yet. The collector saves a sample every five seconds." />
    {!!records.length && <>
      <section className="metric-grid compact-grid">
        <article className="metric-card"><div className="metric-head"><span>Samples shown</span><ChartNoAxesCombined size={16} /></div><div className="metric-value"><strong>{records.length}</strong></div><div className="metric-foot">Latest persisted records</div></article>
        <article className="metric-card"><div className="metric-head"><span>Latest CPU</span><Activity size={16} /></div><div className="metric-value"><strong>{records[0].cpu_percent?.toFixed(1) ?? '—'}</strong><span>%</span></div><div className="metric-foot">{formatTime(records[0].recorded_at)}</div></article>
        <article className="metric-card"><div className="metric-head"><span>Latest memory</span><Boxes size={16} /></div><div className="metric-value"><strong>{records[0].memory_mb?.toFixed(1) ?? '—'}</strong><span>MB</span></div><div className="metric-foot">Target application</div></article>
        <article className="metric-card"><div className="metric-head"><span>Latest P95</span><Clock3 size={16} /></div><div className="metric-value"><strong>{records[0].p95_latency_ms?.toFixed(1) ?? '—'}</strong><span>ms</span></div><div className="metric-foot">Request latency</div></article>
      </section>
      <section className="panel chart-panel">
        <div className="panel-header"><div><span className="eyebrow">Historical samples</span><h3>CPU, memory and latency</h3></div><span className="chart-caption">Most recent {records.length} samples</span></div>
        <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 16, right: 20, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="#202936" strokeDasharray="3 3" />
            <XAxis dataKey="time" tick={{ fill: '#8793a5', fontSize: 10 }} minTickGap={30} />
            <YAxis yAxisId="left" tick={{ fill: '#8793a5', fontSize: 10 }} />
            <YAxis yAxisId="right" orientation="right" tick={{ fill: '#8793a5', fontSize: 10 }} />
            <Tooltip contentStyle={{ background: '#101620', border: '1px solid #202936', borderRadius: 6 }} labelStyle={{ color: '#dce4ef' }} />
            <Line yAxisId="left" type="monotone" dataKey="cpu_percent" name="CPU %" stroke="#4d86ff" dot={false} connectNulls />
            <Line yAxisId="right" type="monotone" dataKey="memory_mb" name="Memory MB" stroke="#34d399" dot={false} connectNulls />
            <Line yAxisId="right" type="monotone" dataKey="p95_latency_ms" name="P95 latency ms" stroke="#fbbf24" dot={false} connectNulls />
          </LineChart>
        </ResponsiveContainer></div>
      </section>
      <section className="panel table-panel">
        <div className="panel-header"><div><span className="eyebrow">Raw samples</span><h3>Recent metrics</h3></div></div>
        <div className="table-scroll"><table className="data-table"><thead><tr><th>Recorded</th><th>Health</th><th>CPU</th><th>Memory</th><th>P95 latency</th><th>Monitor latency</th></tr></thead>
          <tbody>{records.slice(0, 30).map((record) => <tr key={record.id}><td>{formatTime(record.recorded_at)}</td><td><span className={`state-badge ${record.is_healthy ? 'healthy' : 'unhealthy'}`}>{record.is_healthy ? 'Healthy' : 'Unhealthy'}</span></td><td>{record.cpu_percent == null ? '—' : `${record.cpu_percent.toFixed(2)}%`}</td><td>{record.memory_mb == null ? '—' : `${record.memory_mb.toFixed(2)} MB`}</td><td>{record.p95_latency_ms == null ? '—' : `${record.p95_latency_ms.toFixed(2)} ms`}</td><td>{record.monitoring_latency_ms == null ? '—' : `${record.monitoring_latency_ms.toFixed(2)} ms`}</td></tr>)}</tbody>
        </table></div>
      </section>
    </>}
  </div>
}

export function Incidents() {
  const load = useCallback(() => getIncidents(200), [])
  const { data, loading, error, refresh } = usePolling(load, 10000)
  const incidents = data ?? []
  const active = incidents.filter((incident) => incident.status === 'open')

  return <div className="page-content">
    <PageHeader eyebrow="Incident command" title="Incident management" description="Automatically detected incidents with status, severity and an evidence-backed investigation workflow." onRefresh={() => void refresh()} refreshing={loading} />
    <div className="summary-strip"><span><strong>{active.length}</strong> active</span><span><strong>{incidents.length}</strong> total records</span><span>Detection checks health, CPU and P95 latency.</span></div>
    <DataState loading={loading} error={error} empty={!incidents.length} emptyText="No incidents have been recorded. Sentinel is collecting metrics and opens incidents when configured thresholds are crossed." />
    {!!incidents.length && <section className="panel table-panel">
      <div className="table-scroll"><table className="data-table"><thead><tr><th>Severity</th><th>Incident</th><th>Service</th><th>Status</th><th>Created</th><th>Action</th></tr></thead>
        <tbody>{incidents.map((incident) => <tr key={incident.id}>
          <td><span className={severityClass(incident.severity)}>{incident.severity}</span></td>
          <td><strong>{incident.incident_type.replaceAll('_', ' ')}</strong><span className="table-secondary">{incident.description}</span></td>
          <td>{incident.service_name}</td><td><span className={`state-badge ${incident.status}`}>{incident.status}</span></td><td>{formatTime(incident.created_at)}</td>
          <td><Link className="table-link" to={`/investigator?incident_id=${encodeURIComponent(incident.id)}`}>Investigate <ExternalLink size={13} /></Link></td>
        </tr>)}</tbody>
      </table></div>
    </section>}
  </div>
}

export function Investigator() {
  const [searchParams] = useSearchParams()
  const [selectedId, setSelectedId] = useState(searchParams.get('incident_id') ?? '')
  const [run, setRun] = useState<InvestigationRunResult | null>(null)
  const [runError, setRunError] = useState<string | null>(null)
  const [running, setRunning] = useState(false)
  const incidentsLoad = useCallback(() => getIncidents(200), [])
  const { data: incidentsData, loading, error, refresh } = usePolling(incidentsLoad, 15000)
  const incidents = incidentsData ?? []
  const selected = incidents.find((incident) => incident.id === selectedId)
  const investigationsLoad = useCallback(() => selectedId ? getInvestigations(selectedId) : Promise.resolve([] as Investigation[]), [selectedId])
  const { data: investigationsData, refresh: refreshInvestigations } = usePolling(investigationsLoad, 15000)
  const investigations = investigationsData ?? []
  const latestSaved = investigations[0]

  useEffect(() => {
    if (!selectedId && incidents.length) setSelectedId(incidents[0].id)
  }, [incidents, selectedId])

  useEffect(() => {
    setRun(null)
    setRunError(null)
  }, [selectedId])

  const runInvestigation = async () => {
    if (!selectedId) return
    setRunning(true)
    setRunError(null)
    try {
      const result = await investigateIncident(selectedId)
      setRun(result)
      await refreshInvestigations()
    } catch (cause) {
      setRunError(cause instanceof Error ? cause.message : 'Investigation failed')
    } finally {
      setRunning(false)
    }
  }

  const report = run?.investigation ?? latestSaved?.report
  const decision = run?.decision ?? report?.decision

  return <div className="page-content">
    <PageHeader eyebrow="AI Investigator" title="Incident investigation" description="Run an evidence-first investigation using real target logs, health checks and historical metrics." onRefresh={() => void refresh()} refreshing={loading} />
    {error && <DataState loading={false} error={error} empty={false} emptyText="" />}
    {!loading && !error && !incidents.length && <div className="state-card"><Siren size={18} /><span>No incidents are available to investigate. The service is currently below its alert thresholds.</span><Link className="table-link" to="/incidents">View incidents</Link></div>}
    {!!incidents.length && <section className="panel investigator-panel">
      <div className="investigator-controls">
        <label htmlFor="incident-select"><Search size={15} /> Select incident</label>
        <select id="incident-select" value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
          {incidents.map((incident) => <option key={incident.id} value={incident.id}>{incident.severity.toUpperCase()} · {incident.incident_type.replaceAll('_', ' ')} · {formatTime(incident.created_at)}</option>)}
        </select>
        <button className="action-button" type="button" onClick={() => void runInvestigation()} disabled={!selectedId || running}>
          {running ? <LoaderCircle size={15} className="spinning" /> : <TerminalSquare size={15} />} {running ? 'Investigating…' : 'Run investigation'}
        </button>
      </div>
      {selected && <div className="incident-context"><span className={severityClass(selected.severity)}>{selected.severity}</span><strong>{selected.description}</strong><span>{selected.service_name} · {selected.status} · {formatTime(selected.created_at)}</span></div>}
      {runError && <div className="data-error" role="alert">{runError}</div>}
      {report ? <div className="investigation-result">
        <div className="result-header"><div><span className="eyebrow">{run ? 'Latest investigation' : 'Saved investigation'}</span><h3>{report.summary || latestSaved?.summary || 'Investigation report'}</h3></div><span className="state-badge">{run?.investigation ? 'Completed' : latestSaved?.model_used ?? 'Saved'}</span></div>
        <div className="details-grid"><article><span className="eyebrow">Root cause</span><p>{report.root_cause || latestSaved?.root_cause || 'No root cause was provided.'}</p></article><article><span className="eyebrow">Recommendation</span><p><strong>{report.recommended_action?.action ?? 'No action'}</strong> — {report.recommended_action?.reason ?? 'No recommendation detail.'}</p><small>Risk: {report.recommended_action?.risk ?? 'unknown'} · Approval required: {report.recommended_action?.requires_approval ? 'yes' : 'no'}</small></article></div>
        {decision && <div className="decision-note"><ShieldCheck size={16} /><span>{decision.reason || decision.status || 'Recommendation evaluated'}{decision.requires_approval ? ' Human approval is required; no recovery action was executed.' : ''}</span></div>}
        {!!report.evidence?.length && <div className="evidence-list"><h4>Observed evidence</h4>{report.evidence.map((item, index) => <article key={`${item.source}-${index}`}><strong>{item.source}</strong><p>{item.observation}</p>{item.relevance && <small>{item.relevance}</small>}</article>)}</div>}
        {!!report.hypotheses?.length && <div className="evidence-list"><h4>Hypotheses</h4><ul>{report.hypotheses.map((item) => <li key={item}>{item}</li>)}</ul></div>}
        {!!report.limitations?.length && <div className="data-error"><strong>Limitations:</strong> {report.limitations.join(' ')}</div>}
      </div> : <div className="state-card"><Activity size={18} /><span>{investigations.length ? 'No saved report for this incident yet.' : 'Run an investigation to collect live evidence and generate a report.'}</span></div>}
    </section>}
  </div>
}

export function Recovery() {
  const load = useCallback(() => getRecovery(100), [])
  const { data, loading, error, refresh } = usePolling(load, 15000)
  const actions = data ?? []

  return <div className="page-content">
    <PageHeader eyebrow="Recovery actions" title="Controlled recovery" description="Review AI remediation recommendations and their approval requirements. Sentinel does not execute disruptive actions automatically." onRefresh={() => void refresh()} refreshing={loading} />
    <div className="safety-banner"><ShieldCheck size={17} /><span>Safety guardrail: recommendations are recorded, but service restarts and other disruptive actions are not executed by this prototype.</span></div>
    <DataState loading={loading} error={error} empty={!actions.length} emptyText="No recovery recommendations yet. Investigate an incident to generate an evidence-backed recommendation." />
    {!!actions.length && <div className="action-list">{actions.map((item) => <article className="panel recovery-card" key={item.id}>
      <div className="panel-header"><div><span className="eyebrow">Incident {item.incident_id.slice(0, 8)}</span><h3>{item.recommended_action.action ?? 'No action recommended'}</h3></div><span className="state-badge not-executed">Not executed</span></div>
      <p>{item.recommended_action.reason || item.summary || 'No reason provided.'}</p>
      <div className="recovery-meta"><span>Risk: <strong>{item.recommended_action.risk ?? 'unknown'}</strong></span><span>Approval: <strong>{item.decision.requires_approval ? 'Required' : 'Not required'}</strong></span><span>Decision: <strong>{item.decision.status ?? 'Recommendation only'}</strong></span></div>
      <div className="recovery-footer"><span>{item.decision.reason}</span><Link className="table-link" to={`/investigator?incident_id=${encodeURIComponent(item.incident_id)}`}>View investigation <ExternalLink size={13} /></Link></div>
    </article>)}</div>}
  </div>
}

export function AuditLogs() {
  const auditLoad = useCallback(() => getAudit(100), [])
  const logsLoad = useCallback(() => getLogs(50), [])
  const audit = usePolling(auditLoad, 15000)
  const logs = usePolling(logsLoad, 15000)
  const events = audit.data ?? []
  const rows = getLogRows(logs.data)

  return <div className="page-content">
    <PageHeader eyebrow="Audit & logs" title="Operational event stream" description="Target application request logs and Sentinel's persisted incident and investigation history." onRefresh={() => { void audit.refresh(); void logs.refresh() }} refreshing={audit.loading || logs.loading} />
    {(audit.error || logs.error) && <div className="data-error" role="alert">{[audit.error, logs.error].filter(Boolean).join(' · ')}</div>}
    <section className="panel table-panel">
      <div className="panel-header"><div><span className="eyebrow">Target application</span><h3>Recent request logs</h3></div><span className="chart-caption">{logs.data?.count ?? rows.length} events</span></div>
      {logs.loading ? <DataState loading error={null} empty={false} emptyText="" /> : rows.length ? <div className="table-scroll"><table className="data-table"><thead><tr><th>Time</th><th>Kind</th><th>Request</th><th>Status</th><th>Latency</th><th>Error</th></tr></thead>
        <tbody>{rows.map((entry, index) => <tr key={entry.request_id ?? `${entry.ts}-${index}`}><td>{formatTime(entry.ts)}</td><td>{entry.kind ?? entry.event_type ?? 'request'}</td><td>{[entry.method, entry.endpoint].filter(Boolean).join(' ') || entry.detail || '—'}</td><td>{entry.status ?? '—'}</td><td>{entry.latency_ms == null ? '—' : `${entry.latency_ms.toFixed(1)} ms`}</td><td className={entry.error ? 'error-text' : ''}>{entry.error || '—'}</td></tr>)}</tbody>
      </table></div> : <div className="state-card"><Activity size={18} /><span>{logs.data?.error || 'No target application logs returned.'}</span></div>}
    </section>
    <section className="panel table-panel">
      <div className="panel-header"><div><span className="eyebrow">Sentinel history</span><h3>Incidents and investigations</h3></div><span className="chart-caption">{events.length} events</span></div>
      {audit.loading ? <DataState loading error={null} empty={false} emptyText="" /> : events.length ? <div className="audit-event-list">{events.map((event) => <article className="audit-event" key={event.id}>
        <span className={`audit-marker ${event.event_type.startsWith('incident') ? 'incident' : 'investigation'}`} />
        <div><strong>{event.event_type.replaceAll('_', ' ')}</strong><span>{event.description || event.incident_id || 'Recorded operational event'}</span></div>
        <time>{formatTime(event.occurred_at)}</time>
      </article>)}</div> : <div className="state-card"><ClipboardList size={18} /><span>No incidents or investigations have been recorded yet.</span></div>}
    </section>
  </div>
}

export function Settings() {
  const load = useCallback(() => getSettings(), [])
  const { data, loading, error, refresh } = usePolling(load, 0)
  const settings = data

  return <div className="page-content">
    <PageHeader eyebrow="Settings" title="Sentinel configuration" description="Read-only view of the active monitor configuration. Secrets are never returned to the browser." onRefresh={() => void refresh()} refreshing={loading} />
    <DataState loading={loading} error={error} empty={!settings} emptyText="" />
    {settings && <>
      <section className="panel config-panel">
        <div className="panel-header"><div><span className="eyebrow">Runtime</span><h3>Monitoring configuration</h3></div><SettingsIcon size={17} /></div>
        <div className="config-grid">
          <div><span>Monitored service</span><strong>{settings.service_name}</strong></div>
          <div><span>Collection interval</span><strong>{settings.monitoring_interval_seconds} seconds</strong></div>
          <div><span>Target endpoint</span><strong className={settings.target_configured ? 'config-good' : 'error-text'}>{settings.target_configured ? 'Configured' : 'Missing'}</strong></div>
          <div><span>AI provider</span><strong className={settings.llm_configured ? 'config-good' : 'error-text'}>{settings.llm_configured ? 'Configured' : 'Missing API key'}</strong></div>
          <div><span>Primary model</span><strong>{settings.primary_model}</strong></div>
          <div><span>Fallback model</span><strong>{settings.fallback_model}</strong></div>
        </div>
      </section>
      <section className="panel config-panel">
        <div className="panel-header"><div><span className="eyebrow">Detection</span><h3>Alert thresholds</h3></div><AlertTriangle size={17} /></div>
        <div className="config-grid threshold-grid">
          <div><span>CPU warning</span><strong>{settings.thresholds.cpu_warning}%</strong></div>
          <div><span>CPU critical</span><strong>{settings.thresholds.cpu_critical}%</strong></div>
          <div><span>Latency warning</span><strong>{settings.thresholds.latency_warning_ms} ms</strong></div>
          <div><span>Latency critical</span><strong>{settings.thresholds.latency_critical_ms} ms</strong></div>
        </div>
      </section>
      <div className="decision-note"><Check size={16} /><span>This page does not expose or allow editing of environment secrets. Change runtime values in the backend environment file, then restart Sentinel.</span></div>
    </>}
  </div>
}
