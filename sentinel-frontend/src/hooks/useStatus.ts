import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../services/api'
import type { ConnectionState, StatusResponse } from '../types/metrics'

export function useStatus() {
  const [status, setStatus] = useState<StatusResponse | null>(null)
  const [connection, setConnection] = useState<ConnectionState>('connecting')
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)
  const [error, setError] = useState<string | null>(null)
  const timer = useRef<number | null>(null)

  const refresh = useCallback(async () => {
    try {
      const response = await api.get<StatusResponse>('/status')
      setStatus(response.data)
      setConnection(response.data.status === 'starting' ? 'connecting' : 'connected')
      setLastUpdated(new Date())
      setError(null)
    } catch (cause) {
      setConnection('disconnected')
      setError(cause instanceof Error ? cause.message : 'Unable to reach Sentinel')
    }
  }, [])

  useEffect(() => {
    void refresh()
    timer.current = window.setInterval(() => void refresh(), 5000)
    return () => {
      if (timer.current !== null) window.clearInterval(timer.current)
    }
  }, [refresh])

  return { status, connection, lastUpdated, error, refresh }
}
