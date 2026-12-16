import { useCallback, useLayoutEffect, useRef, type RefObject } from 'react'
import { clamp, distance, mascotBounds, trajectory, type Point } from './geometry'
import { chooseDestination, type Trip } from './autonomy'
import { throwPath } from './throw'

const transform = ({ x, y }: Point) => `translate3d(${x}px, ${y}px, 0)`
export const rootScale = () => Number(getComputedStyle(document.documentElement).zoom) || 1
const scaledRect = (rect:DOMRect,scale:number) => new DOMRect(rect.x/scale,rect.y/scale,rect.width/scale,rect.height/scale)

export function useVynMotion(node: RefObject<HTMLDivElement | null>, reduced: boolean) {
  const current = useRef<Point>({ x: 12, y: 12 })
  const running = useRef<Animation | null>(null)
  const bounds = useCallback(() => {
    const scale=rootScale()
    return mascotBounds(
      Math.min(window.visualViewport?.width ?? Infinity, document.documentElement.clientWidth)/scale,
      Math.min(window.visualViewport?.height ?? Infinity, window.innerHeight)/scale,
      node.current?.offsetWidth ?? 0,node.current?.offsetHeight ?? 0,
    )
  },[node])

  const stop = useCallback(() => {
    if (!running.current) return
    const rect = node.current?.getBoundingClientRect()
    running.current.cancel()
    running.current = null
    if (rect && node.current) {
      const scale=rootScale()
      current.current = { x:rect.left/scale,y:rect.top/scale }
      node.current.style.transform = transform(current.current)
    }
  }, [node])

  const position = useCallback((point: Point) => {
    current.current = clamp(point, bounds())
    if (node.current) node.current.style.transform = transform(current.current)
  }, [bounds, node])

  const dock = useCallback(() => {
    const { maxX, maxY } = bounds()
    const mobile = window.innerWidth < 700
    return { x: maxX - (mobile ? 3 : 16), y: maxY - (mobile ? 6 : 16) }
  }, [bounds])

  const explore = useCallback((pattern: Trip) => {
    const element = node.current
    if (!element) return
    const scale=rootScale()
    const reserved = Array.from(document.querySelectorAll(
      '[data-vyn-reserved], .tool-row, .hero-actions, .settings-content input, .module-stage',
    )).map((region) => scaledRect(region.getBoundingClientRect(),scale)).filter(({ width, height }) => width && height)
    return chooseDestination(dock(), bounds(), { width: element.offsetWidth, height: element.offsetHeight },
      reserved, pattern, window.innerWidth < 700)
  }, [bounds, dock, node])

  const beside = useCallback((rect: DOMRect) => {
    const scale=rootScale()
    const target=scaledRect(rect,scale)
    const w = node.current?.offsetWidth ?? 0
    const h = node.current?.offsetHeight ?? 0
    const limits = bounds()
    const midY = target.top + (target.height - h) / 2
    const midX = target.left + (target.width - w) / 2
    const candidates = [
      { x: target.right + 12, y: midY },
      { x: target.left - w - 12, y: midY },
      { x: midX, y: target.bottom + 12 },
      { x: midX, y: target.top - h - 12 },
    ].map((point) => clamp(point, limits))
    const controls = Array.from(document.querySelectorAll(
      '.landing a, .landing button, .workspace a, .workspace button, .workspace input, .composer, .inspector-section',
    )).map((element) => scaledRect(element.getBoundingClientRect(),scale)).filter((rect) => rect.width && rect.height)
    const overlap = (point: Point, rect: DOMRect) =>
      Math.max(0, Math.min(point.x + w, rect.right) - Math.max(point.x, rect.left)) *
      Math.max(0, Math.min(point.y + h, rect.bottom) - Math.max(point.y, rect.top))
    return candidates.find((point) => overlap(point,target)===0 && controls.every((rect)=>overlap(point,rect)===0)) ?? dock()
  }, [bounds, dock, node])

  const aim = useCallback((dx: number, speed = 1) => {
    node.current?.style.setProperty('--vyn-direction', String(Math.sign(dx)))
    node.current?.style.setProperty('--vyn-speed', String(speed))
  }, [node])

  const playPath = useCallback((frames: Point[], duration: number, easing: string, done?: () => void) => {
    const end = frames[frames.length - 1]
    if (!node.current || document.hidden || reduced) {
      position(end)
      done?.()
      return
    }
    const animation = node.current.animate(frames.map((point) => ({ transform: transform(point) })),
      { duration, easing, fill: 'both' })
    running.current = animation
    animation.onfinish = () => {
      if (running.current !== animation) return
      position(end)
      animation.cancel()
      running.current = null
      done?.()
    }
  }, [node, position, reduced])

  const move = useCallback((point: Point, done?: () => void) => {
    stop()
    const end = clamp(point, bounds())
    const length = distance(current.current, end)
    if (length < 2) {
      position(end)
      done?.()
      return
    }
    aim(end.x - current.current.x, length / 120)
    playPath(trajectory(current.current, end, bounds()), Math.min(1100, 470 + length * 1.05), 'cubic-bezier(.28,.65,.28,1)', done)
  }, [aim, bounds, playPath, position, stop])

  const toss = useCallback((velocity: Point, done: () => void) => {
    stop()
    aim(velocity.x)
    const path = throwPath(current.current, velocity, bounds(), window.innerWidth < 700)
    playPath(path.frames, path.duration, 'linear', done)
  }, [aim, bounds, playPath, stop])

  useLayoutEffect(() => {
    position(dock())
    return stop
  }, [dock, position, stop])

  return { current, stop, position, dock, beside, move, explore, aim, toss }
}
