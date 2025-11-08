import axios from 'axios'
import logger from './lib/logger'

const baseURL = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export const api = axios.create({ baseURL, withCredentials: false })

// Attach Authorization header if a session token exists
api.interceptors.request.use((config) => {
  const requestId = (crypto && 'randomUUID' in crypto) ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`
  const token = sessionStorage.getItem('session_token')
  if (token) {
    ;(config as any).headers = config.headers || {}
    ;((config as any).headers)['Authorization'] = `Bearer ${token}`
  }
  // Propagate request id for correlation
  ;(config as any).headers = config.headers || {}
  ;((config as any).headers)['X-Request-ID'] = requestId
  ;(config as any).__requestId = requestId
  logger.info('HTTP request', { url: config.url, method: config.method, baseURL, requestId })
  return config
})

// Simple refresh-once mechanism per request
let isRefreshing = false
let pendingRequests: Array<(token: string) => void> = []

api.interceptors.response.use(
  (resp) => {
    const requestId = (resp.config as any)?.__requestId
    logger.info('HTTP response', { url: resp.config?.url, status: resp.status, requestId })
    return resp
  },
  async (error) => {
    const original = error.config
    if (error?.response?.status === 401 && !original.__isRetry) {
      original.__isRetry = true
      try {
        if (!isRefreshing) {
          isRefreshing = true
          const newToken = await refresh()
          sessionStorage.setItem('session_token', newToken)
          isRefreshing = false
          pendingRequests.forEach((cb) => cb(newToken))
          pendingRequests = []
        } else {
          // queue until refresh completes
          await new Promise<string>((resolve) => pendingRequests.push(resolve))
        }
        original.headers = original.headers || {}
        original.headers['Authorization'] = `Bearer ${sessionStorage.getItem('session_token')}`
        return api(original)
      } catch (e) {
        isRefreshing = false
        pendingRequests = []
        logger.warn('HTTP 401 refresh failed', {})
      }
    }
    logger.warn('HTTP error', { url: original?.url, status: error?.response?.status, message: error?.message })
    return Promise.reject(error)
  }
)

export type AgentRunRequest = {
  input: string
  config?: Record<string, any>
  overrides?: Record<string, any>
}

export async function login(username: string, password: string): Promise<string> {
  const { data } = await api.post('/auth/login', { username, password })
  logger.info('auth/login success', { user: username })
  return data.token as string
}

export async function logout(token: string): Promise<boolean> {
  const { data } = await api.post('/auth/logout', null, { params: { token } })
  logger.info('auth/logout', { revoked: Boolean(data?.revoked) })
  return Boolean(data?.revoked)
}

export async function refresh(): Promise<string> {
  const token = sessionStorage.getItem('session_token') || ''
  const { data } = await api.post('/auth/refresh', null, { params: { token } })
  logger.info('auth/refresh success', {})
  return data.token as string
}

export async function runSummarize(input: string) {
  // FastAPI endpoint defines two body params: (req: AgentRequest, overrides: LangChainOverrides | None)
  // So the payload must be wrapped: { "req": { input, config? }, "overrides": { ... } }
  const body = {
    req: {
      input,
      // config can be added here if needed
    },
    overrides: { max_output_chars: 400 }
  }
  const { data } = await api.post('/agents/summarize/run', body)
  logger.info('agents/summarize/run', { input_len: input.length })
  return data?.result?.output ?? ''
}

// SSE streaming helper for GET /stream
export function openStream(onChunk: (text: string) => void): () => void {
  const url = new URL('/stream', baseURL)
  const es = new EventSource(url.toString())
  es.onmessage = (ev) => {
    // server sends lines like "data: chunk-N"; EventSource provides ev.data
    onChunk(ev.data)
  }
  es.onerror = () => {
    logger.warn('SSE /stream error', {})
    es.close()
  }
  return () => es.close()
}

export function openLLMStream(query: string, onChunk: (text: string) => void): () => void {
  const url = new URL('/agents/langchain/stream', baseURL)
  url.searchParams.set('input', query)
  const requestId = (crypto && 'randomUUID' in crypto) ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`
  url.searchParams.set('request_id', requestId)
  const token = sessionStorage.getItem('session_token')
  const headers: Record<string, string> = {}
  if (token) headers['Authorization'] = `Bearer ${token}`
  // Native EventSource cannot set headers; use a simple polyfill approach if needed.
  // For dev, append token as query param (since backend supports token param via require_auth).
  if (token) url.searchParams.set('token', token)
  const es = new EventSource(url.toString())
  es.onmessage = (ev) => onChunk(ev.data)
  es.onerror = () => {
    logger.warn('SSE /agents/langchain/stream error', { hasToken: Boolean(token), requestId })
    es.close()
  }
  return () => es.close()
}
