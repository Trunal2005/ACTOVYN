import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { qualities, type Quality } from './three/Stage'

type Preferences = { mascot: boolean; motion: boolean; autonomy: boolean; reduceMotion: boolean; quality: Quality; lowResource: boolean; dragEnabled: boolean; throwEnabled: boolean; model: string }
type Controls = Preferences & {
  set: (updates: Partial<Preferences>) => void
  reduced: boolean
  dockRequest: { revision: number; sleep: boolean }
  restoreDock: () => void
  sleepNow: () => void
}

const key = 'actovyn.visual-preferences.v1'
const context = createContext<Controls | null>(null)
const defaults: Preferences = { mascot: true, motion: true, autonomy: true, reduceMotion: false, quality: 'balanced', lowResource: false, dragEnabled: true, throwEnabled: true, model: '' }

export function readPreferences(): Preferences {
  try {
    const saved = JSON.parse(localStorage.getItem(key) ?? 'null')
    return {
      mascot: saved?.mascot !== false,
      motion: saved?.motion !== false,
      autonomy: saved?.autonomy !== false,
      reduceMotion: saved?.reduceMotion === true,
      quality: qualities.includes(saved?.quality) ? saved.quality : 'balanced',
      lowResource: saved?.lowResource === true,
      dragEnabled: saved?.dragEnabled !== false,
      throwEnabled: saved?.throwEnabled !== false,
      model: typeof saved?.model === 'string' ? saved.model : '',
    }
  } catch {
    return defaults
  }
}

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferences] = useState(readPreferences)
  const [systemReduced, setSystemReduced] = useState(() => matchMedia('(prefers-reduced-motion: reduce)').matches)
  const [dockRequest, setDockRequest] = useState({ revision: 0, sleep: false })
  const reduced = systemReduced || !preferences.motion || preferences.reduceMotion

  useEffect(() => {
    const media = matchMedia('(prefers-reduced-motion: reduce)')
    const changed = (event: MediaQueryListEvent) => setSystemReduced(event.matches)
    media.addEventListener('change', changed)
    return () => media.removeEventListener('change', changed)
  }, [])

  useEffect(() => {
    document.documentElement.dataset.reduced = String(reduced)
    try { localStorage.setItem(key, JSON.stringify(preferences)) } catch { /* Storage can be disabled. */ }
  }, [preferences, reduced])

  return <context.Provider value={{
    ...preferences, reduced, dockRequest,
    set: (updates) => setPreferences((previous) => ({ ...previous, ...updates })),
    restoreDock: () => setDockRequest((previous) => ({ revision: previous.revision + 1, sleep: false })),
    sleepNow: () => setDockRequest((previous) => ({ revision: previous.revision + 1, sleep: true })),
  }}>{children}</context.Provider>
}

export function usePreferences() {
  const value = useContext(context)
  if (!value) throw new Error('PreferencesProvider is required')
  return value
}
