import { useEffect, useRef, useState } from 'react'
import { ACESFilmicToneMapping, OrthographicCamera, WebGLRenderer } from 'three'
import { applyPose, type Act } from './poses'
import { buildScene, demos, disposeScene } from './scene'
import { StageFallback, type StageProps } from './Stage'

const profiles = {
  high: { ratio: 1.65, rate: 48 },
  balanced: { ratio: 1.25, rate: 30 },
  low: { ratio: .85, rate: 15 },
  static: { ratio: 1, rate: 1 },
}

export default function Renderer(props: StageProps) {
  const slot = useRef<HTMLDivElement>(null)
  const settings = useRef(props)
  const refresh = useRef<() => void>(() => {})
  const [failure, setFailure] = useState('')
  settings.current = props

  useEffect(() => {
    const node = slot.current
    if (!node) return
    const { hero } = settings.current
    const canvas = document.createElement('canvas')
    let renderer: WebGLRenderer
    let context: WebGL2RenderingContext | null
    try {
      const antialias = (hero && settings.current.quality !== 'low') || settings.current.quality === 'high'
      context = canvas.getContext('webgl2', { alpha: true, antialias, powerPreference: 'low-power' })
      if (!context) throw new Error('WebGL 2 unavailable')
      renderer = new WebGLRenderer({ canvas, context, alpha: true, antialias: false, powerPreference: 'low-power' })
    } catch {
      setFailure('WebGL 2 unavailable. Using the static VYN render.')
      return
    }
    node.appendChild(canvas)
    canvas.setAttribute('aria-label', 'Articulated 3D VYN')
    canvas.setAttribute('role', 'img')
    renderer.setClearColor(0x000000, 0)
    renderer.toneMapping = ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.06
    const { scene, rig, contact, indicators } = buildScene(Boolean(hero))
    const camera = new OrthographicCamera()
    camera.position.set(hero ? .33 : .06, hero ? 2.29 : 1.88, 7.8)
    camera.lookAt(0, hero ? 1.49 : 1.55, 0)
    let inView = true
    let disposed = false
    let contextLost = false
    let timer: number | undefined
    let animation: number | undefined
    let prior = 0
    let frames = 0
    let sampledAt = performance.now()
    let renderSum = 0
    let state = settings.current.act
    let began = performance.now()
    let currentRatio = 0
    let width = 0
    let height = 0
    let zoom = 0
    let yaw = settings.current.yaw ?? 0
    let ambient: { act: Act; since: number } | null = null
    const actor = node.closest<HTMLElement>('.vyn-position')
    const receiveGesture = (event: Event) => {
      const act = (event as CustomEvent<Act>).detail
      if (act === 'look' || act === 'stretch' || act === 'playful') ambient = { act, since: performance.now() }
    }
    actor?.addEventListener('vyn-gesture', receiveGesture)

    function layout() {
      const frame = settings.current
      const ratio = Math.min(devicePixelRatio, profiles[frame.quality].ratio)
      const sizeX = node!.clientWidth
      const sizeY = node!.clientHeight
      const nextZoom = frame.zoom ?? 1
      if (!sizeX || !sizeY || (width === sizeX && height === sizeY && currentRatio === ratio && zoom === nextZoom)) return
      width = sizeX; height = sizeY; currentRatio = ratio; zoom = nextZoom
      const aspect = width / height
      const halfHeight = Math.max(hero ? 1.87 : 1.77, (hero ? 1.96 : 1.23) / aspect) / zoom
      camera.left = -halfHeight * aspect; camera.right = halfHeight * aspect
      camera.top = halfHeight; camera.bottom = -halfHeight
      camera.near = .1; camera.far = 30
      camera.updateProjectionMatrix()
      renderer.setPixelRatio(ratio)
      renderer.setSize(width, height, false)
    }

    function clear() {
      clearTimeout(timer)
      if (animation !== undefined) cancelAnimationFrame(animation)
      animation = undefined
    }

    function draw(now: number) {
      animation = undefined
      if (disposed || contextLost || document.hidden || !inView) return
      const profile = settings.current
      const rate = profile.act === 'sleeping' ? Math.min(8, profiles[profile.quality].rate) : profiles[profile.quality].rate
      const period = 1000 / rate
      if (!profile.reduced && prior && now - prior < period - 1) {
        animation = requestAnimationFrame(draw)
        return
      }
      const start = performance.now()
      const dt = prior ? Math.min(.1, (now - prior) / 1000) : 1 / 24
      prior = now
      if (state !== profile.act) {
        state = profile.act
        began = now
        ambient = null
      }
      layout()
      const direction = Number(actor?.style.getPropertyValue('--vyn-direction') || 0)
      const speed = Number(actor?.style.getPropertyValue('--vyn-speed') || 1)
      const targeted = node!.closest<HTMLElement>('[data-hero-stage]')
      const pointerAngle = Number(targeted?.style.getPropertyValue('--hero-turn') || 0)
      const targetYaw = (profile.yaw ?? 0) + (profile.reduced ? 0 : pointerAngle) +
        (!profile.reduced && (state === 'walking' || state === 'guiding') ? direction * .92 : 0)
      yaw = profile.reduced ? targetYaw : yaw + (targetYaw - yaw) * Math.min(1, dt * 5.4)
      if (ambient && now - ambient.since > 1350) ambient = null
      const gesture = (state === 'idle' || state === 'greeting') && !profile.reduced ? ambient : null
      applyPose(rig, gesture?.act ?? state, (now - (gesture?.since ?? began)) / 1000, now / 1000, dt, yaw, profile.reduced, speed)
      const rise = Math.max(0, rig.pelvis.position.y - 1.12)
      contact.scale.setScalar(1 - rise * .42)
      const active = demos.indexOf(profile.demo ?? 'Meetings')
      for (const [index, { card, material, base }] of indicators.entries()) {
        material.opacity = index === active ? .80 : .20
        card.position.y = base + (profile.reduced || profile.quality === 'low' ? 0 : Math.sin(now / 1050 + index * 1.9) * .05)
      }
      renderer.render(scene, camera)
      frames++
      renderSum += performance.now() - start
      if (now - sampledAt >= 1000 || !canvas.dataset.triangles || profile.reduced) {
        canvas.dataset.triangles = String(renderer.info.render.triangles)
        canvas.dataset.drawCalls = String(renderer.info.render.calls)
        canvas.dataset.quality = profile.quality
        canvas.dataset.act = gesture?.act ?? state
        canvas.dataset.fps = String(Math.round(frames * 1000 / Math.max(16, now - sampledAt)))
        canvas.dataset.renderMs = (renderSum / frames).toFixed(2)
        canvas.dataset.joints = JSON.stringify([rig.head.rotation.x, rig.spine.rotation.y, rig.left.shoulder.rotation.x,
          rig.right.shoulder.rotation.x, rig.left.hip.rotation.x, rig.right.knee.rotation.x, rig.facing.rotation.y])
        frames = 0; renderSum = 0; sampledAt = now
      }
      if (!profile.reduced) {
        const delay = Math.max(0, period - 14 - (performance.now() - start))
        timer = window.setTimeout(() => { animation = requestAnimationFrame(draw) }, delay)
      }
    }

    const restart = () => {
      clear()
      if (!disposed && !contextLost && inView && !document.hidden) animation = requestAnimationFrame(draw)
    }
    const resize = new ResizeObserver(restart)
    resize.observe(node)
    const watcher = new IntersectionObserver(([entry]) => { inView = entry.isIntersecting; restart() })
    watcher.observe(node)
    const lost = (event: Event) => {
      event.preventDefault()
      contextLost = true
      clear()
      setFailure('WebGL context lost. Using supplied character artwork.')
    }
    canvas.addEventListener('webglcontextlost', lost)
    document.addEventListener('visibilitychange', restart)
    refresh.current = restart
    restart()

    return () => {
      disposed = true
      clear()
      refresh.current = () => {}
      resize.disconnect()
      watcher.disconnect()
      canvas.removeEventListener('webglcontextlost', lost)
      actor?.removeEventListener('vyn-gesture', receiveGesture)
      document.removeEventListener('visibilitychange', restart)
      disposeScene(scene)
      renderer.dispose()
      if (!contextLost) renderer.forceContextLoss()
      canvas.remove()
    }
  }, [failure])

  useEffect(() => { refresh.current() }, [props.act, props.demo, props.quality, props.reduced, props.yaw, props.zoom])

  return failure ? <StageFallback pose={props.fallback} reason={failure} /> :
    <div ref={slot} className="vyn-stage" data-renderer="webgl2" />
}
