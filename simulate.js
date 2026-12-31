// Seeded dungeon runs for balance.test.js. The game itself does not load this.
import { add, rand } from './core.js'
import { classes, formulas, goods, hosts, proficient } from './items.js'
import { duties, dungeons, level } from './dungeons.js'
import { equip, stats, team } from './party.js'
import { beltSize, drink, eat, pack, sip, thirsty } from './supplies.js'
import { hurdle, novices, practice, spellSlots, spend, totals } from './mastery.js'
import { gatesOf, spellsOf } from './spells.js'
import { talentsOf } from './talents.js'
import { enter, manaCost, march, step } from './combat.js'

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
  offers: dungeons.map(() => []),
  rerolls: dungeons.map(() => 0),
})
// Gives a member what its class has learned by some level. Spells are what to take
// along in order and talents where the points go first. By default both are random
// picks of what is open.
function teach(s, m, { level, spells: wish, talents: tree, force }) {
  const mixed = (list) => {
    const rest = [...list]
    return list.map(() => rest.splice(Math.floor(rand(s) * rest.length), 1)[0])
  }
  const known = spellsOf(m.type).filter((id) => gatesOf(id)[0] <= level)
  m.ranks = Object.fromEntries(
    known.map((id) => [id, gatesOf(id).filter((gate) => gate <= level).length]),
  )
  const chosen = wish?.[m.type] ?? mixed(known)
  m.spells = chosen.filter((id) => m.ranks[id]).slice(0, spellSlots(m))
  const book = { gold: Infinity, mastery: novices(), parties: [] }
  practice(book, [m.type], totals[level])
  for (let left = tree === null ? 0 : level - 1; left > 0; left--) {
    const open = talentsOf(m.type).filter((id) => !hurdle(book, id))
    const first = (tree?.[m.type] || []).find((id) => open.includes(id))
    spend(book, first ?? pick(s, open))
  }
  m.talents = force?.[m.type] ?? book.mastery[m.type].talents
  for (const key of ['spells', 'talents'])
    if (!Object.keys(m[key]).length) delete m[key]
}
// A player who hands out potions in time, first to whoever is under attack.
function help(s) {
  const party = team(s)
  const low = (m) => m.hp / stats(m).health
  const list = party
    .filter((m) => thirsty(m, 'health') && low(m) < (m === party[s.fight.focus] ? 0.6 : 0.45))
    .sort((a, b) => low(a) - low(b))
  for (const m of list) sip(s, m, 'health')
  for (const m of party)
    if (stats(m).mana && m.mana < manaCost(m) && thirsty(m, 'mana'))
      sip(s, m, 'mana')
}
// Plays one run. Each member has a tier and a type, by default a random class for
// each of the roles. Without kit they fight bare. Hand turns automatic potions off.
// Lore gives them spells and talents, and watch sees every round.
export function run(
  seed,
  d,
  tier,
  { kit, belt = true, types, slots, roles = Object.keys(duties), hand, lore, watch } = {},
) {
  const s = blank(seed, d)
  s.manual = !!hand
  const able = (role) =>
    [...classes.keys()].filter((type) => classes[type].duty === role)
  types ??= roles.map((role) => pick(s, able(role)))
  s.parties[d] = types.map((type) => ({
    type,
    tier,
    lv: level(d, tier),
    gear: {},
  }))
  if (lore) for (const m of s.parties[d]) teach(s, m, lore)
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
    if (hand) help(s)
    const party = team(s)
    const before = watch && structuredClone({ fight: f, party })
    const { turn } = f
    step(s)
    if (f.turn > turn) watch?.(before, { fight: f, party })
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
