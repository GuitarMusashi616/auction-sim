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
  pane,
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
import { compose, frame as framing, lens, orbit, refresh, reshape, settleNow, spread } from './framing.js'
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
  lastTurn,
  turned = false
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
// The renderer sorts by the middle of each mesh. For meshes with bones it would pose
// every corner to find that, although people are never left out of a picture. The order
// of solid things changes nothing on screen.
function outline(root) {
  root.traverse((o) => {
    if (o.isSkinnedMesh && !o.frustumCulled && !o.material.transparent) o.boundingSphere ??= new T.Sphere(new T.Vector3(0, 1, 0), 1)
  })
}
function build() {
  const { room, s } = view.current
  wind()
  stage.clear()
  updates.length = labels.length = targets.length = 0
  yaw = pitch = 0
  zoom = 1
  view.hover = view.camera = view.arrange = view.shot = null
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
  view.arrange?.(framing.tall)
  settleNow()
  outline(stage)
  // Folding keeps furniture where it is, so everything has to be in its place by now.
  if (handheld) fold(stage)
  sizeShadows()
}
// Render character cards from the same meshes as the fighting party.
const portraits = new Map()
const kit = (m) => [...files(outfitFor(m)), 'gear']
const posing = new Set()
// What each canvas on the page shows.
const painted = new WeakMap()
// Cards whose models are here, waiting to be painted. Each takes a few frames, so that none of them stutters.
const easel = new Map()
function paintCards() {
  for (const el of document.querySelectorAll('[data-hero]')) {
    const id = el.dataset.hero,
      copy = portraits.get(id)
    if (copy) {
      if (painted.get(el) !== copy) el.getContext('2d').drawImage(copy, 0, 0)
      painted.set(el, copy)
    } else if (!posing.has(id)) {
      posing.add(id)
      Promise.all(kit(JSON.parse(id)).map(load)).then(
        () => easel.set(id, null),
        () => posing.delete(id),
      )
    }
  }
}
// Shaders whose inputs are known. Asking for them makes the page wait for the graphics
// card, so new ones are asked a few at a time. Returns true once all are known.
const met = new WeakSet()
function meet() {
  const from = performance.now()
  for (const program of renderer.info.programs) {
    if (met.has(program)) continue
    if (performance.now() - from > 5) return false
    program.getUniforms()
    program.getAttributes()
    met.add(program)
  }
  return true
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
  outline(card)
  const textures = new Set()
  card.traverse(({ material }) => {
    for (const t of Object.values(material ?? {})) if (t?.isTexture && t.image) textures.add(t)
  })
  return { card, cam, textures: [...textures] }
}
// Paints one waiting card at most. It uses a corner of the screen, which the scene
// covers right after. Returns true after a step that leaves the screen alone but takes
// long enough on a phone to do without drawing the scene as well.
function paintNext() {
  const [id, posed] = easel.entries().next().value || []
  if (!id) return
  if (!posed) return !!easel.set(id, pose(id))
  if (!posed.ready) {
    renderer.compile(posed.card, posed.cam)
    posed.ready = true
    return true
  }
  if (!compiled()) return
  if (handheld) {
    const from = performance.now()
    if (!meet()) return true
    while (posed.textures.length) {
      renderer.initTexture(posed.textures.pop())
      if (performance.now() - from > 5) return true
    }
  }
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
  // Nameplates have no size until now.
  gaugePlates()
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
    const own = ++builds,
      past = belongings.splice(0, old)
    // Building and compiling each take long on a phone, so the page gets to breathe in
    // between. Compiling comes before disposing, because both scenes may use the same
    // shader.
    const compile = () => {
      const done = own === builds && prime(stage, camera)
      for (const thing of past) thing.dispose()
      if (!done) return
      // The party stays loaded, and so does whoever waits for a portrait.
      const near = [...team(s).map((m) => files(outfitFor(m))), ...[...posing].map((id) => kit(JSON.parse(id)))].flat()
      for (const name of keep([...all, ...near])) {
        forget(adopted.get(name) || [])
        adopted.delete(name)
      }
      return done
    }
    new Promise((next) => setTimeout(() => next(compile()))).then(async () => {
      while (own === builds && !meet()) await new Promise((done) => setTimeout(done))
      if (own !== builds) return
      fresh = false
      rest()
      if (own === 1) begin()
      arrive()
      foresee(view.current)
      // Whoever is for hire comes next.
      if (room === 'portal' && !s.fight) greet(s.offers[s.dungeon].flatMap(kit))
    })
    signature = key
  }
  if (lastTurn !== s.fight?.turn) {
    view.turn = performance.now() / 1000
    lastTurn = s.fight?.turn
  }
  view.focus = panel === 'talk' || panel === 'gear' ? targets[npc] : null
  for (const l of labels) l.el = document.querySelector(l.selector)
  refresh()
  paintCards()
  if (!fresh) arrive()
}
// Loads files one by one, because unpacking several at once would hold up the scene.
async function greet(names) {
  for (const name of names) await load(name).catch(() => {})
}
// Runs once, when the first place is on screen.
function begin() {
  renderer.setAnimationLoop(frame)
  if (!handheld) idle(() => warm([...Object.values(needs).flat(), ...everyone, 'gear']))
}
const idle = window.requestIdleCallback || ((f) => setTimeout(f, 1500))
// Phones pay for what they load, so they fetch no more than the place that most players
// go to next, after a while in the present one.
const onward = { auction: 'trainers', trainers: 'home', masters: 'home', home: 'market', market: 'portal' }
let leaving
function foresee({ room, s }) {
  clearTimeout(leaving)
  const { saveData, effectiveType = '4g' } = navigator.connection || {}
  if (!handheld || saveData || effectiveType !== '4g') return
  const next = onward[room]
  const names = next
    ? [...needs[next], ...staff(next)]
    : // Whoever has hired somebody means to go.
      room === 'portal' && !s.fight && team(s).length
      ? [...areas[s.dungeon].needs, file(s.dungeon)]
      : []
  leaving = setTimeout(() => idle(() => warm(names)), 6000)
}
export function display(room, s, panel, npc) {
  view.current = { room, s, panel, npc }
  sync()
}
// Fingers and mouse buttons on the canvas, by pointer.
const touching = new Map()
let pinch, lastTap, resting
const aim = (e) =>
  pointer.set(
    (e.clientX / innerWidth) * 2 - 1,
    1 - (e.clientY / innerHeight) * 2,
  )
function move(e) {
  const finger = touching.get(e.pointerId)
  if (finger) Object.assign(finger, { x: e.clientX, y: e.clientY })
  if (pinch) {
    zoom = clamp((pinch.zoom * pinch.gap) / Math.max(1, spreadOf()), 0.66, 1.31)
    return
  }
  // Other fingers wait for their turn.
  if (drag && drag.id !== e.pointerId) return
  aim(e)
  if (drag) {
    drag.far = Math.max(drag.far, Math.hypot(e.clientX - drag.x, e.clientY - drag.y))
    // A swipe across a phone turns as far as one across a window.
    const pace = e.pointerType === 'mouse' ? 1 : Math.max(0.7, 380 / Math.min(innerWidth, innerHeight * 1.2))
    yaw = clamp(drag.yaw + (drag.x - e.clientX) * 0.003 * pace, -0.49, 0.49)
    pitch = clamp(drag.pitch + (e.clientY - drag.y) * 0.002 * pace, -0.17, 0.43)
    return
  }
  if (!ready || !view.current) return
  pick.setFromCamera(pointer, camera)
  let obj = pick.intersectObjects(targets, true)[0]?.object
  while (obj && !obj.userData.selector) obj = obj.parent
  // A finger covers more than a point.
  if (!obj && e.pointerType === 'touch') obj = nearest(e.clientX, e.clientY)
  // A figure only answers while its button is there. It still covers whoever is
  // behind it, so that a click never reaches the wrong one.
  view.hover = obj && document.querySelector(obj.userData.selector) ? obj : null
  canvas.style.cursor = view.hover ? 'pointer' : 'grab'
}
// The figure closest to a point on the screen, if a finger there would touch it.
function nearest(x, y) {
  let best = null,
    least = 24
  for (const rig of targets) {
    if (!rig.visible || !document.querySelector(rig.userData.selector)) continue
    const [low, high] = [0, rig.userData.tall].map((h) => {
      spot.set(0, h, 0).applyMatrix4(rig.matrixWorld).project(camera)
      return { x: (spot.x + 1) * 0.5 * innerWidth, y: (1 - spot.y) * 0.5 * innerHeight }
    })
    const tall = Math.max(1, low.y - high.y),
      k = clamp((low.y - y) / tall, 0, 1)
    // People are about a third as wide as they are tall.
    const side = Math.max(0, Math.abs(x - (low.x + (high.x - low.x) * k)) - tall * 0.16)
    const off = Math.hypot(side, y - (low.y - tall * k))
    if (off < least) [best, least] = [rig, off]
  }
  return best
}
function spreadOf() {
  const [a, b] = touching.values()
  return Math.hypot(a.x - b.x, a.y - b.y)
}
const grip = (id, { x, y }, on) => ({ id, x, y, yaw, pitch, on, far: 0 })
function press(e) {
  if (e.button !== 0 || touching.size > 1) return
  resting = false
  if (!touching.size) move(e)
  touching.set(e.pointerId, { x: e.clientX, y: e.clientY })
  if (e.currentTarget === canvas) canvas.setPointerCapture(e.pointerId)
  if (touching.size > 1) {
    pinch = { gap: Math.max(1, spreadOf()), zoom }
    drag = view.hover = null
    return
  }
  // Figures move during a fight, so the one under the press counts.
  drag = { ...grip(e.pointerId, touching.get(e.pointerId), view.hover?.userData.selector), at: e.timeStamp }
}
canvas.addEventListener('pointerdown', press)
canvas.addEventListener('pointermove', (e) => {
  // Without a finger on the canvas, only a mouse points at anything.
  if (e.pointerType !== 'touch' || touching.has(e.pointerId)) move(e)
})
function lift(e) {
  if (!touching.delete(e.pointerId)) return
  const held = drag
  drag = pinch = null
  // The finger that stays goes on turning from where it is, and is no tap any more.
  for (const [id, at] of touching) drag = { ...grip(id, at), far: Infinity }
  if (e.pointerType === 'touch' && !touching.size) {
    view.hover = null
    resting = true
  }
  return held
}
const reset = () => {
  yaw = pitch = 0
  zoom = 1
}
canvas.addEventListener('pointercancel', lift)
// Nameplates cover much of a small screen, so fingers may turn and zoom from there as
// well. A tap remains a click on the button.
const plates = document.querySelector('main')
plates.addEventListener('pointerdown', (e) => {
  if (e.pointerType === 'touch' && e.target.closest('.person, .benches button')) press(e)
})
plates.addEventListener('pointermove', (e) => touching.has(e.pointerId) && move(e))
for (const name of ['pointerup', 'pointercancel']) plates.addEventListener(name, lift)
canvas.addEventListener('pointerup', (e) => {
  if (e.button !== 0) return
  const held = lift(e)
  if (!held) return
  const touch = e.pointerType === 'touch',
    // When it happened, not when a busy page came around to it.
    now = e.timeStamp
  const far = touch ? held.far : Math.hypot(e.clientX - held.x, e.clientY - held.y)
  // Holding a finger down does nothing here.
  if (far >= (touch ? 14 : 6) || (touch && now - held.at > 450)) return (lastTap = null)
  if (touch && !held.on) {
    if (lastTap && now - lastTap.at < 320 && Math.hypot(held.x - lastTap.x, held.y - lastTap.y) < 40) {
      reset()
      return (lastTap = null)
    }
    lastTap = { x: held.x, y: held.y, at: now }
  } else lastTap = null
  // A click beside everyone closes a panel that leaves the scene in reach.
  document.querySelector(held.on || '.shade')?.click()
})
// The browser would send a click of its own after this, right into a panel that a tap
// has just opened.
canvas.addEventListener('touchend', (e) => e.preventDefault(), { passive: false })
// Only a real right click goes back.
canvas.addEventListener('contextmenu', (e) => {
  if (e.pointerType !== 'touch') return
  e.preventDefault()
  e.stopPropagation()
})
canvas.addEventListener(
  'wheel',
  (e) => {
    zoom = clamp(zoom + e.deltaY * 0.0007, 0.66, 1.31)
    e.preventDefault()
  },
  { passive: false },
)
canvas.addEventListener('dblclick', reset)
// While a phone turns, its browser may report a passing size and never correct it.
let fitted,
  unsure = 0
function fit() {
  pane.w = innerWidth
  pane.h = innerHeight
  shown = 0
  fitted = pane.w + 'x' + pane.h
  const { on, tall } = framing
  reshape()
  if (framing.tall !== tall && view.arrange) {
    view.arrange(framing.tall)
    if (handheld) fold(stage)
  }
  // Turning a phone shows the new view at once.
  turned ||= on || framing.on
  if (!framing.on) {
    camera.clearViewOffset()
    for (const { el } of labels) if (el) el.style.visibility = ''
  }
  camera.aspect = pane.w / pane.h
  camera.updateProjectionMatrix()
  resize()
  gaugePlates()
}
// The size of each nameplate on a phone, read only when it may have changed.
function gaugePlates() {
  if (!framing.on) return
  for (const l of labels) {
    if (!l.el) continue
    l.wide = l.el.offsetWidth
    l.tall = Math.max(44, l.el.offsetHeight)
  }
}
// On phones someone who is talking gets the space that the panel leaves free.
let close
function closeUp(rig) {
  if (close?.rig === rig && close.shot === view.shot) return close
  const { eye, look, roof } = view.shot,
    { x, z } = rig.position
  return (close = {
    rig,
    shot: view.shot,
    eye: new T.Vector3(x * 0.8, eye.y * 0.6 + 0.8, eye.z * 0.85),
    look: new T.Vector3(x, look.y, z),
    roof,
    close: 1.6,
    head: 6,
    cast: [{ at: rig.position, wide: 1, low: 0.95, high: rig.userData.tall * rig.scale.y - 0.12 }],
  })
}
const spot = new T.Vector3()
let target = new T.Vector3(0, 1.37, 0)
let previous = 0,
  shown = 0
function frame(ms) {
  // Behind a panel that hides everything, one picture a second is enough.
  const quiet = view.covered || fresh || !view.current
  if (view.covered && !fresh && !easel.size && ms - shown < 1000) {
    pace(ms, 0, true)
    previous = ms
    return
  }
  if (!pace(ms, ms - previous, quiet)) return
  shown = ms
  let alpha = 1 - Math.exp(-Math.min(120, ms - previous) * 0.006)
  previous = ms
  if (ms < unsure && fitted !== innerWidth + 'x' + innerHeight) fit()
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
  if (resting) {
    pointer.multiplyScalar(1 - alpha)
    resting = pointer.lengthSq() > 1e-6
  }
  const shot = framing.on && (view.focus ? closeUp(view.focus) : view.shot)
  if (shot) compose(shot, alpha)
  if (turned) alpha = 1
  turned = false
  const high =
    Math.min(
      (counter ? 1.704 : home ? 3.17 : 2.186) + pitch * Math.min(radius, 6),
      // The camera stays under the beams of the workshop.
      home ? 3.8 : 9,
    )
  const center = view.focus ? view.focus.position.x + 0.716 : 0
  const seat = shot && orbit(shot)
  if (seat) seat.eye.y += 0.014 * Math.sin(t * 0.88)
  camera.position.lerp(
    seat?.eye || new T.Vector3(
      center * 0.69 + Math.sin(a) * radius,
      high + 0.014 * Math.sin(t * 0.88),
      Math.cos(a) * radius * (view.focus ? 0.79 : 1),
    ),
    alpha,
  )
  target.lerp(
    seat?.look || new T.Vector3(center, view.focus ? 1.55 : h + pointer.y * 0.038, 0),
    alpha,
  )
  for (const update of updates) update(t)
  if (view.camera) {
    camera.position.copy(view.camera.eye)
    target.copy(view.camera.look)
  }
  const fov = view.camera?.fov || 36
  if (shot) lens(camera, view.camera?.lens)
  else if (camera.fov !== fov) {
    camera.fov = fov
    camera.updateProjectionMatrix()
  }
  camera.lookAt(target)
  camera.updateMatrixWorld()
  veil.style.opacity = view.veil
  if (shot) namePlates()
  else for (const { el, rig, height } of labels) {
    if (!el) continue
    const p = rig.localToWorld(new T.Vector3(0, height, 0)).project(camera)
    el.style.left =
      Math.round((clamp((p.x + 1) * 50, 7, 93) * pane.w) / 100) + 'px'
    el.style.top =
      Math.round((clamp((1 - p.y) * 50, 13, 82) * pane.h) / 100) + 'px'
    el.classList.toggle('lit', rig === view.hover)
  }
  // Frames left out for a portrait say nothing about the speed of the phone.
  if (paintNext() && handheld) return rest(400)
  draw(stage, camera, view.look, room === 'portal')
}
// Nameplates on a phone keep out of each other's way.
function namePlates() {
  // Whoever is talking has the free space to themselves. The plates stay where they are,
  // because one beyond the edge would make a phone widen the whole page.
  for (const { el } of labels) if (el) el.style.visibility = view.focus ? 'hidden' : ''
  if (view.focus) return
  for (const l of labels) {
    spot.set(0, l.height, 0).applyMatrix4(l.rig.matrixWorld).project(camera)
    l.x = (spot.x + 1) * 0.5 * pane.w
    l.y = (1 - spot.y) * 0.5 * pane.h
  }
  spread(labels)
  for (const { el, rig, x, y } of labels) {
    if (!el) continue
    el.style.left = Math.round(x) + 'px'
    el.style.top = Math.round(y) + 'px'
    el.classList.toggle('lit', rig === view.hover)
  }
}
async function start() {
  renderer = createRenderer(canvas)
  fit()
  addEventListener('resize', () => {
    unsure = performance.now() + 2000
    fit()
  })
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
