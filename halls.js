// The trading halls, the class hall and the characters who work there. The rooms themselves are
// modeled and lit in models/halls_*.py, with their lamps and flames.
import * as T from './assets/engine.js'
import { accent, glow, group, piece, shadow, stage, stain } from './models.js'
import { interactive, light, place, sky, updates, view } from './scene.js'
import { figure, files } from './figures.js'
import { goods } from './items.js'
import { piece as arm } from './gear.js'
import { outfitFor } from './wardrobe.js'
// Files each place loads when the player goes there.
export const needs = {
  auction: ['halls_auction'],
  trainers: ['halls_guild', 'halls_stations'],
  masters: ['halls_guild', 'halls_stations'],
  home: ['halls_workshop', 'halls_stations'],
  market: ['halls_market'],
  portal: ['halls_gate'],
  vanguard: ['halls_guild', 'halls_classes', 'gear'],
  mystic: ['halls_guild', 'halls_classes', 'halls_stations', 'gear'],
  shadow: ['halls_guild', 'halls_classes', 'gear'],
}
// Gear by kind and rank, as recruits wear it.
function wearing(list, weaponRune) {
  const gear = Object.fromEntries(list.split(' ').map((id) => [goods[id].slot, id]))
  return weaponRune ? { ...gear, weaponRune } : gear
}
export const residents = {
  auction: [
    ['gob', 'coat', 'a32625', 'Gavel'],
    ['vex', 'robe', '156058', ''],
  ],
  trainers: [
    ['cook', 'apron', 'e7d7bd', 'Spoon'],
    ['smith', 'apron', '4b576c', 'Hammer'],
    ['tinker', 'coat', '80622c', 'Spanner'],
    ['orc', 'apron', '7d4c2a', 'Dagger'],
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
  // The trainers are heroes in the best gear of their class.
  vanguard: [
    outfitFor({ type: 0, gear: wearing('axe_4 plate_4 bracers_4 cloak_2', 'ember_4') }),
    outfitFor({ type: 3, gear: wearing('mace_3 plate_3 bracers_3 cloak_3') }),
  ],
  mystic: [
    outfitFor({ type: 4, gear: wearing('staff_4 robe_3 cuffs_3 cloak_3') }),
    outfitFor({ type: 1, gear: wearing('staff_2 robe_2 hood_1 cuffs_2 ward_4') }),
  ],
  shadow: [
    outfitFor({ type: 2, gear: wearing('bow_4 jerkin_3 bands_3 cloak_1') }),
    outfitFor({ type: 5, gear: wearing('dagger_4 jerkin_4 hood_4 bands_4', 'venom_4') }),
  ],
}
// The files of the people who work in a place.
export const staff = (room) => (residents[room] || []).flatMap(files)
// Craft stations by profession, and the professions taught in each hall.
const stations = ['Kettle', 'Anvil', 'Gears', 'Loom', 'Retort', 'Altar', 'Rack']
// How high above each station its crystal floats.
const heights = [1.3, 1.3, 1.5, 1.62, 1.55, 1.36, 1.72]
const halls = { trainers: [0, 1, 2, 6], masters: [3, 4, 5] }
// One vaulted room serves both wings. The window sets them apart.
const wings = {
  trainers: { light: 0x4f9bff, glass: ['#3f93ff', '#1f3fb8', '#ffcf86'] },
  masters: { light: 0x9a5cff, glass: ['#a878ff', '#4a24b0', '#ff9fd0'] },
  vanguard: { light: 0xff7a3c, glass: ['#e0562c', '#8f1f1a', '#ffd48a'] },
  mystic: { light: 0x5cc0e8, glass: ['#58b8dc', '#2f5f9c', '#e6f3d0'] },
  shadow: { light: 0x74b06a, glass: ['#5f9c62', '#1f4a44', '#e8c878'] },
}
function guild(room) {
  const { light: color, glass } = wings[room]
  place('Guild')
  accent.value.set(color)
  stain(glass)
  light(0, 3.1, -3.7, color, 5, 6)
  furnish(room)
  return halls[room]?.map((j, i, { length }) => {
    const x = (i - (length - 1) / 2) * (length > 3 ? 1.5 : 1.64)
    const size = length > 3 ? 0.72 : 0.79
    const root = group(x, 0, 0.93)
    station(j, group(0, 0, 0, size, root))
    shadow(root, 0, 0.02, 0, 1.5, 1.04)
    return root
  })
}
// What stands around the trainers: model, place, turn and size.
const furniture = {
  vanguard: [
    ['Arms', 0, -1.55, 0, 1.12],
    ['Pell', -2.62, -0.35, 0.45, 1],
    ['Pell', 2.7, -0.75, -0.5, 1],
  ],
  mystic: [
    ['Tomes', -2.62, -0.55, 0.42, 1.05],
    ['Lectern', -0.1, -0.75, 0.15, 1],
    ['Totem', 2.62, -0.45, -0.35, 1.12],
  ],
  shadow: [
    ['Butt', -2.6, -0.55, 0.45, 1.08],
    ['Arms', 0, -1.55, 0, 1.05],
    ['Stash', 2.45, -0.45, -0.4, 1.02],
  ],
}
// Real weapons on the rack, from left to right.
const armory = {
  vanguard: ['sword_4', 'axe_3', 'mace_2', 'sword_2', 'mace_4', 'axe_1'],
  shadow: ['bow_2', 'dagger_3', 'bow_3', 'sword_1', 'dagger_2', 'bow_1'],
}
function furnish(room) {
  for (const [name, x, z, turned, size] of furniture[room] || []) {
    const base = place(name, x, 0, z, size)
    base.rotation.y = turned
    shadow(stage, x, 0.021, z, 1.7 * size, 1.1 * size)
    if (name !== 'Arms') continue
    armory[room].forEach((id, i) => {
      const hold = arm(id, base)
      if (!hold) return
      // Points up, with the pommel on the lower beam and the flat to the front.
      const box = new T.Box3().setFromObject(hold.children[0])
      const tall = box.max.y - box.min.y,
        fit = Math.min(1, 1.2 / tall)
      hold.scale.setScalar(fit)
      hold.rotation.set(-0.16, Math.PI / 2, 0, 'XYZ')
      hold.position.set(-0.7 + i * 0.28, 0.27, 0.2)
      hold.updateWorldMatrix(true, true)
      const low = new T.Box3().setFromObject(hold).min.y
      hold.position.y += (0.25 * size - low) / size
    })
  }
}
// Masters keep a floating crystal over their station. The altar always has one.
function station(j, root, rank = 0) {
  place(stations[j], 0, 0, 0, 1, root)
  if (j !== 5 && rank < 2) return
  const size = j === 5 ? 1 : 0.42,
    y = heights[j]
  const crystal = piece('Crystal', 0, y, 0, size, root)
  crystal.userData.moves = true
  glow(root, 0, y, 0, 1.3 * size, 1.3 * size, 0x8a5cff, 0.34)
  updates.push((t) => {
    crystal.rotation.y = t * 0.6
    crystal.position.y = y + 0.04 * Math.sin(t * 1.6)
  })
}
function workshop(s) {
  place('Workshop')
  const keys = Object.keys(s.skills)
  if (keys.length <= 3)
    for (const k of [-1, 1])
      place('Chair', k * 2.43, 0, -1.2, 1.09).rotation.y = -k * 0.78
  // All seven fit with four in the back row.
  const wide = keys.length > 6 ? 4 : 3
  const upright = benches(keys.length)
  const rigs = keys.map((id, i) => {
    const row = Math.floor(i / wide),
      cols = Math.min(wide, keys.length - row * wide)
    const x = ((i % wide) - (cols - 1) * 0.5) * (cols > 3 ? 1.6 : 1.95),
      z = keys.length <= 3 ? 0.38 : row ? 1.5 : -1.12
    const { rank } = s.skills[id]
    const rig = group(x, 0, z, (keys.length > 3 ? 0.74 : 1) + rank * 0.04)
    station(Number(id), rig, rank)
    shadow(rig, 0, 0.022, 0, 1.9, 1.5)
    const label = interactive(
      rig,
      '[data-a="bench"][data-v="' + id + '"]',
      keys.length > 3 ? 0.24 : 1.78,
    )
    return { rig, label, spots: [[x, z], upright[i]] }
  })
  const small = keys.length > 3
  view.arrange = (tall) => {
    for (const { rig, label, spots } of rigs) {
      ;[rig.position.x, rig.position.z] = spots[+tall]
      if (small) label.height = tall ? 1.05 : 0.24
    }
    view.shot = {
      eye: new T.Vector3(0, tall ? 3.6 : 3.17, 5.7),
      look: new T.Vector3(0, 1.09, 0),
      roof: 3.8,
      head: small ? 0 : 40,
      cast: rigs.length
        ? rigs.map(({ rig }) => ({ at: rig.position, wide: small ? 1.15 : 1.5, low: 0, high: small ? 1.2 : 1.75 }))
        : [{ at: new T.Vector3(0, 0, -1), wide: 3, low: 0, high: 2 }],
    }
  }
}
// Upright, the stations stand in pairs, with the odd one behind them.
function benches(n) {
  const rows = Math.ceil(n / 2)
  return Array.from({ length: n }, (_, i) => {
    const odd = n % 2,
      row = Math.floor((i + odd) / 2)
    const x = odd && !i ? 0 : (i + odd) % 2 ? 1 : -1
    return n > 3 ? [x * 0.95, -1.7 + row * (3.9 / (rows - 1))] : [x * 0.95, n > 2 ? row * 1.9 - 1 : 0.38]
  })
}
// The sky and the moonlight around the portal.
export function nightfall() {
  stage.background = null
  stage.fog = new T.FogExp2(0x1b2748, 0.03)
  view.fill.color.set(0x9db4ea)
  view.fill.groundColor.set(0x4a4450)
  view.fill.intensity = 1.1
  sky({
    top: 0x0a1330,
    side: 0x1a2c5c,
    haze: 0x35508c,
    light: 0xcfdcff,
    sun: [0.42, 0.42, -0.8],
    disk: 0.055,
    clouds: 0.3,
    cloud: 0x33456f,
    stars: 1,
  })
}
function square() {
  place('Market')
  stage.background = null
  stage.fog = new T.Fog(0xb9d0e2, 16, 150)
  view.fill.color.set(0xcfe2ff)
  view.fill.groundColor.set(0x8f8a5c)
  view.fill.intensity = 1.7
  sky({
    top: 0x2f6cc0,
    side: 0x86b6e6,
    haze: 0xdce6e6,
    light: 0xfff0cc,
    sun: [-0.62, 0.72, 0.62],
    clouds: 0.62,
  })
}
// Where people stand on an upright screen, by their number. The two in the middle of four
// are the shortest, so they stand in front. Everyone else has a neighbor behind a counter.
const ranks = {
  3: [[-0.85, -0.8], [0, 1.1], [0.85, -0.8]],
  4: [[-0.62, -1.6], [-1.02, 1.15], [1.02, 1.15], [0.62, -1.6]],
}
const nearer = { auction: 0.84, market: 1 }
// The camera of each room: height and distance, upright and otherwise, and what it must
// stay below.
const views = {
  auction: { high: [1.704, 2.3], far: 5.1, look: 1.7, roof: 3 },
  market: { high: [1.704, 2.3], far: 5.2, look: 1.46, roof: 4 },
}
const nave = { high: [2.186, 3.9], far: 6.35, look: 1.5, roof: 4.3 }
function welcome(room, benches) {
  const list = residents[room]
  // Soft light from the viewer's side keeps faces readable in warm rooms.
  if (room !== 'market') light(0, 2.35, room === 'auction' ? 3.3 : 3.7, 0xffe6cc, room === 'auction' ? 13 : 17, 7.5)
  // Class trainers have no counter in front of them and stand further apart.
  const gap = furniture[room] ? 2.5 : [0, 0, 2.18, 1.69, 1.5][list.length]
  const crew = list.map((def, i) => {
    const x = (i - (list.length - 1) / 2) * gap
    // Goblins stand on a step to look over the counter.
    const small = room === 'auction'
    const { rig, height } = figure(def, {
      x,
      y: small ? 0.42 : 0,
      size: small ? 1.12 : 1,
      phase: 1.93 * i,
    })
    rig.rotation.y = -x * 0.155
    const talk = '[data-a="talk"][data-v="' + i + '"]'
    interactive(rig, talk, height / rig.scale.y + 0.16)
    return { rig, height, x, bench: benches?.[i], side: benches?.[i].position.x }
  })
  const { high, far, look, roof } = views[room] || nave
  const counter = !!views[room]
  view.arrange = (tall) => {
    crew.forEach(({ rig, x, bench, side }, i) => {
      const [u, z] = tall ? ranks[list.length] ? ranks[list.length][i] : [Math.sign(x) * (nearer[room] || 0.82), 0] : [x, 0]
      rig.position.x = u
      rig.position.z = z
      rig.rotation.y = -u * 0.155
      bench?.position.set(tall ? u : side, 0, z + 0.93)
    })
    view.shot = {
      eye: new T.Vector3(0, high[+tall], far),
      look: new T.Vector3(0, look, 0),
      roof,
      head: 40,
      // Feet are the first thing to go where there is little height.
      cast: crew.map(({ rig, height }) => ({ at: rig.position, wide: benches ? 1.35 : 1.15, low: counter ? 0.55 : tall ? 0 : 0.6, high: height })),
    }
  }
}
export function interior(room, s) {
  accent.value.set(0)
  if (room === 'auction') place('Auction')
  else if (room === 'market') square()
  else if (room === 'home') workshop(s)
  const benches = furniture[room] || halls[room] ? guild(room) : null
  if (residents[room]) welcome(room, benches)
}
