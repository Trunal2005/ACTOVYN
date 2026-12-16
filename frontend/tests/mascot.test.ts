import { describe, expect, it } from 'vitest'
import { findGuide } from '../src/features/mascot/guides'
import { clamp, isDrag, mascotBounds, trajectory } from '../src/features/mascot/geometry'
import { mascotReducer } from '../src/features/mascot/machine'

describe('VYN', () => {
  it('wakes, greets, and sleeps again from idle', () => {
    expect(mascotReducer('sleeping', 'wake')).toBe('waking')
    expect(mascotReducer('waking', 'greet')).toBe('greeting')
    expect(mascotReducer('idle', 'sleep')).toBe('sleeping')
    expect(mascotReducer('guiding', 'sleep')).toBe('guiding')
  })

  it('locks the hidden state until explicitly enabled', () => {
    expect(mascotReducer('guiding', 'disable')).toBe('hidden')
    expect(mascotReducer('hidden', 'wake')).toBe('hidden')
    expect(mascotReducer('hidden', 'enable')).toBe('sleeping')
  })

  it('resolves guide targets and labels planned modules', () => {
    expect(findGuide('settings')?.route).toBe('/workspace/settings')
    expect(findGuide('meeting-flow')?.availability).toBe('available')
    expect(findGuide('screen-coach')?.availability).toBe('planned')
    expect(findGuide('unrecognized')).toBeUndefined()
  })

  it('clamps trajectory endpoints and intermediate points to the viewport', () => {
    const bounds = mascotBounds(390, 844, 55, 93)
    const start = { x: bounds.maxX, y: bounds.maxY }
    const end = { x: 200, y: 5 }
    const path = trajectory(start, end, bounds)
    expect(path[0]).toEqual(start)
    expect(path.at(-1)).toEqual(clamp(end, bounds))
    path.forEach((point) => expect(point).toEqual(clamp(point, bounds)))
  })

  it('allows click jitter without beginning a drag', () => {
    const start = { x: 30, y: 45 }
    expect(isDrag(start, { x: 33, y: 47 })).toBe(false)
    expect(isDrag(start, { x: 42, y: 53 })).toBe(true)
  })
})
