import { useEffect, useState } from 'react'
import { apiClient } from '../../services/api'
import { useAuthStore } from '../../stores/authStore'
import { Skeleton } from '../shared/Skeleton'
import { ProviderIcon } from '../shared/ProviderIcon'

interface HealthStatus {
  status: string
  version: string
  database: string
}

interface ConnectedAccount {
  id: string
  provider: string
  provider_username: string | null
}

export function DashboardWidget() {
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [accounts, setAccounts] = useState<ConnectedAccount[]>([])
  const [loading, setLoading] = useState(true)
  const { user, token, logout } = useAuthStore()

  useEffect(() => {
    apiClient
      .get('/api/health')
      .then((res) => setHealth(res.data))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (token) {
      apiClient
        .get('/api/accounts/')
        .then((res) => setAccounts(res.data))
        .catch(() => {})
    }
  }, [token])

  return (
    <div className="widget-dashboard">
      <h2>System Status</h2>

      {loading ? (
        <Skeleton height="60px" count={1} />
      ) : health ? (
        <div className="status-grid">
          <div className="status-card">
            <span className="status-label">API</span>
            <span className={`status-value ${health.status === 'healthy' ? 'ok' : 'err'}`}>
              {health.status}
            </span>
          </div>
          <div className="status-card">
            <span className="status-label">Database</span>
            <span className={`status-value ${health.database === 'connected' ? 'ok' : 'err'}`}>
              {health.database}
            </span>
          </div>
          <div className="status-card">
            <span className="status-label">Version</span>
            <span className="status-value">{health.version}</span>
          </div>
        </div>
      ) : (
        <div className="status-error">
          Cannot reach backend. Make sure the server is running on port 8000.
        </div>
      )}

      <div className="widget-section">
        <h3>Account</h3>
        {user ? (
          <div className="user-info-row">
            <div className="user-info">
              {user.avatar_url && (
                <img src={user.avatar_url} alt="" className="user-avatar" width={32} height={32} />
              )}
              <span className="user-name">{user.display_name || user.email}</span>
            </div>
            <button className="btn-logout" onClick={logout} aria-label="Sign out">
              Sign Out
            </button>
          </div>
        ) : (
          <p className="placeholder">Not signed in</p>
        )}
      </div>

      <div className="widget-section">
        <h3>Connected Accounts</h3>
        {accounts.length > 0 ? (
          <div className="connected-accounts-list">
            {accounts.map((acc) => (
              <div key={acc.id} className="connected-badge">
                <ProviderIcon provider={acc.provider} size={16} />
                <span className="connected-badge-provider">{acc.provider}</span>
                <span className="connected-badge-user">{acc.provider_username || ''}</span>
              </div>
            ))}
          </div>
        ) : token ? (
          <p className="placeholder">No accounts connected. Open the Accounts window to connect.</p>
        ) : (
          <p className="placeholder">Sign in to connect accounts.</p>
        )}
      </div>
    </div>
  )
}
