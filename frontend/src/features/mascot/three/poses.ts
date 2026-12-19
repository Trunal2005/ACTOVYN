import type { VynRig } from './model'

export const acts = ['sleeping', 'waking', 'idle', 'look', 'walking', 'hover', 'greeting', 'guiding', 'stretch', 'playful', 'dragging', 'tumbling', 'landing', 'thinking', 'working', 'success', 'error'] as const
export type Act = typeof acts[number]
type Limb = { arm: number; elbow: number; armRoll: number; hip: number; knee: number; ankle: number }
const limbs = (): Limb => ({ arm: 0, elbow: -.15, armRoll: .14, hip: 0, knee: .07, ankle: 0 })
const lerp = (a: number, b: number, weight: number) => a + (b - a) * weight

export function applyPose(rig: VynRig, act: Act, elapsed: number, timestamp: number, dt: number, yaw = 0, frozen = false, speed = 1) {
  const time = frozen ? .32 : elapsed
  const world = frozen ? 1 : timestamp
  const left = limbs()
  const right = limbs()
  const blinkPhase = (world + .32 * Math.sin(world * .31)) % 4.7
  const blink = 1 - .93 * Math.max(0, 1 - Math.abs(blinkPhase - .19) / .12)
  let eye = blink
  let eyesX = 0
  let headX = 0
  let headZ = Math.sin(world * .87) * .036
  let headY = Math.sin(world * .62) * .13
  let torsoY = headY * .24
  let torsoZ = Math.sin(world * 1.2) * .025
  let torsoX = Math.sin(world * 2.2) * .025
  let lift = Math.sin(world * 2.2) * .015
  let roll = 0

  switch (act) {
    case 'idle': {
      const breath = Math.sin(world * 1.75)
      const weight = Math.sin(world * .38)
      torsoX = .018 * breath
      torsoZ = .035 * weight
      lift = .011 * breath
      left.knee = .08 + .025 * weight
      right.knee = .08 - .025 * weight
      left.armRoll += .018 * breath
      right.armRoll -= .018 * breath
      eyesX = .012 * Math.sin(world * .62)
      break
    }
    case 'sleeping':
      headX = .31; headZ = -.09; torsoX = .13; eye = .06
      left.elbow = -.12; right.elbow = -.14
      left.knee = .13; right.knee = .13
      break
    case 'waking': {
      const progress = Math.min(1, time / .94)
      const flex = Math.sin(progress * Math.PI)
      headX = .31 * (1 - progress) - flex * .18
      eye = Math.max(.07, progress)
      left.armRoll = right.armRoll = .15 + .78 * flex
      left.arm = right.arm = -.69 * flex
      left.elbow = right.elbow = -.48 * flex
      lift += .13 * flex
      break
    }
    case 'walking': {
      const phase = time * 8.6 * Math.max(.72, Math.min(1.35, speed))
      const step = Math.sin(phase)
      left.hip = .47 * step; right.hip = -.47 * step
      left.knee = .12 + Math.max(0, -step) * .44; right.knee = .12 + Math.max(0, step) * .44
      left.ankle = -.14 * step; right.ankle = .14 * step
      left.arm = -.34 * step; right.arm = .34 * step
      left.elbow = -.18 - Math.max(0, step) * .23; right.elbow = -.18 - Math.max(0, -step) * .23
      torsoY = .12 * step; torsoZ = -.054 * step; torsoX = .07
      lift += Math.abs(Math.cos(phase)) * .062
      headY = -.16 * step
      break
    }
    case 'look':
      headY = Math.sin(time * 3.5) * .42; torsoY = headY * .33; eyesX = headY * .058
      break
    case 'hover':
      left.hip = -.23; right.hip = .12; right.knee = .34; left.knee = .47
      right.armRoll = .36; left.armRoll = .34; lift += .1
      break
    case 'guiding':
      right.armRoll = 1.06; right.arm = -.23; right.elbow = -.24; headY = .26
      eyesX = .018; torsoY = .18
      break
    case 'greeting':
      right.armRoll = 1.65; right.elbow = -.72 + Math.sin(time * 13) * .29
      right.arm = -.28; headZ = -.075
      break
    case 'stretch':
      left.armRoll = right.armRoll = .14 + Math.sin(Math.min(time, 1.3) / 1.3 * Math.PI) * 1.95
      torsoX -= (left.armRoll - .14) * .065; headX = -.14
      break
    case 'playful':
    case 'success': {
      const beat = Math.sin(Math.min(1, time / 1.15) * Math.PI)
      lift += .29 * beat; torsoZ += Math.sin(time * 10) * beat * .15
      left.armRoll += .62 * beat; right.armRoll += .76 * beat
      left.knee = .1 + .34 * beat; right.knee = .1 + .26 * beat
      break
    }
    case 'dragging':
      torsoZ = .16; left.armRoll = .39; right.armRoll = .39
      left.knee = .31; right.knee = .38; headX = -.22
      break
    case 'tumbling':
      roll = Math.sin(Math.min(1, time / .85) * Math.PI) * .94
      left.armRoll = .63; right.armRoll = .65; left.knee = .38; right.knee = .52
      break
    case 'landing': {
      const sink = Math.sin(Math.min(time / .36, 1) * Math.PI)
      lift -= .055 * sink; left.knee += .32 * sink; right.knee += .32 * sink
      torsoX += .13 * sink
      break
    }
    case 'thinking':
      headX = .08; headZ = -.17; right.arm = -.36; right.elbow = -1.13
      break
    case 'working':
      headX = .19; left.arm = -.36 + .035 * Math.sin(time * 3); right.arm = -.38 - .035 * Math.sin(time * 3)
      left.elbow = -.37; right.elbow = -.38
      break
    case 'error':
      headX = .20; headZ = .12; eye = .51; left.armRoll = .08; right.armRoll = .08
      break
  }

  const blend = frozen ? 1 : 1 - Math.exp(-Math.min(dt, .11) * 12)
  rig.facing.rotation.y += Math.atan2(Math.sin(yaw - rig.facing.rotation.y), Math.cos(yaw - rig.facing.rotation.y)) * blend
  rig.facing.rotation.z = lerp(rig.facing.rotation.z, roll, blend)
  rig.pelvis.position.y = lerp(rig.pelvis.position.y, 1.12 + lift, blend)
  rig.spine.rotation.x = lerp(rig.spine.rotation.x, torsoX, blend)
  rig.spine.rotation.y = lerp(rig.spine.rotation.y, torsoY, blend)
  rig.spine.rotation.z = lerp(rig.spine.rotation.z, torsoZ, blend)
  rig.head.rotation.x = lerp(rig.head.rotation.x, headX, blend)
  rig.head.rotation.y = lerp(rig.head.rotation.y, headY, blend)
  rig.head.rotation.z = lerp(rig.head.rotation.z, headZ, blend)

  for (const [side, pose, direction] of [[rig.left, left, -1], [rig.right, right, 1]] as const) {
    side.shoulder.rotation.x = lerp(side.shoulder.rotation.x, pose.arm, blend)
    side.shoulder.rotation.z = lerp(side.shoulder.rotation.z, direction * pose.armRoll, blend)
    side.elbow.rotation.x = lerp(side.elbow.rotation.x, pose.elbow, blend)
    side.wrist.rotation.z = lerp(side.wrist.rotation.z, act === 'guiding' && direction === 1 ? .29 : 0, blend)
    side.hip.rotation.x = lerp(side.hip.rotation.x, pose.hip, blend)
    side.knee.rotation.x = lerp(side.knee.rotation.x, pose.knee, blend)
    side.foot.rotation.x = lerp(side.foot.rotation.x, pose.ankle, blend)
    side.eye.scale.y = lerp(side.eye.scale.y, eye, blend)
    side.eye.position.x = lerp(side.eye.position.x, direction * .205 + eyesX, blend)
  }
}
