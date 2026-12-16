import {
  CircleGeometry, CylinderGeometry, DirectionalLight, Group, HemisphereLight, Mesh, MeshBasicMaterial,
  MeshStandardMaterial, PlaneGeometry, RingGeometry, Scene, TorusGeometry, type Material,
} from 'three'
import { createVynModel } from './model'

export const demos = ['Meetings', 'Documents', 'Code', 'Workflows'] as const
export type Demo = typeof demos[number]

export function buildScene(hero: boolean) {
  const scene = new Scene()
  const rig = createVynModel()
  rig.root.position.y = hero ? -.103 : -.053
  scene.add(rig.root, new HemisphereLight(0xddebff, 0x394959, 2.25))
  const key = new DirectionalLight(0xf0f6ff, 3.35)
  key.position.set(-2.8, 5.6, 4.4)
  const rim = new DirectionalLight(0x48befd, 3.2)
  rim.position.set(1.5, 3, -3)
  scene.add(key, rim)

  const contact = new Group()
  contact.position.y = hero ? -.053 : -.019
  contact.rotation.x = -Math.PI / 2
  scene.add(contact)
  for (const [radius, opacity] of [[.59,.09],[.44,.12],[.33,.16]]) {
    const shadow = new Mesh(new CircleGeometry(radius, 28), new MeshBasicMaterial({ color: 0x001421, transparent: true, opacity, depthWrite: false }))
    shadow.position.z = -radius * .01
    contact.add(shadow)
  }

  const indicators: { card: Group; material: MeshBasicMaterial; base: number }[] = []
  if (hero) {
    const platform = new Mesh(new CylinderGeometry(.98, 1.09, .10, 56), new MeshStandardMaterial({ color: 0x122733, roughness: .47, metalness: .5 }))
    platform.position.y = -.11
    scene.add(platform)
    const cyan = new MeshBasicMaterial({ color: 0x7deaff, transparent: true, opacity: .52 })
    const ring = new Mesh(new TorusGeometry(1.026, .01, 5, 64), cyan)
    ring.rotation.x = -Math.PI / 2
    ring.position.y = -.057
    scene.add(ring)
    const guide = new Mesh(new RingGeometry(1.30, 1.315, 64), new MeshBasicMaterial({ color: 0x79b6d3, transparent: true, opacity: .2 }))
    guide.rotation.x = -Math.PI / 2
    guide.position.y = -.08
    scene.add(guide)

    const panel = new PlaneGeometry(.69, .46)
    const stripe = new PlaneGeometry(1, 1)
    const background = new MeshBasicMaterial({ color: 0x102435, transparent: true, opacity: .96 })
    const quiet = new MeshBasicMaterial({ color: 0x507892, transparent: true, opacity: .58 })
    for (let index = 0; index < demos.length; index++) {
      const sign = index % 2 ? 1 : -1
      const top = index < 2
      const base = top ? 2.55 : 1.28
      const card = new Group()
      card.position.set(sign * (top ? 1.34 : 1.5), base, top ? -.36 : .19)
      card.rotation.y = -sign * .22
      const border = new MeshBasicMaterial({ color: 0x78e7ff, transparent: true, opacity: .27 })
      card.add(new Mesh(panel, border))
      const surface = new Mesh(panel, background)
      surface.scale.set(.959, .935, 1)
      surface.position.z = .015
      card.add(surface)
      function mark(x: number, y: number, width: number, height: number, rotate = 0) {
        const graphic = new Mesh(stripe, border)
        graphic.scale.set(width, height, 1)
        graphic.position.set(x, y, .027)
        graphic.rotation.z = rotate
        card.add(graphic)
      }
      if (index === 0) {
        for (const [i, height] of [.09, .19, .14, .075].entries()) mark(-.245 + i * .038, 0, .016, height)
      } else if (index === 1) {
        mark(-.178, 0, .115, .179); mark(-.223, .035, .012, .135)
      } else if (index === 2) {
        mark(-.195,.035,.072,.015,.68); mark(-.195,-.015,.072,.015,-.68)
        mark(-.112,0,.12,.014,1.05)
      } else {
        mark(-.217, .052, .042, .042); mark(-.128, -.065, .040, .040); mark(-.173, -.006, .125, .012, -.91)
      }
      for (let line = 0; line < 3; line++) {
        const bar = new Mesh(stripe, line === 0 ? border : quiet)
        const sizes = index === 0 ? [.13,.22,.17] : index === 1 ? [.16,.26,.21] : index === 2 ? [.11,.25,.16] : [.14,.21,.25]
        bar.scale.set(sizes[line], .018, 1)
        bar.position.set(.012 + sizes[line] / 2, .10 - .083 * line, .025)
        card.add(bar)
      }
      scene.add(card)
      indicators.push({ card, material: border, base })
    }
  }

  return { scene, rig, contact, indicators }
}

export function disposeScene(scene: Scene) {
  const geometries = new Set<Mesh['geometry']>()
  const materials = new Set<Material>()
  scene.traverse((object) => {
    if (!(object instanceof Mesh)) return
    geometries.add(object.geometry)
    const assigned = Array.isArray(object.material) ? object.material : [object.material]
    for (const material of assigned) materials.add(material)
  })
  geometries.forEach((geometry) => geometry.dispose())
  materials.forEach((material) => material.dispose())
}
