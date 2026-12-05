import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/layout/AppShell'
import { useStatus } from './hooks/useStatus'
import { Overview } from './pages/Overview'
import { AuditLogs, Incidents, Investigator, Metrics, Recovery, Services, Settings } from './pages/PlaceholderPages'

function App() {
  const { status, connection, lastUpdated, error } = useStatus()

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell connection={connection} lastUpdated={lastUpdated} />}>
          <Route index element={<Overview status={status} connection={connection} error={error} />} />
          <Route path="services" element={<Services />} />
          <Route path="metrics" element={<Metrics />} />
          <Route path="incidents" element={<Incidents />} />
          <Route path="investigator" element={<Investigator />} />
          <Route path="recovery" element={<Recovery />} />
          <Route path="audit" element={<AuditLogs />} />
          <Route path="settings" element={<Settings />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
