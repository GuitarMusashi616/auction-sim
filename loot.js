import { rand } from './core.js'
import { goods, hosts, ids, starters, wearable } from './items.js'
import { dungeons } from './dungeons.js'

const basics = ['ore', 'coal', 'flax', 'hide', 'grain', 'herb']
// Chance of each rarity, about ten times lower with every step.
export const odds = [0.9, 0.09, 0.009, 0.0009, 0.0001]
const gear = ids.filter(
  (id) => wearable(id) && !starters.includes(id) && !hosts[goods[id].slot],
)
// Common and uncommon drops match the dungeon's rank. The few better ones are
// crafted goods of the nearest rank with that rarity.
const pools = [0, 1, 2, 3, 4].map((rank) =>
  odds.map((_, rarity) => {
    const list = gear.filter((id) => goods[id].rarity === rarity)
    const gap = (id) => Math.abs(goods[id].rank - rank)
    const nearest = Math.min(...list.map(gap))
    return list.filter((id) => gap(id) === nearest)
  }),
)
const pick = (s, list) => list[Math.floor(rand(s) * list.length)]
export function findGear(s, rank) {
  let roll = rand(s)
  const rarity = odds.findIndex((chance) => (roll -= chance) < 0)
  return pick(s, pools[rank][Math.max(0, rarity)])
}
// Turns an average amount into a whole number.
const some = (s, n) => Math.floor(n + rand(s))
// What one wave leaves behind. The boss adds the dungeon's rare materials.
export function spoils(s, boss) {
  const { rank, goods: value, haul } = dungeons[s.dungeon]
  const id = pick(s, basics)
  const found = [
    { id, qty: some(s, (value / goods[id].base) * (0.7 + rand(s) * 0.6)) },
  ]
  if (boss)
    for (const [id, n] of Object.entries(haul))
      found.push({ id, qty: some(s, n * (0.6 + rand(s) * 0.8)) })
  if (boss || rand(s) < 0.3) found.push({ id: findGear(s, rank), qty: 1 })
  return found.filter(({ qty }) => qty)
}
