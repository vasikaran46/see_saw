import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Activity, Bell, Boxes, ChevronDown, ClipboardList, Gauge, ShieldCheck,
  Siren, Settings, TerminalSquare, UserRound,
} from 'lucide-react'
import type { ConnectionState } from '../../types/metrics'

const navItems = [
  { to: '/', label: 'Overview', icon: Gauge },
  { to: '/services', label: 'Services', icon: Boxes },
  { to: '/metrics', label: 'Metrics', icon: Activity },
  { to: '/incidents', label: 'Incidents', icon: Siren },
  { to: '/investigator', label: 'AI Investigator', icon: TerminalSquare },
  { to: '/recovery', label: 'Recovery Actions', icon: ShieldCheck },
  { to: '/audit', label: 'Audit Logs', icon: ClipboardList },
  { to: '/settings', label: 'Settings', icon: Settings },
]

interface AppShellProps {
  connection: ConnectionState
  lastUpdated: Date | null
  targetName: string
}

export function AppShell({ connection, lastUpdated, targetName }: AppShellProps) {
  const connectionLabel = connection === 'connected' ? 'Monitoring' : connection === 'connecting' ? 'Starting' : 'Disconnected'
  const { pathname } = useLocation()
  const pageTitle = navItems.find(({ to }) => to === pathname)?.label ?? 'Overview'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><ShieldCheck size={20} /></div>
          <div><strong>Sentinel</strong><span>Application Intelligence</span></div>
        </div>
        <nav className="nav-list" aria-label="Primary navigation">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
              <Icon size={17} /><span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="footer-status"><span className={`status-dot ${connection}`} /><span>System {connectionLabel.toLowerCase()}</span></div>
          <div className="version">Sentinel Core · v1.0.0</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb-block">
            <div className="breadcrumb">Workspace <span>/</span> {targetName}</div>
            <h1>{pageTitle}</h1>
          </div>
          <div className="topbar-actions">
            <Link className="service-select" to="/services">{targetName} <ChevronDown size={14} /></Link>
            <div className="monitor-state"><span className={`status-dot ${connection}`} />{connectionLabel}</div>
            <span className="updated">Updated {lastUpdated ? lastUpdated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '—'}</span>
            <Link className="icon-button" to="/incidents" aria-label="View incidents"><Bell size={17} /></Link>
            <span className="profile" aria-label="Sentinel operator"><UserRound size={16} /></span>
          </div>
        </header>
        <Outlet />
      </main>
    </div>
  )
}
