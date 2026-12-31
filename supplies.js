import { add, count } from './core.js'
import { goods, yields } from './items.js'
import { stats, team } from './party.js'

export const beltSize = 8
export const edible = (id) => goods[id].slot in yields
// The belt holds one unit per place. Packed goods leave the backpack.
export function pack(s, id) {
  if (s.fight || s.belt.length >= beltSize || !count(s, id) || !edible(id))
    return
  add(s, id, -1)
  s.belt.push(id)
}
export function unpack(s, i) {
  if (s.fight || !s.belt[i]) return
  add(s, s.belt.splice(i, 1)[0], 1)
}
// Extra attack in the next fight, by the rarity of the meal.
export const cheers = [0, 5, 10, 15, 20]
export function eat(s, i) {
  const f = s.fight,
    { slot, power, rarity } = goods[s.belt[i]] || {}
  if (!f?.camp || f.fed || slot !== 'food') return
  for (const m of team(s))
    if (m.hp > 0) m.hp = Math.min(stats(m).health, m.hp + power)
  f.cheer = cheers[rarity]
  f.fed = true
  s.belt.splice(i, 1)
}
// Health and mana potions refill what they are named after.
const pools = { health: 'hp', mana: 'mana' }
const share = (m, slot) => m[pools[slot]] / stats(m)[slot]
// Rounds a member waits after any potion. Camps end the wait.
export const pace = 4
export const cooldown = (m) => m.wait || 0
export const thirsty = (m, slot) =>
  m.hp > 0 && !cooldown(m) && share(m, slot) < 1
export function drink(s, i, m) {
  const id = s.belt[i],
    { slot, power } = goods[id] || {}
  if (!s.fight || !pools[slot]) return
  m ??= team(s)
    .filter((m) => thirsty(m, slot))
    .sort((a, b) => share(a, slot) - share(b, slot))[0]
  if (!m || !thirsty(m, slot)) return
  s.belt.splice(i, 1)
  return restore(m, slot, power)
}
function restore(m, slot, power) {
  const pool = pools[slot]
  const before = m[pool]
  m[pool] = Math.min(stats(m)[slot], m[pool] + power)
  m.wait = pace
  return { m, slot, power: m[pool] - before }
}
export function personal(s, i, slot) {
  const m = team(s)[i],
    id = m?.potions?.[slot]
  if (!s.fight || !id || !thirsty(m, slot)) return
  delete m.potions[slot]
  return restore(m, slot, goods[id].power)
}
// Personal doses take priority over shared stock.
export const sip = (s, m, slot) =>
  personal(s, team(s).indexOf(m), slot) ??
  drink(
    s,
    s.belt.findIndex((id) => goods[id].slot === slot),
    m,
  )
export const use = (s, i) =>
  goods[s.belt[i]]?.slot === 'food' ? eat(s, i) : drink(s, i)
