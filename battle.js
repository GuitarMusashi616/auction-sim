// The fights and the camps between them.
import { goods, weapons } from './items.js'
import { team } from './party.js'
import {
  glow,
  group,
  mesh,
  oak,
  part,
  stage,
  stone,
} from './models.js'
import { arena } from './arenas.js'
import { clamp, fire, light, updates, view } from './scene.js'
import { figure } from './figures.js'
import { enchanted, outfitFor } from './wardrobe.js'
const monsters = [
  ['fiend', 'coat', '802514', 'Dagger'],
  ['Wolf'],
  ['troll', 'plate', '383044', 'Sword'],
  ['fiend', 'robe', 'c34a10', 'Staff'],
  ['Spider'],
  ['fiend', 'plate', 'a32313', 'Sword'],
]
// Seconds since the last round, sped up with the battle.
const beat = (t) => (t - view.turn) * view.current.s.haste
// The fight on screen. A camp shows the party at rest.
const clash = (s) => (s.fight?.camp ? null : s.fight)
function pulse(t, phase) {
  const f = clash(view.current.s)
  if (!f?.damage) return 0
  if (phase === 3)
    return f.hp ? Math.sin(Math.PI * clamp((beat(t) - 0.34) / 0.34, 0, 1)) : 0
  return Math.sin(Math.PI * clamp((beat(t) - phase * 0.046) / 0.46, 0, 1))
}
export function fight(s) {
  arena(s.dungeon)
  const fighting = !!clash(s),
    crew = team(s)
  if (s.fight?.camp) return camp(s)
  crew.forEach((m, i) => {
    const x = fighting ? -1.17 - i * 0.68 : (i - (crew.length - 1) * 0.5) * 1.32
    const def = outfitFor(m)
    const { rig } = figure(def, {
      x,
      z: fighting ? i * 0.61 - 0.32 : 0.61,
      size: 0.904,
      phase: i,
      swinging: fighting ? (t) => pulse(t, i) : null,
    })
    rig.rotation.y = fighting ? 1.1 : -x * 0.24

    if (!fighting) return
    const f = s.fight
    const type = goods[m.gear.weapon]?.type
    const { ranged } = weapons[type] || {}
    const aura = enchanted(m.gear)
    const color =
      aura || { gun: 0xffd27a, staff: 0x57dbff, wand: 0xc58aff }[type]
    // Stagger the party's strikes, then give the surviving enemy a counterattack.
    const arc = part(
      stage,
      'arc',
      aura || 0xffcf65,
      0.57,
      1,
      0.21,
      0.66,
      0.76,
      0.44,
    )
    arc.castShadow = false
    const sparks = Array.from({ length: 7 }, () =>
      glow(stage, 0, 0, 0, 0.1, 0.1, color || 0xffb94c),
    )
    updates.push((t) => {
      const age = beat(t) - i * 0.046
      const progress = clamp((age - 0.16) / 0.255, 0, 1)
      const hit = m.hp > 0 && f.damage && progress > 0 && progress < 1
      arc.visible = !!hit && !ranged && !!type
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
      const blow = f.events.find(
        (e) => e.i === i && ['hit', 'crit', 'dodge'].includes(e.kind),
      )
      const counter = blow
        ? Math.sin(Math.PI * clamp((beat(t) - 0.42) / 0.27, 0, 1))
        : 0
      if (m.hp > 0) {
        // Lean back from a hit, or step aside when it misses.
        const dodged = blow?.kind === 'dodge'
        rig.rotation.z = (dodged ? 0 : 0.28) * counter
        rig.position.x -= counter * 0.28
        if (dodged) rig.position.z += counter * 0.34
      }
    })
    const shot = glow(stage, x, 1, 0, 0.4, 0.4, color || 0xffc868)
    const arrow = group(0, 0, 0)
    if (type === 'bow') {
      part(arrow, 'box', 0xe8d5a5, 0, 0, 0, 0.62, 0.022, 0.022)
      part(arrow, 'rock', 0xc9d4dc, 0.33, 0, 0, 0.07, 0.035, 0.035)
      part(arrow, 'box', 0xd9523a, -0.27, 0, 0, 0.13, 0.08, 0.012)
    }
    updates.push((t) => {
      const action = clamp((beat(t) - i * 0.052) / 0.385, 0, 1)
      const strike = m.hp > 0 && f.damage ? pulse(t, i) : 0
      rig.position.x = x + strike * (ranged ? 0.15 : 1.42 + i * 0.62)
      rig.position.y = 0.11 * strike
      rig.position.z = (i * 0.61 - 0.32) * (1 - 0.68 * strike)
      shot.visible =
        m.hp > 0 &&
        f.damage > 0 &&
        action > 0 &&
        action < 1 &&
        (ranged || action > 0.68)
      shot.position.set(
        ranged ? x + (1 - x) * action : 0.48,
        1 + Math.sin(action * Math.PI) * 0.23,
        (1 - action) * rig.position.z,
      )
      shot.scale.setScalar(
        ({ staff: 0.95, wand: 0.7, bow: 0.3 }[type] || 0.52) *
          Math.sin(action * Math.PI),
      )
      arrow.visible = shot.visible && type === 'bow'
      arrow.position.copy(shot.position)
      arrow.rotation.z = 0.32 * Math.cos(action * Math.PI)

      if (m.hp <= 0) rig.rotation.z = 1.55
      if (m.hp <= 0) rig.position.y = 0.184
    })
  })
  if (fighting) {
    const f = s.fight
    const { rig: foe } = figure(monsters[f.foe], {
      x: 1.484,
      size: f.foe === 5 ? 1.37 : 1.08,
      phase: 3,
      swinging: (t) => pulse(t, 3),
    })
    foe.rotation.y = -1.1
    if (f.foe === 3)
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
      const age = beat(t)
      const recoil = f.damage
        ? Math.sin(Math.PI * clamp((age - 0.19) / 0.22, 0, 1))
        : 0
      const counter =
        f.hp && f.target != null
          ? Math.sin(Math.PI * clamp((age - 0.34) / 0.34, 0, 1))
          : 0
      const fall = f.hp ? 0 : clamp((age - 0.27) / 0.36, 0, 1)
      foe.position.x =
        1.484 + recoil * 0.24 - counter * (1.5 + (f.target || 0) * 0.62)
      foe.position.z = counter * ((f.target || 0) * 0.61 - 0.32)
      foe.rotation.z = -0.21 * recoil + 0.22 * counter - 1.48 * fall * fall
      foe.position.y = 0.22 * fall
    })
  }
}
// The party rests around a fire between fights. Fallen members are missing.
function camp(s) {
  const pit = group(0, 0, 0.12, 1.15)
  for (let i = 0; i < 9; i++) {
    const a = (i * Math.PI) / 4.5
    const [x, z] = [0.5 * Math.cos(a), 0.42 * Math.sin(a)]
    part(pit, 'rock', stone, x, 0.06, z, 0.13, 0.11, 0.12)
  }
  for (const k of [-1, 0, 1]) {
    const log = part(pit, 'tube', oak, k * 0.05, 0.11, 0, 0.06, 0.78, 0.06)
    log.rotation.set(Math.PI / 2 - 0.12, 0, k * 1.05)
  }
  for (let i = 0; i < 7; i++) {
    const a = i * 2.4
    const size = 3.6 + (i % 3)
    fire(pit, 0.13 * Math.cos(a), 0.36, 0.13 * Math.sin(a), size)
  }
  glow(pit, 0, 0.4, 0.05, 2.1, 1.6, 0xff6d24, 0.38)
  light(0, 0.95, 0.5, 0xff7a26, 7, 5.5, true)
  const crew = team(s)
  crew.forEach((m, i) => {
    if (m.hp <= 0) return
    const side = i - (crew.length - 1) / 2
    const z = side ? 0.05 : -0.95
    const { rig } = figure(outfitFor(m), {
      x: side * 1.4,
      z,
      size: 0.904,
      phase: i * 1.7,
    })
    rig.rotation.y = -side * 0.95
    mesh('Cask', side * 2.15, 0, z - 0.5, 0.62)
  })
}
