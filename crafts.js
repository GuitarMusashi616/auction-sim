import { ITEMS, add, count, log, rand } from './core.js'
export const ranks = ['Novice', 'Apprentice', 'Journeyman', 'Expert', 'Master']
export const gates = [1, 50, 100, 150, 200]
export const jobs = [
  'Cooking',
  'Blacksmithing',
  'Engineering',
  'Tailoring',
  'Alchemy',
  'Enchanting',
]
export const stations = [
  'Cauldron',
  'Forge & anvil',
  'Tinker’s bench',
  'Loom',
  'Distillery',
  'Runic altar',
]
export const goods = { ...ITEMS }
export const plans = {}
function product(id, name, base, slot, power) {
  goods[id] = { name, base, slot, power }
}
product('bread', 'Brown bread', 1, 'food', 4)
product('water', 'Spring water', 1, 'mana', 3)
product('salve', 'Minor healing potion', 3, 'health', 9)
product('dew', 'Minor mana potion', 3, 'mana', 7)
product('junk', 'Cracked fang', 1, null, 0)
const lines = [
  [
    ['stew', 'Hearty stew', { grain: 1, herb: 1 }],
    ['pie', 'Honey oat pie', { grain: 2, herb: 1 }],
    ['roast', 'Wild herb roast', { grain: 2, herb: 2 }],
    ['feast', 'Ember feast', { grain: 3, herb: 2, coal: 1 }],
    ['supper', 'Starfire banquet', { grain: 4, herb: 3, crystal: 1 }],
  ],
  [
    ['blade', 'Iron sword', { ore: 2, coal: 1 }],
    ['shield', 'Iron hauberk', { ore: 3, coal: 2 }],
    ['axe', 'Tempered axe', { ore: 4, coal: 2, hide: 1 }],
    ['mail', 'Crystal mail', { ore: 2, crystal: 1, coal: 1 }],
    ['cleaver', 'Sunsteel greatsword', { ore: 5, coal: 3, crystal: 1 }],
  ],
  [
    ['bolt', 'Spring pistol', { ore: 1, coal: 2 }],
    ['rifle', 'Clockwork carbine', { ore: 2, coal: 2 }],
    ['goggles', 'Brass goggles', { ore: 2, hide: 2 }],
    ['cannon', 'Spark cannon', { ore: 3, coal: 2, crystal: 1 }],
    ['shell', 'Steam plate', { ore: 4, hide: 2, crystal: 1 }],
  ],
  [
    ['cloak', 'Trail cloak', { flax: 2, hide: 1 }],
    ['pack', 'Field pack', { hide: 2, flax: 3 }],
    ['robe', 'Duskweave robe', { flax: 5, herb: 2 }],
    ['mantle', 'Sky mantle', { flax: 4, crystal: 1 }],
    ['vest', 'Moonthread vest', { flax: 6, hide: 2, crystal: 1 }],
  ],
  [
    ['tea', 'Healing draught', { herb: 2 }],
    ['elixir', 'Mana elixir', { herb: 2, grain: 1 }],
    ['tonic', 'Healing tonic', { herb: 3, grain: 1 }],
    ['mist', 'Astral mana flask', { herb: 4, crystal: 1 }],
    ['bloom', 'Life infusion', { herb: 6, crystal: 1 }],
  ],
  [
    ['rune', 'Spark rune', { ore: 1, herb: 1 }],
    ['sigil', 'Wolf sigil', { hide: 1, herb: 2 }],
    ['seal', 'Storm seal', { crystal: 1, herb: 1 }],
    ['glyph', 'Flame glyph', { crystal: 1, ore: 3 }],
    ['star', 'Starlight rune', { crystal: 2, herb: 3 }],
  ],
]
lines.forEach((line, j) =>
  line.forEach(([id, name, inputs], rank) => {
    const slot = [
      'food',
      rank % 2 ? 'armor' : 'weapon',
      [2, 4].includes(rank) ? 'armor' : 'weapon',
      'armor',
      rank % 2 ? 'mana' : 'health',
      'enchant',
    ][j]
    const base =
      ITEMS[id]?.base ||
      Math.ceil(
        Object.entries(inputs).reduce((v, [k, n]) => v + n * ITEMS[k].base, 0) *
          1.35,
      )
    product(
      id,
      name,
      base,
      slot,
      { food: 10, health: 18, mana: 14, weapon: 5, armor: 14, enchant: 3 }[
        slot
      ] *
        (rank + 1),
    )
    plans[id] = { id, inputs, j, rank, level: gates[rank] }
  }),
)
goods.goggles.slot = 'head'
for (const id of ['pack', 'cloak', 'mantle']) goods[id].slot = 'back'
// Each row supplies three additional patterns for every rank. The model also
// selects the item's silhouette in the inventory and on equipped characters.
const patterns = [
  [
    [
      'bread',
      'Seed loaf|Barley bread|Honey braid|Hearth loaf|Sunrise brioche',
      { grain: 2 },
    ],
    [
      'pie',
      'Herb tart|Spiced pastry|Orchard tart|Harvest pie|Solstice tart',
      { grain: 2, herb: 1 },
    ],
    [
      'roast',
      'Campfire roast|Smoked haunch|Pepper roast|Royal roast|Phoenix roast',
      { herb: 2, coal: 1 },
    ],
  ],
  [
    [
      'axe',
      'Wood axe|Iron hatchet|War axe|Frost axe|Dragon axe',
      { ore: 1, hide: 1 },
    ],
    [
      'shield',
      'Iron jerkin|Bronze cuirass|Scale armor|Knight’s plate|Dragon plate',
      { ore: 2, hide: 1 },
    ],
    [
      'blade',
      'Shortsword|Steel saber|Falchion|Frostbrand|Dawnblade',
      { ore: 2, coal: 2 },
    ],
  ],
  [
    [
      'goggles',
      'Workshop lenses|Copper goggles|Surveyor lenses|Night goggles|Prism goggles',
      { hide: 1, ore: 1 },
    ],
    [
      'bolt',
      'Flint pistol|Repeater|Bolt launcher|Storm pistol|Thunder pistol',
      { ore: 2, coal: 1 },
    ],
    [
      'shell',
      'Tin plating|Riveted vest|Gear harness|Piston plate|Titan armor',
      { ore: 2, hide: 1, coal: 1 },
    ],
  ],
  [
    [
      'vest',
      'Linen vest|Quilted vest|Silk waistcoat|Runic vest|Star vest',
      { flax: 2 },
    ],
    [
      'pack',
      'Belt pouch|Travel bag|Scout pack|Silk satchel|Traveler’s vault',
      { hide: 1, flax: 1 },
    ],
    [
      'robe',
      'Linen robe|Wool robe|Silk robe|Frostweave robe|Starlit robe',
      { flax: 3, herb: 1 },
    ],
  ],
  [
    [
      'dew',
      'Mint cordial|Sage cordial|Blue tincture|Sapphire drops|Moon cordial',
      { herb: 1, grain: 1 },
    ],
    [
      'salve',
      'Bitter remedy|Rose syrup|Ruby tonic|Crimson balm|Heartblood',
      { herb: 2, grain: 1 },
    ],
    [
      'mist',
      'Spirit flask|Cloud flask|Dream mist|Arcane essence|Celestial mist',
      { herb: 2, flax: 1 },
    ],
  ],
  [
    [
      'glyph',
      'Cinder mark|Flame mark|Blazing mark|Volcanic mark|Inferno mark',
      { coal: 1, herb: 1 },
    ],
    [
      'seal',
      'Breeze seal|Gale seal|Thunder seal|Tempest seal|Hurricane seal',
      { ore: 1, flax: 2 },
    ],
    [
      'star',
      'Glimmer rune|Moon rune|Aurora rune|Nova rune|Eclipse rune',
      { ore: 1, herb: 2, coal: 1 },
    ],
  ],
]
export const rankFees = [0, 2500, 7500, 20000, 50000]
const lessonFees = [100, 400, 1100, 3000, 8000]
for (const [j, line] of lines.entries()) {
  for (const [rank, [original]] of line.entries()) {
    plans[original].fee = lessonFees[rank]
    for (const [index, [model, names, materials]] of patterns[j].entries()) {
      const id = model + '_' + rank
      const inputs = { ...materials }
      const primary = Object.keys(inputs)[0]
      inputs[primary] += rank
      if (rank >= 3) inputs.crystal = rank - 2
      const base = Math.ceil(
        Object.entries(inputs).reduce((v, [k, n]) => v + n * ITEMS[k].base, 0) *
          1.35,
      )
      const slot = goods[model].slot
      const power =
        {
          food: 10,
          health: 18,
          mana: 14,
          weapon: 5,
          armor: 14,
          head: 11,
          back: 10,
          enchant: 3,
        }[slot] *
          (rank + 1) +
        index +
        1
      goods[id] = { name: names.split('|')[rank], base, slot, power, model }
      plans[id] = {
        id,
        inputs,
        j,
        rank,
        level: gates[rank] + index * 15,
        fee: (lessonFees[rank] * (index + 2)) / 2,
      }
    }
  }
}
export function visiblePlans(s, j, trainer) {
  const skill = s.skills[j]
  return Object.values(plans)
    .filter(
      (p) =>
        p.j === j &&
        p.rank <= skill.rank &&
        (trainer || s.known.includes(p.id)),
    )
    .sort((a, b) => b.rank - a.rank || a.level - b.level || a.fee - b.fee)
}
export function migrateSkills(s) {
  for (const skill of Object.values(s.skills)) {
    if (!('xp' in skill)) continue
    const old = [1, 2, 5, 9, 13]
    const rank = old.findLastIndex((n) => n <= skill.level)
    const progress =
      (skill.level - old[rank] + skill.xp / 100) /
      ((old[rank + 1] ?? 17) - old[rank])
    skill.level =
      gates[rank] +
      Math.floor(progress * ((gates[rank + 1] ?? 250) - gates[rank]))
    delete skill.xp
  }
  if (s.cast && 'xp' in s.cast) {
    s.cast.chance = recipe(s, s.cast.id).chance
    delete s.cast.xp
  }
}
export const ids = Object.keys(goods)
export const held = (s) => ids.filter((id) => count(s, id) > 0)
export const slots = (s) =>
  Math.min(6, 2 + Math.max(s.cleared, Math.floor(s.made / 4)))
export function train(s, j) {
  const skill = s.skills[j],
    rank = skill ? skill.rank + 1 : 0
  if (
    !skill &&
    (Object.keys(s.skills).length >= slots(s) || (j >= 4 && slots(s) < 3))
  )
    return
  if (rank >= 5 || (skill?.level ?? 1) < gates[rank] || s.gold < rankFees[rank])
    return
  s.gold -= rankFees[rank]
  if (!skill) s.skills[j] = { level: 1, rank: 0 }
  else skill.rank = rank
  return ranks[rank] + ' ' + jobs[j] + ' learned.'
}
export function study(s, id) {
  const p = plans[id],
    skill = s.skills[p.j]
  if (
    !skill ||
    skill.rank < p.rank ||
    skill.level < p.level ||
    s.known.includes(id) ||
    s.gold < p.fee
  )
    return
  s.gold -= p.fee
  s.known.push(id)
  return 'Learned ' + goods[id].name + '.'
}
export function recipe(s, id) {
  const p = plans[id],
    skill = s.skills[p.j],
    gap = skill.level - p.level
  const tier = gap < 12 ? 0 : gap < 25 ? 1 : gap < 40 ? 2 : 3
  return {
    ...p,
    color: ['orange', 'yellow', 'green', 'gray'][tier],
    chance: [100, 85, 50, 0][tier],
    duration: [4000, 3000, 2000, 1000][tier],
    ready:
      gap >= 0 &&
      skill.rank >= p.rank &&
      s.known.includes(id) &&
      Object.entries(p.inputs).every(([k, n]) => count(s, k) >= n),
  }
}
export function cast(s, id, now) {
  if (s.cast) return
  const p = recipe(s, id)
  if (!p.ready) return
  for (const [k, n] of Object.entries(p.inputs)) add(s, k, -n)
  s.cast = { id, start: now, end: now + p.duration, chance: p.chance }
}
export function finish(s, now) {
  if (!s.cast || now < s.cast.end) return
  const { id, chance } = s.cast,
    skill = s.skills[plans[id].j]
  s.cast = null
  add(s, id, 1)
  s.made++
  const gained = chance === 100 || (chance > 0 && rand(s) * 100 < chance)
  if (gained) skill.level++
  const message =
    'Made ' + goods[id].name + (gained ? ' · ' + jobs[plans[id].j] + ' +1' : '')
  log(s, message)
  return message
}
export function repair(s, smith) {
  const cost = smith ? 0 : s.broken.length * 250
  if (!s.broken.length || s.gold < cost || (smith && !s.skills[1])) return
  s.gold -= cost
  for (const id of s.broken) add(s, id, 1)
  s.broken = []
  return 'All equipment restored.'
}
