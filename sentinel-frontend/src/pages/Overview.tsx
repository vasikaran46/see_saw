import { Activity, Cpu, Database, Gauge, RadioTower, ShieldCheck, Siren, TimerReset } from 'lucide-react'
import type { StatusResponse } from '../types/metrics'

interface OverviewProps { status: StatusResponse | null; connection: 'connecting' | 'connected' | 'disconnected'; error: string | null }

function MetricCard({ label, value, unit, icon: Icon, tone = 'normal' }: { label: string; value: string; unit?: string; icon: typeof Cpu; tone?: 'normal' | 'good' | 'warning' }) {
  return <article className="metric-card"><div className="metric-head"><span>{label}</span><Icon size={16} /></div><div className="metric-value"><strong>{value}</strong>{unit && <span>{unit}</span>}</div><div className="metric-foot"><span className={`status-dot ${tone}`} /><span>{tone === 'good' ? 'Nominal' : tone === 'warning' ? 'Degraded' : 'Live status'}</span></div></article>
}

export function Overview({ status, connection, error }: OverviewProps) {
  const isStarting = connection === 'connecting'
  const isDisconnected = connection === 'disconnected'
  const cpu = status?.cpu_percent
  const memory = status?.memory_mb
  const latency = status?.p95_latency_ms
  const healthTone = status?.is_healthy ? 'good' : 'warning'

  return <div className="page-content">
    {isDisconnected && <section className="disconnect-banner" role="alert"><div><strong>Backend disconnected</strong><p>{error || 'Unable to reach Sentinel'} - verify FastAPI is running at http://localhost:8000.</p></div><button type="button" onClick={() => window.location.reload()}>Retry connection</button></section>}
    {isStarting && <section className="info-banner"><span className="status-dot connecting" /><span>Waiting for the monitoring loop to collect the first target metrics.</span></section>}

    <section className="metric-grid" aria-label="System health summary">
      <MetricCard label="Service Status" value={status ? (status.is_healthy ? 'Healthy' : 'Degraded') : '-'} icon={ShieldCheck} tone={healthTone} />
      <MetricCard label="CPU Usage" value={cpu == null ? '-' : cpu.toFixed(1)} unit="%" icon={Cpu} tone={cpu != null && cpu > 80 ? 'warning' : 'good'} />
      <MetricCard label="Memory Usage" value={memory == null ? '-' : memory.toString()} unit="MB" icon={Database} tone="good" />
      <MetricCard label="P95 Latency" value={latency == null ? '-' : latency.toString()} unit="ms" icon={TimerReset} tone={latency != null && latency > 500 ? 'warning' : 'good'} />
    </section>

    <section className="workflow-panel"><div className="section-heading"><div><span className="eyebrow">Response pipeline</span><h2>Sentinel workflow</h2></div><span className="live-badge"><RadioTower size={13} /> Live</span></div><div className="workflow">
      {[
        ['Target app', 'Metrics source', Activity], ['Collection', 'Every 5 seconds', Gauge], ['Detection', 'Anomaly analysis', Siren],
        ['Investigation', 'LLM analysis', ShieldCheck], ['Approval', 'Human control', ShieldCheck], ['Recovery', 'Verified action', Activity],
      ].map(([label, detail, Icon], index) => { const WorkflowIcon = Icon as typeof Activity; return <div className="workflow-step" key={String(label)}><div className="workflow-icon"><WorkflowIcon size={17} /></div><div><strong>{String(label)}</strong><span>{String(detail)}</span></div>{index < 5 && <div className="workflow-line" />}</div> })}
    </div></section>

    <section className="overview-grid"><article className="panel incident-panel"><div className="panel-header"><div><span className="eyebrow">Incident command</span><h2>Recent incidents</h2></div><button type="button" className="text-button">View all</button></div><div className="incident-empty"><div className="empty-icon"><Siren size={18} /></div><div><strong>No incident data available</strong><span>The incidents endpoint has not been implemented by the backend.</span></div></div></article><article className="panel activity-panel"><div className="panel-header"><div><span className="eyebrow">Event stream</span><h2>Monitoring activity</h2></div></div>{status?.status !== 'starting' && connection === 'connected' ? <div className="activity-item"><span className="activity-dot" /><div><strong>Metrics collected</strong><span>Sentinel received status from target-app</span></div><time>Just now</time></div> : <div className="activity-empty">Waiting for backend activity</div>}</article></section>
  </div>
}
