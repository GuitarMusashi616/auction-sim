import { ITEMS, add, count, log } from './core.js'
export const ranks = ['Novice', 'Apprentice', 'Journeyman', 'Expert', 'Master']
export const gates = [1, 2, 5, 9, 13]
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
function product(id, name, base, slot, power, art) {
  goods[id] = { name, base, slot, power, art }
}
product('bread', 'Brown bread', 1, 'food', 4, 3)
product('water', 'Spring water', 1, 'mana', 3, 15)
product('salve', 'Minor healing potion', 3, 'health', 9, 15)
product('dew', 'Minor mana potion', 3, 'mana', 7, 15)
product('junk', 'Cracked fang', 1, null, 0, 11)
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
      { food: 3, health: 15, mana: 15, weapon: 7, armor: 6, enchant: 14 }[slot],
    )
    plans[id] = { id, inputs, j, rank, level: gates[rank] }
  }),
)
goods.goggles.slot = 'head'
for (const id of ['pack', 'cloak', 'mantle']) goods[id].slot = 'back'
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
  if (rank >= 5 || (skill?.level ?? 1) < gates[rank] || s.gold < rank * 200)
    return
  s.gold -= rank * 200
  if (!skill) s.skills[j] = { level: 1, xp: 0, rank: 0 }
  else skill.rank = rank
  if (!rank) s.known.push(lines[j][0][0])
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
    s.gold < p.rank * 100
  )
    return
  s.gold -= p.rank * 100
  s.known.push(id)
  return 'Learned ' + goods[id].name + '.'
}
export function recipe(s, id) {
  const p = plans[id],
    skill = s.skills[p.j],
    gap = skill.level - p.level
  const tier = gap < 2 ? 0 : gap < 4 ? 1 : gap < 6 ? 2 : 3
  return {
    ...p,
    color: ['orange', 'yellow', 'green', 'gray'][tier],
    xp: [100, 70, 40, 0][tier],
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
  s.cast = { id, start: now, end: now + p.duration, xp: p.xp }
}
export function finish(s, now) {
  if (!s.cast || now < s.cast.end) return
  const { id, xp } = s.cast,
    skill = s.skills[plans[id].j]
  s.cast = null
  add(s, id, 1)
  s.made++
  skill.xp += xp
  skill.level += Math.floor(skill.xp / 100)
  skill.xp %= 100
  const message = 'Made ' + goods[id].name + ' · +' + xp + ' XP'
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
