// Seeded dungeon runs for balance.test.js. The game itself does not load this.
import { add, rand } from './core.js'
import { classes, formulas, goods, hosts, proficient } from './items.js'
import { dungeons, level } from './dungeons.js'
import { equip, stats, team } from './party.js'
import { beltSize, drink, eat, pack } from './supplies.js'
import { enter, march, step } from './combat.js'

const pick = (s, list) => list[Math.floor(rand(s) * list.length)]
// The order in which a kit fills its slots.
export const order = [
  'weapon',
  'armor',
  'head',
  'wrist',
  'back',
  'trinket',
  ...Object.keys(hosts),
]
// Kits from weakest to strongest. A kit prefers masterworks or avoids them.
export const plain = { rank: 0, rarity: 0 }
export const kits = [0, 1, 2, 3, 4]
  .map((rank) => ({ rank }))
  .concat({ rank: 4, masterwork: true })
export function outfit(s, type, { rank, rarity, masterwork = false }, slots) {
  return order.slice(0, slots).flatMap((slot) => {
    const fits = (id) => goods[id].slot === slot && proficient(type, id)
    if (rarity === 0) {
      const list = Object.keys(goods).filter(
        (id) => goods[id].rarity === 0 && !goods[id].rank && fits(id),
      )
      return list.length ? [pick(s, list)] : []
    }
    const list = formulas
      .filter((f) => f.rank === rank && fits(f.id))
      .map((f) => f.id)
    const best = list.filter((id) => !!goods[id].masterwork === masterwork)
    return [pick(s, best.length ? best : list)]
  })
}
// A belt has one meal per camp and five potions.
function provisions(s, { rank, masterwork = false }, casters) {
  const some = (slot) => {
    const list = formulas.filter(
      (f) => f.rank === rank && goods[f.id].slot === slot,
    )
    const best = list.filter((f) => !!goods[f.id].masterwork === masterwork)
    return pick(s, best.length ? best : list).id
  }
  const mana = Math.min(2, casters)
  return [
    ...Array.from({ length: 3 }, () => some('food')),
    ...Array.from({ length: beltSize - 3 - mana }, () => some('health')),
    ...Array.from({ length: mana }, () => some('mana')),
  ]
}
const blank = (seed, dungeon) => ({
  seed,
  dungeon,
  day: 1,
  gold: 0,
  inv: {},
  log: [],
  skills: {},
  belt: [],
  broken: [],
  cleared: dungeon,
  fight: null,
  parties: dungeons.map(() => []),
  offers: [],
  rerolls: dungeons.map(() => 0),
})
// Plays one run. Each member has a tier and a type. Without kit they fight bare.
export function run(seed, d, tier, { kit, belt = true, types, slots } = {}) {
  const s = blank(seed, d)
  types ??= Array.from({ length: 3 }, () =>
    Math.floor(rand(s) * classes.length),
  )
  s.parties[d] = types.map((type) => ({
    type,
    tier,
    lv: level(d, tier),
    gear: {},
  }))
  const used = []
  for (const [i, type] of types.entries())
    for (const id of kit
      ? outfit(s, type, kit, slots ?? dungeons[d].slots)
      : []) {
      add(s, id, 1)
      equip(s, i, id)
      used.push(id)
    }
  const casters = types.filter((type) => classes[type].bonus.mana).length
  if (belt && kit)
    for (const id of provisions(s, kit, casters)) {
      add(s, id, 1)
      pack(s, id)
      used.push(id)
    }
  enter(s)
  const rounds = [0, 0, 0, 0]
  while (s.fight) {
    const f = s.fight
    if (f.camp) {
      const meal = s.belt.findIndex((id) => goods[id].slot === 'food')
      if (meal >= 0) eat(s, meal)
      // Use a potion on anyone still badly hurt.
      for (const m of team(s))
        if (m.hp > 0 && m.hp < stats(m).health * 0.5)
          drink(
            s,
            s.belt.findIndex((id) => goods[id].slot === 'health'),
            m,
          )
      march(s)
    }
    rounds[f.wave] = f.round + 1
    step(s)
  }
  return { ...s.report, types, used, rounds, s }
}
export function sample(n, d, tier, options, seed = 1) {
  const out = { wins: 0, falls: [0, 0, 0, 0], rounds: [0, 0, 0, 0], runs: [] }
  for (let i = 0; i < n; i++) {
    const result = run((seed + i) * 7919 + d * 104729, d, tier, options)
    out.runs.push(result)
    if (result.won) out.wins++
    else out.falls[result.wave]++
  }
  out.rate = out.wins / n
  return out
}
