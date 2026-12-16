// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { PreferencesProvider, readPreferences, usePreferences } from '../src/features/mascot/preferences'

beforeEach(() => {
  const storage = new Map<string, string>()
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => storage.set(key, value),
  })
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function Example() {
  const prefs = usePreferences()
  return <>
    <button onClick={() => prefs.set({ mascot: false, motion: false, autonomy: false, reduceMotion: true })}>Change preferences</button>
    <p>{String(prefs.reduced)}</p>
  </>
}

it('persists visual preferences and enables reduced motion', () => {
  render(<PreferencesProvider><Example /></PreferencesProvider>)
  fireEvent.click(screen.getByRole('button'))
  expect(document.documentElement.dataset.reduced).toBe('true')
  expect(readPreferences()).toMatchObject({ mascot: false, motion: false, autonomy: false, reduceMotion: true, quality: 'balanced' })
})
