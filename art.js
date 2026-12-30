import { goods, rarities } from './items.js'
// Miniatures share a 48-unit canvas, dark outlines and a top-left highlight.
const path = (fill, d) => `<path fill="#${fill}" d="${d}"/>`
const oval = (fill, x, y, r, h = r) =>
  `<ellipse fill="#${fill}" cx="${x}" cy="${y}" rx="${r}" ry="${h}"/>`
const line = (color, width, d) =>
  `<path fill="none" stroke="#${color}" stroke-width="${width}" d="${d}"/>`
const turn = (angle, html) =>
  `<g transform="rotate(${angle} 24 24)">${html}</g>`
const mirror = (html) =>
  html + `<g transform="matrix(-1 0 0 1 48 0)">${html}</g>`
const gold = 'ffce64',
  light = 'fff4cb',
  ice = 'bdeaff',
  wood = '9f5c30'
const shine = path('ffffff', 'M12 10l2 5 5 2-5 2-2 5-2-5-5-2 5-2Z')
const glory =
  '<path fill="#ffb02e" fill-opacity=".32" stroke="none" d="M24 0L30 15 46 9 36 23 48 34 32 34 24 48 16 34 0 34 12 23 2 9 18 15Z"/>'
const art = {
  bottle:
    path('87b4c9', 'M17 9H31V18Q43 24 39 36L34 43H14L9 36Q5 24 17 18Z') +
    path('243843', 'M20 13H28V21Q40 26 33 38H15Q8 26 20 21Z') +
    path(wood, 'M17 4H31L30 11H18Z') +
    line(ice, 3, 'M15 12H33M14 32Q13 28 18 25'),
  ore:
    path('77879c', 'M3 31L9 17 23 7 38 12 45 31 32 40 14 40Z') +
    path(ice, 'M9 17L23 7 38 12 25 21Z') +
    path('c58050', 'M8 33L17 21 24 26 18 38ZM29 35L36 18 40 29Z'),
  coal:
    path('323044', 'M2 34L8 19 19 16 26 6 39 11 46 33 34 41 14 40Z') +
    path('717491', 'M8 19L19 16 28 24 13 26ZM20 16L26 6 39 11 32 17Z') +
    path('141827', 'M13 26L28 24 35 38 18 40Z'),
  crystal:
    path('7061ed', 'M7 17L24 3 41 17 34 35 24 45 13 35Z') +
    path('52edff', 'M7 17L24 3 17 20 24 45 13 35ZM17 20L24 3 33 20Z') +
    shine,
  hide:
    path(
      'ba6338',
      'M6 11L13 4Q23 16 35 4L43 11Q31 23 44 36L35 44Q23 32 12 44L4 37Q17 24 6 11Z',
    ) +
    path('ecaa5d', 'M13 13Q24 19 35 13Q30 26 36 36Q23 30 13 36Q19 23 13 13Z'),
  junk:
    path('f4e0b8', 'M10 7Q26 2 39 12Q35 36 9 44Q24 25 10 7Z') +
    path('bd956f', 'M10 7Q26 2 39 12L38 17L14 13Z M16 17L28 21 22 24 25 29'),
  bread:
    path('d87b2c', 'M4 28Q9 11 32 9Q46 8 44 24Q40 36 15 40Q2 40 4 28Z') +
    path(gold, 'M5 28Q14 7 35 10Q43 11 42 17Q36 29 13 34Q5 35 5 28Z') +
    path(light, 'M13 18L22 28 18 15ZM24 12L33 22 29 10Z'),
  water:
    path(
      '81dae9',
      'M16 4H32L30 13Q38 18 37 25V40Q24 46 11 40V25Q10 18 18 13Z',
    ) +
    path('228ee9', 'M11 24Q18 20 24 24T37 24V40Q24 46 11 40Z') +
    path('f5cf87', 'M15 4H33V10H15Z') +
    path('e6ffff', 'M18 17L15 21V35L18 36Z') +
    oval(ice, 29, 32, 3),
  pearl:
    path('5d7f9b', 'M3 27Q8 8 24 8T45 27Q36 43 24 43T3 27Z') +
    path('a9d6e0', 'M8 27Q13 14 24 14T40 27Q32 36 24 36T8 27Z') +
    oval('f6ecff', 24, 26, 10) +
    oval('ffffff', 21, 22, 3, 2),
  scale:
    path('5f2c86', 'M24 3Q44 10 42 29L24 46 6 29Q4 10 24 3Z') +
    path('b45cf0', 'M24 3Q44 10 42 29L24 38Z') +
    path('e5b0ff', 'M24 10Q14 14 13 26L24 34Z') +
    line('5f2c86', 1.6, 'M24 4V45M13 26L6 29M35 26L42 29'),
  heart:
    path('8d1f1c', 'M24 45L5 26Q0 9 14 7 21 7 24 14 27 7 34 7 48 9 43 26Z') +
    path(
      'ff6b2b',
      'M24 38L11 24Q9 13 16 13 22 14 24 21 26 14 32 13 39 13 37 24Z',
    ) +
    path('ffe07a', 'M24 33Q15 26 23 17 23 23 28 21 32 27 24 33Z'),
}
for (const [id, c] of Object.entries({
  herb: '70d445',
  grain: 'ffbf3d',
  flax: '91afff',
})) {
  art[id] =
    path('a5bd4d', 'M8 42L36 7 13 44Z') +
    [0, 1, 2]
      .map(
        (i) =>
          `<g transform="translate(${i * 6} ${-i * 7})">${path(c, id === 'herb' ? 'M15 35Q2 34 3 19Q17 21 15 35ZM15 35Q24 22 32 29Q26 39 15 35Z' : 'M15 35Q5 29 11 21Q19 24 15 35ZM15 35Q20 25 28 29Q24 37 15 35Z')}</g>`,
      )
      .join('') +
    oval(c, 35, 9, 5, 7)
}
for (const [id, c] of [
  ['salve', 'ef284f'],
  ['dew', '3556fa'],
])
  art[id] =
    path(ice, 'M20 14H28V26H20Z') +
    path('c08a55', 'M19 9H29V15H19Z') +
    oval(c, 24, 32, 11) +
    oval('ffffff', 19, 28, 2, 3)
art.bank =
  path(
    '8e9cb9',
    'M4 39H44V44H4ZM8 18H14V37H8ZM21 18H27V37H21ZM34 18H40V37H34Z',
  ) +
  path('d9e7fa', 'M2 16L24 3 46 16Z') +
  oval('43ada9', 24, 11, 4)
art.castle =
  path('becdea', 'M4 42V12H10V17H15V12H20V26H28V12H33V17H38V12H44V42Z') +
  path('bd4762', 'M16 12L24 2 32 12Z') +
  path('748aae', 'M17 12H31V32H17Z') +
  path('322638', 'M18 42V34Q24 23 30 34V42Z')
art.anvil =
  path('816148', 'M14 32H34L40 44H8Z') +
  path('8497ae', 'M3 13H45L41 23Q29 23 30 31L36 36H11L17 31Q19 24 13 24Z') +
  path('daedff', 'M2 13H20V9H46V17H7Z')
art.stall =
  path('9d5c3d', 'M7 16H41V43H7Z') +
  path('392c30', 'M11 18H37V31H11Z') +
  path('49c9ae', 'M3 20L9 6H39L45 20Z') +
  path('ffe4ce', 'M12 20L16 6H21L20 20ZM28 20L27 6H32L36 20Z') +
  oval('f65e53', 18, 29, 4) +
  oval('74cd63', 27, 29, 4)
art.portal =
  oval('724ea5', 24, 24, 18, 22) +
  oval('50daff', 24, 24, 13, 18) +
  oval('252154', 25, 25, 9, 14) +
  shine
art.bag =
  path('965536', 'M15 15V8Q24 -1 33 8V15H29V10Q24 5 19 10V15Z') +
  path('c2673c', 'M8 41V17Q8 9 24 9T40 17V41Q24 47 8 41Z') +
  path('3b9c9a', 'M5 12H43L39 24 24 28 9 24Z') +
  path('85422e', 'M13 30H35V40H13Z') +
  path('f4b780', 'M20 19H28V29H20Z') +
  oval('d7faff', 24, 24, 2)

// Main, highlight, trim and gem colors for each rank, after plain goods.
const palettes = {
  metal: [
    '857767 b3a48f 5d4636 6d6156',
    '93a3b4 e2edf5 a0703f c9d4dc',
    'c08f4b ffe3a3 75462a 59c18b',
    '58b4cf d9fcff dfae49 52edff',
    '7a70cc dfd8ff cfd8e8 d46bff',
    'cf4a35 ffcf87 ffcb4d fff0a0',
  ],
  cloth: [
    '9a8b74 c2b496 6f5f4b 85765f',
    'd8c79c fff3d0 a57b46 c8a86a',
    '5e8f5b b4dd9c e0c56d f0dc7a',
    '4862b8 a5bdff e4c05c 7fd8ff',
    '3d9fb5 c5f6ff e8f4ff e3b8ff',
    '7a35a8 e0a5ff ffd25c fff3a8',
  ],
  leather: [
    '8a7458 b59c79 5b4836 6d5a44',
    'a8683a dda065 6d3d22 d6a45f',
    '7c4a2c c08a58 c9ced6 dfe5ee',
    '4f7a43 9cc877 d2a54d 9be37a',
    '473f63 8d82bb 9fa9c9 b98aff',
    '9d2f2f f0795b ffc94f ffe58a',
  ],
}
const liquids = {
  health: ['ff7754', 'f84f94', 'e02748', 'b8123f', 'ff3b2f'],
  mana: ['7fe3c4', '4fb6f5', '3556fa', '7a5cf5', 'b48cff'],
}
const meals = ['c98a4b', 'e0a03c', 'd8632f', 'b8465a', 'f2b632']
const runes = {
  ember: 'd9572b ffb347',
  rime: '3f7fc4 c4f1ff',
  venom: '4c8a3a c9f27a',
  sigil: '8a5a3c ffd9a0',
  seal: 'b99534 fff0b0',
}
// Tablets for weapons, shields for chests and bands for wrists.
const plaques = {
  weaponRune: 'M12 6L36 6 41 24 36 43 12 43 7 24Z',
  armorRune: 'M7 8L24 3 41 8Q42 32 24 45 6 32 7 8Z',
  wristRune: 'M24 4A20 20 0 1 1 23.9 4Z',
}
const marks = {
  ember:
    'M25 11Q35 22 33 30 31 38 24 38 15 38 15 29 15 23 20 19 20 25 23 25 27 20 25 11Z',
  rime: 'M24 9L27 18 36 15 30 24 36 33 27 30 24 39 21 30 12 33 18 24 12 15 21 18Z',
  venom: 'M24 10Q35 24 33 31 31 38 24 38 17 38 15 31 13 24 24 10Z',
  sigil: 'M12 13L19 18H29L36 13 34 28 24 38 14 28Z',
  seal: 'M27 11L14 26H22L20 38 34 22H26Z',
}
// Every kind has one drawing. Rank adds its colors, gems and finish.
const potion = (shape) => (c, h, t, g, rank, liquid) =>
  path(ice, 'M18 9H30V24H18Z') +
  path('c08a55', 'M18 3H30V10H18Z') +
  path(liquid, shape) +
  path(t, 'M16 10H32V14H16Z') +
  oval('ffffff', 17, 27, 2, 4)
const cross = path(light, 'M22 25H27V29H31V34H27V38H22V34H18V29H22Z')
const bolt = path(light, 'M27 21L18 32H23L21 41 31 29H26Z')
const enchant = (kind) => (c, h, t, g, rank) => {
  const [base, mark] = runes[kind].split(' ')
  const { slot } = goods[kind + '_0']
  return (
    path(base, plaques[slot]) +
    line(h, 1 + rank * 0.5, plaques[slot]) +
    path(mark, marks[kind]) +
    [0, 1, 2, 3, 4]
      .slice(0, rank + 1)
      .map((i) => oval(g, 24 + (i - rank / 2) * 6, 43, 2.4))
      .join('')
  )
}
const gun = (barrel, height) => (c, h, t, g, rank) =>
  turn(
    -28,
    path(wood, 'M3 20H28V28H16L11 40H3Z') +
      path(c, `M13 ${22 - height}H${barrel}V26H13Z`) +
      path(h, `M15 ${22 - height}H${barrel}V${24 - height}H15Z`) +
      path(t, `M${barrel - 4} ${20 - height}h5V28h-5Z`) +
      oval(t, 16, 24, 5) +
      oval(g, 16, 24, 2.5) +
      (rank > 1 ? path(g, `M24 ${21 - height}h5v-4h-5Z`) : ''),
  )
const sleeve = (c, h, t, g) =>
  path(c, 'M8 9L22 6 21 38 11 42Q5 26 8 9Z') +
  path(h, 'M10 12L14 11 14 37 12 38Q8 24 10 12Z') +
  path(t, 'M7 11L22 8V13L7 16ZM9 36L21 33V38L11 42Z') +
  oval(g, 16, 24, 2.6)
const draw = {
  loaf: (c, h, t, g, rank, food) =>
    path(food, 'M4 28Q9 11 32 9Q46 8 44 24Q40 36 15 40Q2 40 4 28Z') +
    path(gold, 'M7 26Q16 11 34 12 41 13 40 18 33 28 14 31 7 32 7 26Z') +
    path(light, 'M13 18L22 28 18 15ZM24 12L33 22 29 10Z'),
  stew: (c, h, t, g, rank, food) =>
    path(t, 'M3 21Q24 62 45 21Z') +
    oval(food, 24, 21, 21, 8) +
    oval('8dce37', 14, 20, 5, 3) +
    oval('ff5134', 30, 19, 4) +
    line(light, 1.6, 'M18 11Q14 7 18 3M29 10Q25 6 29 2'),
  tart: (c, h, t, g, rank, food) =>
    oval(ice, 24, 34, 22, 9) +
    oval('e8b45c', 24, 27, 20, 12) +
    oval(food, 24, 25, 15, 8) +
    path(light, 'M11 22L25 35 17 19 34 32 25 17 39 27 31 18Z'),
  roast: (c, h, t, g, rank, food) =>
    oval(ice, 24, 36, 22, 8) +
    path(light, 'M22 24L35 9Q36 1 41 8Q49 10 38 14L28 30Z') +
    oval('8f3f22', 21, 27, 15, 12) +
    oval(food, 18, 23, 9, 5),
  dagger: (c, h, t, g) =>
    path(wood, 'M8 36L16 28 21 33 13 41Z') +
    oval(g, 9, 40, 4) +
    path(c, 'M18 25L36 8 41 7 40 12 24 31Z') +
    path(h, 'M18 25L41 7 21 28Z') +
    path(t, 'M11 22L15 20 29 34 27 38Z'),
  sword: (c, h, t, g, rank) =>
    path(wood, 'M4 40L16 28 21 33 9 45Z') +
    path(c, `M13 27L${34 - rank} ${7 - rank} 45 3 41 ${14 + rank} 21 35Z`) +
    path(h, 'M14 28L45 3 17 31Z') +
    path(t, 'M7 25L12 21 28 37 24 42Z') +
    oval(g, 17, 31, 3.6),
  mace: (c, h, t, g, rank) =>
    path(wood, 'M5 40L24 20 28 24 9 45Z') +
    path(
      c,
      'M31 2L35 7 42 5 41 12 47 16 41 20 42 27 35 26 31 31 26 26 19 27 20 20 15 16 20 12 19 5 26 7Z',
    ) +
    oval(h, 31, 16, 8) +
    oval(rank > 1 ? g : c, 31, 16, 4) +
    path(t, 'M5 36L12 43 8 47 1 40Z'),
  axe: (c, h, t, g, rank) =>
    path(wood, 'M5 40L35 6 40 11 10 45Z') +
    path(c, 'M11 10Q27 10 35 3L45 15Q36 22 37 36Q16 31 11 10Z') +
    path(h, 'M11 10Q16 31 37 36L38 30Q22 25 17 10Z') +
    (rank > 1 ? path(c, 'M36 4L46 2 45 14Z') : '') +
    oval(g, 33, 14, 3),
  helm: (c, h, t, g, rank) =>
    (rank > 1
      ? mirror(path(light, 'M9 20Q1 15 4 4 8 12 15 13Z'))
      : path(t, 'M22 2H26V12H22Z')) +
    path(c, 'M7 40V22Q8 6 24 6T41 22V40L30 44V27H18V44Z') +
    path(h, 'M11 22Q12 11 22 10L20 15Q15 17 15 38L11 39Z') +
    path(t, 'M7 21H41V27H27V38L24 42 21 38V27H7Z') +
    oval(g, 24, 16, 3),
  mail: (c, h, t, g) =>
    path(c, 'M4 14L16 5Q24 12 32 5L44 14 39 25 35 22 36 43H12L13 22 9 25Z') +
    line(
      h,
      1.4,
      'M14 17q3 4 6 0t6 0 6 0M13 23q3 4 6 0t6 0 6 0 4 0M13 29q3 4 6 0t6 0 6 0 4 0M13 35q3 4 6 0t6 0 6 0 4 0',
    ) +
    path(t, 'M12 39H36V44H12ZM16 5Q24 12 32 5L30 12 24 15 18 12Z') +
    oval(g, 24, 13, 2.6),
  plate: (c, h, t, g, rank) =>
    path(c, 'M12 11Q24 17 36 11L38 28 32 43 24 46 16 43 10 28Z') +
    path(h, 'M13 13L22 17 22 27 13 24Z') +
    path(t, 'M12 29L24 34 36 29V34L24 39 12 34Z') +
    mirror(
      path(c, 'M2 21Q2 8 15 7L18 15 10 25Z') +
        path(t, 'M2 21L10 25 11 21 3 17Z') +
        (rank > 2 ? path(light, 'M6 11L2 1 11 8Z') : ''),
    ) +
    oval(g, 24, 22, 3.4),
  bracers: (c, h, t, g) =>
    sleeve(c, h, t, g) +
    `<g transform="translate(24 3)">${sleeve(c, h, t, g)}</g>` +
    line(t, 1.6, 'M10 20L19 18M33 23L43 21M10 29L19 27M33 32L43 30'),
  pistol: gun(34, 7),
  rifle: gun(45, 9),
  goggles: (c, h, t, g, rank) =>
    path('75432a', 'M2 17H46V29H2Z') +
    mirror(
      oval(t, 14, 24, 11) +
        oval(c, 14, 24, 8.5) +
        oval(g, 14, 24, 6) +
        oval('ffffff', 12, 21, 2),
    ) +
    (rank > 1 ? path(h, 'M20 9H28V16H20Z') : ''),
  gadget: (c, h, t, g, rank) =>
    [0, 1, 2, 3].map((i) => turn(i * 45, path(c, 'M20 3H28V45H20Z'))).join('') +
    oval(c, 24, 24, 15) +
    oval(h, 24, 24, 10) +
    oval(t, 24, 24, 6) +
    oval(g, 24, 24, 2 + rank * 0.6),
  ward: (c, h, t, g, rank) =>
    line(t, 2.4, 'M9 4Q24 20 39 4') +
    path(c, 'M24 11L41 20V32L24 45 7 32V20Z') +
    path(h, 'M24 16L36 22V25L24 19 12 25V22Z') +
    oval(t, 24, 29, 8) +
    oval(g, 24, 29, 3 + rank * 0.6),
  hood: (c, h, t, g) =>
    path(c, 'M6 44Q4 8 27 2 43 10 42 44L33 38H15Z') +
    path('2c2436', 'M14 37Q11 18 24 15 37 18 34 37 24 43 14 37Z') +
    path(h, 'M9 38Q9 13 26 6 14 14 13 37Z') +
    line(t, 2.4, 'M14 37Q11 18 24 15 37 18 34 37') +
    path(g, 'M24 9L27 13 24 17 21 13Z'),
  robe: (c, h, t, g) =>
    path(c, 'M16 4H32L44 21 37 26 33 21 40 45H8L15 21 11 26 4 21Z') +
    path(h, 'M15 21L12 42H17L19 12Z') +
    path(
      t,
      'M16 4L24 17 32 4 28 4 24 10 20 4ZM22 17H26V45H22ZM9 41H39L40 45H8Z',
    ) +
    path(t, 'M15 23H33V28H15Z') +
    oval(g, 24, 25.5, 2.6),
  cuffs: (c, h, t, g) =>
    mirror(
      path(c, 'M7 6L20 9 22 41Q12 46 3 38Z') +
        path(h, 'M9 9L12 10 9 38 6 36Z') +
        path(t, 'M7 5L20 8V14L6 11ZM3 33L22 37V43Q12 46 3 39Z') +
        oval(g, 13, 24, 2.4),
    ),
  cloak: (c, h, t, g) =>
    path(c, 'M5 41L12 14Q24 -4 36 14L44 41 35 37 30 44 24 38 18 44 13 37Z') +
    path(h, 'M12 34L17 15 20 13 17 37Z') +
    path('30253d', 'M17 13L24 9 31 13 24 22Z') +
    path(t, 'M12 14L24 23 36 14 24 29Z') +
    oval(g, 24, 25, 2.8),
  pack: (c, h, t, g) =>
    line(t, 3, 'M18 9Q18 2 24 2T30 9') +
    path(t, 'M4 20H11V36H4ZM37 20H44V36H37Z') +
    path(c, 'M9 43V17Q9 7 24 7T39 17V43Q24 47 9 43Z') +
    path(h, 'M9 25V17Q9 7 24 7T39 17V25Q24 32 9 25Z') +
    path(c, 'M14 33H34V42H14Z') +
    path(t, 'M15 9H19V33H15ZM29 9H33V33H29Z') +
    oval(g, 24, 37, 2.6),
  draught: (...args) => potion('M24 15A14 14 0 1 1 23.9 15Z')(...args) + cross,
  tonic: (...args) => potion('M18 14H30L41 39Q24 47 7 39Z')(...args) + cross,
  cordial: (...args) => potion('M24 13L38 29 24 46 10 29Z')(...args) + bolt,
  flask: (...args) =>
    potion('M18 15Q8 22 14 29 5 38 14 45H34Q43 38 34 29 40 22 30 15Z')(
      ...args,
    ) + bolt,
  staff: (c, h, t, g, rank) =>
    path(wood, 'M6 43L31 14 35 18 10 46Z') +
    line(t, 3.4, 'M30 21Q21 9 33 5M29 20Q41 27 44 14') +
    oval(g, 36, 11, 5 + rank * 0.5) +
    oval('ffffff', 34, 9, 1.6) +
    path(t, 'M16 29L21 34 18 37 13 32Z'),
  wand: (c, h, t, g, rank) =>
    path(c, 'M8 37L30 16 33 19 12 41Z') +
    path(t, 'M5 37L10 32 17 39 12 44Z') +
    path(g, 'M34 3L37 11 45 14 37 17 34 25 31 17 23 14 31 11Z') +
    (rank > 1 ? oval(h, 21, 7, 2) + oval(h, 42, 27, 2) : ''),
  ember: enchant('ember'),
  rime: enchant('rime'),
  venom: enchant('venom'),
  sigil: enchant('sigil'),
  seal: enchant('seal'),
  cap: (c, h, t, g) =>
    path(c, 'M7 27Q7 6 24 5T41 27L44 33 34 30H14L4 33Z') +
    path(h, 'M12 24Q13 11 22 9L20 25Z') +
    path(t, 'M6 26Q24 19 42 26L41 32Q24 25 7 32Z') +
    mirror(path(c, 'M8 30L15 30 15 43 9 40Z')) +
    oval(g, 24, 15, 2.6),
  jerkin: (c, h, t, g) =>
    path(c, 'M8 9L18 4 24 12 30 4 40 9 36 20 38 41 24 45 10 41 12 20Z') +
    path(h, 'M14 12L18 9 20 38 14 38Z') +
    path(t, 'M10 33L24 37 38 33V39L24 43 10 39ZM18 4L24 12 30 4 27 17H21Z') +
    line(t, 1.7, 'M20 20L28 24M28 20L20 24M20 27L28 31M28 27L20 31') +
    oval(g, 24, 39, 2.4),
  bands: (c, h, t, g) =>
    mirror(
      path(c, 'M6 12L20 10 21 36 8 38Z') +
        line(h, 2, 'M7 18L20 16M8 25L20 23M8 32L21 30') +
        path(t, 'M10 13H13V36H10Z') +
        oval(g, 11.5, 24, 2.2),
    ),
  bow: (c, h, t, g, rank) =>
    line(light, 1.2, 'M8 5L43 40') +
    line('2b1824', 7, 'M8 5Q40 -1 43 40') +
    line(c, 4.4, 'M8 5Q40 -1 43 40') +
    path(t, 'M29 9L37 17 33 21 26 13Z') +
    line(wood, 2.6, 'M10 39L34 15') +
    path(h, 'M38 10L37 18 31 12Z') +
    path(g, 'M4 38L10 39 11 45 7 41Z') +
    (rank > 1 ? oval(g, 9, 5, 3) + oval(g, 43, 40, 3) : ''),
}
const cloths = ['hood', 'robe', 'cuffs', 'cloak']
const leathers = ['pack', 'cap', 'jerkin', 'bands', 'bow']
for (const [id, { kind, rank, rarity, slot, masterwork }] of Object.entries(
  goods,
)) {
  if (!kind) continue
  const fabric = cloths.includes(kind)
    ? 'cloth'
    : leathers.includes(kind)
      ? 'leather'
      : 'metal'
  const found = id.endsWith('_' + rarities[rarity])
  const tones = palettes[fabric].map((row) => row.split(' '))
  // Worn goods are dull with a trim and gem that still show their rank.
  const colors = rarity
    ? tones[rank + 1]
    : [...tones[0].slice(0, 2), ...tones[rank && rank + 1].slice(2)]
  const filling = (liquids[slot] || meals)[rank]
  art[id] =
    (rank === 4 && !found ? glory : '') +
    draw[kind](...colors, rank, filling) +
    (rank === 3 && !found ? shine : '') +
    (found
      ? line('2b1824', 1.3, 'M30 33L37 40' + (rarity ? '' : 'M34 32L38 36'))
      : '') +
    (masterwork
      ? path(
          gold,
          'M40 34L42 39 47 40 43 43 44 48 40 45 36 48 37 43 33 40 38 39Z',
        )
      : '')
}
export const picture = (id) =>
  `<svg class="art" aria-hidden="true" viewBox="0 0 48 48">${art[id]}</svg>`
