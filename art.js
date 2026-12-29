// Miniatures share a 48-unit canvas, dark outlines and a top-left highlight.
const path = (fill, d) => `<path fill="#${fill}" d="${d}"/>`
const oval = (fill, x, y, r, h = r) =>
  `<ellipse fill="#${fill}" cx="${x}" cy="${y}" rx="${r}" ry="${h}"/>`
const gold = 'ffce64',
  light = 'fff4cb',
  ice = 'bdeaff'
const shine = path('ffffff', 'M12 10l2 5 5 2-5 2-2 5-2-5-5-2 5-2Z')
const art = {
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
  goggles:
    path('9d4f2a', 'M3 15H45V29H3Z') +
    [14, 34]
      .map(
        (x) =>
          oval(gold, x, 24, 11) +
          oval('2498bd', x, 24, 8) +
          oval(ice, x - 2, 21, 3),
      )
      .join(''),
  pack:
    path('b06336', 'M9 42V16Q9 4 24 4T39 16V42Z') +
    path('e69d54', 'M6 12H42L38 24H10ZM13 29H35V39H13Z') +
    path(gold, 'M20 18H28V27H20Z'),
  axe:
    path('9f5c30', 'M5 40L35 6 40 11 10 45Z') +
    path('99bed4', 'M11 10Q27 10 35 3L45 15Q36 22 37 36Q16 31 11 10Z') +
    path('e2fbff', 'M11 10Q16 31 37 36L38 29Q22 25 18 10Z'),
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
for (const [i, [id, c]] of Object.entries(
  Object.entries({
    salve: 'ef284f',
    dew: '3556fa',
    tea: 'ff7754',
    elixir: '13b8e9',
    tonic: 'f84f94',
    mist: '8b60fb',
    bloom: 'db1451',
  }),
)) {
  const shape = [
    oval(c, 24, 29, 16),
    path(c, 'M24 12L41 28 24 46 7 28Z'),
    path(c, 'M17 14H31L41 39Q24 47 7 39Z'),
  ][i % 3]
  art[id] =
    path(ice, 'M17 8H31V24H17Z') +
    path('c08a55', 'M17 3H31V10H17Z') +
    shape +
    path(gold, 'M15 10H33V15H15Z') +
    oval('ffffff', 15, 24, 2, 4) +
    (i % 2
      ? path(light, 'M25 19L18 30H24L22 39 31 26H25Z')
      : path(light, 'M22 22H27V27H32V32H27V37H22V32H17V27H22Z')) +
    (i >= 4 ? shine : '')
}
for (const [id, c] of Object.entries({ blade: ice, cleaver: gold })) {
  art[id] =
    path('af643b', 'M4 40L18 26 23 31 9 45Z') +
    path(
      c,
      id === 'blade'
        ? 'M14 28L35 6 45 3 42 14 20 34Z'
        : 'M11 27L29 6 46 2 42 19 21 37Z',
    ) +
    path('fff9de', 'M15 28L45 3 18 31Z') +
    path(gold, 'M6 25L11 21 28 38 24 43Z') +
    oval('e53b34', 17, 31, 4)
}
for (const [i, id] of ['bolt', 'rifle', 'cannon'].entries()) {
  art[id] =
    `<g transform="rotate(-28 24 24)">` +
    path('b66e3e', 'M3 18H32V28H15L10 39H3Z') +
    path(
      ['adbcd2', '669fa1', '9c73dc'][i],
      `M13 ${16 - i * 3}H${33 + i * 6}V28H13Z`,
    ) +
    oval(gold, 16, 23, 6) +
    oval('524035', 16, 23, 2) +
    path(gold, `M${29 + i * 6} ${14 - i * 3}h5V30h-5Z`) +
    '</g>'
}
for (const [id, c] of Object.entries({
  shield: '9bacbe',
  mail: '40cfee',
  shell: 'c88339',
  vest: '8976ea',
  robe: 'a74b99',
  cloak: '459962',
  mantle: '479af7',
})) {
  const cape = ['cloak', 'mantle', 'robe'].includes(id)
  art[id] =
    path(
      c,
      cape
        ? 'M5 41L12 15Q24 -6 36 15L44 41 29 37 24 44 17 38Z'
        : 'M5 12L17 5Q24 15 31 5L43 12 39 22 34 20 37 40 24 44 11 40 14 20 9 22Z',
    ) +
    path(
      gold,
      cape ? 'M12 15L24 23 36 15 24 29Z' : 'M12 29L24 33 36 29V34L24 39 12 34Z',
    ) +
    path(cape ? '30253d' : light, 'M17 13L24 9 31 13 24 22Z') +
    (id === 'mail' || id === 'mantle' ? shine : '')
}
for (const [i, id] of ['rune', 'sigil', 'seal', 'glyph', 'star'].entries()) {
  art[id] =
    path(
      ['e59824', '56a870', '347acb', 'ef5134', '8751ce'][i],
      'M5 15L24 3 43 15 40 36 24 45 8 36Z',
    ) +
    path(
      light,
      [
        'M26 8L13 26H23L19 39 35 19H25Z',
        'M10 12L24 20 38 12 33 30 24 38 15 30Z',
        'M11 22L19 11 35 16 36 27 22 36 15 25 26 20 25 26 30 21 19 18Z',
        'M22 9Q28 19 16 22L14 16Q4 36 24 39Q42 32 31 15L30 25Z',
        'M24 7L28 19 41 20 31 28 34 40 24 33 14 40 17 28 7 20 20 19Z',
      ][i],
    )
}
for (const [i, id] of ['stew', 'pie', 'roast', 'feast', 'supper'].entries()) {
  art[id] =
    oval(i === 4 ? gold : ice, 24, 33, 22, 9) +
    (i === 0
      ? path('bf5032', 'M4 22Q24 60 44 22Z') + oval('ee982e', 24, 22, 20, 8)
      : i === 1
        ? oval('e89b39', 24, 26, 20, 12) +
          path(light, 'M10 21L25 36 16 18 34 33 25 16 40 29 30 18Z')
        : path(light, 'M20 24L35 9Q36 1 41 8Q49 10 38 14L28 30Z') +
          oval('bb5429', 21, 26, 14, 11) +
          oval('f29b46', 18, 22, 8, 4))
  if (i !== 1 && i !== 2)
    art[id] += oval('8dce37', 13, 24, 5, 3) + oval('ff5134', 30, 21, 4)
  if (i === 4) art[id] += shine
}
export const picture = (id) =>
  `<svg class="art" aria-hidden="true" viewBox="0 0 48 48">${art[id]}</svg>`
