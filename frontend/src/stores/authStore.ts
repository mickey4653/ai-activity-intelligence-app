import { create } from 'zustand'
import { apiClient } from '../services/api'

interface User {
  id: string
  email: string
  display_name: string | null
  avatar_url: string | null
}

interface AuthStore {
  user: User | null
  token: string | null
  isLoading: boolean
  setToken: (token: string) => void
  logout: () => void
  fetchUser: () => Promise<void>
  initialize: () => void
}

export const useAuthStore = create<AuthStore>((set, get) => ({
  user: null,
  token: localStorage.getItem('access_token'),
  isLoading: false,

  setToken: (token: string) => {
    localStorage.setItem('access_token', token)
    set({ token })
  },

  logout: () => {
    localStorage.removeItem('access_token')
    set({ user: null, token: null })
  },

  fetchUser: async () => {
    const { token } = get()
    if (!token) return

    set({ isLoading: true })
    try {
      const res = await apiClient.get('/api/auth/me')
      set({ user: res.data, isLoading: false })
    } catch {
      // Token invalid, clear it
      localStorage.removeItem('access_token')
      set({ user: null, token: null, isLoading: false })
    }
  },

  initialize: () => {
    const { token, fetchUser } = get()
    if (token) {
      fetchUser()
    }
  },
}))
