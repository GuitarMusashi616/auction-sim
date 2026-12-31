// How every attack looks. A move is called once a frame with the seconds since
// its turn began. It draws its effects and fills in a pose: the distance from the
// attacker's place and, for models without clips, how the body bends. Contact
// moments come from playback.js.
import * as T from './assets/engine.js'
import { V, bell, calm, clamp, ease, flash, fx, rnd, rush, seg, warmers } from './effects.js'
import { group, once } from './models.js'
const steel = 0xffe2b0
export const pose = () => ({
  x: 0,
  y: 0,
  z: 0,
  spin: 0,
  lean: 0,
  roll: 0,
  arm: 0,
  off: 0,
  chop: 0,
  squash: 0,
  show: true,
})
// A blow stops for a moment when it lands. Time catches up afterwards.
const held = (t, at, long = 0.07) =>
  calm() || t < at ? t : t < at + long ? at : t < at + long * 3 ? at + (t - at - long) * 1.5 : t
const aims = ({ u, foe }) => V(foe.home.x - u.home.x, 0, foe.home.z - u.home.z).normalize()
// Where the attacker stands to reach the target, as an offset from home.
function reach({ u, foe }, gap = 0) {
  const d = V(foe.home.x - u.home.x, 0, foe.home.z - u.home.z)
  return d.setLength(Math.max(0.2, d.length() - foe.girth - gap))
}
// Runs in, strikes and leaps back to its place.
function dash(t, c, o, { go = 0.04, land, leave = land + 0.2, back = leave + 0.26, gap = 0.62, hop = 0 }) {
  const d = reach(c, gap),
    f = rush(seg(t, go, land)) * (1 - ease(seg(t, leave, back)))
  o.x += d.x * f
  o.z += d.z * f
  o.y += hop * bell(seg(t, go, land)) + 0.32 * bell(seg(t, leave, back))
  o.lean += 0.34 * bell(seg(t, go, land + 0.1)) - 0.16 * bell(seg(t, leave, back))
  // Dust where the feet push off and where they stop.
  const from = V(c.u.home.x, 0.05, c.u.home.z)
  c.fx.puffs('off', seg(t, go, go + 0.55), {
    n: 7, at: from, aim: d.clone().normalize().multiplyScalar(-1), reach: 0.7, cone: 0.7, flat_: 0.9,
    size: 0.22, rise: 0.12, density: 0.4, shade: c.ground.shade, tint: c.ground.dust,
  })
  return { x: c.u.home.x + d.x, z: c.u.home.z + d.z }
}
// What a weapon and its enchant throw up when they hit.
export function impact(k, t, at, c, { weight = 1, tint = steel, blunt = false } = {}) {
  if (t <= 0 || c.miss) return
  const { aura, rune, ground } = c,
    way = aims(c),
    big = weight * (c.crit ? 1.35 : 1)
  c.fx.flare(k + 'star', seg(t, 0, 0.2), { at, size: 0.85 * big, tint: aura || tint, spin: rnd(c.salt) * 6, power: 3.4 })
  fx.shine(at, aura || tint, 8 * big * flash(seg(t, -0.02, 0.3)))
  c.fx.sparks(k + 'chips', seg(t, 0, 0.5), {
    n: 54, at, aim: way.clone().multiplyScalar(0.5).setY(0.35), cone: 0.75, reach: 1.5 * big, fall: 1.1,
    size: 0.021 * Math.sqrt(big), hot: 0xfff3d6, cool: tint, power: 3.2,
  })
  if (blunt)
    c.fx.puffs(k + 'thud', seg(t, 0, 0.7), {
      n: 9, at, reach: 0.65 * big, size: 0.26 * big, rise: 0.1, density: 0.45, shade: ground.shade, tint: ground.dust,
    })
  if (rune === 'fire') {
    c.fx.puffs(k + 'fire', seg(t, 0, 0.55), {
      n: 14, at, reach: 0.6 * big, size: 0.26 * big, rise: 0.6, heat: 1, hot: 0xffd890, cool: 0xff4d12, shade: 0x120c0a, tint: 0x33241d, power: 3, density: 0.8,
    })
    c.fx.sparks(k + 'embers', seg(t, 0, 1), {
      n: 34, at, reach: 1 * big, rise: 0.7, size: 0.018, streak: 0.3, hot: 0xffd9a0, cool: 0xff5a18, power: 4, twinkle: 0.7,
    })
  }
  if (rune === 'frost') {
    splinters(c, k + 'ice', t, at, 9, 0xbfe4f2, 'ice', 0.07, 1.3 * big)
    c.fx.puffs(k + 'mist', seg(t, 0, 0.9), {
      n: 9, at, reach: 0.6 * big, size: 0.3, density: 0.32, shade: 0x5d7f90, tint: 0xd8edf5,
    })
  }
  if (rune === 'poison') {
    c.fx.sparks(k + 'drops', seg(t, 0, 0.75), {
      n: 30, at, reach: 0.95 * big, aim: V(0, 0.6, 0), fall: 2.2, size: 0.03, streak: 0.5, hot: 0xd6f59a, cool: 0x5c9a22, power: 1.5,
    })
    c.fx.puffs(k + 'fumes', seg(t, 0.03, 1.1), {
      n: 7, at, reach: 0.45 * big, size: 0.32, rise: 0.25, density: 0.28, shade: 0x243312, tint: 0x86ad4a,
    })
  }
}
// Pieces fly out, land and sink away.
export function splinters(c, id, t, at, n, color, kind = 'rock', size = 0.1, far = 1.5, long = 1.1) {
  if (t <= 0 || t >= long) return
  c.fx.pieces(id, n, kind, color, (o, i) => {
    const a = i * 2.399 + c.salt,
      v = far * (0.45 + 0.7 * rnd(i + 2)),
      lift = 2.2 + 2.4 * rnd(i + 5),
      s = size * (0.5 + rnd(i + 9)) * (1 - seg(t, long - 0.3, long))
    // Up and down once, then a small second bounce.
    const air = at.y + lift * t - 7.5 * t * t
    const land = (lift + Math.sqrt(lift * lift + 30 * at.y)) / 15
    const after = Math.max(0, t - land)
    const y = t < land ? air : Math.max(0, after * 1.1 - 7.5 * after * after)
    const run = Math.min(t, land + 0.12) + Math.max(0, Math.min(t, land + 0.3) - land - 0.12) * 0.4
    o.position.set(at.x + Math.cos(a) * v * run * 1.7, Math.max(s * 0.4, y), at.z + Math.sin(a) * v * run * 1.4)
    const turn = Math.min(t, land + 0.15) * (7 + 9 * rnd(i))
    o.rotation.set(turn, a, turn * 0.6)
    o.scale.setScalar(s)
  })
}
const shaft = () => once('fxshaft', () => new T.MeshStandardMaterial({ color: 0x8a6a45, roughness: 0.75 }))
const iron = () => once('fxiron', () => new T.MeshStandardMaterial({ color: 0xb4bcc2, roughness: 0.32, metalness: 0.8 }))
function arrow() {
  const g = group(0, 0, 0)
  const add = (geometry, material, x, turn = 0) => {
    const m = new T.Mesh(geometry, material)
    m.position.x = x
    m.rotation.set(turn, 0, 0)
    m.castShadow = true
    g.add(m)
    return m
  }
  const pole = new T.CylinderGeometry(0.009, 0.009, 0.78, 6).rotateZ(Math.PI / 2)
  add(pole, shaft(), 0)
  add(new T.ConeGeometry(0.026, 0.1, 4).rotateZ(-Math.PI / 2).scale(1, 1, 0.45), iron(), 0.43)
  const vane = new T.Shape([
    new T.Vector2(-0.09, 0.008),
    new T.Vector2(0.07, 0.008),
    new T.Vector2(-0.02, 0.05),
    new T.Vector2(-0.12, 0.052),
  ])
  const feather = once('fxfeather', () => new T.MeshStandardMaterial({ color: 0xc9b79a, roughness: 0.9, side: T.DoubleSide }))
  for (const k of [0, 1, 2]) add(new T.ShapeGeometry(vane), feather, -0.29, (k * Math.PI * 2) / 3)
  return g
}
const X = V(1, 0, 0)
const lead = (o, way) => o.quaternion.setFromUnitVectors(X, way.clone().normalize())
const along = (from, to, arc = 0) => (q) => from.clone().lerp(to, q).add(V(0, arc * Math.sin(Math.PI * clamp(q, 0, 1)), 0))
// Remembers where something was let go.
const keep = (c, key, make) => (c.memo[key] ??= make())

// Orc warrior: leaps over the field and splits the ground.
function leap(t, c, o) {
  const [hit] = c.hits,
    s = held(t, hit, 0.09),
    warm = c.aura || 0xffb869
  const d = reach(c, 0.75),
    f = ease(seg(s, 0.12, hit - 0.02)) * (1 - ease(seg(s, 0.78, 1.06)))
  o.x = d.x * f
  o.z = d.z * f
  o.y = 0.95 * bell(seg(s, 0.12, hit)) + 0.4 * bell(seg(s, 0.78, 1.06))
  o.squash = 0.13 * bell(seg(s, 0, 0.17)) + 0.16 * bell(seg(s, hit - 0.01, hit + 0.3))
  const up = ease(seg(s, 0.05, 0.32)) * (1 - ease(seg(s, hit - 0.09, hit)))
  o.arm = 2.5 * up + 0.35 * bell(seg(s, hit - 0.06, 0.95))
  o.off = 2 * up
  o.chop = 1.7 * ease(seg(s, hit - 0.09, hit)) * (1 - seg(s, 0.74, 0.95))
  o.lean = -0.3 * up + 0.55 * ease(seg(s, hit - 0.1, hit)) * (1 - ease(seg(s, 0.7, 0.95)))
  const way = aims(c),
    foot = V(c.u.home.x + d.x, 0, c.u.home.z + d.z).addScaledVector(way, 0.42),
    far = foot.clone().addScaledVector(way, 2.5)
  c.fx.puffs('jump', seg(t, 0.12, 0.8), {
    n: 10, at: V(c.u.home.x, 0.05, c.u.home.z), reach: 0.75, flat_: 1, size: 0.26, density: 0.45, shade: c.ground.shade, tint: c.ground.dust,
  })
  const mid = V(foot.x - way.x * 0.75, 1.15, foot.z + 0.28)
  c.fx.slash('cut', seg(t, hit - 0.08, hit + 0.3), { at: mid, turn: [Math.PI - 0.12, 0.22, 0.5], size: 1.62, tint: warm, power: 2.6 })
  c.fx.slash('cut2', seg(t, hit - 0.06, hit + 0.24), { at: mid, turn: [Math.PI + 0.12, 0.1, 0.62], size: 1.34, tint: warm, power: 1.3, seed: 5 })
  const q = t - hit
  if (q <= 0) return
  c.fx.scar('split', seg(q, 0, 2.2), { from: foot, to: far, wide: 0.72, tint: warm, power: 3.4, seed: c.salt })
  c.fx.ring('wave', seg(q, 0, 0.55), { at: foot, size: 2.5, tint: warm, power: 0.9, seed: c.salt })
  c.fx.puffs('skirt', seg(q, 0, 1.1), {
    n: 26, at: V(foot.x, 0.08, foot.z), reach: 1.9, flat_: 1, size: 0.42, rise: 0.25, density: 0.55, shade: c.ground.shade, tint: c.ground.dust,
  })
  c.fx.puffs('spout', seg(q, 0.01, 0.8), {
    n: 14, at: foot.clone().lerp(far, 0.35), reach: 1, aim: V(0, 1.4, 0), cone: 0.6, size: 0.3, fall: 0.5, density: 0.5, shade: c.ground.shade, tint: c.ground.dust,
  })
  c.fx.sparks('grit', seg(q, 0, 0.8), {
    n: 80, at: foot, aim: way.clone().setY(1.3), cone: 0.8, reach: 2.4, fall: 2.3, size: 0.02, hot: 0xffe9c4, cool: warm, power: 2.6,
  })
  splinters(c, 'rubble', q, V(foot.x + way.x * 0.4, 0.05, foot.z), 16, c.ground.rock, 'rock', 0.12, 1.5, 1.25)
  // Slabs of the floor tilt up along the crack and settle again.
  c.fx.pieces('slabs', 14, 'rock', c.ground.rock, (m, i) => {
    const k = (i + 0.5) / 14,
      born = 0.015 + k * 0.13,
      rise = rush(seg(q, born, born + 0.09)) * (1 - ease(seg(q, 0.62 + k * 0.2, 1.05 + k * 0.2)))
    if (rise <= 0) return false
    const side = i % 2 ? 1 : -1,
      at = foot.clone().lerp(far, k * 0.92),
      size = (0.2 + 0.2 * rnd(i + 3)) * (1.1 - 0.5 * k)
    m.position.set(at.x, size * (0.95 * rise - 0.75), at.z + side * (0.13 + 0.12 * rnd(i)))
    m.rotation.set(side * (0.5 + 0.4 * rnd(i + 1)) * rise, rnd(i) * 3, 0.35 * (rnd(i + 7) - 0.5))
    m.scale.set(size * 1.15, size, size * 0.75)
  })
  fx.shine(foot.clone().setY(0.7), warm, 10 * flash(seg(q, -0.02, 0.5)))
  impact('hit', q, c.foe.chest(0.85), c, { weight: 1.5 })
}

// Troll shaman: calls lightning, which chains through the enemy while it heals.
function storm(t, c, o) {
  const [hit] = c.hits,
    s = held(t, hit),
    blue = 0x86bdf2
  const up = ease(seg(s, 0.03, 0.26)) * (1 - ease(seg(s, 0.66, 0.9)))
  const throwing = bell(seg(s, hit - 0.1, hit + 0.26))
  o.arm = 0.8 * up + 0.3 * throwing
  o.off = 1.9 * up
  o.lean = -0.16 * up + 0.3 * throwing
  o.y = 0.1 * up
  o.squash = 0.05 * bell(seg(s, 0, 0.14))
  const tip = c.u.tip()
  c.fx.sparks('draw', seg(t, 0.02, hit), { n: 46, at: tip, inward: 1, reach: 1, delay: 0.5, size: 0.017, hot: 0xffffff, cool: blue, power: 3 })
  c.fx.glow('orb', tip, 0.62 * up, blue, 1.8 * up)
  // Small arcs crawl over the staff before the strike.
  for (const k of [0, 1]) {
    const step = Math.floor(t * 22) + k * 7
    const a = rnd(step) * 6.28
    if (up > 0.3 && t < hit + 0.1)
      c.fx.bolt('crawl' + k, 0.25, { from: tip, to: tip.clone().add(V(Math.cos(a) * 0.4, (rnd(step + 3) - 0.6) * 0.8, Math.sin(a) * 0.4)), width: 0.07, branches: 1, seed: step, tint: blue, power: 2.2 * up })
  }
  const q = t - hit
  if (q <= 0) return
  const heart = c.foe.chest(0.6),
    floor = V(c.foe.home.x, 0, c.foe.home.z)
  const sky = V(c.foe.home.x + 0.7, 7.5, c.foe.home.z - 1.4)
  c.fx.bolt('sky', seg(q, 0, 0.24), { from: sky, to: V(floor.x - 0.05, 0.05, floor.z + 0.1), width: 0.34, jitter: 0.2, branches: 5, seed: c.salt, tint: blue, power: 3.4 })
  c.fx.bolt('chain', seg(q, 0.03, 0.3), { from: tip, to: heart, width: 0.2, jitter: 0.17, branches: 3, seed: c.salt + 3, tint: blue, power: 3 })
  // The charge keeps jumping between the body and the ground.
  for (let i = 0; i < 4; i++) {
    const a = i * 1.9 + c.salt,
      r = c.foe.girth * 0.85
    const from = V(heart.x + Math.cos(a) * r * 0.6, heart.y + (rnd(i) - 0.3) * c.foe.height * 0.5, heart.z + 0.25 + Math.sin(a) * r * 0.5)
    const to = i % 2 ? V(floor.x + Math.cos(a) * r * 1.7, 0.04, floor.z + 0.35 + Math.sin(a) * r) : V(heart.x - Math.cos(a) * r * 0.6, heart.y - 0.35, heart.z + 0.4)
    c.fx.bolt('leap' + i, seg(q, 0.08 + i * 0.05, 0.36 + i * 0.07), { from, to, width: 0.1, jitter: 0.38, branches: 1, seed: i * 11, tint: blue, power: 2.6 })
  }
  fx.shine(heart, 0xa9d0ff, 17 * flash(seg(q, -0.02, 0.24)) + 7 * flash(seg(q, 0.11, 0.42)), 10)
  c.fx.flare('burst', seg(q, 0, 0.2), { at: heart, size: 1.35, tint: blue, spin: c.salt, power: 3.4 })
  c.fx.ring('wave', seg(q, 0, 0.5), { at: floor, size: 2, tint: blue, power: 1 })
  c.fx.scar('scorch', seg(q, 0, 2), { at: floor, size: 1.15, tint: 0x9fc6ff, power: 1.6, crack: 0, scorch: 1, seed: c.salt })
  if (!c.miss)
    c.fx.sparks('zap', seg(q, 0, 0.55), { n: 90, at: heart, reach: 1.7, fall: 1, size: 0.02, hot: 0xffffff, cool: blue, power: 3.4 })
  c.fx.puffs('smoke', seg(q, 0.05, 1.3), { n: 10, at: V(floor.x, 0.3, floor.z), reach: 0.6, rise: 1.1, size: 0.34, density: 0.3, shade: 0x15171b, tint: 0x5c6670 })
}
// Healing light that rises around an ally in ribbons.
export function mend(id, t, ally, tint = 0x9fd88a) {
  if (t <= 0 || t >= 1.25) return
  const at = ally.at(),
    h = ally.height,
    q = seg(t, 0, 1.25)
  for (const k of [0, 1]) {
    const path = (u) => {
      const a = u * 7.4 + k * Math.PI
      const r = 0.52 * (1 - 0.35 * u)
      return V(at.x + Math.cos(a) * r, at.y + 0.08 + u * h * 1.05, at.z + Math.sin(a) * r)
    }
    fx.trail(id + 'wind' + k, path, rush(seg(t, 0, 0.75)), { long: 0.42, width: 0.055, look: 'streak', tint, power: 2, fade: 1 - seg(t, 0.55, 1), seed: k * 5 })
  }
  fx.pillar(id + 'light', bell(q) * 0.3, { at, width: 0.55, height: h * 1.35, tint, power: 0.9, time: t })
  fx.ring(id + 'ring', seg(t, 0, 0.7), { at, size: 1.05, tint, power: 1 })
  fx.sparks(id + 'motes', q, { n: 44, at: V(at.x, at.y + 0.1, at.z), reach: 0.62, flat_: 1, rise: h * 0.95, delay: 0.45, size: 0.022, streak: 0.4, hot: 0xffffff, cool: tint, power: 2.6, twinkle: 0.5 })
  fx.shine(V(at.x, h * 0.6, at.z + 0.6), tint, 2 * bell(q), 4)
}
// The shield a paladin lends an ally.
export function ward(id, t, ally, tint = 0xffce7a) {
  if (t <= 0 || t >= 1.35) return
  const at = ally.at()
  fx.ward(id + 'shell', seg(t, 0, 1.35), { at, height: ally.height * 1.02, tint, power: 1.15, time: t })
  fx.ring(id + 'ring', seg(t, 0, 0.6), { at, size: 1.1, tint, power: 1 })
  fx.sparks(id + 'motes', seg(t, 0, 0.9), { n: 26, at: V(at.x, 0.1, at.z), reach: 0.8, flat_: 1, rise: 1.6, delay: 0.3, size: 0.018, hot: 0xffffff, cool: 0xffc566, power: 2.6 })
  fx.shine(V(at.x, 1.2, at.z + 0.8), 0xffce7a, 2 * bell(seg(t, 0, 0.9)), 4)
}
// A potion: a splash of its color and a few rising motes.
export function sip(id, t, ally, tint) {
  if (t <= 0 || t >= 0.9) return
  const at = ally.at()
  fx.sparks(id + 'motes', seg(t, 0, 0.9), { n: 30, at: V(at.x, at.y + 0.3, at.z), reach: 0.5, flat_: 0.8, rise: 1.5, delay: 0.4, size: 0.02, streak: 0.4, hot: 0xffffff, cool: tint, power: 2.4 })
  fx.ring(id + 'ring', seg(t, 0, 0.6), { at, size: 0.85, tint, power: 0.9 })
}

// Elf ranger: draws the wind into one arrow, which passes straight through.
function pierce(t, c, o) {
  const [hit] = c.hits,
    loose = hit - 0.085,
    pale = c.aura || 0xf0d9a4
  const s = held(t, loose, 0.05)
  const d = ease(seg(s, 0.03, 0.24)) * (1 - ease(seg(s, 0.74, 0.92))),
    kick = bell(seg(s, loose, loose + 0.24))
  const way = aims(c)
  o.arm = 0.85 * d
  o.off = 1.5 * d - 0.75 * ease(seg(s, 0.22, 0.42)) * (1 - seg(s, loose, loose + 0.05)) * d
  o.lean = -0.1 * d - 0.16 * kick
  o.squash = 0.07 * d
  o.x = -way.x * 0.26 * kick
  o.z = -way.z * 0.26 * kick
  const from = keep(c, t < loose ? 'draw' + Math.round(t * 60) : 'from', () => c.u.hand().addScaledVector(way, 0.28)),
    heart = c.foe.chest(0.62),
    line = heart.clone().sub(from).normalize(),
    to = from.clone().addScaledVector(line, heart.distanceTo(from) + 6.5),
    path = along(from, to)
  const wind = seg(t, 0.06, loose)
  c.fx.sparks('draw', wind, { n: 60, at: from, inward: 1, reach: 1.15, delay: 0.55, size: 0.015, streak: 1.4, hot: 0xffffff, cool: pale, power: 3 })
  // Air curls along the shaft while the bow is bent.
  for (const k of [0, 1, 2]) {
    const coil = (u) => {
      const a = u * 9 + (k * Math.PI * 2) / 3 + t * 9,
        r = 0.05 + 0.24 * (1 - u)
      return from.clone().addScaledVector(line, -0.55 + u * 1.2).add(V(0, Math.cos(a) * r, Math.sin(a) * r))
    }
    c.fx.trail('coil' + k, coil, 0.35 + 0.65 * wind, { long: 0.6, width: 0.022, look: 'streak', tint: pale, power: 1.7, fade: t < loose ? ease(wind) : 0 })
  }
  c.fx.glow('charge', from.clone().addScaledVector(line, 0.42), 0.5 * ease(wind), pale, t < loose ? 1.7 * ease(wind) : 0)
  if (t < loose) fx.shine(from, pale, 2 * wind, 4)
  const q = seg(t, loose, loose + 0.17)
  if (t > 0.08 && q < 1) {
    const m = fx.prop(c.id + 'arrow', arrow)
    m.position.copy(path(q))
    m.scale.setScalar(1.15)
    lead(m, line)
  }
  if (t > loose) {
    const fade = 1 - seg(t, loose + 0.16, loose + 0.5)
    c.fx.trail('path', path, q, { long: 1, width: 0.11 * (0.4 + fade), look: 'streak', tint: pale, power: 3, fade })
    c.fx.trail('air', path, q, { long: 1, width: 0.34, look: 'trail', tint: 0x8d8a80, hot: pale, power: 0.35, fade: fade * 0.7, time: t })
    c.fx.puffs('snap', seg(t, loose, loose + 0.4), { n: 8, at: from, reach: 0.6, size: 0.17, density: 0.25, shade: 0x6d675c, tint: 0xd9d2c2 })
    // Rings of pushed air hang where the arrow went.
    ;[0.16, 0.34, 0.54].forEach((f, i) =>
      c.fx.ring('air' + i, seg(t, loose + 0.17 * f, loose + 0.17 * f + 0.36), { at: path(f * 0.42), size: 0.75 + 0.16 * i, axis: line, tint: 0xe8e0cf, power: 0.8, wide: 0.1, seed: i }))
  }
  const h = t - hit
  if (h > 0 && !c.miss) {
    const out = heart.clone().addScaledVector(line, c.foe.girth * 0.8)
    c.fx.sparks('exit', seg(h, 0, 0.6), { n: 80, at: out, aim: line.clone().multiplyScalar(1.7), cone: 0.55, reach: 2.6, fall: 0.9, size: 0.021, hot: 0xffffff, cool: pale, power: 3.4 })
    c.fx.ring('hole', seg(h, 0, 0.4), { at: heart.clone().addScaledVector(line, -c.foe.girth * 0.7), size: 1.05, axis: line, tint: pale, power: 1.6, wide: 0.12 })
    impact('hit', h, heart, c, { weight: 1.2, tint: 0xf3dcaa })
  }
}

// Dwarf paladin: a hammer of light falls from above.
function maul() {
  const g = group(0, 0, 0)
  const gold = new T.ShaderMaterial({
    uniforms: { fade: { value: 1 }, time: { value: 0 } },
    transparent: true,
    side: T.DoubleSide,
    blending: T.CustomBlending,
    blendSrc: T.OneFactor,
    blendDst: T.OneMinusSrcAlphaFactor,
    vertexShader:
      'varying vec3 n,e,p;void main(){p=position;vec4 m=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);e=normalize(-m.xyz);gl_Position=projectionMatrix*m;}',
    fragmentShader: `varying vec3 n,e,p;uniform float fade,time;void main(){
 float f=1.-abs(dot(normalize(n),normalize(e)));
 float a=(.72+.28*pow(f,1.4))*fade;
 float sheen=pow(.5+.5*sin(p.y*7.+p.x*3.-time*13.),6.);
 vec3 c=mix(vec3(.85,.36,.06),vec3(1.,.8,.42),pow(f,1.3)+.35*sheen);
 gl_FragColor=vec4(c*a*(.75+1.8*pow(f,2.)+.7*sheen),a*.85);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`,
  })
  g.userData.gold = gold
  const add = (geometry, y = 0, x = 0) => {
    const m = new T.Mesh(geometry, gold)
    m.position.set(x, y, 0)
    m.renderOrder = 3
    g.add(m)
  }
  // A waisted head with flared, beveled faces on a long grip.
  const half = [[0.0, 0.17], [0.16, 0.18], [0.27, 0.23], [0.36, 0.29], [0.5, 0.29], [0.55, 0.23]]
  const outline = [...half, ...half.toReversed().map(([x, y]) => [x, -y])]
  const shape = new T.Shape([...outline.map(([x, y]) => [x, y]), ...outline.toReversed().map(([x, y]) => [-x, y])].map((p) => new T.Vector2(...p)))
  add(new T.ExtrudeGeometry(shape, { depth: 0.3, bevelThickness: 0.07, bevelSize: 0.05, bevelSegments: 2 }).translate(0, 0, -0.15))
  add(new T.CylinderGeometry(0.045, 0.055, 1.35, 10), 0.88)
  add(new T.CylinderGeometry(0.075, 0.06, 0.13, 10), 0.3)
  add(new T.CylinderGeometry(0.05, 0.08, 0.14, 10), 1.6)
  return g
}
function hammer(t, c, o) {
  const [hit] = c.hits,
    s = held(t, hit, 0.09),
    gold = 0xffcb74
  const up = ease(seg(s, 0.03, 0.26)) * (1 - ease(seg(s, hit - 0.12, hit - 0.01)))
  const down = bell(seg(s, hit - 0.1, hit + 0.34))
  o.arm = 2.4 * up
  o.off = 0.9 * up
  o.lean = -0.16 * up + 0.32 * down
  o.chop = 0.9 * down
  o.squash = 0.08 * down
  const floor = V(c.foe.home.x, 0, c.foe.home.z),
    top = c.foe.height
  const tip = c.u.tip()
  c.fx.sparks('call', seg(t, 0.04, hit - 0.1), { n: 34, at: tip, inward: 1, reach: 0.8, delay: 0.5, size: 0.016, hot: 0xffffff, cool: gold, power: 2.8 })
  c.fx.glow('hand', tip, 0.5 * up, gold, 1.4 * up)
  const q = seg(t, hit - 0.17, hit),
    born = ease(seg(t, 0.14, 0.32)),
    gone = seg(t, hit + 0.1, hit + 0.34)
  // Light gathers above, takes the shape of a hammer and falls.
  const high = top + 0.75,
    low = Math.max(0.5, top * 0.86)
  const at = V(floor.x - 0.12, high + (low - high) * q * q * q + 0.12 * bell(seg(t, 0.2, hit - 0.17)), floor.z + 0.5)
  c.fx.sparks('gather', seg(t, 0.06, 0.36), { n: 60, at: V(floor.x, high, floor.z), inward: 1, reach: 1.5, delay: 0.4, size: 0.02, hot: 0xffffff, cool: gold, power: 3 })
  if (born > 0 && gone < 1) {
    const m = fx.prop(c.id + 'hammer', maul)
    m.position.copy(at)
    m.rotation.set(0.1, -0.35, 1.25 - 0.55 * q * q)
    m.scale.setScalar(0.95 * born * (1 + 0.12 * gone))
    const { fade, time } = m.userData.gold.uniforms
    fade.value = born * (1 - gone) ** 2
    time.value = t
    c.fx.glow('halo', at, 1.9 * born, gold, 0.42 * fade.value)
  }
  if (q > 0.2)
    for (const k of [-1, 1])
      c.fx.trail('fall' + k, (u) => V(at.x + k * 0.5, at.y + (1 - u) * 2.4, at.z), 1, { long: 1, width: 0.15, look: 'streak', tint: gold, power: 1.5, fade: q * (1 - seg(t, hit, hit + 0.16)), seed: k * 3 })
  const h = t - hit
  if (h <= 0) return fx.shine(at, gold, 3 * born, 7)
  const beam = (1 - ease(seg(h, 0.05, 0.62))) * Math.min(1, h * 30)
  c.fx.pillar('beam', beam, { at: floor, width: 0.95 * (0.65 + 0.35 * beam), height: 7, tint: gold, power: 0.6, time: t })
  c.fx.ring('wave', seg(h, 0, 0.55), { at: floor, size: 2.3, tint: gold, power: 0.9, seed: 2 })
  c.fx.ring('wave2', seg(h, 0.07, 0.75), { at: floor, size: 1.7, tint: 0xffe2ac, power: 0.9, seed: 8 })
  c.fx.scar('dent', seg(h, 0, 2), { at: floor, size: 1.25, tint: 0xffb54f, power: 1.6, crack: 0, scorch: 0.75, seed: c.salt })
  c.fx.puffs('dust', seg(h, 0, 1), { n: 20, at: V(floor.x, 0.08, floor.z), reach: 1.7, flat_: 1, size: 0.36, rise: 0.2, density: 0.42, shade: c.ground.shade, tint: 0xb9a179 })
  c.fx.sparks('shower', seg(h, 0, 0.95), { n: 90, at: V(floor.x, low, floor.z), reach: 1.9, aim: V(0, 0.5, 0), fall: 1.5, size: 0.022, hot: 0xffffff, cool: gold, power: 3.2 })
  splinters(c, 'rubble', h, V(floor.x, 0.05, floor.z), 9, c.ground.rock, 'rock', 0.08, 1.5)
  fx.shine(V(floor.x - 0.3, 1.5, floor.z + 1), gold, 17 * flash(seg(h, -0.02, 0.6)), 9)
  impact('hit', h, c.foe.chest(0.8), c, { weight: 1.2, tint: gold })
}

// Human mage: gathers a ball of fire and throws it.
function fireball(t, c, o) {
  const [hit] = c.hits,
    loose = hit - 0.17,
    s = held(t, hit, 0.06)
  const up = ease(seg(s, 0.02, 0.24)) * (1 - ease(seg(s, loose - 0.05, loose + 0.06))),
    push = bell(seg(s, loose - 0.06, loose + 0.34))
  o.arm = 0.75 * up + 0.6 * push
  o.off = 1.9 * up + 1.1 * push
  o.lean = -0.2 * up + 0.32 * push
  o.y = 0.13 * up
  const way = aims(c)
  const hold = c.u.tip().addScaledVector(way, 0.18).add(V(0, 0.16, 0))
  // In front of the mage and in sight, wherever the staff points.
  hold.x = Math.max(hold.x, c.u.home.x + 0.4)
  hold.y = Math.min(hold.y, 2.2)
  const from = keep(c, t < loose ? 'hold' + Math.round(t * 60) : 'from', () => hold),
    heart = c.foe.chest(0.58),
    path = along(from, heart, 0.42)
  const grow = ease(seg(t, 0.04, loose)),
    q = seg(t, loose, hit),
    at = path(q * q)
  const size = (0.07 + 0.14 * grow) * (1 + 0.07 * Math.sin(t * 50))
  c.fx.sparks('draw', seg(t, 0.02, loose + 0.03), { n: 70, at: from, inward: 1, reach: 1.2, delay: 0.55, size: 0.019, hot: 0xffe6b4, cool: 0xff6a1e, power: 3.4 })
  // Two tongues of flame spiral into the ball.
  for (const k of [0, 1]) {
    const wind = (u) => {
      const a = u * 6 + k * Math.PI + t * 7,
        r = 0.72 * (1 - u) + 0.1
      return V(from.x + Math.cos(a) * r, from.y - 0.5 * (1 - u), from.z + Math.sin(a) * r)
    }
    c.fx.trail('tongue' + k, wind, seg(t, 0.03, loose), { long: 0.55, width: 0.1, tint: 0xff4d10, hot: 0xffd98c, power: 2.6, time: t, fade: 1 - seg(t, loose - 0.05, loose + 0.04), seed: k * 7 })
  }
  if (t < hit) {
    c.fx.orb('ball', at, size, { time: t * 1.6, hot: 0xffc25a, cool: 0xe02a04, power: 1.5, rough: 0.34 })
    c.fx.glow('halo', at, size * 6, 0xff6a1a, 0.5 * grow)
    fx.shine(at.clone().add(V(0, 0.1, 0.35)), 0xff8a3a, 6 * grow, 7)
    if (q > 0) {
      c.fx.trail('tail', (u) => path(u * u), q, { long: 0.85, width: 0.27, tint: 0xff3c08, hot: 0xffdf9a, power: 2.6, time: t })
      c.fx.trail('smoke', (u) => path(u * u), q, { long: 1, width: 0.36, tint: 0x7a2408, hot: 0xff8a3a, power: 0.6, time: t * 0.7, seed: 9 })
    }
  }
  if (t > loose)
    c.fx.sparks('wake', seg(t, loose, loose + 0.85), { n: 50, at: path(0.6), reach: 0.55, rise: 0.3, delay: 0.25, size: 0.018, streak: 0.4, hot: 0xffdf9a, cool: 0xff4a10, power: 3.2, twinkle: 0.6 })
  const h = t - hit
  if (h <= 0) return
  const floor = V(heart.x, 0, heart.z)
  // The burst: a shell of fire, flames that turn to smoke, embers, burnt ground.
  c.fx.orb('burst', heart, 0.22 + 0.66 * rush(seg(h, 0, 0.26)), { time: t, hot: 0xffb84e, cool: 0xd92803, power: 1.35 * (1 - 0.5 * seg(h, 0, 0.32)), rough: 0.5, burn: seg(h, 0, 0.27) })
  c.fx.puffs('flames', seg(h, 0, 0.95), { n: 34, at: heart, reach: 1.25, rise: 0.65, size: 0.5, grow: 1.7, heat: 1, hot: 0xffd98a, cool: 0xf53c08, shade: 0x0d0a09, tint: 0x40322a, power: 1.9, density: 0.85 })
  c.fx.puffs('plume', seg(h, 0.1, 1.5), { n: 12, at: heart, reach: 0.7, rise: 1.7, size: 0.55, density: 0.34, shade: 0x0f0c0b, tint: 0x4a3f38 })
  c.fx.sparks('embers', seg(h, 0, 1.2), { n: 110, at: heart, reach: 2.4, aim: V(0, 0.35, 0), fall: 0.9, size: 0.023, hot: 0xffe6b0, cool: 0xff4a10, power: 4, twinkle: 0.4 })
  c.fx.ring('wave', seg(h, 0, 0.5), { at: floor, size: 2.7, tint: 0xff7a2a, power: 1.5, seed: c.salt })
  c.fx.flare('star', seg(h, 0, 0.17), { at: heart, size: 1.7, tint: 0xffa04a, spin: c.salt, power: 3 })
  c.fx.scar('burnt', seg(h, 0, 2.2), { at: floor, size: 1.35, tint: 0xff5a14, power: 2.4, crack: 0, scorch: 1, seed: c.salt })
  splinters(c, 'cinders', h, V(heart.x, 0.5, heart.z), 8, 0x2a1a14, 'rock', 0.06, 1.8)
  fx.shine(heart.clone().add(V(-0.3, 0.3, 0.9)), 0xff8030, 22 * flash(seg(h, -0.02, 0.62)), 10)
}

// Gnome rogue: gone in a puff of smoke, then two cuts from behind.
function vanish(t, c, o) {
  const [first, second] = c.hits,
    s = held(held(t, first, 0.05), second, 0.07)
  const edge = c.aura || 0xc9d6c0
  const behind = V(c.foe.home.x + c.foe.girth + 0.3, 0, c.foe.home.z + 0.55),
    home = V(c.u.home.x, 0, c.u.home.z)
  const there = s > 0.27 && s < 0.78
  o.show = !((s > 0.12 && s < 0.27) || (s > 0.78 && s < 0.87))
  o.squash = 0.2 * bell(seg(s, 0, 0.2))
  const cuts = [first, second].map((at) => bell(seg(s, at - 0.12, at + 0.13)))
  if (there) {
    o.x = behind.x - home.x
    o.z = behind.z - home.z
    o.y = 0.75 * (1 - ease(seg(s, 0.27, first)))
    o.spin = Math.PI + 0.15 + 0.5 * cuts[0] - 0.6 * cuts[1]
    o.x -= 0.28 * (cuts[0] + cuts[1])
    o.lean = 0.4 * (cuts[0] + cuts[1])
    o.arm = 1.7 * cuts[0] + 1.3 * cuts[1]
    o.off = 0.9 * cuts[1]
    o.chop = 1.2 * cuts[1]
  }
  const smoke = { n: 22, shade: 0x14161a, tint: 0x59606a, density: 0.8, size: 0.46, reach: 0.72, rise: 0.35 }
  const body = c.u.height * 0.42
  c.fx.puffs('gone', seg(t, 0.07, 1), { ...smoke, at: V(home.x, body, home.z) })
  c.fx.sparks('glint', seg(t, 0.09, 0.45), { n: 22, at: V(home.x, body, home.z), reach: 0.8, size: 0.013, hot: 0xffffff, cool: 0x9aa4ad, power: 1.6 })
  c.fx.puffs('come', seg(t, 0.2, 0.95), { ...smoke, at: V(behind.x, body + 0.35, behind.z), reach: 0.6, density: 0.6 })
  c.fx.puffs('leave', seg(t, 0.74, 1.35), { ...smoke, n: 14, at: V(behind.x, body, behind.z), density: 0.55 })
  c.fx.puffs('back', seg(t, 0.8, 1.45), { ...smoke, n: 12, at: V(home.x, body, home.z), density: 0.45, reach: 0.5 })
  // A thin wake shows which way the smoke went.
  const way = along(V(home.x, body, home.z), V(behind.x, body + 0.6, behind.z - 0.9), 0.35)
  c.fx.trail('wake', way, ease(seg(t, 0.1, 0.32)), { long: 0.5, width: 0.16, tint: 0x33383e, hot: 0x7a838c, power: 0.55, time: t, fade: bell(seg(t, 0.08, 0.46)) })
  const heart = c.foe.chest(0.56).add(V(0.28, 0, 0.42))
  c.fx.slash('one', seg(t, first - 0.05, first + 0.24), { at: heart.clone().add(V(0.55, 0.32, 0)), turn: [0.35, Math.PI - 0.25, -0.75], size: 1.15, tint: edge, power: 2.6 })
  c.fx.slash('two', seg(t, second - 0.05, second + 0.28), { at: heart.clone().add(V(0.6, -0.25, 0)), turn: [Math.PI - 0.3, Math.PI - 0.15, -0.65], size: 1.3, tint: edge, power: 3, seed: 4 })
  const from = { ...c, u: { home: behind } }
  impact('hit', t - first, heart, from, { weight: 0.8, tint: 0xe6ecdc })
  impact('hit2', t - second, heart.clone().add(V(0.05, -0.12, 0)), from, { weight: 1.15, tint: 0xe6ecdc })
}

// Plain attacks, one for each way of using a weapon.
function swing(t, c, o) {
  const [hit] = c.hits,
    heavy = c.type === 'axe' ? 1 : c.type === 'mace' ? 0.8 : 0,
    s = held(t, hit, 0.045 + 0.03 * heavy)
  const place = dash(s, c, o, { land: hit - 0.05, leave: hit + 0.15, back: hit + 0.42 })
  const up = ease(seg(s, 0.04, hit - 0.1)) * (1 - ease(seg(s, hit - 0.09, hit + 0.02)))
  o.arm = (1.6 + 0.7 * heavy) * up + 0.3 * bell(seg(s, hit - 0.05, hit + 0.3))
  o.off = 0.5 * up
  o.chop = 1.5 * ease(seg(s, hit - 0.09, hit)) * (1 - seg(s, hit + 0.12, hit + 0.32))
  o.spin = -0.45 * up + 0.4 * bell(seg(s, hit - 0.06, hit + 0.3))
  const at = V(place.x + 0.05, 1.12, place.z + 0.32),
    tint = c.aura || (heavy ? 0xe9d3b0 : 0xdfe6ea)
  c.fx.slash('cut', seg(t, hit - 0.09, hit + 0.23), { at, turn: [Math.PI - 0.35 + 0.25 * heavy, 0.25, 0.25 + 0.3 * heavy], size: 1.28 + 0.14 * heavy, tint, power: c.crit ? 2.8 : 1.9 })
  impact('hit', t - hit, c.foe.chest(0.6), c, { weight: 0.75 + 0.3 * heavy, blunt: c.type === 'mace' })
}
function stab(t, c, o) {
  const [hit] = c.hits,
    s = held(t, hit, 0.05)
  dash(s, c, o, { land: hit - 0.03, leave: hit + 0.12, back: hit + 0.36, gap: 0.5 })
  const f = bell(seg(s, hit - 0.12, hit + 0.2))
  o.arm = 1.4 * f
  o.spin = 0.5 * f
  o.lean += 0.15 * f
  const heart = c.foe.chest(0.52),
    way = aims(c)
  c.fx.trail('thrust', along(heart.clone().addScaledVector(way, -1.7), heart.clone().addScaledVector(way, 0.3)), rush(seg(t, hit - 0.08, hit + 0.05)), {
    long: 0.95, width: 0.13, look: 'streak', tint: c.aura || 0xdfe6ea, power: 2.2, fade: 1 - seg(t, hit, hit + 0.2) - (t < hit - 0.08),
  })
  impact('hit', t - hit, heart, c, { weight: 0.7 })
}
const blunt = (t, c, o) => {
  const [hit] = c.hits,
    s = held(t, hit, 0.05)
  dash(s, c, o, { land: hit - 0.03, leave: hit + 0.12, back: hit + 0.36, gap: 0.5 })
  const f = bell(seg(s, hit - 0.12, hit + 0.18))
  o.arm = 1.7 * f
  o.spin = 0.6 * f
  impact('hit', t - hit, c.foe.chest(0.6), c, { weight: 0.55, tint: 0xd9c9ae, blunt: true })
}
function shoot(t, c, o) {
  const [hit] = c.hits,
    gun = c.type === 'gun',
    loose = hit - (gun ? 0.045 : 0.1),
    way = aims(c)
  const d = ease(seg(t, 0.02, 0.16)) * (1 - ease(seg(t, hit + 0.14, hit + 0.32))),
    kick = bell(seg(t, loose, loose + 0.2))
  o.arm = (gun ? 0.75 : 0.8) * d + (gun ? 0.35 : 0) * kick
  o.off = 1.2 * d - (gun ? 0 : 0.5) * ease(seg(t, 0.1, loose)) * (1 - seg(t, loose, loose + 0.04))
  o.lean = -0.05 * d - 0.12 * kick
  o.x = -way.x * 0.14 * kick
  o.z = -way.z * 0.14 * kick
  const from = keep(c, t < loose ? 'aim' + Math.round(t * 60) : 'from', () => c.u.hand().addScaledVector(way, gun ? 0.7 : 0.25).add(V(0, gun ? 0.14 : 0, 0))),
    heart = c.foe.chest(0.6),
    line = heart.clone().sub(from).normalize(),
    path = along(from, c.miss ? heart.clone().addScaledVector(line, 4) : heart),
    q = seg(t, loose, hit + (c.miss ? 0.12 : 0))
  if (!gun && t > 0.06 && q < 1) {
    const m = fx.prop(c.id + 'arrow', arrow)
    m.position.copy(path(q))
    m.scale.setScalar(1)
    lead(m, line)
  }
  if (t > loose)
    c.fx.trail('path', path, q, { long: 0.75, width: gun ? 0.045 : 0.05, look: 'streak', tint: c.aura || (gun ? 0xffdfa0 : 0xd8d2c4), power: gun ? 3 : 1.3, fade: 1 - seg(t, hit, hit + 0.16) })
  if (gun) {
    const m = t - loose
    c.fx.flare('muzzle', seg(m, 0, 0.12), { at: from, size: 0.62, stretch: 1.4, tint: 0xffb458, power: 3.4, spin: c.salt })
    c.fx.puffs('powder', seg(m, 0, 0.95), { n: 14, at: from, aim: way.clone().multiplyScalar(1.4), cone: 0.5, reach: 0.85, rise: 0.3, size: 0.24, heat: 0.5, hot: 0xffd890, cool: 0xff7a28, shade: 0x2a2826, tint: 0x8c867e, density: 0.42 })
    fx.shine(from, 0xffb458, 7 * flash(seg(m, -0.01, 0.2)), 6)
  }
  impact('hit', t - hit, heart, c, { weight: gun ? 0.85 : 0.65 })
}
function zap(t, c, o) {
  const [hit] = c.hits,
    loose = hit - 0.14,
    tint = c.aura || (c.type === 'wand' ? 0xe0a8c8 : 0x9cc7dc)
  const up = ease(seg(t, 0.02, 0.18)) * (1 - ease(seg(t, loose - 0.02, loose + 0.08))),
    push = bell(seg(t, loose - 0.05, loose + 0.28)),
    way = aims(c)
  o.arm = 0.9 * up + 0.5 * push
  o.off = 0.6 * push
  o.lean = -0.08 * up + 0.18 * push
  const from = keep(c, t < loose ? 'tip' + Math.round(t * 60) : 'from', () => c.u.tip()),
    heart = c.foe.chest(0.6),
    path = along(from, c.miss ? heart.clone().addScaledVector(way, 3) : heart, 0.12),
    q = seg(t, loose, hit + (c.miss ? 0.1 : 0))
  c.fx.sparks('draw', seg(t, 0.02, loose), { n: 20, at: from, inward: 1, reach: 0.5, delay: 0.4, size: 0.013, hot: 0xffffff, cool: tint, power: 2.4 })
  if (q < 1) {
    const s = 0.075 * ease(seg(t, 0.05, loose))
    c.fx.orb('bolt', path(q), s, { time: t * 2, hot: 0xffffff, cool: tint, power: 2.4, rough: 0.2 })
    c.fx.glow('halo', path(q), s * 6, tint, 1)
  }
  if (t > loose) c.fx.trail('tail', path, q, { long: 0.6, width: 0.075, tint, hot: 0xffffff, power: 1.9, time: t, fade: 1 - seg(t, hit, hit + 0.16) })
  impact('hit', t - hit, heart, c, { weight: 0.6, tint })
}

// Monsters. U is the monster and foe the member it goes for.
function strike(t, c, o) {
  const [hit] = c.hits,
    { kind, flame } = c
  const s = held(t, hit, c.crit ? 0.09 : 0.06)
  const imp = kind === 0,
    guard = kind === 2,
    spider = kind === 4,
    boss = kind === 5
  const place = dash(s, c, o, { land: hit - 0.03, leave: hit + 0.17, back: hit + 0.5, gap: c.u.girth + 0.15, hop: imp ? 0.9 : spider ? 0.55 : 0.12 })
  const up = ease(seg(s, 0.02, hit - 0.1)) * (1 - ease(seg(s, hit - 0.08, hit + 0.02)))
  o.lean += -0.24 * up + 0.22 * bell(seg(s, hit - 0.08, hit + 0.26))
  o.spin = 0.35 * up - 0.35 * bell(seg(s, hit - 0.06, hit + 0.3))
  const chest = c.foe.chest(0.6),
    way = aims(c),
    face = Math.PI + 0.2
  const tint = imp ? flame.hot : guard || boss ? 0xe8d6bd : spider ? 0xc6dd8c : 0xe9e0d2
  const mid = V(place.x, Math.min(1.5, c.u.height * 0.6), place.z + 0.35)
  if (spider) fangs(c, 'bite', t - hit, chest, 0x9fcf4a, 0.9)
  else {
    const size = boss ? 1.75 : guard ? 1.5 : 1.15
    c.fx.slash('cut', seg(t, hit - 0.09, hit + 0.26), { at: mid, turn: [guard || boss ? Math.PI - 0.1 : 0.3, face, guard || boss ? -0.45 : -0.2], size, tint, power: c.crit ? 3 : 2.1 })
    // Claws leave more than one mark, and a critical hit crosses them.
    if (imp || c.crit)
      for (const k of [1, 2])
        c.fx.slash('claw' + k, seg(t, hit - 0.09 + 0.02 * k, hit + 0.22), { at: mid.clone().add(V(0, 0.1 - 0.17 * k, 0.03 * k)), turn: [0.3 + (c.crit && k === 2 ? 2.7 : 0), face, -0.2], size: size * 0.92, tint, power: 1.6, seed: k })
  }
  const q = t - hit
  if (q <= 0) return
  if (guard || boss) {
    const foot = V(chest.x - way.x * 0.5, 0, chest.z)
    c.fx.puffs('slam', seg(q, 0, 0.9), { n: 16, at: foot, reach: 1.3, flat_: 1, size: 0.34, rise: 0.15, density: 0.45, shade: c.ground.shade, tint: c.ground.dust })
    c.fx.ring('wave', seg(q, 0, 0.45), { at: foot, size: 1.5, tint: 0xd8c4a6, power: 0.7 })
    if (!c.miss) splinters(c, 'chips', q, foot, 7, c.ground.rock, 'rock', 0.07, 1.2)
  }
  if (c.miss) return
  impact('hit', q, chest, { ...c, rune: imp && c.crit ? 'fire' : spider ? 'poison' : null, aura: null }, { weight: boss || guard ? 1.1 : 0.8, tint: spider ? 0xc6dd8c : steel })
}
// Two rows of teeth that snap shut.
function fangs(c, id, q, at, tint, size = 1) {
  const shut = seg(q, -0.12, 0),
    fade = seg(q, 0, 0.24)
  if (shut <= 0 || fade >= 1) return
  for (const k of [-1, 1])
    c.fx.slash(id + k, 0.16 + 0.24 * shut + 0.5 * fade, {
      at: V(at.x + 0.12, at.y + k * (0.62 * (1 - shut * shut) + 0.12), at.z + 0.36), turn: [0, 0.4, (k * Math.PI) / 2], size: 0.62 * size, tint, power: 2.2, seed: k,
    })
}
// Two quick bites, sometimes at two different heroes.
function double(t, c, o) {
  const [one, two] = c.hits
  const second = t > (one + two) / 2 - 0.02
  const spots = c.marks.map((u) => {
    const d = V(u.home.x - c.u.home.x, 0, u.home.z - c.u.home.z)
    return d.setLength(d.length() - c.u.girth - 0.55)
  })
  const [a, b = a] = spots
  const s = held(held(t, one, 0.05), two, 0.06)
  const go = rush(seg(s, 0.02, one - 0.02)),
    away = ease(seg(s, two + 0.14, two + 0.44)),
    shift = ease(seg(s, one + 0.07, two - 0.02))
  const at = a.clone().lerp(b, shift).multiplyScalar(go * (1 - away))
  // A short step back between the bites.
  const pull = 1 - 0.2 * bell(seg(s, one + 0.03, two))
  o.x = at.x * pull
  o.z = at.z * pull
  o.y = 0.42 * bell(seg(s, 0.02, one)) + 0.24 * bell(seg(s, one + 0.05, two)) + 0.2 * bell(seg(s, two + 0.14, two + 0.44))
  o.lean = 0.3 * (bell(seg(s, one - 0.14, one + 0.12)) + bell(seg(s, two - 0.14, two + 0.14)))
  o.roll = 0.16 * bell(seg(s, one - 0.1, one + 0.12)) - 0.2 * bell(seg(s, two - 0.1, two + 0.16))
  c.fx.puffs('off', seg(t, 0.02, 0.6), { n: 8, at: V(c.u.home.x, 0.05, c.u.home.z), reach: 0.8, flat_: 1, size: 0.25, density: 0.4, shade: c.ground.shade, tint: c.ground.dust })
  c.marks.forEach((u, k) => {
    const hit = c.hits[k],
      chest = u.chest(0.62)
    fangs(c, 'bite' + k, t - hit, chest, 0xf1e6d2, 1)
    impact('hit' + k, t - hit, chest, { ...c, foe: u, rune: null, aura: null, miss: c.dodges.has(k), crit: c.crits.has(k) }, { weight: 0.7, tint: 0xf0d3b0 })
  })
  return second
}
// Fire that rolls over the whole party. The boss gathers more of it.
function sweep(t, c, o) {
  const [hit] = c.hits,
    boss = c.kind === 5,
    { hot, cool, smoke } = c.flame
  const s = held(t, hit, boss ? 0.08 : 0.04)
  const up = ease(seg(s, 0, hit - 0.14)) * (1 - ease(seg(s, hit - 0.12, hit - 0.02))),
    push = bell(seg(s, hit - 0.14, hit + 0.36))
  o.lean = -0.26 * up + 0.34 * push
  o.y = 0.16 * up
  o.x = -0.55 * push
  o.squash = -0.05 * up
  const mouth = V(c.u.home.x - c.u.girth * 0.7, c.u.height * 0.6, c.u.home.z + 0.3)
  const big = boss ? 1.35 : 1
  c.fx.sparks('draw', seg(t, 0, hit - 0.1), { n: boss ? 90 : 44, at: mouth, inward: 1, reach: 1.6 * big, delay: 0.5, size: 0.022, hot, cool, power: 3.4 })
  c.fx.orb('ball', mouth, 0.3 * big * up, { time: t * 1.5, hot, cool, power: 1.5, rough: 0.4 })
  c.fx.glow('halo', mouth, 2 * big * up, cool, 0.55 * up)
  if (up > 0) fx.shine(mouth, cool, 7 * up * big, 8)
  const launch = hit - 0.13,
    q = t - launch
  if (q <= 0) return
  // The front runs from the monster past the last hero.
  const front = V(-3.9, 0, -0.2),
    from = V(mouth.x - 0.2, 0, 0.2)
  const run = rush(seg(q, 0, 0.42))
  const way = front.clone().sub(from).normalize()
  c.fx.trail('jet', along(mouth, V(-1.4, 0.7, 0.4)), rush(seg(q, 0, 0.16)), { long: 1, width: 0.62 * big, tint: cool, hot, power: 2.2, time: t, fade: 1 - seg(q, 0.12, 0.36) })
  for (let k = 0; k < 4; k++) {
    const born = k * 0.045,
      at = from.clone().lerp(front, 0.3 + k * 0.23)
    c.fx.puffs('wall' + k, seg(q, born, born + 0.85), {
      n: 20, at: at.setY(0.25), aim: way.clone().multiplyScalar(0.8), cone: 1, flat_: 0.35, reach: 1.15 * big, rise: 0.75, size: 0.52 * big, grow: 1.5, heat: 1, hot, cool, shade: smoke, tint: 0x3a302b, power: 2.3, density: 0.78,
    })
  }
  c.fx.sparks('embers', seg(q, 0.02, 1.15), { n: 110, at: from.clone().lerp(front, 0.45).setY(0.4), aim: way.clone().setY(0.35), cone: 1.1, reach: 2.8, rise: 0.6, fall: 0.5, size: 0.022, hot, cool, power: 4, twinkle: 0.4 })
  c.fx.scar('burnt', seg(q, 0.05, 2.1), { at: V(-2.4, 0, 0.1), size: 2.2, tint: cool, power: 1.7, crack: 0, scorch: 0.9, seed: c.salt })
  if (boss) c.fx.ring('wave', seg(q, 0.06, 0.7), { at: V(-2.2, 0, 0.1), size: 3.4, tint: cool, power: 1.5 })
  fx.shine(from.clone().lerp(front, run).add(V(0, 0.9, 1)), cool, 18 * big * flash(seg(q, -0.02, 0.7)), 10)
}
warmers.push(() => {
  for (const make of [arrow, maul]) fx.prop('warm' + make.name, make).position.set(0, -9, 0)
})
// Two or more plain attacks in one turn, each with its own effects.
const again = (move, gap) => (t, c, o) => {
  c.hits.forEach((hit, k) => {
    const start = k ? (c.hits[k - 1] + hit) / 2 - gap : 0
    if (t < start) return
    const own = Object.fromEntries(
      Object.entries(c.fx).map(([key, f]) => [key, (id, ...rest) => f(k + id, ...rest)]),
    )
    const mine = pose()
    const memo = (c.memo['turn' + k] ??= {})
    move(t, { ...c, id: c.id + k, fx: own, memo, hits: [hit] }, mine)
    const next = c.hits[k + 1]
    const share = next ? 1 - seg(t, (hit + next) / 2 - gap, (hit + next) / 2) : 1
    for (const key of ['x', 'y', 'z', 'spin', 'lean', 'arm', 'off', 'chop']) o[key] += mine[key] * share
  })
}
// Burning rocks that fall from behind the caster. Size 1 is as large as a head.
function rock(k, t, c, hit, size) {
  const to = c.foe.chest(0.55).add(V(0.25 * (k - 1), 0.1 * k, 0.1)),
    from = V(to.x - 3.4 + 0.5 * k, 7 + 0.4 * k, to.z - 1.2 + 0.5 * k)
  const path = along(from, to),
    q = seg(t, hit - 0.34, hit)
  if (q > 0 && t < hit) {
    const at = path(q)
    c.fx.orb('rock' + k, at, 0.17 * size, { time: t * 2, hot: 0xffd08a, cool: 0xd84410, power: 1.8, rough: 0.6 })
    c.fx.glow('halo' + k, at, 1.3 * size, 0xff7a2a, 0.7)
    c.fx.trail('tail' + k, path, q, { long: 0.5, width: 0.3 * size, tint: 0xff4a10, hot: 0xffe0a0, power: 2.8, time: t, seed: k * 5 })
  }
  const h = t - hit
  if (h <= 0 || c.miss) return
  const floor = V(to.x, 0, to.z)
  c.fx.puffs('blast' + k, seg(h, 0, 0.9), { n: 18, at: to, reach: 0.8 * size, rise: 0.7, size: 0.36 * size, heat: 1, hot: 0xffd98a, cool: 0xf54a10, shade: 0x120d0b, tint: 0x40322a, power: 2, density: 0.8 })
  c.fx.sparks('embers' + k, seg(h, 0, 1), { n: 46, at: to, reach: 1.7 * size, fall: 1.1, size: 0.022, hot: 0xffe6b0, cool: 0xff5a14, power: 3.8 })
  c.fx.ring('wave' + k, seg(h, 0, 0.45), { at: floor, size: 1.7 * size, tint: 0xff8a3a, power: 1.2 })
  impact('hit' + k, h, to, c, { weight: 0.7 * size, tint: 0xffb060 })
  if (size > 1.5) {
    splinters(c, 'crater', h, V(to.x, 0.1, to.z), 16, 0x3a2a26, 'rock', 0.13, 1.8)
    c.fx.scar('crater', seg(h, 0, 2.2), { at: floor, size: 1.7, tint: 0xff5a14, power: 3, crack: 1, scorch: 1, seed: c.salt })
  }
  fx.shine(to.clone().add(V(-0.3, 0.4, 0.8)), 0xff8a3a, 13 * size * flash(seg(h, -0.02, 0.45)), 9)
}
// The caster calls with a raised hand and brings it down.
function call(t, c, o) {
  const [hit] = c.hits
  const up = ease(seg(t, 0.02, 0.24)) * (1 - ease(seg(t, hit - 0.14, hit))),
    down = bell(seg(t, hit - 0.12, hit + 0.3))
  o.off = 2 * up
  o.arm = 1.2 * up + 0.4 * down
  o.lean = -0.18 * up + 0.26 * down
  o.y = 0.1 * up
}
function stars(t, c, o) {
  call(t, c, o)
  c.hits.forEach((hit, k) => rock(k, t, c, hit, 1))
}
function comet(t, c, o) {
  call(t, c, o)
  rock(1, t, c, c.hits[0], 2.1)
}
export const moves = {
  volley: again(shoot, 0.05),
  flurry: again(stab, 0.05),
  stars,
  comet,
  leap, storm, pierce, hammer, fireball, vanish, swing, stab, shoot, zap, punch: blunt, strike, double, sweep,
}
// The clips a move plays, with the contact each one is for.
export const acting = {
  leap: [['leap', 0]],
  storm: [['raise', 0]],
  pierce: [['shoot', 0, -0.085]],
  hammer: [['raise', 0]],
  fireball: [['cast', 0, -0.17]],
  vanish: [['stab', 0], ['swing', 1]],
  swing: [['swing', 0]],
  stab: [['stab', 0]],
  shoot: [['shoot', 0, -0.1]],
  zap: [['cast', 0, -0.14]],
  punch: [['stab', 0]],
  volley: [['shoot', 0, -0.1], ['shoot', 1, -0.1]],
  flurry: [['stab', 0], ['swing', 1]],
  stars: [['raise', 0]],
  comet: [['raise', 0, -0.14]],
  strike: [['attack', 0]],
  double: [['attack', 0], ['attack', 1]],
  sweep: [['special', 0, -0.1]],
}
