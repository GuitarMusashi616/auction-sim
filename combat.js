import { rand, add, count, log } from './core.js'
import { goods } from './crafts.js'
export const dungeons = [
  'Cinder Chasm',
  'Howling Burrows',
  'Drowned Mines',
  'Thornkeep',
  'Ashen Cathedral',
  'Obsidian Spire',
]
export const heroes = [
  'Orc warrior',
  'Troll shaman',
  'Elf ranger',
  'Dwarf paladin',
  'Human mage',
  'Gnome rogue',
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
export function recruit(s) {
  const pool = heroes.map((_, i) => i)
  s.offers = Array.from({ length: 3 }, () => {
    const type = pool.splice(Math.floor(rand(s) * pool.length), 1)[0]
    const lv = level(s.dungeon) + Math.floor(rand(s) * 3) - 1
    return { type, lv, cost: lv * 135 + type * 23 }
  })
}
export function hire(s, i) {
  const m = s.offers[i]
  if (!m || s.team.length >= 3 || s.gold < m.cost || s.fight) return
  s.gold -= m.cost
  s.team.push(m)
  recruit(s)
}
export const equipment = ['weapon', 'head', 'armor', 'back', 'enchant']
export function equip(s, i, id) {
  const m = s.team[i],
    slot = goods[id]?.slot
  if (s.fight || !m) return
  if (equipment.includes(id)) {
    if (m[id]) add(s, m[id], 1)
    delete m[id]
  } else if (equipment.includes(slot) && count(s, id)) {
    if (m[slot]) add(s, m[slot], 1)
    m[slot] = id
    add(s, id, -1)
  }
}
export function dismiss(s, i) {
  if (s.fight) return
  for (const slot of equipment) equip(s, i, slot)
  s.team.splice(i, 1)
}
const power = (id) => goods[id]?.power || 0
export const attack = (m) =>
  !m.weapon
    ? 1 + Math.floor(m.lv / 10) + power(m.enchant)
    : 5 +
      Math.floor(m.lv * 0.65) +
      power(m.weapon) +
      power(m.enchant) +
      ([2, 4, 5].includes(m.type) ? 2 : 0)
export const health = (m) =>
  24 +
  m.lv * 3 +
  power(m.armor) +
  power(m.head) +
  power(m.back) +
  ([0, 3].includes(m.type) ? 9 : 0)
function spawn(s, wave) {
  const hp = Math.round([32, 48, 69, 106][wave] * (1 + s.dungeon * 0.65))
  Object.assign(s.fight, {
    wave,
    damage: 0,
    target: null,
    hit: 0,
    hp,
    max: hp,
    type: wave === 3 ? 11 : 6 + ((s.dungeon + wave) % 5),
  })
}
export function enter(s) {
  if (!s.team.length || s.fight) return
  s.fight = { loot: [], turn: 0, gold: 0 }
  for (const m of s.team) m.hp = health(m) + (s.food || 0)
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
    for (const slot of equipment) if (m[slot]) s.broken.push(m[slot])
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
  f.damage =
    alive.reduce((n, m) => n + attack(m) + Math.floor(rand(s) * 3), 0) +
    (s.boost?.mana || 0)
  if (s.boost) s.boost.mana = 0
  f.hp = Math.max(0, f.hp - f.damage)
  if (!f.hp) {
    const pool =
      f.wave === 3
        ? ['crystal', 'mail', 'axe', 'mantle', 'glyph']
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
  f.hit = Math.floor((7 + f.wave * 2 + s.dungeon * 3) * (0.8 + rand(s) * 0.5))
  f.target = s.team.indexOf(target)
  target.hp = Math.max(0, target.hp - f.hit)
  if (s.boost?.health && target.hp < health(target) * 0.55) {
    target.hp = Math.min(health(target), target.hp + s.boost.health)
    s.boost.health = 0
  }
  if (!s.team.some((m) => m.hp > 0)) conclude(s, false)
}
