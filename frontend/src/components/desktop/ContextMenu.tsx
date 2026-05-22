import { useWindowStore } from '../../stores/windowStore'

interface ContextMenuProps {
  x: number
  y: number
  onClose: () => void
}

export function ContextMenu({ x, y, onClose }: ContextMenuProps) {
  const { openWindow, windows } = useWindowStore()

  const handleAction = (action: string) => {
    switch (action) {
      case 'dashboard':
        openWindow('dashboard', 'Dashboard', 'dashboard')
        break
      case 'activity':
        openWindow('activity', 'Activity Feed', 'activity')
        break
      case 'insights':
        openWindow('insights', 'AI Insights', 'insights')
        break
      case 'stats':
        openWindow('stats', 'Statistics', 'stats')
        break
      case 'cascade':
        // Handled by store in future
        break
    }
    onClose()
  }

  return (
    <>
      <div className="context-backdrop" onClick={onClose} />
      <div className="context-menu" style={{ left: x, top: y }}>
        <button className="context-item" onClick={() => handleAction('dashboard')}>
          📊 Open Dashboard
        </button>
        <button className="context-item" onClick={() => handleAction('activity')}>
          📋 Activity Feed
        </button>
        <button className="context-item" onClick={() => handleAction('insights')}>
          🤖 AI Insights
        </button>
        <button className="context-item" onClick={() => handleAction('stats')}>
          📈 Statistics
        </button>
        <div className="context-divider" />
        <button className="context-item" disabled={windows.length === 0} onClick={() => handleAction('cascade')}>
          🪟 Arrange Windows ({windows.length})
        </button>
      </div>
    </>
  )
}
