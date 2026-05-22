import { useEffect, useState } from 'react'
import { useAuthStore } from '../../stores/authStore'
import { useToastStore } from '../../stores/toastStore'
import { LoadingSpinner } from '../shared/LoadingSpinner'

/**
 * Handles the OAuth callback redirect.
 * Extracts the JWT token from the URL and stores it.
 */
export function AuthCallback() {
  const { setToken, fetchUser } = useAuthStore()
  const { addToast } = useToastStore()
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const token = params.get('token')
    const errorParam = params.get('error')

    if (errorParam) {
      setError(`Authentication failed: ${errorParam}`)
      addToast('error', 'GitHub authentication failed. Please try again.')
      setTimeout(() => {
        window.location.href = '/'
      }, 3000)
      return
    }

    if (token) {
      setToken(token)
      fetchUser()
      addToast('success', 'Successfully connected to GitHub!')
      // Clean URL and navigate to dashboard
      window.history.replaceState({}, '', '/')
      window.location.href = '/'
    } else {
      setError('No authentication token received.')
      setTimeout(() => {
        window.location.href = '/'
      }, 3000)
    }
  }, [setToken, fetchUser, addToast])

  if (error) {
    return (
      <div className="auth-callback">
        <div className="auth-callback-content">
          <span className="auth-callback-icon">⚠️</span>
          <p>{error}</p>
          <p className="hint">Redirecting to dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="auth-callback">
      <LoadingSpinner size="lg" message="Completing authentication..." />
    </div>
  )
}
