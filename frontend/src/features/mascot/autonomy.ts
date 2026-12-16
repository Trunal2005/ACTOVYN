import { clamp, distance, trajectory, type Bounds, type Point } from './geometry'

export type Region = { left: number; top: number; right: number; bottom: number }
export type Trip = 'slide' | 'hover' | 'approach'
export const wakeTime = 930
export const sleepDelay = 38_000

export function explorationDelay(random = Math.random) {
  return 22_000 + Math.floor(random() * 19_000)
}

export function canExplore(conditions: {
  enabled: boolean; reduced: boolean; visible: boolean; open: boolean;
  busy: boolean; permitted: boolean;
}) {
  return conditions.enabled && !conditions.reduced && conditions.visible && !conditions.open
    && !conditions.busy && conditions.permitted
}

export function overlap(point: Point, width: number, height: number, region: Region) {
  return Math.max(0, Math.min(point.x + width, region.right) - Math.max(point.x, region.left)) *
    Math.max(0, Math.min(point.y + height, region.bottom) - Math.max(point.y, region.top))
}

export function chooseDestination(
  home: Point, limits: Bounds, size: { width: number; height: number }, reserved: Region[],
  pattern: Trip, compact: boolean,
) {
  const lift = compact ? 30 : 88
  const shift = compact ? 25 : 112
  const goals = {
    slide: [{ x: home.x - shift, y: home.y }, { x: home.x, y: home.y - lift * .67 }],
    hover: [{ x: home.x - shift * .2, y: home.y - lift }, { x: home.x, y: home.y - lift }],
    approach: [{ x: home.x - shift * .68, y: home.y - lift * .8 }, { x: home.x, y: home.y - lift }],
  }[pattern]
  return goals.map((point) => clamp(point, limits)).find((point) => {
    if (distance(point, home) < 12) return false
    return trajectory(home, point, limits).every((sample) =>
      reserved.every((region) => overlap(sample, size.width, size.height, region) === 0))
  })
}
