/// <reference types="vite/client" />
import { lazy, Suspense } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Landing } from './features/landing/Landing'
import { Workspace } from './features/workspace/Workspace'
import { PreferencesProvider } from './features/mascot/preferences'
import { Vyn } from './features/mascot/Vyn'
import { LocalProvider } from './services/local'
import { CommandsProvider } from './services/commands'
import './design-tokens.css'
import './styles.css'
import './features/mascot/three/stage.css'

const VynLab = lazy(() => import('./features/mascot/three/Lab').then(({ VynLab }) => ({ default: VynLab })))
const ProductDemo = lazy(() => import('./features/demo/ProductDemo').then(({ ProductDemo }) => ({ default: ProductDemo })))

createRoot(document.getElementById('root')!).render(
  <BrowserRouter>
    <PreferencesProvider>
      <LocalProvider>
        <CommandsProvider>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/demo" element={<Suspense fallback={<p role="status">Opening demonstration…</p>}><ProductDemo /></Suspense>} />
          <Route path="/workspace/*" element={<Workspace />} />
          {import.meta.env.DEV && <Route path="/dev/vyn-lab" element={<Suspense fallback={<p>Loading character lab…</p>}><VynLab /></Suspense>} />}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <Vyn />
        </CommandsProvider>
      </LocalProvider>
    </PreferencesProvider>
  </BrowserRouter>,
)
