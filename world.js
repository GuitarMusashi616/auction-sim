// One WebGL context for the whole campaign: camera, input and the frame loop.
import * as T from './assets/engine.js'
import { team } from './party.js'
import { areas } from './arenas.js'
import { handheld } from './device.js'
import { fold } from './fold.js'
import { keep, load, loaded, progress, reload, share, shared, warm } from './load.js'
import {
  addSurfaces,
  adopt,
  forget,
  glow,
  put,
  renew,
  stage,
} from './models.js'
import {
  compiled,
  createRenderer,
  draw,
  lost,
  onLevel,
  onReturn,
  pace,
  prime,
  resize,
  rest,
  shadowSize,
  surround,
} from './renderer.js'
import {
  belongings,
  clamp,
  labels,
  light,
  pointer,
  targets,
  updates,
  view,
} from './scene.js'
import { file } from './creatures.js'
import { everyone, figure, files } from './figures.js'
import { interior, needs, staff } from './halls.js'
import { fight } from './battle.js'
import { portalHall } from './portal.js'
import { outfitFor } from './wardrobe.js'
const canvas = document.querySelector('#viewport')
const camera = new T.PerspectiveCamera(36, 1, 0.25, 140)
const pick = new T.Raycaster()
let renderer,
  signature,
  ready = false,
  yaw = 0,
  pitch = 0,
  zoom = 1,
  drag,
  lastTurn
const status = document.querySelector('#loading')
const veil = document.querySelector('#veil')
// The lighting that metal and glass reflect in each place.
const atmosphere = {
  auction: 'hall',
  home: 'hall',
  trainers: 'forge',
  masters: 'arcane',
  vanguard: 'forge',
  mystic: 'arcane',
  shadow: 'hall',
  market: 'day',
  portal: 'night',
}
// Scenes may add their own lights. Every caster follows the graphics setting, and one
// that came with a size of its own takes that at most.
function sizeShadows() {
  stage.traverse((o) => {
    if (!o.castShadow || !o.isLight) return
    const own = (o.userData.finest ??= o === view.key ? 4096 : o.shadow.mapSize.x)
    const size = Math.min(shadowSize(), own)
    if (o.shadow.mapSize.x === size) return
    o.shadow.mapSize.set(size, size)
    o.shadow.map?.dispose()
    o.shadow.map = null
  })
}
// Shaders get the clock in 32 bits, which move in visible steps after some hours. So it
// starts over once in a while, when nobody can see it.
let since = 0
function wind() {
  if (performance.now() - since > 3600000) since = performance.now()
}
function build() {
  const { room, s } = view.current
  wind()
  stage.clear()
  updates.length = labels.length = targets.length = 0
  yaw = pitch = 0
  zoom = 1
  view.hover = view.camera = null
  view.veil = 0
  view.look = {}
  const outside = room === 'portal'
  stage.background = new T.Color(outside ? 0x111a37 : 0x2c1917)
  stage.fog = new T.FogExp2(outside ? 0x1d2041 : 0x361e22, 0.045)
  stage.environment = surround(atmosphere[room])
  stage.environmentIntensity = 0.5
  view.fill = new T.HemisphereLight(0xc2c8f4, 0x965136, needs[room].length ? 1 : 0.55)
  stage.add(view.fill)
  if (room === 'market') {
    stage.background = new T.Color(0xa9def9)
    stage.fog = new T.FogExp2(0xc5e4ed, 0.054)
    stage.add(new T.HemisphereLight(0xeaffff, 0xb5a061, 1.1))
  }
  const key = put(stage, new T.DirectionalLight(0xffe0b5, 1.69), -4.7, 5, 3)
  view.key = key
  key.castShadow = true
  Object.assign(key.shadow.camera, {
    left: -5,
    right: 5,
    top: 5,
    bottom: -5,
    near: 0.1,
    far: 16,
  })
  key.shadow.normalBias = 0.025
  key.shadow.bias = -0.0004
  if (!needs[room].length) {
    light(0.46, 3.18, 2.01, 0xffc379, 2.3, 6)
    light(1.37, 2.55, -1.12, 0x85baff, 3.17, 4.9)
  }
  // Slowly drifting embers catch the light close to the fire or portal.
  if (outside || room === 'home' || room === 'trainers' || room === 'vanguard') {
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
  if (!outside) interior(room, s)
  else if (s.fight) fight(s)
  else portalHall(s)
  if (handheld) fold(stage)
  sizeShadows()
}
// Render character cards from the same meshes as the fighting party.
const portraits = new Map()
const kit = (m) => [...files(outfitFor(m)), 'gear']
const posing = new Set()
// Cards whose models are here, waiting to be painted. Each takes a few frames, so that none of them stutters.
const easel = new Map()
function paintCards() {
  for (const el of document.querySelectorAll('[data-hero]')) {
    const id = el.dataset.hero,
      copy = portraits.get(id)
    if (copy) el.getContext('2d').drawImage(copy, 0, 0)
    else if (!posing.has(id)) {
      posing.add(id)
      Promise.all(kit(JSON.parse(id)).map(load)).then(
        () => easel.set(id, null),
        () => posing.delete(id),
      )
    }
  }
}
function pose(id) {
  const card = new T.Scene(),
    cam = new T.PerspectiveCamera(32, 1, 0.05, 7)
  card.background = new T.Color(0x282223)
  card.environment = surround('hall')
  card.environmentIntensity = 0.6
  card.add(new T.HemisphereLight(0xffebd4, 0x987565, 1.85))
  put(card, new T.DirectionalLight(0xffdda5, 2.11), -2, 3, 3)
  put(card, new T.DirectionalLight(0x77ccff, 2.62), 1, 2, -2)
  const before = updates.length
  const { rig: bust, height, bones } = figure(outfitFor(JSON.parse(id)), { root: card })
  updates.splice(before)
  bust.rotation.y = 0.38
  // Head and shoulders, whatever the height. Cards are small.
  const face = bones.Head.getWorldPosition(new T.Vector3())
  const k = 0.55 + 0.45 * (height / 1.85)
  cam.position.set(face.x, face.y + 0.06 * k, face.z + 1.62 * k)
  cam.lookAt(face.x, face.y - 0.03 * k, face.z)
  renderer.compile(card, cam)
  return { card, cam }
}
// Paints one waiting card at most. It uses a corner of the screen, which the scene
// covers right after.
function paintNext() {
  const [id, posed] = easel.entries().next().value || []
  if (!id) return
  if (!posed) return easel.set(id, pose(id))
  if (!compiled()) return
  easel.delete(id)
  posing.delete(id)
  const { card, cam } = posed
  // Drawn at twice the size, because the canvas itself has no antialiasing.
  const size = 320 / renderer.getPixelRatio()
  renderer.setViewport(0, 0, size, size)
  renderer.render(card, cam)
  const copy = document.createElement('canvas')
  copy.width = copy.height = 160
  const pen = copy.getContext('2d')
  pen.imageSmoothingQuality = 'high'
  pen.drawImage(canvas, 0, canvas.height - 320, 320, 320, 0, 0, 160, 160)
  card.traverse((o) => o.skeleton?.dispose())
  if (portraits.size >= 64) portraits.clear()
  portraits.set(id, copy)
  renderer.setViewport(0, 0, innerWidth, innerHeight)
  paintCards()
}
share('halls_surfaces')
// Models that came from each hall file.
const adopted = new Map()
// Files the current place cannot do without, beyond the shared ones.
const needed = ({ room, s }) => [
  ...(room === 'portal' ? team(s).flatMap(kit) : staff(room)),
  ...(room === 'portal' && s.fight ? [...areas[s.dungeon].needs, file(s.dungeon)] : needs[room]),
]
const bar = document.createElement('progress')
let announce
// Shows how far loading has come. Quick loads pass without a message.
function wait(names) {
  document.body.classList.remove('ready')
  const first = !signature
  const tell = () => {
    status.textContent = first ? 'Entering Emberfall…' : 'Travelling…'
    bar.value = progress(names)
    status.append(bar)
    status.hidden = false
  }
  clearInterval(announce)
  if (first) tell()
  announce = setInterval(tell, first ? 60 : 180)
}
// Counts the scenes built so far. Fresh is true until the newest one can be drawn, and
// the picture stands still until then.
let builds = 0,
  fresh = false
function arrive() {
  clearInterval(announce)
  status.hidden = true
  document.body.classList.add('ready')
}
function sync() {
  if (!ready || !view.current || lost()) return
  const { room, s, panel, npc } = view.current
  const all = [...new Set([...shared, ...needed(view.current)])]
  if (all.some((name) => !loaded(name))) {
    wait(all)
    Promise.all(all.map(load)).then(sync, (error) => {
      clearInterval(announce)
      console.error(error)
      status.textContent = 'This place did not load. Reload to try again.'
      status.hidden = false
    })
    return
  }
  for (const name of all) {
    if (!name.startsWith('halls_') || adopted.has(name)) continue
    const gltf = loaded(name)
    if (name === 'halls_surfaces') addSurfaces(gltf)
    adopted.set(name, name === 'halls_surfaces' ? [] : adopt(gltf))
  }
  const key = JSON.stringify([
    room,
    room === 'home'
      ? Object.entries(s.skills).map(([i, v]) => [i, v.rank])
      : null,
    room === 'portal'
      ? [
          team(s).map(({ type, gear, hp }) => [
            type,
            gear,
            s.fight?.camp && hp > 0,
          ]),
          s.fight?.foe,
          s.fight?.wave,
          s.fight?.camp,
        ]
      : null,
  ])
  if (key !== signature) {
    const old = belongings.length
    stage.traverse((o) => {
      if (o.isLight || o.isInstancedMesh) o.dispose()
      // People and monsters bring bones of their own, which live in a texture.
      o.skeleton?.dispose()
    })
    build()
    wait(all)
    fresh = true
    const own = ++builds
    // Compiling comes before disposing, because both scenes may use the same shader.
    prime(stage, camera).then(() => {
      if (own !== builds) return
      fresh = false
      rest()
      if (own === 1) begin()
      arrive()
      // Whoever is for hire comes next.
      if (room === 'portal' && !s.fight) for (const name of s.offers[s.dungeon].flatMap(kit)) load(name).catch(() => {})
    })
    for (const thing of belongings.splice(0, old)) thing.dispose()
    // The party stays loaded, and so does whoever waits for a portrait.
    const near = [...team(s).map((m) => files(outfitFor(m))), ...[...posing].map((id) => kit(JSON.parse(id)))].flat()
    for (const name of keep([...all, ...near])) {
      forget(adopted.get(name) || [])
      adopted.delete(name)
    }
    signature = key
  }
  if (lastTurn !== s.fight?.turn) {
    view.turn = performance.now() / 1000
    lastTurn = s.fight?.turn
  }
  view.focus = panel === 'talk' || panel === 'gear' ? targets[npc] : null
  for (const l of labels) l.el = document.querySelector(l.selector)
  paintCards()
  if (!fresh) arrive()
}
// Runs once, when the first place is on screen.
function begin() {
  renderer.setAnimationLoop(frame)
  const idle = window.requestIdleCallback || ((f) => setTimeout(f, 1500))
  idle(() => warm([...Object.values(needs).flat(), ...everyone, 'gear']))
}
export function display(room, s, panel, npc) {
  view.current = { room, s, panel, npc }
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
  if (!ready || !view.current) return
  pick.setFromCamera(pointer, camera)
  let obj = pick.intersectObjects(targets, true)[0]?.object
  while (obj && !obj.userData.selector) obj = obj.parent
  // A figure only answers while its button is there. It still covers whoever is
  // behind it, so that a click never reaches the wrong one.
  view.hover = obj && document.querySelector(obj.userData.selector) ? obj : null
  canvas.style.cursor = view.hover ? 'pointer' : 'grab'
}
canvas.addEventListener('pointerdown', (e) => {
  if (e.button !== 0) return
  move(e)
  // Figures move during a fight, so the one under the press counts.
  const on = view.hover?.userData.selector
  drag = { x: e.clientX, y: e.clientY, yaw, pitch, on }
  canvas.setPointerCapture(e.pointerId)
})
canvas.addEventListener('pointermove', move)
canvas.addEventListener('pointercancel', () => (drag = null))
canvas.addEventListener('pointerup', (e) => {
  if (e.button !== 0) return
  const slack = e.pointerType === 'touch' ? 14 : 6
  // A click beside everyone closes a panel that leaves the scene in reach.
  if (drag && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < slack)
    document.querySelector(drag.on || '.shade')?.click()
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
function fit() {
  camera.aspect = innerWidth / innerHeight
  camera.updateProjectionMatrix()
  resize()
}
let target = new T.Vector3(0, 1.37, 0)
let previous = 0
function frame(ms) {
  if (!pace(ms, ms - previous, fresh || !view.current)) return
  const alpha = 1 - Math.exp(-Math.min(120, ms - previous) * 0.006)
  previous = ms
  const t = (ms - since) * 0.001
  if (!view.current || fresh) return
  const { room, s } = view.current
  const counter = room === 'auction' || room === 'market',
    home = room === 'home'
  const h =
    room === 'auction'
      ? 1.7
      : counter
        ? 1.46
        : home
          ? 1.09
          : room === 'portal'
            ? 1.47
            : 1.72
  const radius =
    (room === 'market'
      ? 5.2
      : counter
        ? 5.1
        : home
          ? 6.243
          : room === 'portal'
            ? 6.68
            : 6.35) *
    zoom *
    Math.max(1, 1.61 / camera.aspect)
  const a = yaw + pointer.x * 0.032
  // Scenes that direct the camera add this to their own view.
  view.orbit = { yaw: a, pitch, zoom }
  const high =
    Math.min(
      (counter ? 1.704 : home ? 3.17 : 2.186) + pitch * Math.min(radius, 6),
      // The camera stays under the beams of the workshop.
      home ? 3.8 : 9,
    )
  const center = view.focus ? view.focus.position.x + 0.716 : 0
  camera.position.lerp(
    new T.Vector3(
      center * 0.69 + Math.sin(a) * radius,
      high + 0.014 * Math.sin(t * 0.88),
      Math.cos(a) * radius * (view.focus ? 0.79 : 1),
    ),
    alpha,
  )
  target.lerp(
    new T.Vector3(center, view.focus ? 1.55 : h + pointer.y * 0.038, 0),
    alpha,
  )
  for (const update of updates) update(t)
  if (view.camera) {
    camera.position.copy(view.camera.eye)
    target.copy(view.camera.look)
  }
  const fov = view.camera?.fov || 36
  if (camera.fov !== fov) {
    camera.fov = fov
    camera.updateProjectionMatrix()
  }
  camera.lookAt(target)
  camera.updateMatrixWorld()
  veil.style.opacity = view.veil
  for (const { el, rig, height } of labels) {
    if (!el) continue
    const p = rig.localToWorld(new T.Vector3(0, height, 0)).project(camera)
    el.style.left =
      Math.round((clamp((p.x + 1) * 50, 7, 93) * innerWidth) / 100) + 'px'
    el.style.top =
      Math.round((clamp((1 - p.y) * 50, 13, 82) * innerHeight) / 100) + 'px'
    el.classList.toggle('lit', rig === view.hover)
  }
  paintNext()
  draw(stage, camera, view.look, room === 'portal')
}
async function start() {
  renderer = createRenderer(canvas)
  fit()
  addEventListener('resize', fit)
  onLevel(sizeShadows)
  document.addEventListener('visibilitychange', () => document.hidden || wind())
  // A new graphics card knows nothing, so the place is built as on arrival.
  onReturn(() => {
    reload()
    renew()
    adopted.clear()
    easel.clear()
    posing.clear()
    signature = null
    // Whatever is on the stage has lost its pictures, so the last frame stays.
    fresh = true
    sync()
  })
  camera.position.set(0, 2, 5)
  ready = true
  sync()
}
start().catch((error) => {
  console.error(error)
  status.textContent =
    '3D unavailable. Enable WebGL 2 and reload. You can still use the location controls.'
  document.body.classList.add('fallback')
})
