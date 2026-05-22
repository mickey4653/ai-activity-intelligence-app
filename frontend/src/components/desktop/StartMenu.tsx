import { useWindowStore } from '../../stores/windowStore'
import { useAuthStore } from '../../stores/authStore'

interface StartMenuProps {
  isOpen: boolean
  onClose: () => void
}

const APPS = [
  { id: 'dashboard', title: 'Dashboard', component: 'dashboard', icon: '📊', desc: 'System overview' },
  { id: 'activity', title: 'Activity Feed', component: 'activity', icon: '📋', desc: 'Recent events' },
  { id: 'insights', title: 'AI Insights', component: 'insights', icon: '🤖', desc: 'AI analysis' },
  { id: 'stats', title: 'Statistics', component: 'stats', icon: '📈', desc: 'Activity charts' },
  { id: 'accounts', title: 'Accounts', component: 'accounts', icon: '🔗', desc: 'Manage connections' },
]

export function StartMenu({ isOpen, onClose }: StartMenuProps) {
  const { openWindow } = useWindowStore()
  const { user, logout } = useAuthStore()

  if (!isOpen) return null

  const handleOpen = (app: typeof APPS[number]) => {
    openWindow(app.id, app.title, app.component)
    onClose()
  }

  return (
    <>
      <div className="start-menu-backdrop" onClick={onClose} />
      <div className="start-menu">
        <div className="start-menu-header">
          {user ? (
            <div className="start-menu-user">
              {user.avatar_url && (
                <img src={user.avatar_url} alt="" className="start-menu-avatar" />
              )}
              <div>
                <p className="start-menu-name">{user.display_name || user.email}</p>
                <p className="start-menu-email">{user.email}</p>
              </div>
            </div>
          ) : (
            <p className="start-menu-name">Activity Intelligence</p>
          )}
        </div>

        <div className="start-menu-apps">
          {APPS.map((app) => (
            <button
              key={app.id}
              className="start-menu-app"
              onClick={() => handleOpen(app)}
            >
              <span className="start-menu-app-icon">{app.icon}</span>
              <div className="start-menu-app-info">
                <span className="start-menu-app-title">{app.title}</span>
                <span className="start-menu-app-desc">{app.desc}</span>
              </div>
            </button>
          ))}
        </div>

        {user && (
          <div className="start-menu-footer">
            <button className="start-menu-logout" onClick={logout}>
              ⏻ Sign Out
            </button>
          </div>
        )}
      </div>
    </>
  )
}
