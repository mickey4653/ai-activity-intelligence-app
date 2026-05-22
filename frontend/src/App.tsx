import { useEffect } from 'react'
import { Desktop } from './components/desktop/Desktop'
import { AuthCallback } from './components/auth/AuthCallback'
import { ErrorBoundary } from './components/shared/ErrorBoundary'
import { ToastContainer } from './components/shared/ToastContainer'
import { useAuthStore } from './stores/authStore'

function App() {
  const { initialize } = useAuthStore()

  useEffect(() => {
    initialize()
  }, [initialize])

  // Handle OAuth callback route
  if (window.location.pathname === '/auth/callback') {
    return <AuthCallback />
  }

  return (
    <ErrorBoundary>
      <Desktop />
      <ToastContainer />
    </ErrorBoundary>
  )
}

export default App
