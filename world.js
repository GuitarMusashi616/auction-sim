import { goods } from './crafts.js'
import { unpack } from './geometry.js'
// One WebGL context for the whole campaign. Imported meshes are immutable and shared.
import * as T from './assets/engine.js'
const canvas = document.querySelector('#viewport')
const stage = new T.Scene(),
  camera = new T.PerspectiveCamera(36, 1, 0.25, 55)
const library = {},
  materials = new Map(),
  updates = [],
  targets = [],
  labels = []
const clamp = T.MathUtils.clamp
const pointer = new T.Vector2(),
  pick = new T.Raycaster()
let renderer,
  current,
  signature,
  ready = false,
  yaw = 0,
  pitch = 0,
  zoom = 1,
  drag,
  hover,
  focus,
  turnTime = 0,
  lastTurn
const status = document.querySelector('#loading')
const merchant = {
  auction: [
    ['gob', 'coat', 'a32625', 'Gavel'],
    ['vex', 'robe', '156058', ''],
  ],
  trainers: [
    ['cook', 'apron', 'e7d7bd', 'Spoon'],
    ['smith', 'apron', '4b576c', 'Hammer'],
    ['tinker', 'coat', '80622c', 'Spanner'],
  ],
  masters: [
    ['elf', 'robe', '873155', ''],
    ['sage', 'apron', '477457', ''],
    ['troll', 'robe', '624292', 'Staff'],
  ],
  market: [
    ['elf', 'robe', '3c763e', ''],
    ['troll', 'plate', '793330', 'Sword'],
  ],
}
const monsters = [
  ['fiend', 'coat', '802514', 'Dagger'],
  ['Wolf'],
  ['troll', 'plate', '383044', 'Sword'],
  ['fiend', 'robe', 'c34a10', 'Staff'],
  ['Spider'],
  ['fiend', 'plate', 'a32313', 'Sword'],
]
const anchors = ['Kettle', 'Anvil', 'Gears', 'Loom', 'Retort', 'Altar']
function put(parent, obj, x = 0, y = 0, z = 0, size = 1) {
  obj.position.set(x, y, z)
  obj.scale.setScalar(size)
  parent.add(obj)
  return obj
}
function group(x, y, z, scale = 1, root = stage) {
  return put(root, new T.Group(), x, y, z, scale)
}
function once(key, create) {
  if (!materials.has(key)) materials.set(key, create())
  return materials.get(key)
}
// Coarse and fine grain are sampled in object space so they follow animated parts.
function grain() {
  const c = document.createElement('canvas')
  c.width = c.height = 256
  const ctx = c.getContext('2d'),
    im = ctx.createImageData(256, 256)
  for (let i = 0; i < im.data.length; i += 4) {
    const n = Math.random() * 255
    im.data.set([n, n, n, 255], i)
  }
  ctx.putImageData(im, 0, 0)
  const map = new T.CanvasTexture(c)
  map.wrapS = map.wrapT = T.RepeatWrapping
  return map
}
const noise = grain()
function surface(dye, wood) {
  return once(dye + wood, () => {
    const mat = new T.MeshStandardMaterial({
      vertexColors: true,
      side: T.DoubleSide,
      roughness: wood ? 0.84 : 0.63,
    })
    const plain = dye === '947654'
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.grain = { value: noise }
      shader.uniforms.tint = { value: new T.Color('#' + (dye || 'ffffff')) }
      shader.vertexShader =
        'varying vec3 localPoint;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\nlocalPoint=position;',
        )
      shader.fragmentShader =
        'varying vec3 localPoint;uniform sampler2D grain;uniform vec3 tint;\n' +
        shader.fragmentShader.replace(
          '#include <color_fragment>',
          `#include <color_fragment>
 vec3 c=diffuseColor.rgb;
 ${dye ? 'if(c.b>c.r*3.3 && c.b>c.g*2.5) c=tint*c.b*2.0;' : ''}
 ${plain ? 'if(c.r>.23 || c.g>c.r*1.2)c=vec3(.22,.14,.081);' : ''}
 vec2 st=vec2(localPoint.x+.53*localPoint.z,localPoint.y+.78*localPoint.z);
 float grit=texture2D(grain,st*1.48).r-.5;
 float broad=texture2D(grain,st*.046).r-.5;
 float vein=texture2D(grain,st*.122).r-.5;
 float fiber=texture2D(grain,st*vec2(.029,.88)+broad*.009+vein*.0025).r-.5;
 float ring=sin(60.*st.y+6.*broad+1.4*vein);
 bool timber=c.r>c.b*1.82;
 if(${wood ? 'true' : 'false'}){
    c*=timber?vec3(.82,.84,.86)*(1.+ring*.092+fiber*.28+vein*.16):vec3(.74,.75,.8)*(1.+vein*.32);
 }
 if(c.r>c.g*1.75 && c.g>c.b*3.3)c*=vec3(.96,.96,1.);

 diffuseColor.rgb=c*(1.+grit*.26+broad*.26+fiber*${wood ? '0.24' : '0.13'});
 `,
        )
    }
    mat.customProgramCacheKey = () => String(wood) + Boolean(dye) + plain
    return mat
  })
}
function mesh(name, x = 0, y = 0, z = 0, size = 1, root = stage, dye = '') {
  const g = library[name]
  if (!g) throw Error('Missing model ' + name)
  const wood = [
    'GreatHall',
    'Library',
    'Cask',
    'Table',
    'Counter',
    'Standard',
    'Gate',
  ].includes(name)
  const mat =
    name === 'Glass'
      ? once(
          'glass',
          () =>
            new T.MeshBasicMaterial({ color: 0x6694bb, side: T.DoubleSide }),
        )
      : surface(dye, wood)
  const obj = put(root, new T.Mesh(g, mat), x, y, z, size)
  obj.name = name
  obj.receiveShadow = true
  obj.castShadow = !['GreatHall', 'Glass', 'Gate'].includes(name)
  return obj
}
function radial() {
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const ctx = c.getContext('2d'),
    grad = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  for (const [t, a] of [
    [0, 1],
    [0.13, 0.74],
    [0.37, 0.26],
    [0.68, 0.07],
    [1, 0],
  ])
    grad.addColorStop(t, 'rgba(255,255,255,' + a + ')')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 128, 128)
  return new T.CanvasTexture(c)
}
const halo = radial(),
  disk = new T.PlaneGeometry(1, 1)
function glow(root, x, y, z, w, h, color, opacity = 0.68) {
  const m = once(
    'halo' + color + ':' + opacity,
    () =>
      new T.SpriteMaterial({
        map: halo,
        color,
        transparent: true,
        opacity,
        depthWrite: false,
        blending: T.AdditiveBlending,
      }),
  )
  const s = put(root, new T.Sprite(m), x, y, z)
  s.scale.set(w, h, 1)
  return s
}
function shadow(root, x, y, z, w, h) {
  const m = once(
    'shade',
    () =>
      new T.MeshBasicMaterial({
        map: halo,
        color: 0x120909,
        transparent: true,
        opacity: 0.87,
        depthWrite: false,
      }),
  )
  const s = put(root, new T.Mesh(disk, m), x, y, z)
  s.rotation.x = -Math.PI / 2
  s.scale.set(w, h, 1)
}
function fire(root, x, y, z, size) {
  const base = group(x, y, z, size, root)
  const material = once(
    'flame',
    () =>
      new T.ShaderMaterial({
        uniforms: { clock: { value: 0 } },
        transparent: true,
        side: T.DoubleSide,
        depthWrite: false,
        vertexShader: `varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
        fragmentShader: `varying vec2 st;uniform float clock;
 void main(){
 float y=st.y;
 float x=st.x-.5+.09*sin(y*6.-clock*4.)*y+.042*sin(clock*8.+y*13.);
 float v=length(vec2(x*mix(1.86,5.,y),y-.32));
 float f=1.-smoothstep(.25,.62,v);
 vec3 c=mix(vec3(1.,.19,.01),vec3(1.,.89,.42),f*f);
 gl_FragColor=vec4(c,f);
 }`,
      }),
  )
  const flame = put(base, new T.Mesh(disk, material))
  glow(base, 0, 0, 0.017, 0.45, 0.65, 0xff8724, 0.38)
  updates.push((t) => {
    const f = Math.sin(t * 8 + x * 47) + Math.sin(t * 13 + z * 39)
    material.uniforms.clock.value = t
    flame.scale.set(0.123, 0.192 + f * 0.026, 1)
    flame.rotation.z = 0.11 * f
  })
}
function light(x, y, z, c, intensity, range, flame = false) {
  const o = put(stage, new T.PointLight(c, intensity, range, 1.65), x, y, z)
  if (flame)
    updates.push(
      (t) =>
        (o.intensity =
          intensity *
          (1 + 0.06 * Math.sin(t * 7 + x) + 0.03 * Math.sin(t * 12))),
    )
}
function candles(x, y, z, size = 1) {
  const g = group(x, y, z, size)
  mesh('Candles', 0, 0, 0, 1, g)
  shadow(g, 0, 0.006, 0, 0.85, 0.55)
  for (let i = 0; i < 3; i++) fire(g, (i - 1) * 0.164, 0.373 + 0.062 * i, 0, 1)
  if (z > 0)
    light(x, y + 0.53 * size, z + 0.05, 0xff922d, 1.25 * size, 2.4, true)
}
function fireplace(x, z) {
  mesh('Hearth', x, 0, z)
  for (let i = 0; i < 10; i++)
    fire(
      stage,
      x + 0.115 * i - 0.52,
      0.42 + Math.sin(i * 4) * 0.08,
      z + 0.31,
      3.9 + (i % 4),
    )
  glow(stage, x, 0.52, z + 0.32, 2.35, 2.2, 0xff6420, 0.49)
  light(x, 0.73, z + 0.54, 0xff6617, 6, 4.6, true)
  candles(x - 0.91, 2.436, z + 0.2, 0.83)
}
// Shared low-poly scenery and equipment parts.
function part(root, shape, color, x, y, z, w, h, d) {
  const geo = once(shape, () =>
    ({
      box: () => new T.BoxGeometry(),
      rock: () => new T.IcosahedronGeometry(1, 0),
      cone: () => new T.CylinderGeometry(0, 1, 1, 9),
      tube: () => new T.CylinderGeometry(1, 1, 1, 12),
      arc: () => new T.TorusGeometry(1, 0.048, 5, 32, 2.5),
    })[shape](),
  )
  const mat = once(
    'paint' + color,
    () =>
      new T.MeshStandardMaterial({ color, flatShading: true, roughness: 0.76 }),
  )
  const o = put(root, new T.Mesh(geo, mat), x, y, z)
  o.scale.set(w, h, d)
  o.castShadow = o.receiveShadow = true
  return o
}
const brass = 0xc88a3d,
  stone = 0x9c99a3,
  oak = 0x65301d
function archway(x, y, z, r, color, width) {
  for (let i = 0; i < 21; i++) {
    const a = (Math.PI * (i + 0.5)) / 21
    part(
      stage,
      'box',
      i === 10 ? brass : color,
      x + r * Math.cos(a),
      y + r * Math.sin(a),
      z,
      width,
      r * 0.148,
      i === 10 ? 0.35 : 0.3,
    ).rotation.z = a
  }
}
// The same elliptical profile defines the ceiling and the ribs on each pair
// of capitals. Each section spans the chord between consecutive points. The
// lengths differ so that no two overlapping blocks end on the same plane.
function vaultedRoof() {
  const spring = 3.12,
    span = 3.75,
    rise = 2.32
  const sections = 18
  const point = (i) => [
    span * Math.cos((Math.PI * i) / sections),
    spring + rise * Math.sin((Math.PI * i) / sections),
  ]
  for (let i = 0; i < sections; i++) {
    const [x, y] = point(i),
      [u, v] = point(i + 1)
    const angle = Math.atan2(v - y, u - x)
    const width = Math.hypot(u - x, v - y)
    const course = (color, z, h, d, offset) => {
      const block = part(
        stage,
        'box',
        color,
        (x + u) / 2,
        (y + v) / 2,
        z,
        width + 0.028,
        h,
        d,
      )
      block.rotation.z = angle
      block.translateY(offset)
    }
    if (i % 2) course(0x535571, -1.48, 0.18, 8.29, -0.11)
    else course(0x5c5d79, -1.48, 0.18, 8.33, -0.11)
    for (const z of [-4.1, -1.6, 1.1]) {
      course(stone, z, 0.22, 0.31, 0.085)
      course(brass, z, 0.042, 0.095, 0.21)
    }
  }
  for (const k of [-1, 1]) {
    part(stage, 'box', stone, span * k, spring + 0.04, -1.48, 0.61, 0.12, 8.37)
    part(
      stage,
      'box',
      brass,
      span * k,
      spring + 0.108,
      -1.48,
      0.64,
      0.055,
      8.41,
    )
    part(stage, 'box', 0x4c4958, k * 5.53, 3.29, -1.48, 3.46, 0.2, 8.25)
  }
  // Tie the rear arcade into the vault over the rose window.
  part(stage, 'box', stone, 0, 5.14, -4.35, 10.64, 0.69, 0.46)
  part(stage, 'box', brass, 0, 4.87, -4.35, 10.72, 0.08, 0.5)
  light(0, 3.8, 0.15, 0xffd19a, 6, 5)
}
function castle(mystic) {
  vaultedRoof()
  mesh('GreatHall', 0, 0, 0, 1.42)
  part(stage, 'box', 0x55546a, 0, -0.05, 0, 14, 0.105, 13)
  mesh('Carpet', 0, 0.012, 0.36, 1.42)
  const accent = mystic ? 0xbf85ff : 0x60caff
  for (const k of [-1, 1]) {
    for (const [distance, z] of [
      [1.68, -4.35],
      [5.16, -4.35],
      [3.75, -1.6],
      [3.75, 1.1],
    ]) {
      const x = k * distance
      part(stage, 'tube', stone, x, 1.46, z, 0.29, 2.92, 0.29)
      for (const [y, r, h, c] of [
        [0.18, 0.48, 0.36, stone],
        [0.42, 0.4, 0.13, brass],
        [2.68, 0.34, 0.11, brass],
        [2.89, 0.46, 0.3, stone],
        [3.08, 0.51, 0.09, brass],
      ])
        part(stage, 'tube', c, x, y, z, r, h, r)
    }
    mesh('Standard', k * 1.68, -0.61, -3.75, 0.88)
    mesh('Standard', k * 3.73, -0.85, -1.02, 0.94)
    mesh('Lancet', k * 3.49, -0.35, -5.1, 1.49)
    mesh('Glass', k * 3.49, -0.35, -5.1, 1.49)
    mesh('Altar', k * 2.86, 0, -1.87, 0.96)
    fire(stage, k * 2.86, 0.97, -1.87, 3)
    light(k * 2.86, 1.38, -1.87, 0xff8a3b, 4, 4, true)
    light(k * 3.27, 3.12, -4.53, accent, 7, 7)
    archway(k * 3.42, 3.09, -4.4, 1.74, stone, 0.33)
    mesh('Lantern', k * 2.51, 3.19, -0.63, 1.2)
    glow(stage, k * 2.51, 3.17, -0.59, 1.55, 1.55, 0xffb545)
  }
  archway(0, 3.09, -4.35, 1.68, stone, 0.39)
  archway(0, 3.09, -4.17, 1.49, brass, 0.073)
  // Rose window with a ring of faceted stained glass petals.
  for (const [r, c, z] of [
    [1.47, stone, -5.12],
    [1.33, brass, -5],
    [1.25, 0x202849, -4.91],
  ]) {
    part(stage, 'tube', c, 0, 2.82, z, r, 0.12, r).rotation.x = Math.PI / 2
  }
  for (let i = 0; i < 16; i++) {
    const a = (i * Math.PI) / 8
    part(
      stage,
      'rock',
      i % 2 ? accent : 0x346fbf,
      0.76 * Math.cos(a),
      2.82 + 0.76 * Math.sin(a),
      -4.79,
      0.49,
      0.168,
      0.09,
    ).rotation.z = a
  }
  mesh('Gem', 0, 2.82, -4.65, 0.64)
  glow(stage, 0, 2.82, -4.47, 3, 3, accent)
  light(0, 3.4, -3.93, accent, 9, 5)
}
function countingHouse() {
  // Oak canopy seated on the teller posts and the outer brass grilles.
  part(stage, 'box', oak, 0, 3.095, 0.46, 6.64, 0.25, 0.42)
  for (const [y, w, h, c] of [
    [2.99, 6.68, 0.048, brass],
    [3.21, 6.81, 0.09, 0x904626],
    [3.28, 6.9, 0.045, brass],
  ]) {
    part(stage, 'box', c, 0, y, 0.49, w, h, 0.53)
  }
  part(stage, 'box', 0x44231d, 0, 3.34, -1.37, 6.84, 0.15, 4.18).rotation.x =
    0.065
  for (let i = -4; i <= 4; i++) {
    const x = i * 0.79
    part(stage, 'box', oak, x, 3.21, -1.41, 0.11, 0.19, 3.82).rotation.x = 0.065
    part(stage, 'rock', brass, x, 3.103, 0.683, 0.052, 0.052, 0.03)
  }
  for (const k of [-1, 1]) {
    part(stage, 'box', oak, k * 3.13, 2.01, 0.46, 0.17, 2.02, 0.22)
    part(stage, 'box', oak, k * 3.13, 1.68, -2.42, 0.19, 3.36, 0.19)
    light(k * 1.1, 2.53, 1.53, 0xffcb86, 1.65, 3.5)
  }

  // Iron-bound treasury door, banks of lockboxes and a brass teller grille.
  archway(0, 1.96, -3, 1.15, stone, 0.27)
  part(stage, 'box', oak, 0, 1, -3.21, 2.23, 2, 0.2)
  part(stage, 'tube', oak, 0, 1.95, -3.21, 1.11, 0.2, 1.11).rotation.x =
    Math.PI / 2
  for (let i = -5; i <= 5; i++) {
    const h = 1.96 + Math.sqrt(1.2 - (i * 0.2) ** 2)
    part(stage, 'box', 0x321f1d, i * 0.2, h / 2, -3.09, 0.024, h, 0.03)
  }
  for (const y of [0.65, 1.68, 2.49]) {
    part(stage, 'box', 0x34303b, 0, y, -3.01, 2, 0.13, 0.08)
    for (let i = -3; i <= 3; i++)
      part(stage, 'rock', brass, i * 0.28, y, -2.95, 0.041, 0.041, 0.04)
  }
  for (const k of [-1, 1]) {
    for (let i = 0; i < 5; i++)
      for (let j = 0; j < 6; j++) {
        const x = k * (1.56 + 0.53 * i),
          y = 0.42 + 0.435 * j
        part(
          stage,
          'box',
          i % 2 ? oak : 0x754027,
          x,
          y,
          -2.78,
          0.514,
          0.422,
          0.37,
        )
        part(stage, 'box', brass, x, y, -2.58, 0.2, 0.083, 0.048)
        part(stage, 'rock', 0x2a1e1b, x, y, -2.55, 0.037, 0.036, 0.023)
      }
    for (const x of [0.24, 1.96]) {
      part(stage, 'tube', oak, x * k, 2, 0.46, 0.065, 2, 0.065)
      for (const y of [1.16, 2.37, 2.88])
        part(stage, 'tube', brass, k * x, y, 0.46, 0.091, 0.084, 0.091)
    }
    archway(k * 1.1, 2.12, 0.46, 0.86, oak, 0.097)
    for (let i = 0; i < 6; i++)
      part(
        stage,
        'tube',
        brass,
        k * (2.12 + 0.15 * i),
        2,
        0.46,
        0.024,
        1.96,
        0.024,
      )
    for (let i = 0; i < 3; i++)
      for (let j = 0; j < 3 - i; j++)
        part(
          stage,
          'box',
          0xf6ab39,
          k * (1.51 + j * 0.154 + i * 0.077),
          1.145 + i * 0.108,
          1.06,
          0.143,
          0.1,
          0.27,
        )
  }
  // Counter balance and suspended pans.
  part(stage, 'tube', brass, 0, 1.44, 1.06, 0.025, 0.72, 0.025)
  part(stage, 'tube', brass, 0, 1.125, 1.06, 0.17, 0.067, 0.17)
  part(stage, 'box', brass, 0, 1.71, 1.06, 0.84, 0.033, 0.035)
  part(stage, 'rock', brass, 0, 1.82, 1.06, 0.06, 0.09, 0.06)
  for (const k of [-1, 1]) {
    part(stage, 'tube', brass, k * 0.36, 1.39, 1.06, 0.147, 0.036, 0.147)
    for (const side of [-1, 1])
      part(
        stage,
        'tube',
        brass,
        k * 0.36 + side * 0.061,
        1.55,
        1.06,
        0.007,
        0.34,
        0.007,
      ).rotation.z = side * 0.36
    mesh('Crowns', k * 0.36, 1.415, 1.06, 0.42)
  }
}
function booth() {
  const green = 0x77a343
  part(stage, 'box', green, 0, -0.24, -7, 64, 0.42, 44)
  part(stage, 'tube', 0xd4aa74, 0, -0.08, 0, 5, 0.16, 5)
  for (let i = 0; i < 15; i++) {
    const x = (i - 7) * 3.2,
      z = -16 - Math.cos(i) * 4,
      h = 4 + Math.sin(i * 7) * 2
    part(stage, 'cone', 0x779bb0, x, h * 0.35, z, 5, h * 1.8, 5)
    part(stage, 'cone', 0xeeeef9, x, h * 1.025, z, 1.26, h * 0.45, 1.26)
  }
  for (let i = 0; i < 22; i++) {
    const x = (i - 10.5) * 1.35,
      z = -7 + 2 * Math.cos(i * 9)
    const h = 2.4 + 1.1 * Math.sin(5 * i)
    part(stage, 'tube', 0x643f2a, x, h / 2, z, 0.16, h, 0.16)

    for (let j = 0; j < 3; j++)
      part(
        stage,
        'rock',
        j === 1 ? green : 0xb2bf43,
        x + Math.cos(j * 3) * 0.6,
        h + j * 0.48,
        z + 0.4 * Math.sin(j),
        1.4,
        1.3,
        1.24,
      )
    part(stage, 'rock', green, x, 0.35, z + 2, 1.1, 0.75, 0.95)
  }
  for (const k of [-1, 1]) {
    for (let i = 0; i < 5; i++) {
      const x = k * (0.55 + i * 1.18)
      part(stage, 'box', 0x91857b, x, 0.33, -3.55, 1.16, 0.7, 0.52)
      part(stage, 'box', 0xc6b39a, x, 0.72, -3.55, 1.18, 0.1, 0.64)
    }
    mesh('Cask', k * 3, 0, -1)
    part(stage, 'box', oak, k * 2.08, 1.48, -1.27, 0.13, 2.96, 0.13)
    part(stage, 'box', oak, k * 2.08, 2.47, 0, 0.15, 0.13, 2.74)
    part(stage, 'box', oak, k * 2.08, 0.48, -0.27, 0.16, 0.96, 2.09)
    mesh('Cask', k * 1.68, 0, -0.92, 0.91)
    mesh('Fruit', k * 1.68, 0.94, -0.92, 0.81)
  }
  mesh('Canopy', 0, 2.94, 0).scale.set(0.62, 1, 2.52)
  part(stage, 'box', oak, 0, 2.58, 1.22, 4.34, 0.16, 0.14)
  for (const y of [0.33, 0.67, 1.02])
    part(stage, 'box', oak, 0, y, -1.25, 4.23, 0.32, 0.11)
}
const faces = ['orc', 'troll', 'elf', 'smith', 'sage', 'tinker']
function outfitFor(m) {
  const model = (id) => goods[id]?.model || id
  m = {
    ...m,
    weapon: model(m.weapon),
    armor: model(m.armor),
    back: model(m.back),
  }

  const [outfit, dye] = {
    robe: ['robe', '862887'],
    vest: ['coat', '5953c8'],
    shield: ['plate', '718091'],
    mail: ['plate', '28bcea'],
    shell: ['plate', 'c17b2a'],
  }[m.armor] || ['coat', '947654']
  return [faces[m.type], outfit, dye, m.weapon, m]
}
function accessories(m, torso, skull) {
  if (m.head)
    for (const k of [-1, 1]) {
      part(
        skull,
        'tube',
        0xe5ad40,
        k * 0.094,
        0.231,
        0.174,
        0.091,
        0.062,
        0.091,
      ).rotation.x = Math.PI / 2
      part(
        skull,
        'tube',
        0x28ccff,
        k * 0.094,
        0.231,
        0.21,
        0.067,
        0.015,
        0.067,
      ).rotation.x = Math.PI / 2
    }
  if (m.back) {
    const pack = m.back === 'pack',
      color = pack ? 0xa75523 : m.back === 'cloak' ? 0x318054 : 0x38a3dc
    for (const k of [-1, 1]) {
      part(torso, 'rock', color, k * 0.31, 1.36, 0, 0.19, 0.112, 0.24)
      part(torso, 'rock', 0xffbd53, k * 0.258, 1.34, 0.2, 0.06, 0.06, 0.04)
    }
    if (pack) {
      part(torso, 'box', color, 0, 1.09, -0.31, 0.66, 0.7, 0.28)
      part(
        torso,
        'tube',
        0xcda065,
        0,
        1.48,
        -0.29,
        0.116,
        0.84,
        0.116,
      ).rotation.z = Math.PI / 2
    } else
      for (let i = -3; i <= 3; i++) {
        const fold = part(
          torso,
          'box',
          color,
          i * 0.132,
          0.84,
          -0.342,
          0.146,
          1.23,
          0.068,
        )
        fold.rotation.x = 0.285
        fold.rotation.z = i * 0.052
      }
  }
  if (m.armor) {
    const color = {
      mail: 0x55dfff,
      shell: 0xdd882a,
      shield: 0xbac6d8,
      robe: 0xf461ab,
      vest: 0xb398ff,
    }[m.armor]
    part(torso, 'rock', color, 0, 1.24, 0.225, 0.115, 0.15, 0.058)
    for (const k of [-1, 1])
      part(
        torso,
        'box',
        color,
        k * 0.152,
        1.16,
        0.196,
        0.052,
        0.35,
        0.046,
      ).rotation.z = k * 0.46
  }
  if (m.enchant) glow(torso, -0.46, 1.24, 0.53, 0.72, 0.87, 0xb079ff)
}
function weapon(arm, id) {
  const prop = group(0.02, -0.517, 0.416, 1, arm)
  if (id === 'blade' || id === 'cleaver') {
    mesh('Sword', 0, 0, 0, id === 'blade' ? 0.8 : 1.1, prop)
    if (id === 'cleaver')
      part(prop, 'box', 0xffba44, 0, 0.67, 0, 0.05, 0.88, 0.09)
  } else if (id === 'axe') {
    part(prop, 'tube', 0x87421c, 0, 0.22, 0, 0.036, 1, 0.036)
    part(prop, 'rock', 0xc1d3e1, 0.132, 0.553, 0, 0.297, 0.221, 0.064)
    part(prop, 'box', 0xe3ae41, 0, 0.56, 0, 0.108, 0.245, 0.102)
  } else {
    const r = id === 'cannon' ? 0.123 : 0.063,
      len = id === 'bolt' ? 0.39 : 0.86
    part(prop, 'box', 0x995323, 0, 0.02, 0, 0.109, 0.33, 0.105)
    part(prop, 'tube', 0x505f6d, 0, 0.144, len * 0.28, r, len, r).rotation.x =
      Math.PI / 2
    part(
      prop,
      'tube',
      0xf3af3d,
      0,
      0.144,
      len * 0.73,
      r * 1.2,
      0.081,
      r * 1.2,
    ).rotation.x = Math.PI / 2
  }
  return prop
}
function actor(def, x, y, z, size, phase, root = stage) {
  const [face, outfit, dye, tool, member] = def
  // Gnomes stand shorter than the rest of the party.
  const rig = group(x, y, z, member?.type === 5 ? size * 0.84 : size, root)
  shadow(rig, 0, 0.013, 0, 1.8, 1.1)
  if (!outfit) {
    const beast = mesh(face, 0, 0, 0, 1, rig)
    updates.push((t) => (beast.scale.y = 1 + Math.sin(t * 3) * 0.032))
    return rig
  }
  const torso = group(0, 0, 0, 1, rig)
  if (['elf', 'sage', 'vex', 'cook'].includes(face)) {
    torso.scale.x = 0.81
    torso.scale.z = 0.91
  }
  if (['smith', 'orc'].includes(face)) torso.scale.x = 1.18
  mesh(outfit, 0, 0, 0, 1, torso, dye)
  const neck = group(0, 1.469, 0.012, 1, torso)
  const skull = group(
    0,
    0,
    0,
    ['gob', 'vex', 'tinker'].includes(face) ? 1.18 : 1,
    neck,
  )
  mesh(face, 0, 0, 0, 1, skull)
  const eyes = mesh(face + 'Eyes', 0, 0, 0, 1, skull)
  if (member) accessories(member, torso, skull)
  const arms = [-1, 1].map((k) => {
    const arm = group(k * 0.325, 1.347, 0, 1, torso)
    arm.scale.x = k
    mesh(outfit + 'Arm', 0, 0, 0, 1, arm, dye)
    if (k === -1 && tool) {
      const prop = member
        ? weapon(arm, tool)
        : mesh(tool, 0.02, -0.517, 0.416, 1, arm)
      prop.rotation.z = -0.282
      prop.rotation.x = 0.49
      if (['bolt', 'rifle', 'cannon'].includes(tool)) prop.rotation.x = 0.39
      else if (current.s.fight)
        updates.push((t) => {
          const angle = pulse(t, phase)
          prop.rotation.x =
            tool === 'Staff' ? 0.51 + 0.93 * angle : 0.71 + 2.31 * angle
        })
    }
    return arm
  })
  updates.push((t) => {
    const moving = t * 1.86 + phase,
      breathe = Math.sin(moving)
    const engaged = hover === rig || focus === rig
    torso.scale.y = 1 + 0.006 * breathe
    neck.rotation.y =
      0.093 * Math.sin(0.71 * moving) +
      pointer.x * 0.109 +
      (engaged ? 0.103 : 0)
    neck.rotation.x = 0.035 * Math.cos(moving * 0.89) + (engaged ? 0.078 : 0)
    neck.rotation.z = 0.03 * Math.sin(moving * 0.6)
    const blink = clamp(Math.abs(((t + phase) % 4.1) - 2) * 16, 0.035, 1)
    eyes.scale.y = blink
    eyes.position.y = 0.235 * (1 - blink)
    const swing = current.s.fight ? pulse(t, phase) : 0
    arms[0].rotation.x =
      (tool ? -0.39 : -0.06) +
      0.079 * Math.sin(moving) +
      Math.min(0, Math.sin(moving * 0.53)) ** 4 * -0.35 -
      swing * 0.91
    arms[1].rotation.x = -0.12 + 0.055 * Math.cos(moving) + 0.12 * swing
    if (['bolt', 'rifle', 'cannon'].includes(tool)) {
      arms[0].rotation.x = -0.39 - 0.055 * swing
      arms[0].position.z = -0.09 * swing
    }
    arms[0].rotation.z = -0.117 - swing * 0.3
    arms[1].rotation.z = 0.118
  })
  return rig
}
function pulse(t, phase) {
  const f = current.s.fight
  if (!f?.damage) return 0
  if (phase === 3)
    return f.hp
      ? Math.sin(Math.PI * clamp((t - turnTime - 0.34) / 0.34, 0, 1))
      : 0
  return Math.sin(Math.PI * clamp((t - turnTime - phase * 0.046) / 0.46, 0, 1))
}
function interactive(rig, selector, height) {
  rig.userData.selector = selector
  targets.push(rig)
  labels.push({ rig, height, selector })
}
function residents(room) {
  const list = merchant[room],
    two = list.length === 2
  list.forEach((def, i) => {
    const x = two ? (i ? 1.09 : -1.09) : (i - 1) * 1.69
    const scale = def[0] === 'smith' ? 1.16 : def[0] === 'cook' ? 0.91 : 1.05
    const rig = actor(def, x, def[0] === 'cook' ? 0.075 : 0, 0, scale, 1.93 * i)
    rig.rotation.y = -x * 0.155
    interactive(
      rig,
      '[data-a="talk"][data-v="' + i + '"]',
      def[0] === 'cook' ? 2.31 : 2.09,
    )
  })
}
function interior(room, s) {
  const home = room === 'home',
    auction = room === 'auction',
    market = room === 'market'
  if (market) booth()
  else if (!home && !auction) castle(room === 'masters')
  else mesh('GreatHall')
  if (home) mesh('Carpet', 0, 0.014, 0.1, 1.23)

  if (home) {
    for (const k of [-1, 1]) {
      mesh('Chair', k * 2.43, 0, -1.2, 1.09).rotation.y = -k * 0.78
      mesh('Standard', k * 1.38, 0.32, -3.05, 0.77)
    }
  }
  if (auction) countingHouse()
  if (home) {
    for (const k of [-1, 1]) {
      const x = k * 1.42
      mesh('Lantern', x, 2.548, -2.57)
      glow(stage, x, 2.55, -2.417, 1.25, 1.51, 0xff9623, 0.83)
      light(x, 2.58, -2.262, 0xff9a37, 1.37, 2.7, true)
    }
    for (const k of [-1, 1]) {
      const x = k * 2.62
      mesh('Lancet', x, 0, -3.61)
      mesh('Glass', x, 0, -3.61)
      glow(stage, x, 2.42, -3.44, 3.6, 4.11, 0x629ddf, 0.39)
      light(x, 2.9, -2.91, 0x67baff, 3, 5)
      mesh('Cask', k * 3.89, 0, -1.55)
      mesh('Cask', k * 3.48, 0, -0.67, 0.87)
      mesh('Standard', k * 4.55, -0.67, -3.12, 0.97)
    }
    fireplace(0, -3.06)
  }
  if (auction || market) {
    mesh('Counter', 0, 0, 0.956).scale.x = market ? 0.54 : 1
    for (const k of [-1, 1]) {
      if (market) candles(k * 1.864, 1.092, 1.063, 0.95)
      mesh(market ? 'Potions' : 'Crowns', k * 1.213, 1.092, 1.19, 0.84)
      shadow(stage, k * 1.213, 1.094, 1.19, 1.06, 0.46)
    }
    if (market) {
      mesh('Fruit', 0, 1.092, 1.071, 0.724)
    } else mesh('Books', -0.83, 1.092, 1.034, 0.58).rotation.y = 0.28
  } else if (home) {
    const keys = Object.keys(s.skills)
    keys.forEach((id, i) => {
      const row = Math.floor(i / 3),
        cols = Math.min(3, keys.length - row * 3)
      const x = ((i % 3) - (cols - 1) * 0.5) * 1.95,
        z = keys.length <= 3 ? 0.38 : row ? 1.52 : -0.91
      const rig = group(
        x,
        0,
        z,
        (keys.length > 3 ? 0.84 : 1) + s.skills[id].rank * 0.058,
      )
      mesh(anchors[id], 0, 0, 0, 1, rig)
      shadow(rig, 0, 0.014, 0, 2.45, 1.87)
      if (id === '0')
        for (let k = 0; k < 6; k++)
          fire(rig, 0.326 * Math.cos(k), 0.247, 0.31 * Math.sin(k), 1.8)
      if (id === '5' || s.skills[id].rank >= 2) {
        const gem = mesh('Gem', 0, 1.19, 0, id === '5' ? 1 : 0.42, rig)
        updates.push((t) => {
          gem.rotation.y = t
          gem.position.y = 1.344 + 0.063 * Math.sin(t * 2)
        })
        glow(rig, 0, 1.29, 0, 1, 1, 0xb26fff)
      }
      interactive(
        rig,
        '[data-a="bench"][data-v="' + id + '"]',
        keys.length > 3 ? 0.24 : 1.78,
      )
    })
  } else {
    for (let i = 0; i < 3; i++) {
      const x = (i - 1) * 1.64
      const name =
        room === 'trainers'
          ? ['Kettle', 'Anvil', 'Gears'][i]
          : ['Loom', 'Retort', 'Altar'][i]
      mesh(name, x, 0, 0.93, 0.79)
      shadow(stage, x, 0.01, 0.93, 1.84, 1.04)
      if (name === 'Kettle')
        for (let k = -1; k <= 1; k++)
          fire(stage, x + k * 0.183, 0.195, 1.169, 1.57)
    }
  }
  if (merchant[room]) residents(room)
}
function dungeon(s) {
  mesh('Gate', 0, 0.18, -3.95)
  mesh('Rubble', 0, 0, -3.95)
  const portal = once(
    'portal',
    () =>
      new T.ShaderMaterial({
        uniforms: { time: { value: 0 } },
        vertexShader:
          'varying vec2 v; void main(){v=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader: `varying vec2 v; uniform float time;
 void main(){
 float r=length(v),a=atan(v.y,v.x)+time*.45+4.*r;
 float f=sin(a*5.+sin(r*13.+time)*1.6)+sin(a*7.+time+sin(a*4.));
 vec3 c=mix(vec3(.012,.016,.091),vec3(.04,.84,1.),pow(r,3.));
 c+=vec3(.03,.29,.43)*(.6+.31*f)*(.4+r);
 gl_FragColor=vec4(c,1.);
 #include <colorspace_fragment>
 }`,
      }),
  )
  put(
    stage,
    new T.Mesh(
      once('circle', () => new T.CircleGeometry(1, 64)),
      portal,
    ),
    0,
    2.195,
    -2.828,
    1.51,
  )
  updates.push((t) => (portal.uniforms.time.value = t))
  light(0, 2, -2.064, 0x42d8ff, 9, 6)
  for (const k of [-1, 1]) {
    mesh('Altar', k * 2.25, 0, -2.017)
    fire(stage, k * 2.25, 1.018, -2.017, 4)
    light(k * 2.25, 1.2, -1.927, 0xff6a10, 3, 3, true)
  }
  const fighting = !!s.fight
  s.team.forEach((m, i) => {
    const x = fighting
      ? -1.17 - i * 0.68
      : (i - (s.team.length - 1) * 0.5) * 1.32
    const def = outfitFor(m)
    const rig = actor(def, x, 0, fighting ? i * 0.61 - 0.32 : 0.61, 0.904, i)
    rig.rotation.y = fighting ? 1.1 : -x * 0.24

    if (!fighting) return
    const ranged = ['bolt', 'rifle', 'cannon'].includes(def[3])
    // Stagger the party's strikes, then give the surviving enemy a counterattack.
    const arc = part(
      stage,
      'arc',
      m.enchant ? 0xca84ff : 0xffcf65,
      0.57,
      1,
      0.21,
      0.66,
      0.76,
      0.44,
    )
    arc.castShadow = false
    const sparks = Array.from({ length: 7 }, () =>
      glow(stage, 0, 0, 0, 0.1, 0.1, ranged ? 0x69faff : 0xffb94c),
    )
    updates.push((t) => {
      const age = t - turnTime - i * 0.046
      const progress = clamp((age - 0.16) / 0.255, 0, 1)
      const hit = m.hp > 0 && s.fight.damage && progress > 0 && progress < 1
      arc.visible = !!hit && !ranged && !!m.weapon
      arc.rotation.set(0.32, 0.6, 1.1 - progress * 2.9)
      arc.scale.setScalar(0.39 + progress * 0.5)
      sparks.forEach((spark, j) => {
        spark.visible = !!hit
        const a = j * 2.4 + i
        spark.position.set(
          0.9 + Math.cos(a) * progress * 0.82,
          1.21 + Math.sin(a) * progress * 0.88 - progress * progress * 0.28,
          0.23 + Math.sin(j) * progress * 0.4,
        )
        spark.scale.setScalar(0.23 * (1 - progress))
      })
      const counter =
        s.fight.target === i && s.fight.hp
          ? Math.sin(Math.PI * clamp((t - turnTime - 0.42) / 0.27, 0, 1))
          : 0
      if (m.hp > 0) {
        rig.rotation.z = 0.28 * counter
        rig.position.x -= counter * 0.28
      }
    })
    const shot = glow(stage, x, 1, 0, 0.4, 0.4, ranged ? 0x57dbff : 0xffc868)
    updates.push((t) => {
      const action = clamp((t - turnTime - i * 0.052) / 0.385, 0, 1)
      const strike = m.hp > 0 && s.fight.damage ? pulse(t, i) : 0
      rig.position.x = x + strike * (ranged ? 0.15 : 1.42 + i * 0.62)
      rig.position.y = 0.11 * strike
      rig.position.z = (i * 0.61 - 0.32) * (1 - 0.68 * strike)
      shot.visible =
        m.hp > 0 &&
        s.fight.damage > 0 &&
        action > 0 &&
        action < 1 &&
        (ranged || action > 0.68)
      shot.position.set(
        ranged ? x + (1 - x) * action : 0.48,
        1 + Math.sin(action * Math.PI) * 0.23,
        (1 - action) * rig.position.z,
      )
      shot.scale.setScalar(0.52 * Math.sin(action * Math.PI))

      if (m.hp <= 0) rig.rotation.z = 1.55
      if (m.hp <= 0) rig.position.y = 0.184
    })
  })
  if (fighting) {
    const f = s.fight
    const foe = actor(
      monsters[f.type - 6],
      1.484,
      0,
      0,
      f.type === 11 ? 1.37 : 1.08,
      3,
    )
    foe.rotation.y = -1.1
    if (f.type === 9)
      for (let j = 0; j < 5; j++)
        glow(
          foe,
          Math.sin(j) * 0.26,
          0.55 + j * 0.32,
          0.26,
          0.88,
          0.94,
          0xff550f,
        )
    updates.push((t) => {
      const age = t - turnTime
      const recoil = f.damage
        ? Math.sin(Math.PI * clamp((age - 0.19) / 0.22, 0, 1))
        : 0
      const counter =
        f.hp && f.hit ? Math.sin(Math.PI * clamp((age - 0.34) / 0.34, 0, 1)) : 0
      const fall = f.hp ? 0 : clamp((age - 0.27) / 0.36, 0, 1)
      foe.position.x =
        1.484 + recoil * 0.24 - counter * (1.5 + (f.target || 0) * 0.62)
      foe.position.z = counter * ((f.target || 0) * 0.61 - 0.32)
      foe.rotation.z = -0.21 * recoil + 0.22 * counter - 1.48 * fall * fall
      foe.position.y = 0.22 * fall
    })
  }
}
function build() {
  const { room, s } = current
  stage.clear()
  updates.length = labels.length = targets.length = 0
  yaw = pitch = 0
  zoom = 1
  hover = null
  const outside = room === 'portal'
  stage.background = new T.Color(outside ? 0x111a37 : 0x2c1917)
  stage.fog = new T.FogExp2(outside ? 0x1d2041 : 0x361e22, 0.045)
  stage.add(new T.HemisphereLight(0xc2c8f4, 0x965136, 0.79))
  if (room === 'market') {
    stage.background = new T.Color(0xa9def9)
    stage.fog = new T.FogExp2(0xc5e4ed, 0.054)
    stage.add(new T.HemisphereLight(0xeaffff, 0xb5a061, 1.49))
  }
  const key = put(stage, new T.DirectionalLight(0xffe0b5, 1.69), -4.7, 5, 3)
  key.castShadow = true
  Object.assign(key.shadow.camera, {
    left: -5,
    right: 5,
    top: 5,
    bottom: -5,
    near: 0.1,
    far: 16,
  })
  key.shadow.mapSize.set(1024, 1024)
  key.shadow.normalBias = 0.012
  key.shadow.bias = -0.0004
  light(0.46, 3.18, 2.01, 0xffc379, 2.3, 6)
  light(1.37, 2.55, -1.12, 0x85baff, 3.17, 4.9)
  // Slowly drifting embers catch the light close to the fire or portal.
  if (outside || room === 'home' || room === 'trainers') {
    for (let i = 0; i < 22; i++) {
      const ember = glow(
        stage,
        0,
        0,
        -2.15,
        0.069,
        0.069,
        outside ? 0x85eaff : 0xffb443,
        0.86,
      )
      updates.push((t) => {
        const u = (t * (0.18 + (i % 5) * 0.024) + i * 0.613) % 1
        ember.position.x =
          Math.sin(i * 8.73 + 0.87 * u) * (outside ? 1.83 : 0.73)
        ember.position.y = 0.54 + u * (outside ? 3.4 : 1.74)
        ember.scale.setScalar(0.076 * Math.sin(u * Math.PI))
      })
    }
  }
  if (outside) dungeon(s)
  else interior(room, s)
}
// Render character cards from the same meshes as the fighting party.
const portraits = new Map()
function paintCards() {
  for (const el of document.querySelectorAll('[data-hero]')) {
    const id = el.dataset.hero
    if (!portraits.has(id)) {
      const card = new T.Scene(),
        cam = new T.PerspectiveCamera(32, 1, 0.05, 7)
      card.background = new T.Color(0x282223)
      card.add(new T.HemisphereLight(0xffebd4, 0x987565, 1.85))
      put(card, new T.DirectionalLight(0xffdda5, 2.11), -2, 3, 3)
      put(card, new T.DirectionalLight(0x77ccff, 2.62), 1, 2, -2)
      const before = updates.length
      const bust = actor(outfitFor(JSON.parse(id)), 0, 0, 0, 1, 0, card)
      updates.splice(before)
      bust.rotation.y = 0.38
      cam.position.set(0, 1.43, 3.64)
      cam.lookAt(0, 1.02, 0)
      const size = 160 / renderer.getPixelRatio()
      renderer.setViewport(0, 0, size, size)
      renderer.render(card, cam)
      const copy = document.createElement('canvas')
      copy.width = copy.height = 160
      copy
        .getContext('2d')
        .drawImage(canvas, 0, canvas.height - 160, 160, 160, 0, 0, 160, 160)
      if (portraits.size >= 64) portraits.clear()
      portraits.set(id, copy)
      renderer.setViewport(0, 0, innerWidth, innerHeight)
    }
    el.getContext('2d').drawImage(portraits.get(id), 0, 0)
  }
}
function sync() {
  if (!ready) return
  const { room, s, panel, npc } = current
  const key = JSON.stringify([
    room,
    room === 'home'
      ? Object.entries(s.skills).map(([i, v]) => [i, v.rank])
      : null,
    room === 'portal'
      ? [
          s.team.map((m) => [
            m.type,
            m.head,
            m.back,
            m.armor,
            m.enchant,
            m.weapon,
          ]),
          s.fight?.type,
        ]
      : null,
  ])
  if (key !== signature) {
    stage.traverse((o) => {
      if (o.isLight) o.dispose()
    })
    build()
    signature = key
  }
  if (lastTurn !== s.fight?.turn) {
    turnTime = performance.now() / 1000
    lastTurn = s.fight?.turn
  }
  focus = panel === 'talk' ? targets[npc] : null
  for (const l of labels) l.el = document.querySelector(l.selector)
  paintCards()
  document.body.classList.add('ready')
}
export function display(room, s, panel, npc) {
  current = { room, s, panel, npc }
  sync()
}
function move(e) {
  pointer.set(
    (e.clientX / innerWidth) * 2 - 1,
    1 - (e.clientY / innerHeight) * 2,
  )
  if (drag) {
    yaw = clamp(drag.yaw + (drag.x - e.clientX) * 0.003, -0.49, 0.49)
    pitch = clamp(drag.pitch + (e.clientY - drag.y) * 0.002, -0.17, 0.43)
    return
  }
  if (!ready || !current) return
  pick.setFromCamera(pointer, camera)
  let obj = pick.intersectObjects(targets, true)[0]?.object
  while (obj && !obj.userData.selector) obj = obj.parent
  hover = obj
  canvas.style.cursor = hover ? 'pointer' : 'grab'
}
canvas.addEventListener('pointerdown', (e) => {
  if (e.button !== 0) return
  move(e)
  drag = { x: e.clientX, y: e.clientY, yaw, pitch }
  canvas.setPointerCapture(e.pointerId)
})
canvas.addEventListener('pointermove', move)
canvas.addEventListener('pointercancel', () => (drag = null))
canvas.addEventListener('pointerup', (e) => {
  if (e.button !== 0) return
  if (drag && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6 && hover)
    document.querySelector(hover.userData.selector)?.click()
  drag = null
})
canvas.addEventListener(
  'wheel',
  (e) => {
    zoom = clamp(zoom + e.deltaY * 0.0007, 0.66, 1.31)
    e.preventDefault()
  },
  { passive: false },
)
canvas.addEventListener('dblclick', () => {
  yaw = pitch = 0
  zoom = 1
})
let resolution = 1,
  slowFrames = 0
function resize() {
  renderer.setPixelRatio(
    Math.min(
      1.5,
      devicePixelRatio,
      Math.sqrt(3000000 / (innerWidth * innerHeight)),
    ) * resolution,
  )
  camera.aspect = innerWidth / innerHeight
  camera.updateProjectionMatrix()
  renderer.setSize(innerWidth, innerHeight, false)
}
let target = new T.Vector3(0, 1.37, 0)
let previous = 0
function frame(ms) {
  // Keep the interface sharp even when a slow GPU needs a smaller render target.
  if (ms - previous > 50 && !document.hidden) slowFrames++
  else slowFrames = Math.max(0, slowFrames - 1)
  if (slowFrames >= 18 && resolution > 0.61) {
    resolution *= 0.77
    slowFrames = 0
    resize()
  }
  const alpha = 1 - Math.exp(-Math.min(120, ms - previous) * 0.006)
  previous = ms
  const t = ms * 0.001
  if (!current) return
  const { room, s } = current
  const counter = room === 'auction' || room === 'market',
    home = room === 'home'
  const h =
    room === 'auction'
      ? 1.74
      : counter
        ? 1.46
        : home
          ? 1.09
          : room === 'portal'
            ? 1.47
            : 1.93
  const radius =
    (room === 'market'
      ? 5.64
      : counter
        ? 5.94
        : home
          ? 6.243
          : room === 'portal'
            ? 6.68
            : 7.48) *
    zoom *
    Math.max(1, 1.61 / camera.aspect)
  const a = yaw + pointer.x * 0.032
  const high =
    (counter ? 1.704 : home ? 3.17 : 2.186) + pitch * Math.min(radius, 6)
  const center = focus ? focus.position.x + 0.716 : 0
  camera.position.lerp(
    new T.Vector3(
      center * 0.69 + Math.sin(a) * radius,
      high + 0.014 * Math.sin(t * 0.88),
      Math.cos(a) * radius * (focus ? 0.79 : 1),
    ),
    alpha,
  )
  target.lerp(
    new T.Vector3(center, focus ? 1.55 : h + pointer.y * 0.038, 0),
    alpha,
  )
  camera.lookAt(target)
  camera.updateMatrixWorld()
  for (const update of updates) update(t)
  for (const { el, rig, height } of labels) {
    if (!el) continue
    const p = rig.localToWorld(new T.Vector3(0, height, 0)).project(camera)
    el.style.left =
      Math.round((clamp((p.x + 1) * 50, 7, 93) * innerWidth) / 100) + 'px'
    el.style.top =
      Math.round((clamp((1 - p.y) * 50, 13, 82) * innerHeight) / 100) + 'px'
    el.classList.toggle('lit', rig === hover)
  }
  renderer.render(stage, camera)
}
async function start() {
  renderer = new T.WebGLRenderer({
    canvas,
    antialias: true,
    powerPreference: 'high-performance',
  })

  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.09
  resize()
  addEventListener('resize', resize)
  const loader = new T.GLTFLoader().setMeshoptDecoder(T.MeshoptDecoder)
  await Promise.all(
    ['actors', 'halls', 'props', 'decor'].map(async (id) => {
      const gltf = await loader.loadAsync(
        new URL('./assets/' + id + '.glb', import.meta.url).href,
      )
      unpack(gltf, library)
    }),
  )
  camera.position.set(0, 2, 5)
  ready = true
  sync()
  renderer.setAnimationLoop(frame)
  status.hidden = true
}
start().catch((error) => {
  console.error(error)
  status.textContent =
    '3D unavailable. Enable WebGL 2 and reload. You can still use the location controls.'
  document.body.classList.add('fallback')
})
