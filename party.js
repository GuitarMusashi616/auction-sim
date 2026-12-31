import { rand, add, count } from './core.js'
import {
  classes,
  equipment,
  goods,
  hosts,
  proficient,
  slotNames,
  statNames,
} from './items.js'
import { dungeons, duties, level, tiers } from './dungeons.js'
import { welcome } from './mastery.js'
import { pointsIn, raised, talentBonus } from './talents.js'

// Mercenaries stay with the dungeon they were hired for, so every dungeon keeps
// its own party and offers. A contract ends with the run.
export const team = (s) => s.parties[s.dungeon]
const shares = [0.15, 0.4, 1]
export const hireCost = (d, tier) => Math.round(dungeons[d].hire * shares[tier])
function offer(s, d, tier, type) {
  return {
    type,
    tier,
    lv: level(d, tier),
    cost: hireCost(d, tier),
    gear: {},
  }
}
export const duty = (m) => classes[m.type].duty
const pick = (s, list) => list[Math.floor(rand(s) * list.length)]
const recruit = (s, d, tier, role) =>
  offer(
    s,
    d,
    tier,
    pick(s, [...classes.keys()].filter((type) => classes[type].duty === role)),
  )
// Three offers from the lowest to the highest tier, one for each role.
export function post(s, d) {
  const roles = Object.keys(duties)
  s.offers[d] = tiers.map((_, tier) => {
    const role = pick(s, roles)
    roles.splice(roles.indexOf(role), 1)
    return recruit(s, d, tier, role)
  })
}
// The roles that nobody in a list has.
export const missing = (list) =>
  Object.keys(duties).filter((role) => !list.some((m) => duty(m) === role))
// Whoever takes the place of a hired recruit mostly has a role the party still
// lacks, and one that nobody else on offer has if possible.
function wanted(s, i) {
  const roles = Object.keys(duties)
  if (rand(s) < 0.25) return roles
  const others = missing(s.offers[s.dungeon].filter((_, k) => k !== i))
  const lacking = missing(team(s))
  const both = lacking.filter((role) => others.includes(role))
  return [both, lacking, others, roles].find((list) => list.length)
}
export function choose(s, d) {
  if (!s.fight && dungeons[d] && d <= s.cleared) s.dungeon = d
}
export function hire(s, i) {
  const party = team(s),
    m = s.offers[s.dungeon][i]
  if (s.fight || !m || party.length >= 3 || s.gold < m.cost) return
  s.gold -= m.cost
  welcome(s, m)
  party.push(m)
  s.offers[s.dungeon][i] = recruit(s, s.dungeon, i, pick(s, wanted(s, i)))
}
// Each reroll costs more. The count resets when the dungeon is cleared.
const rerolls = [0.1, 0.3, 0.8]
export const rerollsLeft = (s) => rerolls.length - s.rerolls[s.dungeon]
export const rerollCost = (s) =>
  Math.round(dungeons[s.dungeon].hire * rerolls[s.rerolls[s.dungeon]])
export function reroll(s) {
  if (s.fight || !rerollsLeft(s) || s.gold < rerollCost(s)) return
  s.gold -= rerollCost(s)
  s.rerolls[s.dungeon]++
  post(s, s.dungeon)
}
// Why this member cannot wear an item, or undefined when it fits.
export function obstacle(m, id) {
  const { slot, type } = goods[id],
    host = hosts[slot]
  if (!proficient(m.type, id)) return type[0].toUpperCase() + type.slice(1)
  if (host && !m.gear[host]) return 'Needs ' + slotNames[host].toLowerCase()
}
export const potionSlots = (m) =>
  classes[m.type].bonus.mana ? ['health', 'mana'] : ['health']
// Swapping an item keeps its enchant, while removing it returns both.
export function equip(s, i, id) {
  const m = team(s)[i],
    slot = goods[id]?.slot
  if (s.fight || !m || !count(s, id)) return
  if (potionSlots(m).includes(slot)) {
    unequip(s, i, slot)
    m.potions ??= {}
    m.potions[slot] = id
    add(s, id, -1)
    return
  }
  if (!equipment.includes(slot)) return
  if (obstacle(m, id)) return
  if (m.gear[slot]) add(s, m.gear[slot], 1)
  m.gear[slot] = id
  add(s, id, -1)
}
export function unequip(s, i, slot) {
  const m = team(s)[i]
  const gear = m?.potions?.[slot] ? m.potions : m?.gear
  if (s.fight || !gear?.[slot]) return
  add(s, gear[slot], 1)
  delete gear[slot]
  for (const [rune, host] of Object.entries(hosts))
    if (host === slot) unequip(s, i, rune)
}
// The fee is not refunded.
export function dismiss(s, i) {
  if (s.fight || !team(s)[i]) return
  for (const slot of [...equipment, ...potionSlots(team(s)[i])])
    unequip(s, i, slot)
  team(s).splice(i, 1)
}
// Everything a member brings to a fight, from level, class, role and gear.
export function stats(m) {
  const role = duties[duty(m)]
  const total = Object.fromEntries(statNames.map((k) => [k, 0]))
  const base = {
    attack: m.gear.weapon ? 4 + m.lv : 1,
    health: 20 + m.lv * 4,
    crit: 5,
    mana: m.lv * 2.5,
  }
  const gear = Object.values(m.gear).map((id) => goods[id].stats)
  for (const block of [base, classes[m.type].bonus, ...gear])
    for (const [k, n] of Object.entries(block)) total[k] += n
  if (!classes[m.type].bonus.mana) total.mana = 0
  // Experienced fighters get more out of the same gear.
  const mastery = 1 + m.lv / 20
  for (const k of ['attack', 'health']) total[k] *= mastery
  for (const k of ['attack', 'health', 'armor']) total[k] *= role[k]
  for (const k of ['crit', 'dodge']) total[k] += talentBonus(m, k)
  for (const k of statNames)
    total[k] = ['attack', 'health', 'armor', 'mana'].includes(k)
      ? raised(total[k], talentBonus(m, k), pointsIn(m, k))
      : Math.round(total[k])
  return total
}
