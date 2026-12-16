export type Point = { x: number; y: number }
export type Bounds = { minX: number; minY: number; maxX: number; maxY: number }

export function mascotBounds(width: number, height: number, mascotWidth: number, mascotHeight: number, margin = 12): Bounds {
  return { minX: margin, minY: margin, maxX: Math.max(margin, width - mascotWidth - margin), maxY: Math.max(margin, height - mascotHeight - margin) }
}

export function clamp(point: Point, bounds: Bounds): Point {
  return {
    x: Math.min(bounds.maxX, Math.max(bounds.minX, point.x)),
    y: Math.min(bounds.maxY, Math.max(bounds.minY, point.y)),
  }
}

export function distance(first: Point, second: Point) {
  return Math.hypot(first.x - second.x, first.y - second.y)
}

export function isDrag(first: Point, second: Point) {
  return distance(first, second) >= 7
}

export function trajectory(start: Point, end: Point, bounds: Bounds) {
  const lift = Math.min(100, distance(start, end) * .24)
  const first = clamp({ x: start.x + (end.x - start.x) / 3, y: start.y - lift }, bounds)
  const second = clamp({ x: end.x - (end.x - start.x) / 3, y: end.y - lift }, bounds)
  return Array.from({ length: 21 }, (_, index) => {
    const t = index / 20
    const u = 1 - t
    const axis = (key: keyof Point) => u ** 3 * start[key] + 3 * u ** 2 * t * first[key] + 3 * u * t ** 2 * second[key] + t ** 3 * end[key]
    return clamp({ x: axis('x'), y: axis('y') }, bounds)
  })
}
