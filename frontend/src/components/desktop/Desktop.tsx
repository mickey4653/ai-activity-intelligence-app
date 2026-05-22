import { useState, useCallback } from 'react'
import { useWindowStore } from '../../stores/windowStore'
import { WindowFrame } from './WindowFrame'
import { Taskbar } from './Taskbar'
import { ContextMenu } from './ContextMenu'
import { StartMenu } from './StartMenu'
import { DashboardWidget } from '../widgets/DashboardWidget'
import { StatsWidget } from '../widgets/StatsWidget'
import { AccountsWidget } from '../widgets/AccountsWidget'
import { ActivityFeed } from '../panels/ActivityFeed'
import { AiInsights } from '../panels/AiInsights'

const COMPONENT_MAP: Record<string, React.FC> = {
  dashboard: DashboardWidget,
  activity: ActivityFeed,
  insights: AiInsights,
  stats: StatsWidget,
  accounts: AccountsWidget,
}

export function Desktop() {
  const { windows } = useWindowStore()
  const [contextMenu, setContextMenu] = useState<{ x: number; y: number } | null>(null)
  const [startMenuOpen, setStartMenuOpen] = useState(false)

  const handleContextMenu = useCallback((e: React.MouseEvent) => {
    // Only show on the desktop background, not on windows
    if ((e.target as HTMLElement).closest('.window-container')) return
    e.preventDefault()
    setContextMenu({ x: e.clientX, y: e.clientY })
  }, [])

  return (
    <div className="desktop">
      <div className="desktop-area" onContextMenu={handleContextMenu}>
        {windows.map((win) => {
          const Component = COMPONENT_MAP[win.component]
          return (
            <WindowFrame key={win.id} window={win}>
              {Component ? <Component /> : <div>Unknown widget</div>}
            </WindowFrame>
          )
        })}

        <DesktopIcons />

        {contextMenu && (
          <ContextMenu
            x={contextMenu.x}
            y={contextMenu.y}
            onClose={() => setContextMenu(null)}
          />
        )}

        <StartMenu
          isOpen={startMenuOpen}
          onClose={() => setStartMenuOpen(false)}
        />
      </div>
      <Taskbar onStartClick={() => setStartMenuOpen((v) => !v)} />
    </div>
  )
}

function DesktopIcons() {
  const { openWindow } = useWindowStore()

  const icons = [
    { id: 'dashboard', title: 'Dashboard', component: 'dashboard', icon: '📊' },
    { id: 'activity', title: 'Activity Feed', component: 'activity', icon: '📋' },
    { id: 'insights', title: 'AI Insights', component: 'insights', icon: '🤖' },
    { id: 'stats', title: 'Statistics', component: 'stats', icon: '📈' },
    { id: 'accounts', title: 'Accounts', component: 'accounts', icon: '🔗' },
  ]

  return (
    <div className="desktop-icons">
      {icons.map((icon) => (
        <button
          key={icon.id}
          className="desktop-icon"
          onDoubleClick={() => openWindow(icon.id, icon.title, icon.component)}
          aria-label={`Open ${icon.title}`}
        >
          <span className="desktop-icon-img">{icon.icon}</span>
          <span className="desktop-icon-label">{icon.title}</span>
        </button>
      ))}
    </div>
  )
}
