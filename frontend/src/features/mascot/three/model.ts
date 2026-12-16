import {
  BufferGeometry, CapsuleGeometry, CatmullRomCurve3, DoubleSide, ExtrudeGeometry, Float32BufferAttribute,
  Group, Mesh, MeshStandardMaterial, Shape, SphereGeometry, TubeGeometry, Vector3, type Material,
} from 'three'

export type Side = { shoulder: Group; elbow: Group; wrist: Group; hip: Group; knee: Group; foot: Group; eye: Group }
export type VynRig = { root: Group; facing: Group; pelvis: Group; spine: Group; head: Group; left: Side; right: Side }

const sides = 36

function hoodPoint(angle: number, ring: number) {
  const when = Math.sin(ring * Math.PI / 2)
  const volume = Math.max(.015, Math.cos(ring * Math.PI / 2) * (1 + .19 * Math.sin(ring * Math.PI * 1.8)))
  const crown = Math.max(0, Math.sin(angle))
  return new Vector3(
    Math.cos(angle) * .69 * volume,
    (.55 * Math.sin(angle) + .19 * crown ** 8) * volume + .12 * when,
    .34 - when * .96 - .085 * crown * volume,
  )
}

function hoodShell() {
  const positions: number[] = []
  const index: number[] = []
  const rings = 12
  for (let row = 0; row <= rings; row++) {
    for (let col = 0; col < sides; col++) {
      const point = hoodPoint(col / sides * Math.PI * 2, row / rings)
      positions.push(...point.toArray())
      if (row === rings) continue
      const a = row * sides + col
      const b = row * sides + (col + 1) % sides
      index.push(a, a + sides, b, b, a + sides, b + sides)
    }
  }
  const mesh = new BufferGeometry()
  mesh.setAttribute('position', new Float32BufferAttribute(positions, 3))
  mesh.setIndex(index)
  mesh.computeVertexNormals()
  return mesh
}

function contour(points: Vector3[], radius: number, closed = false) {
  return new TubeGeometry(new CatmullRomCurve3(points, closed), points.length * 2, radius, 5, closed)
}

function roundedPanel(points: readonly number[][], depth: number, bevel: number) {
  const shape = new Shape()
  points.forEach(([x, y], i) => { if (i === 0) shape.moveTo(x, y); else shape.lineTo(x, y) })
  shape.closePath()
  return new ExtrudeGeometry(shape, { depth, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2, steps: 1, curveSegments: 8 })
}

function visorGeometry() {
  const shape = new Shape()
  shape.moveTo(-.48, .21)
  shape.bezierCurveTo(-.42, .36, .42, .36, .48, .21)
  shape.bezierCurveTo(.55, -.07, .39, -.32, .16, -.35)
  shape.quadraticCurveTo(0, -.38, -.16, -.35)
  shape.bezierCurveTo(-.39, -.32, -.55, -.07, -.48, .21)
  return new ExtrudeGeometry(shape, { depth: .09, bevelSize: .04, bevelThickness: .036, bevelSegments: 3, curveSegments: 10 })
}

export function createVynModel(): VynRig {
  const matte = new MeshStandardMaterial({ color: 0x253142, roughness: .83, metalness: .13, side: DoubleSide })
  const armor = new MeshStandardMaterial({ color: 0x38465a, roughness: .44, metalness: .39 })
  const edge = new MeshStandardMaterial({ color: 0x67758b, roughness: .36, metalness: .45 })
  const rubber = new MeshStandardMaterial({ color: 0x101825, roughness: .79 })
  const visor = new MeshStandardMaterial({ color: 0x04090f, roughness: .19, metalness: .23 })
  const light = new MeshStandardMaterial({ color: 0x72dbff, emissive: 0x24a3e5, emissiveIntensity: 1.25, roughness: .32 })
  const eyeMaterial = new MeshStandardMaterial({ color: 0xc3f6ff, emissive: 0x47ccff, emissiveIntensity: 2 })
  const sphere = new SphereGeometry(1, 16, 12)
  const capsule = new CapsuleGeometry(1, 1, 4, 9)

  function pivot(parent: Group, name: string, x = 0, y = 0, z = 0) {
    const group = new Group()
    group.name = name
    group.position.set(x, y, z)
    parent.add(group)
    return group
  }

  function form(parent: Group, geometry: BufferGeometry, material: Material, x: number, y: number, z: number,
    scale: [number, number, number] = [1, 1, 1]) {
    const mesh = new Mesh(geometry, material)
    mesh.position.set(x, y, z)
    mesh.scale.set(...scale)
    parent.add(mesh)
    return mesh
  }

  const root = new Group()
  root.name = 'VynRoot'
  const facing = pivot(root, 'CharacterOrientation')
  const pelvis = pivot(facing, 'Pelvis', 0, 1.12)
  const spine = pivot(pelvis, 'Spine', 0, .19)
  const head = pivot(spine, 'HoodAndHead', 0, 1.08, .005)

  form(head, hoodShell(), matte, 0, 0, 0)
  const rim = Array.from({ length: sides }, (_, i) => hoodPoint(i / sides * Math.PI * 2, 0))
  form(head, contour(rim, .036, true), rubber, 0, 0, .005)
  form(head, contour(rim.map((p) => new Vector3(p.x * .976, p.y * .962, p.z + .028)), .013, true), light, 0, 0, 0)
  form(head, contour(Array.from({ length: 13 }, (_, i) => hoodPoint(Math.PI / 2, .09 + i * .062)), .013), armor, 0, .016, -.006)
  form(head, sphere, armor, 0, -.014, .068, [.599, .473, .305])
  form(head, visorGeometry(), visor, 0, .002, .344)
  form(head, contour([new Vector3(-.36,.23,.459),new Vector3(-.24,.277,.467),new Vector3(-.08,.296,.471),new Vector3(.06,.297,.471)], .01), edge, 0, 0, 0)

  const cloakGeometry = roundedPanel([[-.37,.61],[.37,.61],[.51,.14],[.59,-.49],[.32,-.37],[.21,-.57],[-.22,-.54],[-.55,-.42],[-.47,.08]], .025, .04)
  const cloak = form(spine, cloakGeometry, matte, 0, -.02, -.27)
  cloak.rotation.x = .24
  form(spine, contour([new Vector3(-.34,.44,-.31),new Vector3(-.43,.01,-.34),new Vector3(-.52,-.33,-.425)], .015), light, 0, 0, 0)
  form(spine, contour([new Vector3(.34,.44,-.31),new Vector3(.43,.01,-.34),new Vector3(.54,-.39,-.425)], .015), light, 0, 0, 0)

  form(pelvis, sphere, rubber, 0, -.02, 0, [.32,.20,.218])
  form(pelvis, roundedPanel([[-.30,.16],[.30,.16],[.21,-.20],[0,-.25],[-.21,-.20]], .095, .044), armor, 0, .026, .12)
  form(spine, sphere, rubber, 0, .29, -.006, [.35,.46,.254])
  const plate = roundedPanel([[-.42,.34],[0,.45],[.42,.34],[.43,.12],[.25,-.25],[0,-.34],[-.25,-.25],[-.43,.12]], .155, .065)
  form(spine, plate, armor, 0, .38, .07, [1,1,1])
  form(spine, sphere, rubber, 0, .76, 0, [.33,.135,.37])
  form(spine, contour([new Vector3(-.37,.70,.17),new Vector3(-.14,.57,.316),new Vector3(0,.55,.343),new Vector3(.17,.58,.315),new Vector3(.37,.70,.17)], .020), light, 0, 0, 0)
  const emblem = roundedPanel([[0,.118],[.038,.039],[.111,0],[.039,-.039],[0,-.115],[-.041,-.039],[-.107,0],[-.039,.04]], .016, .007)
  form(spine, emblem, light, 0, .34, .306)
  form(spine, roundedPanel([[-.15,.23],[.15,.23],[.14,-.20],[-.14,-.20]], .08, .05), armor, 0, .25, -.31)
    .rotation.y = Math.PI

  function limb(sign: number, name: string): Side {
    const shoulder = pivot(spine, name + 'Shoulder', .445 * sign, .59, .005)
    form(shoulder, sphere, rubber, 0, 0, 0, [.155,.156,.164])
    form(shoulder, sphere, armor, .065 * sign, -.035, .025, [.20,.13,.207]).rotation.z = -.40 * sign
    form(shoulder, capsule, armor, .018 * sign, -.21, -.004, [.105,.126,.116])
    const elbow = pivot(shoulder, name + 'Elbow', .016 * sign, -.332, 0)
    form(elbow, sphere, rubber, 0, 0, 0, [.112,.115,.112])
    form(elbow, capsule, armor, 0, -.146, .026, [.109,.128,.13])
    form(elbow, contour([new Vector3(.039 * sign,-.059,.145),new Vector3(.063 * sign,-.126,.153),new Vector3(.043 * sign,-.226,.129)], .012), light, 0, 0, 0)
    const wrist = pivot(elbow, name + 'Hand', 0, -.31, .023)
    form(wrist, sphere, armor, 0, -.034, .015, [.106,.116,.077])
    form(wrist, sphere, rubber, -.074 * sign, -.020, .064, [.045,.067,.046])
    const hip = pivot(pelvis, name + 'Hip', .213 * sign, -.09, -.005)
    form(hip, capsule, armor, 0, -.173, .005, [.144,.159,.143])
    const knee = pivot(hip, name + 'Knee', 0, -.413, 0)
    form(knee, sphere, rubber, 0, 0, .008, [.123,.11,.123])
    form(knee, capsule, armor, 0, -.155, -.004, [.139,.137,.133])
    form(knee, roundedPanel([[-.101,.035],[0,.1],[.098,.032],[.070,-.103],[-.071,-.103]], .019, .013), edge, 0, 0, .126)
    form(knee, contour([new Vector3(.077*sign,-.114,.115),new Vector3(.087*sign,-.208,.119),new Vector3(.067*sign,-.294,.103)], .011), light, 0, 0, 0)
    const foot = pivot(knee, name + 'Foot', 0, -.419, .022)
    form(foot, sphere, rubber, 0, -.076, .086, [.151,.074,.259])
    form(foot, sphere, armor, 0, -.034, .075, [.141,.110,.232])
    form(foot, contour([new Vector3(-.105,-.044,.235),new Vector3(0,-.04,.277),new Vector3(.105,-.044,.235)], .012), light, 0, 0, 0)

    const eye = pivot(head, name + 'Eye', sign * .205, .01, .488)
    const lens = new Shape()
    lens.moveTo(-.135 * sign, .092)
    lens.quadraticCurveTo(.009 * sign, .125, .134 * sign, .068)
    lens.bezierCurveTo(.133 * sign, -.111, -.082 * sign, -.126, -.135 * sign, .012)
    lens.closePath()
    form(eye, new ExtrudeGeometry(lens, { depth: .015, bevelEnabled: false, curveSegments: 10 }), eyeMaterial, 0, 0, 0)
    return { shoulder, elbow, wrist, hip, knee, foot, eye }
  }

  return { root, facing, pelvis, spine, head, left: limb(-1, 'Left'), right: limb(1, 'Right') }
}
