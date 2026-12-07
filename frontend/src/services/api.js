import axios from 'axios'

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim().replace(/\/+$/, '')

if (!configuredApiUrl && !import.meta.env.DEV) {
  console.error('VITE_API_URL environment variable is not configured.')
}

const API_BASE_URL =
  configuredApiUrl || (import.meta.env.DEV ? 'http://localhost:8000' : '')

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('hyundai_ai_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname
      if (path !== '/login' && path !== '/register') {
        localStorage.removeItem('hyundai_ai_token')
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export function getErrorMessage(error, fallback = 'Something went wrong.') {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((item) => item.msg || String(item)).join(', ')
  }
  return error?.message || fallback
}

export default api
