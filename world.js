// One WebGL context for the whole campaign: camera, input and the frame loop.
import * as T from './assets/engine.js'
import { team } from './party.js'
import { areas } from './arenas.js'
import { load, loaded } from './load.js'
import { gnomeHead, unpack } from './geometry.js'
import { glow, library, put, stage } from './models.js'
import { clamp, labels, light, pointer, targets, updates, view } from './scene.js'
import { figure, loadPeople } from './figures.js'
import { interior } from './halls.js'
import { fight } from './battle.js'
import { portalHall } from './portal.js'
import { outfitFor } from './wardrobe.js'
const canvas = document.querySelector('#viewport')
const camera = new T.PerspectiveCamera(36, 1, 0.25, 55)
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
function build() {
  const { room, s } = view.current
  stage.clear()
  updates.length = labels.length = targets.length = 0
  yaw = pitch = 0
  zoom = 1
  view.hover = view.camera = null
  view.veil = 0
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
  if (!outside) interior(room, s)
  else if (s.fight) fight(s)
  else portalHall(s)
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
      const { rig: bust, height } = figure(outfitFor(JSON.parse(id)), { root: card })
      updates.splice(before)
      bust.rotation.y = 0.38
      // Short and tall heroes fill their cards alike.
      const k = height / 1.85
      cam.position.set(0, 1.43 * k, 3.64 * k)
      cam.lookAt(0, 1.02 * k, 0)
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
// Model files the current scene uses beyond the shared ones.
const needed = ({ room, s }) =>
  room === 'portal' && s.fight ? areas[s.dungeon].needs : []
function sync() {
  if (!ready) return
  const { room, s, panel, npc } = view.current
  const missing = needed(view.current).filter((name) => !loaded(name))
  if (missing.length) {
    status.textContent = 'Travelling…'
    status.hidden = false
    Promise.all(missing.map(load)).then(sync, (error) => {
      console.error(error)
      status.textContent = 'This place did not load. Reload to try again.'
    })
    return
  }
  status.hidden = true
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
    stage.traverse((o) => {
      if (o.isLight) o.dispose()
    })
    build()
    signature = key
  }
  if (lastTurn !== s.fight?.turn) {
    view.turn = performance.now() / 1000
    lastTurn = s.fight?.turn
  }
  view.focus = panel === 'talk' ? targets[npc] : null
  for (const l of labels) l.el = document.querySelector(l.selector)
  paintCards()
  document.body.classList.add('ready')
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
  view.hover = obj
  canvas.style.cursor = view.hover ? 'pointer' : 'grab'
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
  if (drag && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6 && view.hover)
    document.querySelector(view.hover.userData.selector)?.click()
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
  if (!view.current) return
  const { room, s } = view.current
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
  await Promise.all([
    loadPeople(),
    ...['actors', 'halls', 'props', 'decor'].map(async (id) =>
      unpack(await load(id), library),
    ),
  ])
  library.gnome = gnomeHead(library.gob)
  library.gnomeEyes = library.tinkerEyes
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
