// How spells look on top of the attack they come with. Each has something around
// the caster as the turn begins, something on the enemy when it lands, or both. What
// allies receive is drawn by battle.js, in the colors below.
import { V, bell, calm, ease, flash, fx, seg } from './effects.js'
import { impact, splinters } from './moves.js'

// Around the caster, before the blow.
// Where the caster is right now, at some share of the height. Attackers run.
const body = (c, share = 0) => c.u.at().add(V(0, c.u.height * share, 0))
const starts = {
  // A shout that rolls away from the mouth.
  shout(t, c, tint) {
    const at = body(c, 0.86).add(V(0.25, 0, 0.1))
    for (const k of [0, 1, 2])
      c.fx.ring('shout' + k, seg(t, 0.02 + k * 0.07, 0.42 + k * 0.07), { at, size: 0.7 + 0.3 * k, axis: V(1, 0.05, 0.35).normalize(), tint, power: 1.7, wide: 0.12 })
    c.fx.ring('ground', seg(t, 0.04, 0.6), { at: body(c), size: 1.7, tint, power: 1.2 })
    c.fx.puffs('breath', seg(t, 0.03, 0.7), { n: 10, at, aim: V(1.2, 0, 0.3), cone: 0.4, reach: 1, size: 0.16, density: 0.2, shade: 0x4a3a30, tint: 0xa8937a })
  },
  // A shell that closes around the body.
  shell(t, c, tint) {
    c.fx.ward('shell', seg(t, 0.02, 1), { at: body(c), height: c.u.height * 1.04, tint, power: 1, time: t })
    c.fx.ring('ground', seg(t, 0.02, 0.5), { at: body(c), size: 1.1, tint, power: 1.2 })
  },
  // Light that gathers in the hand.
  gather(t, c, tint) {
    const at = c.u.tip(),
      grow = ease(seg(t, 0.02, 0.3)) * (1 - seg(t, 0.36, 0.5))
    c.fx.sparks('gather', seg(t, 0.01, 0.36), { n: 46, at, inward: 1, reach: 0.9, delay: 0.5, size: 0.017, hot: 0xffffff, cool: tint, power: 3 })
    c.fx.glow('gather', at, 0.7 * grow, tint, 1.3 * grow)
    fx.shine(at, tint, 5 * grow, 5)
  },
  // Something wakes inside and rises off the shoulders.
  rise(t, c, tint) {
    c.fx.sparks('rise', seg(t, 0.01, 0.95), { n: 44, at: body(c, 0.08), reach: 0.55, flat_: 1, rise: c.u.height, delay: 0.4, size: 0.024, streak: 0.5, hot: 0xffffff, cool: tint, power: 2.8 })
    c.fx.pillar('rise', 0.3 * bell(seg(t, 0, 0.7)), { at: body(c), width: 0.6, height: c.u.height * 1.4, tint, power: 0.9, time: t })
  },
  leaves(t, c, tint) {
    c.fx.puffs('cover', seg(t, 0.02, 1), { n: 16, at: body(c, 0.45), reach: 0.75, rise: 0.3, size: 0.32, density: 0.5, shade: 0x141d0e, tint })
    c.fx.sparks('leaves', seg(t, 0.02, 1.2), { n: 40, at: body(c, 0.5), reach: 0.9, fall: 0.35, size: 0.045, streak: 0.25, hot: 0xb7c46a, cool: 0x7f9440, power: 0.9, twinkle: 0.5 })
  },
}
const floor = (c) => V(c.foe.home.x, 0, c.foe.home.z)
// On the enemy. T counts from the moment of contact.
const lands = {
  bleed(t, c, tint) {
    const at = c.foe.chest(0.55)
    c.fx.sparks('bleed', seg(t, 0, 0.95), { n: 46, at, reach: 0.85, aim: V(-0.3, 0.7, 0.2), fall: 2.4, size: 0.034, streak: 0.55, hot: 0xff6a50, cool: tint, power: 1.4 })
    c.fx.puffs('spray', seg(t, 0, 0.6), { n: 9, at, reach: 0.5, size: 0.2, density: 0.45, shade: 0x2a0606, tint })
    c.fx.sparks('drops', seg(t, 0.12, 1.3), { n: 26, at: at.clone().add(V(-0.2, -0.1, 0.25)), reach: 0.3, fall: 1.6, delay: 0.5, size: 0.036, streak: 0.4, hot: 0xff6a50, cool: tint, power: 1.4 })
  },
  burn(t, c, tint) {
    const at = c.foe.chest(0.5)
    c.fx.puffs('burn', seg(t, 0, 1.2), { n: 22, at, reach: 0.7, rise: 1, size: 0.34, grow: 1.4, heat: 1, hot: 0xffd98a, cool: tint, shade: 0x120c0a, tint: 0x3a2a22, power: 2.2, density: 0.7 })
    c.fx.sparks('burn', seg(t, 0, 1.3), { n: 40, at, reach: 1, rise: 0.9, size: 0.019, hot: 0xffe0a8, cool: tint, power: 3.6, twinkle: 0.6 })
    fx.shine(at, tint, 9 * flash(seg(t, -0.02, 0.6)))
  },
  poison(t, c, tint) {
    const at = c.foe.chest(0.5)
    c.fx.sparks('drip', seg(t, 0, 1), { n: 40, at, reach: 0.9, aim: V(0, 0.6, 0), fall: 2.2, size: 0.034, streak: 0.5, hot: 0xe0ff9a, cool: tint, power: 1.6 })
    c.fx.puffs('fumes', seg(t, 0.02, 1.3), { n: 12, at, reach: 0.6, size: 0.38, rise: 0.4, density: 0.35, shade: 0x243312, tint })
  },
  // Stars around a head that no longer knows where it is.
  daze(t, c, tint) {
    if (t <= 0 || t >= 1.6) return
    const top = V(c.foe.home.x, c.foe.height * 0.98, c.foe.home.z + 0.15),
      fade = Math.min(1, t * 8) * (1 - seg(t, 1.2, 1.6))
    for (let i = 0; i < 5; i++) {
      const a = (calm() ? 0 : t * 4.4) + (i * Math.PI * 2) / 5
      const at = top.clone().add(V(Math.cos(a) * 0.46, 0.08 * Math.sin(a * 2), Math.sin(a) * 0.34))
      c.fx.glow('star' + i, at, 0.15 * fade, tint, 1.5 * fade)
    }
    c.fx.ring('daze', seg(t, 0, 0.5), { at: top, size: 0.8, tint, power: 1.6 })
    c.fx.flare('daze', seg(t, 0, 0.24), { at: top, size: 1.2, tint, spin: c.salt, power: 3.2 })
  },
  chill(t, c, tint) {
    const at = c.foe.chest(0.5)
    splinters(c, 'shards', t, at, 14, 0xbfe4f2, 'ice', 0.09, 1.6)
    c.fx.puffs('mist', seg(t, 0, 1.3), { n: 16, at: at.clone().setY(0.5), reach: 0.9, flat_: 0.6, size: 0.45, density: 0.4, shade: 0x5d7f90, tint: 0xd8edf5 })
    c.fx.ring('frost', seg(t, 0, 0.7), { at: floor(c), size: 1.6, tint, power: 1.4 })
    fx.shine(at, tint, 9 * flash(seg(t, -0.02, 0.5)))
  },
  // Ice grows around the enemy and breaks later.
  freeze(t, c, tint) {
    lands.chill(t, c, tint)
    const hold = ease(seg(t, 0, 0.14)) * (1 - seg(t, 1.15, 1.3))
    if (hold > 0)
      c.fx.pieces('block', 13, 'ice', 0xa8d8ee, (m, i) => {
        const a = (i * Math.PI * 2) / 13 + 0.2,
          tall = c.foe.height * (0.3 + 0.3 * ((i * 7) % 5) * 0.25)
        m.position.set(c.foe.home.x + Math.cos(a) * c.foe.girth * 1.05, tall * 0.5 * hold, c.foe.home.z + Math.sin(a) * c.foe.girth * 0.85)
        m.rotation.set(Math.sin(a) * 0.3, a, -Math.cos(a) * 0.3)
        m.scale.set(0.17 * hold, tall * hold, 0.17 * hold)
      })
  },
  // A sign that hangs before the enemy and closes in.
  mark(t, c, tint) {
    const at = c.foe.chest(0.62).add(V(-0.05, 0, 0.3))
    const way = V(-1, 0.1, 0.5).normalize()
    for (const k of [0, 1])
      c.fx.ring('mark' + k, seg(t, 0.02 + k * 0.1, 1.05), { at, size: 0.95 - 0.4 * k, axis: way, tint, power: 2.2, wide: 0.07 })
    c.fx.glow('mark', at, 0.34 * bell(seg(t, 0, 1.1)), tint, 1.8 * bell(seg(t, 0, 1.1)))
  },
  // Cords that wind up around the body and tighten.
  bind(t, c, tint) {
    const grip = 1 - 0.42 * ease(seg(t, 0, 0.45)),
      tall = Math.min(1.5, c.foe.height * 0.7)
    for (const k of [0, 1, 2]) {
      const cord = (u) => {
        const a = u * 8 + k * 2.1
        return V(c.foe.home.x + Math.cos(a) * c.foe.girth * grip, 0.2 + u * tall, c.foe.home.z + 0.1 + Math.sin(a) * c.foe.girth * 0.8 * grip)
      }
      c.fx.trail('cord' + k, cord, ease(seg(t, 0.02 * k, 0.32)), { long: 0.95, width: 0.05, look: 'streak', tint, power: 1.9, fade: 1 - seg(t, 0.75, 1.1), seed: k * 4 })
    }
    c.fx.puffs('dust', seg(t, 0, 0.9), { n: 12, at: floor(c).setY(0.1), reach: 1, flat_: 1, size: 0.3, density: 0.45, shade: c.ground.shade, tint: c.ground.dust })
  },
  light(t, c, tint) {
    const beam = Math.min(1, Math.max(0, t) * 20) * (1 - ease(seg(t, 0.05, 0.6)))
    c.fx.pillar('light', beam, { at: floor(c), width: 0.8, height: 6, tint, power: 0.6, time: t })
    c.fx.ring('light', seg(t, 0, 0.6), { at: floor(c), size: 1.9, tint, power: 1.2 })
    fx.shine(c.foe.chest(0.6), tint, 10 * flash(seg(t, -0.02, 0.5)))
  },
  // Ground that stays bright under the enemy.
  hallow(t, c, tint) {
    lands.light(t, c, tint)
    c.fx.scar('holy', seg(t, 0, 2.2), { at: floor(c), size: 1.7, tint, power: 3, crack: 0.6, scorch: 0, seed: c.salt })
    c.fx.sparks('holy', seg(t, 0, 1.4), { n: 50, at: floor(c).setY(0.08), reach: 1.2, flat_: 1, rise: 1.3, delay: 0.5, size: 0.022, hot: 0xffffff, cool: tint, power: 2.8 })
  },
  blow(t, c, tint) {
    impact('charm', t, c.foe.chest(0.7), c, { weight: 0.8, tint })
    c.fx.ring('blow', seg(t, 0, 0.5), { at: floor(c), size: 2.2, tint, power: 1.1 })
  },
}
// What each spell shows: at the start, when it lands, and the color of both.
const looks = {
  jeer: ['shout', '', 0xffa04e],
  gash: ['', 'bleed', 0xb01616],
  brace: ['shell', '', 0xb9c4cf],
  hobble: ['', 'bind', 0xd2b48c],
  knock: ['', 'daze', 0xffd87a],
  warcry: ['shout', '', 0xff6a3c],
  finish: ['rise', 'blow', 0xff5a3a],
  stream: ['gather', '', 0x8fdcc0],
  lash: ['gather', 'burn', 0xff5a18],
  bark: ['gather', '', 0xb08a58],
  rain: ['rise', '', 0xb6e08a],
  hex: ['gather', 'bind', 0xb07fd0],
  spring: ['rise', '', 0x7fc8ec],
  tide: ['rise', '', 0x8fe0e8],
  barb: ['', 'bleed', 0xb01616],
  mark: ['', 'mark', 0xff5a40],
  twin: ['', '', 0xf0d9a4],
  snare: ['', 'bind', 0xc8a870],
  breath: ['gather', '', 0xf2f0dc],
  leaves: ['leaves', '', 0x4a5a2a],
  seeker: ['gather', '', 0xffdf9a],
  rebuke: ['shout', 'light', 0xffcb74],
  prayer: ['rise', '', 0xffe2a0],
  vow: ['shell', '', 0xffce7a],
  toll: ['', 'daze', 0xffe2a0],
  hallow: ['', 'hallow', 0xffc05a],
  shelter: ['rise', '', 0xffce7a],
  grace: ['rise', '', 0xfff0c0],
  cinder: ['', 'burn', 0xff5a18],
  lance: ['gather', 'chill', 0x9fdcf4],
  rime: ['shell', '', 0xa8def4],
  stars: ['gather', '', 0xffa04e],
  freeze: ['gather', 'freeze', 0x9fdcf4],
  clear: ['rise', '', 0xa8c8ff],
  comet: ['gather', 'burn', 0xff7a30],
  cuts: ['', '', 0xc9d6c0],
  fester: ['', 'poison', 0x86c23a],
  low: ['', 'daze', 0xffd87a],
  smoke: ['', '', 0x9aa4ad],
  seam: ['', 'mark', 0xe8e0cf],
  rush: ['rise', '', 0xe23a2a],
  throat: ['', 'bleed', 0xb01616],
}
export const tintOf = (spell) => looks[spell]?.[2]
export function charm(spell, t, c) {
  const [start, land, tint] = looks[spell]
  starts[start]?.(t, c, tint)
  if (!c.miss) lands[land]?.(t - c.hits[0], c, tint)
}
