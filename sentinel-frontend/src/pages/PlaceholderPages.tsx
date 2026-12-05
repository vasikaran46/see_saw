import { Boxes, ChartNoAxesCombined, ClipboardList, RotateCcw, Siren, TerminalSquare, Settings as SettingsIcon } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

function FuturePage({ title, eyebrow, description, icon: Icon }: { title: string; eyebrow: string; description: string; icon: LucideIcon }) {
  return <div className="page-content"><div className="placeholder-page"><div className="placeholder-icon"><Icon size={22} /></div><span className="eyebrow">{eyebrow}</span><h2>{title}</h2><p>{description}</p></div></div>
}

export const Services = () => <FuturePage title="Service inventory" eyebrow="Services" description="No service registry endpoint is available yet. The monitored target is target-app." icon={Boxes} />
export const Metrics = () => <FuturePage title="Metrics history" eyebrow="Metrics" description="Historical charts await the future /metrics endpoint. No synthetic values are displayed." icon={ChartNoAxesCombined} />
export const Incidents = () => <FuturePage title="Incident management" eyebrow="Incidents" description="Incident data will appear here when /incidents is implemented by the backend." icon={Siren} />
export const Investigator = () => <FuturePage title="AI investigation workspace" eyebrow="AI Investigator" description="Select an incident and investigate through the backend. No AI results are fabricated here." icon={TerminalSquare} />
export const Recovery = () => <FuturePage title="Controlled recovery" eyebrow="Recovery Actions" description="Recovery actions will remain disabled until backend authorization endpoints are available." icon={RotateCcw} />
export const AuditLogs = () => <FuturePage title="Audit history" eyebrow="Audit Logs" description="The audit trail will appear here when /audit-logs is implemented." icon={ClipboardList} />
export const Settings = () => <FuturePage title="Sentinel settings" eyebrow="Settings" description="Configuration is managed through the backend and environment variables." icon={SettingsIcon} />
