import { add } from './core.js'
import { goods, ids } from './items.js'
import { dungeons, level } from './dungeons.js'
import { post, hireCost } from './party.js'
import { introduce, refreshShops } from './town.js'
import { novices } from './mastery.js'

// What prepared supplies restored before runs had a belt.
const plain = { bread: 4, water: 3, salve: 9, dew: 7 }
const rates = { food: 1.3, health: 2, mana: 1.45 }
const oldPower = (id) =>
  plain[id] ?? Math.round(rates[goods[id].slot] * goods[id].base ** 0.9)
// Early v3 saves had one party, one set of offers and prepared supplies. A fight
// in progress is called off, everyone survives and nothing is lost.
export function migrate(s) {
  if (!Object.hasOwn(s.stock, 'bottle')) {
    refreshShops(s)
    if (s.parties)
      for (const [d, offers] of s.offers.entries()) {
        for (const m of offers) m.cost = hireCost(d, m.tier)
      }
  }
  if (!Object.hasOwn(s, 'hearth')) {
    s.hearth = 0
    introduce(s, 'hearthstone')
  }
  s.mastery ??= novices()
  if (s.parties) return s
  const { team = [], food, boost = {}, ...rest } = s
  s = {
    ...rest,
    belt: [],
    fight: null,
    report: null,
    parties: dungeons.map(() => []),
    offers: [],
    rerolls: dungeons.map(() => 0),
    haste: 1,
  }
  for (const [slot, power] of Object.entries({ food, ...boost })) {
    const same = (id) => goods[id].slot === slot && oldPower(id) === power
    if (power) add(s, ids.find(same), 1)
  }
  // Members join the dungeon that suits their level.
  for (const { type, lv, cost, gear } of team) {
    const gaps = dungeons.map((_, d) => Math.abs(level(d) - lv))
    const d = gaps.indexOf(Math.min(...gaps))
    s.parties[d].push({ type, tier: 1, lv, cost, gear })
  }
  for (const d of dungeons.keys()) post(s, d)
  return s
}
