// The five trading halls and the characters who work there.
import {
  accent,
  brass,
  glow,
  group,
  mesh,
  oak,
  part,
  piece,
  shadow,
  stage,
  stain,
  stone,
} from './models.js'
import {
  archway,
  candles,
  fire,
  interactive,
  light,
  place,
  updates,
} from './scene.js'
import { figure } from './figures.js'
// Files each place loads when the player goes there.
export const needs = {
  auction: ['halls_auction'],
  trainers: ['halls_guild', 'halls_stations'],
  masters: ['halls_guild', 'halls_stations'],
  home: ['halls_workshop', 'halls_stations'],
  market: [],
  portal: [],
}
const merchant = {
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
// Station meshes by profession, and the professions taught in each hall. The
// tanning rack has no mesh and is assembled by furnish.
const anchors = ['Kettle', 'Anvil', 'Gears', 'Loom', 'Retort', 'Altar']
const halls = { trainers: [0, 1, 2, 6], masters: [3, 4, 5] }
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
// A hide stretched on an oak frame over a tanning tub.
function furnish(j, root) {
  if (anchors[j]) return mesh(anchors[j], 0, 0, 0, 1, root)
  for (const k of [-1, 1]) {
    part(root, 'box', oak, k * 0.52, 0.76, 0, 0.09, 1.52, 0.09)
    part(root, 'box', oak, k * 0.52, 0.05, 0.02, 0.13, 0.1, 0.62)
    part(root, 'box', oak, k * 0.52, 0.34, 0.16, 0.06, 0.66, 0.06).rotation.x =
      -0.5
    part(root, 'box', brass, k * 0.52, 1.53, 0, 0.12, 0.05, 0.12)
    // Forelegs and hind legs of the hide with their lacing.
    for (const [y, tilt] of [
      [1.2, 0.8],
      [0.62, -0.8],
    ]) {
      part(
        root,
        'rock',
        0xb06a37,
        k * 0.29,
        y,
        0.03,
        0.2,
        0.09,
        0.022,
      ).rotation.z = k * tilt
      part(
        root,
        'box',
        0xeed9a8,
        k * 0.44,
        y + Math.sign(tilt) * 0.12,
        0.03,
        0.16,
        0.016,
        0.016,
      ).rotation.z = k * tilt
    }
    part(root, 'box', 0xeed9a8, k * 0.41, 0.91, 0.03, 0.2, 0.016, 0.016)
  }
  for (const y of [0.32, 1.45]) part(root, 'box', oak, 0, y, 0, 1.2, 0.09, 0.08)
  part(root, 'ball', 0xb06a37, 0, 0.91, 0.03, 0.33, 0.43, 0.026)
  part(root, 'ball', 0xd9975a, 0, 0.91, 0.045, 0.2, 0.3, 0.022)
  part(root, 'tube', oak, 0.12, 0.13, 0.44, 0.27, 0.26, 0.21)
  part(root, 'tube', brass, 0.12, 0.18, 0.44, 0.28, 0.035, 0.22)
  part(root, 'tube', 0x6d3b1c, 0.12, 0.262, 0.44, 0.235, 0.01, 0.175)
}
function residents(room) {
  const list = merchant[room]
  const gap = [0, 0, 2.18, 1.69, 1.5][list.length]
  list.forEach((def, i) => {
    const x = (i - (list.length - 1) / 2) * gap
    const scale = { smith: 1.16, cook: 0.91, orc: 1.1 }[def[0]] || 1.05
    const { rig } = figure(def, {
      x,
      y: def[0] === 'cook' ? 0.075 : 0,
      size: scale,
      phase: 1.93 * i,
    })
    rig.rotation.y = -x * 0.155
    interactive(
      rig,
      '[data-a="talk"][data-v="' + i + '"]',
      { cook: 2.31, orc: 2.2 }[def[0]] || 2.09,
    )
  })
}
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
const stations = ['Kettle', 'Anvil', 'Gears', 'Loom', 'Retort', 'Altar', 'Rack']
// Masters keep a floating crystal over their station. The altar always has one.
function station(j, root, rank = 0) {
  place(stations[j], 0, 0, 0, 1, root)
  if (j !== 5 && rank < 2) return
  const size = j === 5 ? 1 : 0.42,
    y = j === 5 ? 1.36 : 1.72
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
export function interior(room, s) {
  accent.value.set(0)
  if (needs[room].length) {
    if (room === 'auction') place('Auction')
    if (room === 'home') workshop(s)
    if (halls[room]) guild(room)
    if (merchant[room]) residents(room)
    return
  }
  const home = room === 'home',
    auction = room === 'auction',
    market = room === 'market'
  if (market) booth()
  else if (!home && !auction) castle(room === 'masters')
  else mesh('GreatHall')
  if (home) mesh('Carpet', 0, 0.014, 0.1, 1.23)

  if (home) {
    for (const k of [-1, 1]) {
      if (Object.keys(s.skills).length <= 3)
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
        z = keys.length <= 3 ? 0.38 : row ? 1.5 : -1.12
      const rig = group(
        x,
        0,
        z,
        (keys.length > 3 ? 0.74 : 1) + s.skills[id].rank * 0.04,
      )
      furnish(id, rig)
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
    halls[room].forEach((j, i, { length }) => {
      const x = (i - (length - 1) / 2) * (length > 3 ? 1.5 : 1.64)
      furnish(j, group(x, 0, 0.93, length > 3 ? 0.72 : 0.79))
      shadow(stage, x, 0.01, 0.93, 1.84, 1.04)
      if (j === 0)
        for (let k = -1; k <= 1; k++)
          fire(stage, x + k * 0.183, 0.195, 1.169, 1.57)
    })
  }
  if (merchant[room]) residents(room)
}
