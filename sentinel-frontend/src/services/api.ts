import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 8000,
})

// TODO: Implement centralized calls for /metrics when backend history is available.
// TODO: Implement /incidents and /incidents/{incident_id} when available.
// TODO: Implement investigation, recovery, and audit endpoints when available.
