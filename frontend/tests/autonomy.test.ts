import { expect, it } from 'vitest'
import { canExplore, chooseDestination, explorationDelay, overlap } from '../src/features/mascot/autonomy'
import { mascotBounds, trajectory } from '../src/features/mascot/geometry'
import { mascotReducer } from '../src/features/mascot/machine'

it('uses bounded delay and yields to hidden tabs, guidance, preferences and other work', () => {
  expect(explorationDelay(() => 0)).toBe(22_000)
  expect(explorationDelay(() => .99999)).toBeLessThan(41_000)
  const ready = { enabled: true, reduced: false, visible: true, open: false, busy: false, permitted: true }
  expect(canExplore(ready)).toBe(true)
  for (const key of Object.keys(ready) as (keyof typeof ready)[]) {
    expect(canExplore({ ...ready, [key]: !ready[key] })).toBe(false)
  }
})

it('finds an entire safe curve or skips when there is no eligible path', () => {
  const size = { width: 88, height: 154 }
  const bounds = mascotBounds(1440, 900, size.width, size.height)
  const start = { x: bounds.maxX - 16, y: bounds.maxY - 16 }
  const blocks = [{ left: 1000, top: 400, right: 1315, bottom: 900 }]
  const end = chooseDestination(start, bounds, size, blocks, 'slide', false)!
  expect(end).toBeDefined()
  expect(end).not.toEqual(start)
  expect(trajectory(start, end, bounds).every((point) => overlap(point, size.width, size.height, blocks[0]) === 0)).toBe(true)
  expect(chooseDestination(start, bounds, size, [{ left: 0, top: 0, right: 1440, bottom: 900 }], 'hover', false)).toBeUndefined()
})

it('ignores stale exploration completion after a guide or drag interrupts', () => {
  expect(mascotReducer('waking', 'explore')).toBe('exploring')
  expect(mascotReducer('exploring', 'observe')).toBe('observing')
  expect(mascotReducer('dragging', 'explore')).toBe('dragging')
  expect(mascotReducer('guiding', 'observe')).toBe('guiding')
  expect(mascotReducer('returning', 'settle')).toBe('settling')
})
