import { expect, it } from 'vitest'
import { Mesh, Vector3 } from 'three'
import { createVynModel } from '../src/features/mascot/three/model'
import { applyPose } from '../src/features/mascot/three/poses'
import { mascotBounds } from '../src/features/mascot/geometry'
import { releaseVelocity, throwPath } from '../src/features/mascot/throw'

it('models depth using volumetric meshes and attaches pivots in a hierarchy', () => {
  const rig = createVynModel()
  let volumes = 0
  rig.root.traverse((part) => {
    if (!(part instanceof Mesh)) return
    part.geometry.computeBoundingBox()
    const size = part.geometry.boundingBox?.getSize(new Vector3())
    if (size && size.x > .01 && size.y > .01 && size.z > .01) volumes++
  })
  expect(volumes).toBeGreaterThan(25)
  expect(rig.head.parent).toBe(rig.spine)
  expect(rig.left.elbow.parent).toBe(rig.left.shoulder)
  expect(rig.right.knee.parent).toBe(rig.right.hip)
})

it('animates independent joints, alternating steps, head turns and sleep expressions', () => {
  const rig = createVynModel()
  applyPose(rig, 'walking', 1.2, 1, .1, -.85)
  expect(rig.left.hip.rotation.x * rig.right.hip.rotation.x).toBeLessThan(0)
  expect(rig.left.shoulder.rotation.x * rig.right.shoulder.rotation.x).toBeLessThan(0)
  expect(rig.left.knee.rotation.x).not.toEqual(rig.right.knee.rotation.x)
  expect(rig.facing.rotation.y).toBeLessThan(-.3)
  applyPose(rig, 'look', .32, 2, .12)
  expect(Math.abs(rig.head.rotation.y)).toBeGreaterThan(Math.abs(rig.spine.rotation.y))
  applyPose(rig, 'sleeping', 0, 3, .1, 0, true)
  expect(rig.left.eye.scale.y).toBeLessThan(.1)
  const sleeping = rig.head.rotation.x
  applyPose(rig, 'waking', 0, 4, .1, 0, true)
  expect(rig.head.rotation.x).toBeLessThan(sleeping)
  expect(rig.left.shoulder.rotation.z).toBeLessThan(-.4)
  applyPose(rig, 'guiding', 1, 5, .1, .7, true)
  expect(rig.right.shoulder.rotation.z).toBeGreaterThan(1)
  expect(rig.right.shoulder.rotation.z).toBeGreaterThan(-rig.left.shoulder.rotation.z)
})

it('filters slow releases and bounds a fast toss to one short keyframe sequence', () => {
  const velocity = releaseVelocity([{ x: 90, y: 39, time: 0 }, { x: 184, y: 14, time: 50 }],
    { x: 186, y: 14, time: 55 }, false)
  expect(velocity).not.toBeNull()
  expect(releaseVelocity([{ x: 5, y: 7, time: 0 }, { x: 12, y: 13, time: 80 }],
    { x: 12, y: 13, time: 85 }, false)).toBeNull()
  const bounds = mascotBounds(390, 844, 100, 162)
  const path = throwPath({ x: 245, y: 400 }, velocity!, bounds, true)
  expect(path.duration).toBeLessThan(1000)
  expect(path.frames.every(({ x, y }) => x >= bounds.minX && x <= bounds.maxX && y >= bounds.minY && y <= bounds.maxY)).toBe(true)
})
