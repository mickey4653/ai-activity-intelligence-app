import { create } from 'zustand'
import { WindowState } from '../types/window'

interface WindowStore {
  windows: WindowState[]
  nextZIndex: number
  openWindow: (id: string, title: string, component: string) => void
  closeWindow: (id: string) => void
  focusWindow: (id: string) => void
  minimizeWindow: (id: string) => void
  maximizeWindow: (id: string) => void
  updateWindowPosition: (id: string, x: number, y: number) => void
  updateWindowSize: (id: string, width: number, height: number) => void
}

export const useWindowStore = create<WindowStore>((set) => ({
  windows: [],
  nextZIndex: 1,

  openWindow: (id, title, component) =>
    set((state) => {
      // If window already exists, just focus it
      const existing = state.windows.find((w) => w.id === id)
      if (existing) {
        return {
          windows: state.windows.map((w) =>
            w.id === id
              ? { ...w, isMinimized: false, zIndex: state.nextZIndex }
              : w
          ),
          nextZIndex: state.nextZIndex + 1,
        }
      }

      // Create new window with offset based on count
      const offset = (state.windows.length % 5) * 30
      const newWindow: WindowState = {
        id,
        title,
        component,
        x: 100 + offset,
        y: 80 + offset,
        width: 600,
        height: 400,
        isMinimized: false,
        isMaximized: false,
        zIndex: state.nextZIndex,
      }

      return {
        windows: [...state.windows, newWindow],
        nextZIndex: state.nextZIndex + 1,
      }
    }),

  closeWindow: (id) =>
    set((state) => ({
      windows: state.windows.filter((w) => w.id !== id),
    })),

  focusWindow: (id) =>
    set((state) => ({
      windows: state.windows.map((w) =>
        w.id === id ? { ...w, zIndex: state.nextZIndex } : w
      ),
      nextZIndex: state.nextZIndex + 1,
    })),

  minimizeWindow: (id) =>
    set((state) => ({
      windows: state.windows.map((w) =>
        w.id === id ? { ...w, isMinimized: !w.isMinimized } : w
      ),
    })),

  maximizeWindow: (id) =>
    set((state) => ({
      windows: state.windows.map((w) =>
        w.id === id ? { ...w, isMaximized: !w.isMaximized } : w
      ),
    })),

  updateWindowPosition: (id, x, y) =>
    set((state) => ({
      windows: state.windows.map((w) =>
        w.id === id ? { ...w, x, y } : w
      ),
    })),

  updateWindowSize: (id, width, height) =>
    set((state) => ({
      windows: state.windows.map((w) =>
        w.id === id ? { ...w, width, height } : w
      ),
    })),
}))
