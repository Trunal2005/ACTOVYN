import { clamp, type Bounds, type Point } from './geometry'

export type Sample = Point & { time: number }

export function releaseVelocity(samples: Sample[], release: Sample, compact: boolean): Point | null {
  const recent = samples.filter((point) => release.time - point.time <= 105)
  const first = recent[0]
  const last = recent.at(-1)
  if (!first || !last || release.time - last.time > 48 || last.time - first.time < 18) return null
  const duration = (last.time - first.time) / 1000
  const x = (last.x - first.x) / duration
  const y = (last.y - first.y) / duration
  const speed = Math.hypot(x, y)
  if (speed < (compact ? 850 : 690)) return null
  const scale = Math.min(1, (compact ? 570 : 1110) / speed)
  return { x: x * scale, y: y * scale }
}

export function throwPath(start: Point, velocity: Point, bounds: Bounds, compact: boolean) {
  const frames = [clamp(start, bounds)]
  const step = 1 / 60
  const count = compact ? 34 : 53
  let point = frames[0]
  let x = velocity.x
  let y = Math.min(velocity.y * .44 - (compact ? 106 : 210), 180)
  let bounces = 0
  for (let index = 0; index < count; index++) {
    y += (compact ? 1040 : 1230) * step
    const next = { x: point.x + x * step, y: point.y + y * step }
    const clamped = clamp(next, bounds)
    if (next.x !== clamped.x) x = bounces++ < 2 ? x * -.38 : 0
    if (next.y !== clamped.y) y = bounces++ < 2 ? y * -.31 : 0
    x *= clamped.y >= bounds.maxY - 2 ? .80 : .96
    if (Math.abs(y) < 35 && clamped.y >= bounds.maxY - 2) y = 0
    point = clamped
    frames.push(point)
  }
  return { frames, duration: count * step * 1000 }
}
