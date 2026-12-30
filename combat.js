import { rand, add, count, log } from './core.js'
import {
  classes,
  equipment,
  goods,
  hosts,
  proficient,
  slotNames,
  statNames,
  weapons,
} from './items.js'
export const dungeons = [
  'Cinder Chasm',
  'Howling Burrows',
  'Drowned Mines',
  'Thornkeep',
  'Ashen Cathedral',
  'Obsidian Spire',
]
export const enemies = [
  'Cinder imp',
  'Dire wolf',
  'Crypt guard',
  'Fire spirit',
  'Broodmother',
  'Lord of Embers',
]
export const level = (d) => 5 + 4 * d
// The rarest thing a boss can drop in each dungeon.
const trophies = ['crystal', 'crystal', 'pearl', 'pearl', 'scale', 'heart']
export function recruit(s) {
  const pool = classes.map((_, i) => i)
  s.offers = Array.from({ length: 3 }, () => {
    const type = pool.splice(Math.floor(rand(s) * pool.length), 1)[0]
    const lv = level(s.dungeon) + Math.floor(rand(s) * 3) - 1
    return { type, lv, cost: lv * 135 + type * 23, gear: {} }
  })
}
export function hire(s, i) {
  const m = s.offers[i]
  if (!m || s.team.length >= 3 || s.gold < m.cost || s.fight) return
  s.gold -= m.cost
  s.team.push(m)
  recruit(s)
}
// Why this member cannot wear an item, or undefined when it fits.
export function obstacle(m, id) {
  const { slot, type } = goods[id],
    host = hosts[slot]
  if (!proficient(m.type, id)) return type[0].toUpperCase() + type.slice(1)
  if (host && !m.gear[host]) return 'Needs ' + slotNames[host].toLowerCase()
}
// Swapping an item keeps its enchant, while removing it returns both.
export function equip(s, i, id) {
  const m = s.team[i],
    slot = goods[id]?.slot
  if (s.fight || !m || !equipment.includes(slot) || !count(s, id)) return
  if (obstacle(m, id)) return
  if (m.gear[slot]) add(s, m.gear[slot], 1)
  m.gear[slot] = id
  add(s, id, -1)
}
export function unequip(s, i, slot) {
  const gear = s.team[i]?.gear
  if (s.fight || !gear?.[slot]) return
  add(s, gear[slot], 1)
  delete gear[slot]
  for (const [rune, host] of Object.entries(hosts))
    if (host === slot) unequip(s, i, rune)
}
export function dismiss(s, i) {
  if (s.fight || !s.team[i]) return
  for (const slot of equipment) unequip(s, i, slot)
  s.team.splice(i, 1)
}
// Everything a member brings to a fight, from level, class and gear.
export function stats(m) {
  const total = Object.fromEntries(statNames.map((k) => [k, 0]))
  const level = {
    attack: m.gear.weapon
      ? 5 + Math.floor(m.lv * 0.65)
      : 1 + Math.floor(m.lv / 10),
    health: 24 + m.lv * 3,
    crit: 5,
  }
  const gear = Object.values(m.gear).map((id) => goods[id].stats)
  for (const block of [level, classes[m.type].bonus, ...gear])
    for (const [k, n] of Object.entries(block)) total[k] += n
  if (!classes[m.type].bonus.mana) total.mana = 0
  return total
}
function spawn(s, wave) {
  const hp = Math.round([45, 70, 100, 170][wave] * (1 + s.dungeon * 1.1))
  Object.assign(s.fight, {
    wave,
    damage: 0,
    target: null,
    hit: 0,
    poison: 0,
    hp,
    max: hp,
    type: wave === 3 ? 11 : 6 + ((s.dungeon + wave) % 5),
  })
}
export function enter(s) {
  if (!s.team.length || s.fight) return
  s.fight = { loot: [], turn: 0, gold: 0 }
  for (const m of s.team) {
    const { health, mana } = stats(m)
    m.hp = health + (s.food || 0)
    m.mana = mana
  }
  s.food = 0
  spawn(s, 0)
}
export function consume(s, id) {
  if (!count(s, id)) return
  const { slot, power } = goods[id]
  if (slot === 'food' && !s.fight && !s.food) s.food = power
  else if (['health', 'mana'].includes(slot) && !s.boost?.[slot]) {
    s.boost ??= {}
    s.boost[slot] = power
  } else return
  add(s, id, -1)
}
function conclude(s, won) {
  if (won) s.cleared = Math.max(s.cleared, s.dungeon + 1)
  s.team = s.team.filter((m) => {
    if (m.hp > 0) return true
    s.broken.push(...Object.values(m.gear))
    return false
  })
  s.report = { ...s.fight, won }
  log(
    s,
    dungeons[s.dungeon] +
      (won ? ' cleared' : ' defeated') +
      ' · ' +
      s.fight.loot.length +
      ' drops',
  )
  s.fight = null
}
// One attack. Fire always lands in full, poison and frost linger on the enemy.
const spell = 8
function strike(s, m) {
  const { attack, crit, fire, frost, poison } = stats(m)
  const { spread = 0, venom = 1 } = weapons[goods[m.gear.weapon]?.type] || {}
  const lucky = rand(s) * 100 < crit
  let damage = attack * (1 + spread * (rand(s) * 2 - 1)) * (lucky ? 2 : 1)
  if (m.mana >= spell) {
    m.mana -= spell
    damage *= 1.4
  }
  return {
    crit: lucky,
    damage: Math.round(damage) + fire,
    frost,
    poison: Math.round(poison * venom),
  }
}
// Armor has diminishing returns and frost takes off up to half of a hit.
function wound(s, raw, { armor, dodge }, chill) {
  if (rand(s) * 100 < Math.min(60, dodge)) return 0
  const cold = 1 - Math.min(50, chill) / 100
  return Math.max(1, Math.floor((raw * cold * 60) / (60 + armor)))
}
export function step(s) {
  const f = s.fight
  if (!f) return
  if (f.hp <= 0) {
    if (f.wave === 3) return conclude(s, true)
    spawn(s, f.wave + 1)
    return
  }
  f.turn++
  const alive = s.team.filter((m) => m.hp > 0)
  const target = alive[Math.floor(rand(s) * alive.length)]
  const blows = alive.map((m) => strike(s, m))
  const sum = (k) => blows.reduce((n, blow) => n + blow[k], 0)
  f.crit = blows.some((blow) => blow.crit)
  f.damage = sum('damage') + f.poison + (s.boost?.mana || 0)
  f.poison += sum('poison')
  if (s.boost) s.boost.mana = 0
  f.hp = Math.max(0, f.hp - f.damage)
  if (!f.hp) {
    const pool =
      f.wave === 3
        ? ['crystal', 'crystal', 'crystal', 'crystal', trophies[s.dungeon]]
        : ['ore', 'hide', 'herb', 'grain', 'junk', 'flax', 'coal']
    const id = pool[Math.floor(rand(s) * pool.length)]
    const n = f.wave === 3 ? 1 : 2 + s.dungeon
    add(s, id, n)
    f.loot.push({ id, qty: n })
    const gold = (f.wave + 1) * (150 + s.dungeon * 90)
    f.gold += gold
    s.gold += gold
    return
  }
  const defense = stats(target)
  const raw = (12 + f.wave * 4) * (1 + s.dungeon * 0.8) * (0.8 + rand(s) * 0.5)
  f.hit = wound(s, raw, defense, sum('frost'))
  f.target = s.team.indexOf(target)
  target.hp = Math.max(0, target.hp - f.hit)
  if (s.boost?.health && target.hp < defense.health * 0.55) {
    target.hp = Math.min(defense.health, target.hp + s.boost.health)
    s.boost.health = 0
  }
  if (!s.team.some((m) => m.hp > 0)) conclude(s, false)
}
