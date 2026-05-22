import { useEffect, useState } from 'react'
import { useWindowStore } from '../../stores/windowStore'
import { useAuthStore } from '../../stores/authStore'

interface TaskbarProps {
  onStartClick: () => void
}

export function Taskbar({ onStartClick }: TaskbarProps) {
  const { windows, focusWindow, minimizeWindow } = useWindowStore()
  const { user } = useAuthStore()
  const [time, setTime] = useState(new Date())

  useEffect(() => {
    const interval = setInterval(() => setTime(new Date()), 30000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="taskbar">
      <div className="taskbar-start">
        <button
          className="taskbar-menu-btn"
          onClick={onStartClick}
          aria-label="Open start menu"
        >
          ◆ AI Dash
        </button>
      </div>

      <div className="taskbar-windows">
        {windows.map((win) => (
          <button
            key={win.id}
            className={`taskbar-window-btn ${!win.isMinimized ? 'active' : ''}`}
            onClick={() => {
              if (win.isMinimized) {
                minimizeWindow(win.id) // toggles back
              } else {
                focusWindow(win.id)
              }
            }}
            title={win.title}
          >
            {win.title}
          </button>
        ))}
      </div>

      <div className="taskbar-tray">
        {user && (
          <span className="taskbar-user" title={user.email}>
            {user.avatar_url ? (
              <img src={user.avatar_url} alt="" className="taskbar-avatar" />
            ) : (
              <span className="taskbar-user-icon">👤</span>
            )}
          </span>
        )}
        <span className="taskbar-clock">
          {time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
    </div>
  )
}
