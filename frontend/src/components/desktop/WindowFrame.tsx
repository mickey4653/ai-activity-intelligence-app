import { Rnd } from 'react-rnd'
import { WindowState } from '../../types/window'
import { useWindowStore } from '../../stores/windowStore'

interface WindowFrameProps {
  window: WindowState
  children: React.ReactNode
}

export function WindowFrame({ window: win, children }: WindowFrameProps) {
  const { closeWindow, focusWindow, minimizeWindow, maximizeWindow, updateWindowPosition, updateWindowSize, windows } =
    useWindowStore()

  if (win.isMinimized) return null

  // Determine if this is the topmost (focused) window
  const maxZ = Math.max(...windows.filter(w => !w.isMinimized).map(w => w.zIndex))
  const isFocused = win.zIndex === maxZ

  const position = win.isMaximized ? { x: 0, y: 0 } : { x: win.x, y: win.y }
  const size = win.isMaximized
    ? { width: '100%', height: 'calc(100vh - 48px)' }
    : { width: win.width, height: win.height }

  return (
    <Rnd
      position={position}
      size={size}
      minWidth={320}
      minHeight={220}
      disableDragging={win.isMaximized}
      enableResizing={!win.isMaximized}
      dragHandleClassName="window-title-bar"
      style={{ zIndex: win.zIndex }}
      onDragStop={(_e, d) => updateWindowPosition(win.id, d.x, d.y)}
      onResizeStop={(_e, _dir, ref, _delta, pos) => {
        updateWindowSize(win.id, parseInt(ref.style.width), parseInt(ref.style.height))
        updateWindowPosition(win.id, pos.x, pos.y)
      }}
      onMouseDown={() => focusWindow(win.id)}
    >
      <div className={`window-container ${isFocused ? 'focused' : 'unfocused'}`}>
        <div className="window-title-bar" onDoubleClick={() => maximizeWindow(win.id)}>
          <span className="window-title">{win.title}</span>
          <div className="window-controls">
            <button
              className="window-btn minimize"
              onClick={(e) => { e.stopPropagation(); minimizeWindow(win.id) }}
              aria-label="Minimize window"
            >
              ─
            </button>
            <button
              className="window-btn maximize"
              onClick={(e) => { e.stopPropagation(); maximizeWindow(win.id) }}
              aria-label={win.isMaximized ? 'Restore window' : 'Maximize window'}
            >
              {win.isMaximized ? '❐' : '□'}
            </button>
            <button
              className="window-btn close"
              onClick={(e) => { e.stopPropagation(); closeWindow(win.id) }}
              aria-label="Close window"
            >
              ✕
            </button>
          </div>
        </div>
        <div className="window-content">
          {children}
        </div>
      </div>
    </Rnd>
  )
}
