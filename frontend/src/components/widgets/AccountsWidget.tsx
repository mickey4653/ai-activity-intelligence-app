import { useEffect, useState } from 'react'
import { apiClient } from '../../services/api'
import { useAuthStore } from '../../stores/authStore'
import { useToastStore } from '../../stores/toastStore'
import { ProviderIcon } from '../shared/ProviderIcon'

interface ConnectedAccount {
  id: string
  provider: string
  provider_username: string | null
  connected_at: string
}

const PROVIDERS = [
  {
    id: 'github',
    name: 'GitHub',
    description: 'Commits, PRs, issues, reviews',
  },
  {
    id: 'discord',
    name: 'Discord',
    description: 'Server activity, presence',
  },
  {
    id: 'google',
    name: 'Google',
    description: 'Calendar events, meetings',
  },
]

export function AccountsWidget() {
  const { token } = useAuthStore()
  const { addToast } = useToastStore()
  const [accounts, setAccounts] = useState<ConnectedAccount[]>([])
  const [loading, setLoading] = useState(false)

  const fetchAccounts = async () => {
    if (!token) return
    try {
      const res = await apiClient.get('/api/accounts/')
      setAccounts(res.data)
    } catch {
      // handled by interceptor
    }
  }

  useEffect(() => {
    fetchAccounts()
  }, [token])

  const handleConnect = async (provider: string) => {
    setLoading(true)
    try {
      const res = await apiClient.get(`/api/auth/${provider}/authorize`)
      window.location.href = res.data.authorize_url
    } catch {
      // Error toast handled by interceptor
    } finally {
      setLoading(false)
    }
  }

  const handleDisconnect = async (accountId: string, provider: string) => {
    try {
      await apiClient.delete(`/api/accounts/${accountId}`)
      addToast('success', `${provider} disconnected`)
      await fetchAccounts()
    } catch {
      // handled by interceptor
    }
  }

  if (!token) {
    return (
      <div className="widget-accounts">
        <h2>Connected Accounts</h2>
        <p className="placeholder">Sign in to manage your connected accounts.</p>
      </div>
    )
  }

  return (
    <div className="widget-accounts">
      <h2>Connected Accounts</h2>

      <div className="accounts-list">
        {PROVIDERS.map((provider) => {
          const connected = accounts.find((a) => a.provider === provider.id)
          return (
            <div key={provider.id} className={`account-card ${connected ? 'connected' : ''}`}>
              <div className="account-card-header">
              <span className="account-icon"><ProviderIcon provider={provider.id} size={24} /></span>
                <div className="account-info">
                  <span className="account-name">{provider.name}</span>
                  {connected ? (
                    <span className="account-status">
                      ● {connected.provider_username || 'Connected'}
                    </span>
                  ) : (
                    <span className="account-status disconnected">○ Not connected</span>
                  )}
                  <span className="account-desc">{provider.description}</span>
                </div>
              </div>
              <div className="account-card-action">
                {connected ? (
                  <button
                    className="btn-disconnect"
                    onClick={() => handleDisconnect(connected.id, provider.name)}
                  >
                    Disconnect
                  </button>
                ) : (
                  <button
                    className="btn-connect"
                    onClick={() => handleConnect(provider.id)}
                    disabled={loading}
                  >
                    Connect
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
