import { useCallback, useEffect, useReducer, useRef, useState, type PointerEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useCommands } from '../../services/commands'
import { useAgentActivity } from '../agent/client'
import { useModelActivity } from '../agent/modelActivity'
import { useKnowledgeActivity } from '../knowledge/activity'
import { useScreenActivity, type ScreenPhase } from '../screen/activity'
import { useArtifactActivity } from '../workspace/artifactActivity'
import { canExplore, explorationDelay, sleepDelay, wakeTime, type Trip } from './autonomy'
import { distance, isDrag, type Point } from './geometry'
import { findGuide, targetSelector } from './guides'
import { mascotReducer } from './machine'
import { usePreferences } from './preferences'
import { rootScale, useVynMotion } from './useVynMotion'
import { VynCharacter } from './VynCharacter'
import { VynGuidePanel } from './VynGuidePanel'
import { releaseVelocity, type Sample } from './throw'
import type { Act } from './three/poses'
import type { Quality } from './three/Stage'
import './character.css'

type Drag = { id: number; start: Point; origin: Point; active: boolean; samples: Sample[] }
const trips: Trip[] = ['slide', 'hover', 'approach']
const isEditable = (element: EventTarget | null) =>
  element instanceof HTMLElement && Boolean(element.closest('textarea, select, input:not([type=checkbox]), [contenteditable=true]'))

export function Vyn() {
  const { mascot, reduced, autonomy, dockRequest, quality, lowResource, dragEnabled, throwEnabled } = usePreferences()
  const { busy, phase } = useCommands()
  const { pathname } = useLocation()
  const knowledge = useKnowledgeActivity(mascot && pathname.startsWith('/workspace'))
  const agent = useAgentActivity(mascot && pathname.startsWith('/workspace'))
  const screen = useScreenActivity(pathname==='/workspace/screen-coach')
  const artifact = useArtifactActivity(pathname==='/workspace/artifact-studio')
  const model = useModelActivity(pathname==='/workspace/smart-engine')
  if (!mascot || !pathname.startsWith('/workspace')) return null
  const activity: Partial<Record<typeof phase, Act>> = { accepted: 'thinking', working: 'working', complete: 'greeting', verified: 'success', error: 'error' }
  const screenAct:Partial<Record<ScreenPhase,Act>> = {capturing:'thinking',recognizing:'working',analyzing:'working',
    completed:'success',failed:'error'}
  const saving = busy || phase === 'accepted' || phase === 'working' || lowResource || knowledge.working || agent.working ||
    agent.phase === 'awaiting_approval' || (screen!==null && ['capturing','recognizing','analyzing'].includes(screen)) ||
    artifact==='drafting' || artifact==='exporting' || model==='predicting'
  const artifactAct:Act|undefined = artifact==='completed' ? 'success' : artifact==='failed' ? 'error' : artifact ? 'working' : undefined
  const currentPhase = phase !== 'idle' ? phase : screen ? `screen-${screen}` :
    artifact ? `artifact-${artifact}` : model ? `model-${model}` : agent.phase ? `agent-${agent.phase}` : knowledge.phase ? `knowledge-${knowledge.phase}` : phase
  const modelAct:Act|undefined = model==='completed' ? 'success' : model==='failed' ? 'error' : model ? 'working' : undefined
  return <VynGuide reduced={reduced} autonomy={autonomy && !saving && quality !== 'static'} dockRequest={dockRequest}
    quality={quality !== 'static' && saving ? 'low' : quality} dragEnabled={dragEnabled}
    throwEnabled={throwEnabled && !saving && !reduced} activity={activity[phase] ?? (screen ? screenAct[screen] : artifactAct ?? modelAct ?? agent.act ?? knowledge.act)} phase={currentPhase} />
}

function VynGuide({ reduced, autonomy, dockRequest, quality, dragEnabled, throwEnabled, activity, phase }: {
  reduced: boolean; autonomy: boolean; dockRequest: { revision: number; sleep: boolean }
  quality: Quality; dragEnabled: boolean; throwEnabled: boolean; activity?: Act; phase: string
}) {
  const dockNode = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const panel = useRef<HTMLElement>(null)
  const pointer = useRef<Drag | null>(null)
  const suppressClick = useRef(false)
  const dragTimer = useRef<number | undefined>(undefined)
  const coldStart = useRef(true)
  const quietSleep = useRef(false)
  const tour = useRef<Point | null>(null)
  const tripMode = useRef<Trip>('slide')
  const nextPattern = useRef(0)
  const autoActive = useRef(false)
  const lastActivity = useRef(Date.now())
  const previousRoute = useRef<string | null>(null)
  const restored = useRef(dockRequest.revision)
  const [state, dispatch] = useReducer(mascotReducer, 'sleeping')
  const [open, setOpen] = useState(false)
  const [visible, setVisible] = useState(() => !document.hidden)
  const [topic, setTopic] = useState<string | null>(null)
  const [target, setTarget] = useState<HTMLElement | null>(null)
  const [pathRequest, setPathRequest] = useState<string | null>(null)
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const { current, move, position, stop, dock, beside, explore, toss, aim } = useVynMotion(dockNode, reduced)
  const gesture = useCallback(() => { if (!reduced) dispatch('attend') }, [reduced])
  const guide = topic ? findGuide(topic) : undefined
  const asleep = state === 'sleeping'
  const isWorkspace = pathname.startsWith('/workspace')

  const goHome = useCallback((sleep = false) => {
    clearTimeout(dragTimer.current)
    tour.current = null
    if (sleep) coldStart.current = false
    setPathRequest(null)
    setTopic(null)
    setTarget(null)
    dispatch('return')
    move(dock(), () => {
      autoActive.current = false
      dispatch(sleep ? 'sleep' : 'settle')
    })
  }, [dock, move])

  const dismiss = useCallback(() => {
    setOpen(false)
    goHome()
    button.current?.focus()
  }, [goHome])

  function choose(id: string) {
    const entry = findGuide(id)
    if (!entry) return
    clearTimeout(dragTimer.current)
    autoActive.current = false
    tour.current = null
    stop()
    setTopic(id)
    setOpen(true)
    setPathRequest(id)
    if (!document.querySelector(targetSelector(entry)) && pathname !== entry.route) navigate(entry.route)
  }

  useEffect(() => {
    if (!pathRequest) return
    const entry = findGuide(pathRequest)
    if (!entry) return
    const element = document.querySelector<HTMLElement>(targetSelector(entry))
    if (!element) {
      if (pathname === entry.route) setPathRequest(null)
      return
    }
    setPathRequest(null)
    const rect = element.getBoundingClientRect()
    if (rect.bottom > window.innerHeight - 76 || rect.top < 64) {
      element.scrollIntoView({ block: 'center', behavior: 'instant' })
    }
    setTarget(element)
    dispatch('move')
    const bounds = element.getBoundingClientRect()
    const destination = beside(bounds)
    move(destination, () => {
      aim(bounds.left + bounds.width / 2 - destination.x - (dockNode.current?.offsetWidth ?? 0) / 2)
      dispatch('guide')
    })
  }, [aim, beside, move, pathname, pathRequest])

  useEffect(() => {
    if (!target?.isConnected) return
    target.dataset.vynHighlighted = 'true'
    return () => { delete target.dataset.vynHighlighted }
  }, [target, pathname])

  useEffect(() => {
    const previous = previousRoute.current
    previousRoute.current = pathname
    if (!previous || previous === pathname || pathRequest) return
    if (open || autoActive.current || (target && !target.isConnected)) {
      setOpen(false)
      goHome()
    } else if (asleep && !quietSleep.current && pathname.startsWith('/workspace/') && pathname !== '/workspace/settings') {
      dispatch('wake')
    } else if (!asleep) {
      gesture()
    }
  }, [asleep, gesture, goHome, open, pathname, pathRequest, target])

  useEffect(() => {
    if (restored.current === dockRequest.revision) return
    restored.current = dockRequest.revision
    quietSleep.current = dockRequest.sleep
    setOpen(false)
    goHome(dockRequest.sleep)
  }, [dockRequest, goHome])

  useEffect(() => {
    if ((!autonomy || reduced) && autoActive.current) goHome()
  }, [autonomy, goHome, reduced])

  useEffect(() => {
    const resetPosition = () => {
      if (pointer.current) return
      const onTour = autoActive.current
      autoActive.current = false
      tour.current = null
      stop()
      if (target?.isConnected) {
        position(beside(target.getBoundingClientRect()))
        dispatch('guide')
      } else {
        position(dock())
        if (!asleep || onTour) dispatch('idle')
      }
    }
    const onVisibility = () => {
      setVisible(!document.hidden)
      if (document.hidden) resetPosition()
    }
    let scrollFrame = 0
    const followGuide = () => {
      if (!target?.isConnected || scrollFrame) return
      scrollFrame = window.requestAnimationFrame(() => {
        scrollFrame = 0
        resetPosition()
      })
    }
    window.addEventListener('resize', resetPosition)
    window.visualViewport?.addEventListener('resize', resetPosition)
    if (target) document.addEventListener('scroll', followGuide, { capture: true, passive: true })
    let scale=rootScale()
    const zoomObserver=new MutationObserver(() => {
      const currentScale=rootScale()
      if (currentScale!==scale) {
        scale=currentScale
        resetPosition()
      }
    })
    zoomObserver.observe(document.documentElement,{attributes:true,attributeFilter:['style']})
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      window.removeEventListener('resize', resetPosition)
      window.visualViewport?.removeEventListener('resize', resetPosition)
      document.removeEventListener('scroll', followGuide, true)
      window.cancelAnimationFrame(scrollFrame)
      zoomObserver.disconnect()
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [asleep, beside, dock, position, stop, target])

  const startTrip = useCallback((destination: Point) => {
    dispatch(tripMode.current === 'hover' ? 'hover' : 'explore')
    move(destination, () => dispatch('observe'))
  }, [move])

  useEffect(() => {
    if (!visible) return
    const blocked = () => document.hidden || Boolean(document.querySelector('dialog[open], .sidebar-open'))
      || isEditable(document.activeElement) || pointer.current !== null
    const schedule = (callback: () => void, duration: number) => {
      const timer = window.setTimeout(callback, duration)
      return () => clearTimeout(timer)
    }

    if (state === 'waking') {
      return schedule(() => {
        if (tour.current && !blocked()) startTrip(tour.current)
        else {
          tour.current = null
          autoActive.current = false
          dispatch('greet')
        }
      }, reduced ? 0 : wakeTime)
    }
    if (state === 'observing') return schedule(() => goHome(), 850)
    if (state === 'settling') return schedule(() => dispatch('idle'), reduced ? 0 : 370)
    if (state === 'attending' || state === 'stretching' || state === 'playful') {
      return schedule(() => dispatch('idle'), state === 'attending' ? 1130 : 1350)
    }
    if (state !== 'idle' && state !== 'greeting' && (state !== 'sleeping' || !coldStart.current)) return

    const eligible = canExplore({
      enabled: autonomy, reduced, visible, open, busy: false,
      permitted: pathname === '/' || pathname === '/workspace',
    })
    if (open) return
    if (asleep && !eligible) return
    let timeout: number
    const began = Date.now()
    let sleepAt = lastActivity.current + sleepDelay
    let next = eligible ? began + explorationDelay() : Number.POSITIVE_INFINITY
    // Decorative gestures share the same deadline queue and never compete with a trip.
    let attention = !asleep && eligible ? began + 7_000 + Math.random() * 3_000 : Number.POSITIVE_INFINITY

    const plan = () => {
      clearTimeout(timeout)
      const due = asleep ? next : Math.min(next, sleepAt, attention)
      timeout = window.setTimeout(() => {
        if (blocked()) {
          next = eligible ? Date.now() + 6_000 : Number.POSITIVE_INFINITY
          sleepAt = Date.now() + sleepDelay
          attention = Number.POSITIVE_INFINITY
          plan()
          return
        }
        if (!asleep && Date.now() >= sleepAt) {
          goHome(true)
          return
        }
        if (Date.now() < next && Date.now() >= attention) {
          const elapsed = Date.now() - lastActivity.current
          attention = Number.POSITIVE_INFINITY
          // Keep the already scheduled trip. Joint idle motion supplies regular weight shifts.
          clearTimeout(timeout)
          dockNode.current?.dispatchEvent(new CustomEvent('vyn-gesture', { detail: elapsed > 20_000 ? 'playful' : elapsed > 12_000 ? 'stretch' : 'look' }))
          plan()
          return
        }
        const pattern = trips[nextPattern.current % trips.length]
        nextPattern.current += 1
        const destination = explore(pattern)
        if (!destination) {
          gesture()
          next = Date.now() + explorationDelay()
          plan()
          return
        }
        coldStart.current = false
        autoActive.current = true
        tripMode.current = pattern
        tour.current = destination
        if (asleep) dispatch('wake')
        else startTrip(destination)
      }, Math.max(0, due - Date.now()))
    }

    const activity = () => {
      lastActivity.current = Date.now()
      sleepAt = Date.now() + sleepDelay
      if (eligible) next = Date.now() + explorationDelay()
      if (eligible && !asleep) attention = Date.now() + 7_000 + Math.random() * 3_000
      plan()
    }
    plan()
    window.addEventListener('pointerdown', activity, { passive: true })
    window.addEventListener('keydown', activity)
    return () => {
      clearTimeout(timeout)
      window.removeEventListener('pointerdown', activity)
      window.removeEventListener('keydown', activity)
    }
  }, [asleep, autonomy, explore, gesture, goHome, open, pathname, reduced, startTrip, state, visible])

  useEffect(() => {
    const interrupt = (event: Event) => {
      if (event.type !== 'focusin') lastActivity.current = Date.now()
      if (!autoActive.current || !(event.target instanceof Node) || dockNode.current?.contains(event.target)) return
      if (event.type === 'focusin' && !isEditable(event.target) && !document.querySelector('dialog[open]')) return
      goHome()
    }
    document.addEventListener('pointerdown', interrupt, { passive: true })
    document.addEventListener('wheel', interrupt, { passive: true })
    document.addEventListener('keydown', interrupt)
    document.addEventListener('focusin', interrupt)
    return () => {
      document.removeEventListener('pointerdown', interrupt)
      document.removeEventListener('wheel', interrupt)
      document.removeEventListener('keydown', interrupt)
      document.removeEventListener('focusin', interrupt)
      clearTimeout(dragTimer.current)
    }
  }, [goHome])

  useEffect(() => {
    if (!open) return
    panel.current?.focus({ preventScroll: true })
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !event.defaultPrevented && !document.querySelector('dialog[open]')) dismiss()
    }
    document.addEventListener('keydown', escape)
    return () => document.removeEventListener('keydown', escape)
  }, [dismiss, open])

  function pointerDown(event: PointerEvent<HTMLButtonElement>) {
    if (!dragEnabled || !event.isPrimary || event.button !== 0) return
    stop()
    tour.current = null
    autoActive.current = false
    suppressClick.current = false
    const scale=rootScale()
    const start={x:event.clientX/scale,y:event.clientY/scale}
    pointer.current = { id:event.pointerId,start,origin:current.current,active:false,samples:[{...start,time:event.timeStamp}] }
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  function pointerMove(event: PointerEvent<HTMLButtonElement>) {
    const drag = pointer.current
    if (!drag || event.pointerId !== drag.id) return
    const scale=rootScale()
    const point = { x:event.clientX/scale,y:event.clientY/scale }
    drag.samples = [...drag.samples.slice(-6), { ...point, time: event.timeStamp }]
    if (!drag.active) {
      if (!isDrag(point, drag.start)) return
      drag.active = true
      dispatch('drag')
      setPathRequest(null)
      setTarget(null)
      setTopic(null)
      setOpen(false)
      clearTimeout(dragTimer.current)
    }
    position({ x: drag.origin.x + point.x - drag.start.x, y: drag.origin.y + point.y - drag.start.y })
  }

  function pointerEnd(event: PointerEvent<HTMLButtonElement>) {
    const drag = pointer.current
    if (!drag || event.pointerId !== drag.id) return
    pointer.current = null
    if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId)
    if (!drag.active) {
      if (event.type !== 'pointerup' && distance(current.current, dock()) > 2) goHome()
      return
    }
    suppressClick.current = true
    const hit = event.type === 'pointerup' ? document.elementsFromPoint(event.clientX, event.clientY)
      .map((element) => element.closest<HTMLElement>('[data-vyn-guide]')).find(Boolean) : null
    const scale=rootScale()
    const velocity = throwEnabled && event.type === 'pointerup'
      ? releaseVelocity(drag.samples, { x:event.clientX/scale,y:event.clientY/scale,time:event.timeStamp }, window.innerWidth < 700) : null
    if (hit?.dataset.vynGuide) choose(hit.dataset.vynGuide)
    else if (velocity) {
      dispatch('tumble')
      toss(velocity, () => {
        dispatch('settle')
        dragTimer.current = window.setTimeout(() => goHome(), 260)
      })
    }
    else {
      dispatch('settle')
      dragTimer.current = window.setTimeout(() => goHome(), 220)
    }
  }

  function interact() {
    if (suppressClick.current) {
      suppressClick.current = false
      return
    }
    if (open) {
      dismiss()
      return
    }
    clearTimeout(dragTimer.current)
    quietSleep.current = false
    tour.current = null
    autoActive.current = false
    if (asleep) dispatch('wake')
    else if (distance(current.current, dock()) > 2 && !topic) goHome()
    else if (!['idle', 'greeting', 'waking'].includes(state)) dispatch('idle')
    setOpen(true)
  }

  function sleep() {
    quietSleep.current = true
    setOpen(false)
    goHome(true)
    button.current?.focus()
  }

  return <>
    <div ref={dockNode} className="vyn-position" data-visible={visible} data-state={state} data-ai-phase={phase}>
      <button ref={button} className="vyn-character" aria-label={asleep ? 'Wake VYN' : 'VYN guide'} aria-expanded={open}
        aria-controls={open ? 'vyn-guide-panel' : undefined} onClick={interact} onPointerEnter={() => { if (!asleep && !pointer.current && !autoActive.current) gesture() }}
        onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={pointerEnd}
        onPointerCancel={pointerEnd} onLostPointerCapture={pointerEnd}>
        <VynCharacter state={state} quality={quality} reduced={reduced}
          activity={['dragging', 'tumbling', 'guiding', 'moving'].includes(state) ? undefined : activity} />
      </button>
    </div>
    {open && <VynGuidePanel panel={panel} character={dockNode} target={target} arrived={state === 'guiding'}
      workspace={isWorkspace} guide={guide} choose={choose} dismiss={dismiss} sleep={sleep} />}
  </>
}
