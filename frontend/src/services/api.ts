import axios, { AxiosError } from 'axios'
import { useToastStore } from '../stores/toastStore'

// In dev, call backend directly. CORS is configured to allow it.
const API_URL = 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // 30s timeout
})

// Request interceptor to attach auth token
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor for global error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: string }>) => {
    const { addToast } = useToastStore.getState()

    if (error.response) {
      const status = error.response.status
      const detail = error.response.data?.detail

      switch (status) {
        case 401:
          localStorage.removeItem('access_token')
          addToast('warning', 'Session expired. Please sign in again.')
          break
        case 403:
          addToast('error', 'You do not have permission to perform this action.')
          break
        case 404:
          // Don't toast 404s — let components handle them
          break
        case 422:
          addToast('error', detail || 'Invalid request. Please check your input.')
          break
        case 429:
          addToast('warning', 'Too many requests. Please wait a moment.')
          break
        case 500:
          addToast('error', detail || 'Server error. Please try again later.')
          break
        case 502:
        case 503:
          addToast('error', detail || 'Service unavailable. Please try again later.')
          break
        default:
          if (status >= 500) {
            addToast('error', 'Something went wrong on the server.')
          }
      }
    } else if (error.code === 'ECONNABORTED') {
      addToast('error', 'Request timed out. Please check your connection.')
    } else if (!error.response) {
      addToast('error', 'Network error. Is the backend running?')
    }

    return Promise.reject(error)
  }
)
