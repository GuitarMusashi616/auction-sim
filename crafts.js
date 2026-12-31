import { add, count, log, rand } from './core.js'
import {
  essences,
  formulas,
  goods,
  hosts,
  ids,
  retail,
  wearable,
} from './items.js'
export const ranks = ['Novice', 'Apprentice', 'Journeyman', 'Expert', 'Master']
export const gates = [1, 50, 100, 150, 200]
// Items, skills and saves refer to a profession by its index here.
export const jobs = [
  'Cooking',
  'Blacksmithing',
  'Engineering',
  'Tailoring',
  'Alchemy',
  'Enchanting',
  'Leatherworking',
]
export const stations = [
  'Cauldron',
  'Forge & anvil',
  'Tinker’s bench',
  'Loom',
  'Distillery',
  'Runic altar',
  'Tanning rack',
]
export const rankFees = [0, 2500, 7500, 20000, 50000]
const lessonFees = [100, 400, 1100, 3000, 8000]
// The two cheapest recipes of a rank open at once and the rest unlock evenly
// over the next thirty points, so every rank offers practice until the next.
export const plans = Object.fromEntries(
  formulas.map(({ id, inputs, j, rank, place, of }) => {
    const wait = Math.round((30 * Math.max(0, place - 1)) / (of - 2))
    return [
      id,
      {
        id,
        inputs,
        j,
        rank,
        level: gates[rank] + wait,
        fee: Math.round(lessonFees[rank] * (1 + wait / 30)),
      },
    ]
  }),
)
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
export const held = (s) => ids.filter((id) => count(s, id) > 0)
export const slots = (s) =>
  Math.min(jobs.length, 2 + Math.max(s.cleared, Math.floor(s.made / 4)))
export function train(s, j) {
  const skill = s.skills[j],
    rank = skill ? skill.rank + 1 : 0
  if (!skill && Object.keys(s.skills).length >= slots(s)) return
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
    // How many the ingredients in the backpack are enough for.
    most: Math.min(
      ...Object.entries(p.inputs).map(([k, n]) => Math.floor(count(s, k) / n)),
    ),
    // A known recipe stays usable, even if an update moved its level up.
    ready:
      skill.rank >= p.rank &&
      s.known.includes(id) &&
      Object.entries(p.inputs).every(([k, n]) => count(s, k) >= n),
  }
}
// A batch takes as long as a single craft.
export function cast(s, id, now, qty = 1) {
  if (s.cast) return
  const p = recipe(s, id)
  if (!p.ready || !Number.isSafeInteger(qty) || qty < 1 || qty > p.most) return
  for (const [k, n] of Object.entries(p.inputs)) add(s, k, -n * qty)
  s.cast = { id, start: now, end: now + p.duration, qty }
}
export function finish(s, now) {
  if (!s.cast || now < s.cast.end) return
  if (s.cast.salvage) return settle(s)
  const { id, qty = 1 } = s.cast,
    { j } = plans[id]
  s.cast = null
  add(s, id, qty)
  s.made += qty
  // Every item rolls at the skill reached so far, as if made one by one.
  let gained = 0
  for (let i = 0; i < qty; i++) {
    const { chance } = recipe(s, id)
    if (chance < 100 && (!chance || rand(s) * 100 >= chance)) continue
    s.skills[j].level++
    gained++
  }
  const message =
    'Made ' +
    (qty > 1 ? qty + ' × ' : '') +
    goods[id].name +
    (gained ? ' · ' + jobs[j] + ' +' + gained : '')
  log(s, message)
  return message
}
// Disenchanting turns gear into the essence of its rank. The rarity decides how
// much comes out, how often one essence of the next rank does, in percent, and
// how much skill it takes beyond the start of the rank.
const remains = [
  { least: 1, most: 1, odds: 0, wait: 0 },
  { least: 1, most: 2, odds: 10, wait: 8 },
  { least: 2, most: 3, odds: 15, wait: 16 },
  { least: 3, most: 3, odds: 20, wait: 24 },
  { least: 4, most: 6, odds: 25, wait: 30 },
]
const enchanting = jobs.indexOf('Enchanting')
// Enchants are made of essence already and never turn back into it.
export const salvageable = (id) => wearable(id) && !hosts[goods[id].slot]
export function salvage(s, id) {
  const { rank, rarity } = goods[id],
    { least, most, odds, wait } = remains[rarity],
    skill = s.skills[enchanting]
  const need = gates[rank] + wait,
    gap = (skill?.level ?? 0) - need
  // The same steps as in recipe.
  const tier = gap < 12 ? 0 : gap < 25 ? 1 : gap < 40 ? 2 : 3
  const better = essences[rank + 1]
  return {
    rank,
    level: need,
    essence: essences[rank],
    least,
    most,
    better,
    odds: better ? odds : 0,
    color: ['orange', 'yellow', 'green', 'gray'][tier],
    chance: [100, 85, 50, 0][tier],
    duration: 2000 + 1000 * rank + 500 * rarity,
    able: gap >= 0 && skill.rank >= rank,
  }
}
// The item is gone at once and the essence appears when the time is up.
export function disenchant(s, id, now) {
  if (s.cast || !count(s, id) || !salvageable(id)) return
  const { able, duration } = salvage(s, id)
  if (!able) return
  add(s, id, -1)
  s.cast = { id, start: now, end: now + duration, salvage: true }
}
function settle(s) {
  const { id } = s.cast,
    { essence, least, most, better, odds, chance } = salvage(s, id)
  s.cast = null
  const found = [[essence, least + Math.floor(rand(s) * (most - least + 1))]]
  if (rand(s) * 100 < odds) found.push([better, 1])
  for (const [k, n] of found) add(s, k, n)
  const gained = rand(s) * 100 < chance
  if (gained) s.skills[enchanting].level++
  const message =
    'Disenchanted: ' +
    found.map(([k, n]) => n + ' × ' + goods[k].name).join(', ') +
    (gained ? ' · Enchanting +1' : '')
  log(s, message)
  return message
}
// Repairs cost a share of an item's value. A blacksmith in the player's own
// ranks saves more with every rank.
const wear = 0.13
const smith = jobs.indexOf('Blacksmithing')
export const discount = (s) =>
  s.skills[smith] ? 10 + 5 * s.skills[smith].rank : 0
export const repairCost = (s, list = s.broken) =>
  list.reduce(
    (sum, id) =>
      sum +
      Math.ceil((goods[id].base * retail * wear * (100 - discount(s))) / 100),
    0,
  )
// Repairs one damaged item, or all of them.
export function repair(s, id) {
  const list = id ? s.broken.filter((b) => b === id).slice(0, 1) : [...s.broken]
  const cost = repairCost(s, list)
  if (!list.length || s.gold < cost) return
  s.gold -= cost
  for (const id of list) {
    add(s, id, 1)
    s.broken.splice(s.broken.indexOf(id), 1)
  }
  return id ? 'Repaired ' + goods[id].name + '.' : 'All gear repaired.'
}
