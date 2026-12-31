// How the picture is framed on phones, upright and sideways. The camera stays where a
// place wants it. Its focal length and the point it is centered on are chosen so that the
// people fill the space that header, docks and panels leave free. Computers do not
// use any of this.
import * as T from './assets/engine.js'
import { handheld } from './device.js'
import { clamp, pane, view } from './scene.js'
// On is whether this window needs it, and tall whether people regroup to stand closer.
// Focal, x and y are in pixels and describe the lens in use.
export const frame = { on: false, tall: false, focal: 0, x: 0, y: 0 }
const goal = { focal: 0, x: 0, y: 0 }
// What covers the picture, as [left, top, right, bottom].
export const covers = []
let stale = true,
  jump = true,
  calmAt = 0,
  known,
  solved
export const refresh = () => (stale = true)
// The next picture takes its place at once instead of gliding there.
export const settleNow = () => (stale = jump = true)
export function reshape() {
  const aspect = pane.w / pane.h
  frame.on = handheld && (aspect < 1.2 || pane.h < 500)
  frame.tall = handheld && aspect < 0.85
  settleNow()
}
const watched = new Set()
const watcher = globalThis.ResizeObserver && new ResizeObserver(refresh)
// Panels that slide in are measured again once they have arrived.
for (const name of ['animationend', 'transitionend'])
  addEventListener(name, (e) => e.target.matches?.('.window, aside, header, nav, .dock, .arena, .arena *') && refresh())
function measure() {
  covers.length = 0
  // Hidden parts keep their place while the party walks through the portal, except for
  // the bar, which never shows during a run.
  const found = document.querySelectorAll('header > *, body:not(.fighting) nav, .dock, .benches, .arena > *')
  const panels = view.focus ? document.querySelectorAll('.window, aside:not([hidden])') : []
  for (const el of watched)
    if (!el.isConnected) {
      watcher?.unobserve(el)
      watched.delete(el)
    }
  for (const el of [...found, ...panels]) {
    if (!watched.has(el)) {
      watched.add(el)
      watcher?.observe(el)
    }
    const r = el.getBoundingClientRect()
    if (r.width && r.height && r.bottom > 0 && r.top < pane.h)
      covers.push([r.left, r.top, r.right, r.bottom])
  }
}
const eyes = new T.PerspectiveCamera(),
  point = new T.Vector3()
// Everyone as the camera sees them: left, top, right and bottom for a focal length of 1.
function outline(eye, look, cast) {
  eyes.position.copy(eye)
  eyes.lookAt(look)
  eyes.updateMatrixWorld()
  return cast.map(({ at, wide, low, high }) => {
    const box = [Infinity, Infinity, -Infinity, -Infinity]
    for (const y of [low, high])
      for (const side of [-1, 1]) {
        point.set(at.x + (side * wide) / 2, at.y + y, at.z).applyMatrix4(eyes.matrixWorldInverse)
        const u = point.x / -point.z,
          v = point.y / point.z
        box[0] = Math.min(box[0], u)
        box[1] = Math.min(box[1], v)
        box[2] = Math.max(box[2], u)
        box[3] = Math.max(box[3], v)
      }
    return box
  })
}
// Where the lens may be centered so that nobody is covered or cut off.
function places(boxes, focal, head) {
  const w = pane.w,
    h = pane.h,
    edge = 5,
    list = []
  const left = Math.min(...boxes.map((b) => b[0])) * focal,
    right = Math.max(...boxes.map((b) => b[2])) * focal
  const top = Math.min(...boxes.map((b) => b[1])) * focal - head,
    bottom = Math.max(...boxes.map((b) => b[3])) * focal
  const wide = w - 2 * edge - (right - left),
    high = h - 2 * edge - (bottom - top)
  if (wide < 0 || high < 0) return list
  for (let i = 0; i <= 8; i++)
    for (let k = 0; k <= 24; k++) {
      const x = edge - left + (wide * i) / 8,
        y = edge - top + (high * k) / 24
      const clear = boxes.every((b) =>
        covers.every(
          (c) =>
            x + b[2] * focal <= c[0] ||
            x + b[0] * focal >= c[2] ||
            y + b[3] * focal <= c[1] ||
            y + b[1] * focal - head >= c[3],
        ),
      )
      if (clear) list.push([x, y])
    }
  return list
}
// Finds the longest lens that shows the whole cast. Head is the room for a nameplate.
function solve({ eye, look, cast, head = 0, close = 1 }) {
  const boxes = outline(eye, look, cast)
  const far = eye.distanceTo(look)
  // Nobody comes closer than about three meters of view.
  let most = (Math.min(pane.w, pane.h * 0.95) * far * close) / 2.9,
    least = most * 0.2,
    found = places(boxes, least, head)
  if (!found.length) return
  for (let i = 0; i < 11; i++) {
    const focal = (least + most) / 2,
      list = places(boxes, focal, head)
    if (list.length) {
      least = focal
      found = list
    } else most = focal
  }
  // A slightly smaller picture is better than one far off to a side.
  const middle = (Math.min(...boxes.map((b) => b[0])) + Math.max(...boxes.map((b) => b[2]))) / 2
  let best,
    top = -Infinity
  for (const share of [1, 0.93, 0.86, 0.8]) {
    const focal = least * share,
      list = share === 1 ? found : places(boxes, focal, head)
    const y = list.reduce((sum, p) => sum + p[1], 0) / list.length
    for (const p of list) {
      const off = Math.abs(p[0] + middle * focal - pane.w / 2) / pane.w
      const score = share - 0.9 * off - (0.4 * Math.abs(p[1] - y)) / pane.h
      if (score > top) {
        top = score
        best = { focal, x: p[0], y: p[1] }
      }
    }
  }
  return best
}
// Measures and solves again if anything changed, then glides toward the result. Returns
// true when the camera has to jump as well.
export function compose(shot, alpha) {
  if (stale) {
    stale = false
    measure()
    const next = [covers, pane.w, pane.h].join()
    if (jump || shot !== solved || next !== known) {
      known = next
      solved = shot
      // Without any room, such as behind a panel that covers everything, the last view stays.
      const found = solve(shot)
      if (found) Object.assign(goal, found)
      else if (!goal.focal) Object.assign(goal, { focal: pane.w * 1.4, x: pane.w / 2, y: pane.h / 2 })
    }
  }
  // The page may take a few frames to settle into its new shape.
  if (jump) calmAt = performance.now() + 500
  const k = performance.now() < calmAt ? 1 : alpha
  for (const key of ['focal', 'x', 'y']) frame[key] += (goal[key] - frame[key]) * k
  const now = jump
  jump = false
  return now
}
// The view of a shot after the player has turned it.
export function orbit({ eye, look, roof = 9 }) {
  const { yaw, pitch } = view.orbit
  const from = eye.clone().sub(look).applyAxisAngle(up, yaw).add(look)
  from.y = clamp(from.y + pitch * 6, 0.5, roof)
  return { eye: from, look: look.clone() }
}
const up = new T.Vector3(0, 1, 0)
// Gives a camera the lens. Free from 0 to 1 brings its center back to the middle of the
// screen, and longer multiplies the focal length.
export function lens(camera, { free = 0, longer = 1 } = {}) {
  const w = pane.w,
    h = pane.h
  camera.aspect = w / h
  camera.fov = T.MathUtils.radToDeg(2 * Math.atan(h / 2 / ((frame.focal * longer) / view.orbit.zoom)))
  camera.setViewOffset(w, h, (w / 2 - frame.x) * (1 - free), (h / 2 - frame.y) * (1 - free), w, h)
}
// The lowest edge of whatever covers the picture above a point.
export function under(x, y, half) {
  let edge = 0
  for (const c of covers)
    if (c[0] < x + half && c[2] > x - half && (c[1] + c[3]) / 2 < Math.max(y, pane.h * 0.3)) edge = Math.max(edge, c[3])
  return edge
}
// Moves nameplates apart that would overlap and keeps them on the screen. Each has the
// middle of its lower edge at x and y. A finger needs 44 pixels.
export function spread(plates) {
  const gap = 4
  // Sideways, the bar with the places stands at the left edge.
  const west = Math.max(0, ...covers.filter((c) => c[0] < 1 && c[3] - c[1] > pane.h * 0.9 && c[2] < pane.w / 2).map((c) => c[2]))
  for (let round = 0; round < 10; round++) {
    for (let i = 0; i < plates.length; i++)
      for (let k = i + 1; k < plates.length; k++) {
        const a = plates[i],
          b = plates[k]
        if (!a.el || !b.el) continue
        const x = (a.wide + b.wide) / 2 + gap - Math.abs(a.x - b.x)
        const upper = a.y - a.tall / 2 <= b.y - b.tall / 2 ? a : b,
          lower = upper === a ? b : a
        const y = lower.tall + gap - (lower.y - upper.y)
        if (x <= 0 || y <= 0) continue
        if (x < y) {
          const way = a.x <= b.x ? 0.5 : -0.5
          a.x -= x * way
          b.x += x * way
        } else {
          upper.y -= y / 2
          lower.y += y / 2
        }
      }
    for (const p of plates) {
      if (!p.el) continue
      p.x = clamp(p.x, west + p.wide / 2 + 4, pane.w - p.wide / 2 - 4)
      p.y = clamp(p.y, under(p.x, p.y, p.wide / 2) + p.tall + 2, pane.h - 4)
    }
  }
}
