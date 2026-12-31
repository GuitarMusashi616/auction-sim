// The five trading halls and the characters who work there. The rooms themselves are
// modeled and lit in models/halls_*.py, with their lamps and flames.
import * as T from './assets/engine.js'
import { accent, glow, group, piece, shadow, stage, stain } from './models.js'
import { interactive, light, place, sky, updates, view } from './scene.js'
import { figure, files } from './figures.js'
// Files each place loads when the player goes there.
export const needs = {
  auction: ['halls_auction'],
  trainers: ['halls_guild', 'halls_stations'],
  masters: ['halls_guild', 'halls_stations'],
  home: ['halls_workshop', 'halls_stations'],
  market: ['halls_market'],
  portal: ['halls_gate'],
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
}
function guild(room) {
  const { light: color, glass } = wings[room]
  place('Guild')
  accent.value.set(color)
  stain(glass)
  light(0, 3.1, -3.7, color, 5, 6)
  halls[room].forEach((j, i, { length }) => {
    const x = (i - (length - 1) / 2) * (length > 3 ? 1.5 : 1.64)
    const size = length > 3 ? 0.72 : 0.79
    station(j, group(x, 0, 0.93, size))
    shadow(stage, x, 0.02, 0.93, 1.5, 1.04)
  })
}
// Masters keep a floating crystal over their station. The altar always has one.
function station(j, root, rank = 0) {
  place(stations[j], 0, 0, 0, 1, root)
  if (j !== 5 && rank < 2) return
  const size = j === 5 ? 1 : 0.42,
    y = heights[j]
  const crystal = piece('Crystal', 0, y, 0, size, root)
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
  keys.forEach((id, i) => {
    const row = Math.floor(i / 3),
      cols = Math.min(3, keys.length - row * 3)
    const x = ((i % 3) - (cols - 1) * 0.5) * 1.95,
      z = keys.length <= 3 ? 0.38 : row ? 1.5 : -1.12
    const { rank } = s.skills[id]
    const rig = group(x, 0, z, (keys.length > 3 ? 0.74 : 1) + rank * 0.04)
    station(Number(id), rig, rank)
    shadow(rig, 0, 0.022, 0, 1.9, 1.5)
    interactive(
      rig,
      '[data-a="bench"][data-v="' + id + '"]',
      keys.length > 3 ? 0.24 : 1.78,
    )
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
function welcome(room) {
  const list = residents[room]
  // Soft light from the viewer's side keeps faces readable in warm rooms.
  if (room !== 'market') light(0, 2.35, room === 'auction' ? 3.3 : 3.7, 0xffe6cc, room === 'auction' ? 13 : 17, 7.5)
  const gap = [0, 0, 2.18, 1.69, 1.5][list.length]
  list.forEach((def, i) => {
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
  })
}
export function interior(room, s) {
  accent.value.set(0)
  if (room === 'auction') place('Auction')
  else if (room === 'market') square()
  else if (room === 'home') workshop(s)
  else guild(room)
  if (residents[room]) welcome(room)
}
