import test from 'node:test'
import assert from 'node:assert/strict'
import { classes, formulas, retail, cost } from './items.js'
import { dungeons } from './dungeons.js'
import { rerollCost } from './party.js'
import { start, startingGold, price, quoteUnits } from './town.js'
import { kits, plain, sample } from './simulate.js'
import { spells, spellsOf } from './spells.js'

// Seeded, so a failure always means that a rule or number changed.
const runs = 1000
const results = dungeons.map(({ rank }, d) => ({
  high: sample(runs, d, 2, { kit: kits[rank] }),
  middle: sample(runs, d, 1, { kit: kits[rank] }),
  low: sample(runs, d, 0, { kit: kits[rank] }),
  // One rank better, or masterworks where no better rank exists.
  boosted: sample(runs, d, 0, { kit: kits[rank + 1] }),
  common: sample(runs, d, 2, { kit: plain, belt: false }),
  bare: sample(200, d, 2, {}),
  hand: sample(runs, d, 2, { kit: kits[rank], hand: true }),
  // Parties that leave out a role, or have nothing but damage.
  noTank: sample(runs, d, 2, {
    kit: kits[rank],
    roles: ['healer', 'damage', 'damage'],
  }),
  noHealer: sample(runs, d, 2, {
    kit: kits[rank],
    roles: ['tank', 'damage', 'damage'],
  }),
  reckless: sample(runs, d, 2, {
    kit: kits[rank],
    roles: ['damage', 'damage', 'damage'],
  }),
  twoTanks: sample(runs, d, 2, {
    kit: kits[rank],
    roles: ['tank', 'tank', 'healer'],
  }),
}))
const bands = {
  high: [0.65, 0.85],
  middle: [0.2, 0.45],
  low: [0.03, 0.2],
  boosted: [0.45, 0.75],
  common: [0, 0.05],
  bare: [0, 0],
  noTank: [0.08, 0.5],
  noHealer: [0.4, 0.65],
}
test('win rates stay within the balance targets of every dungeon', () => {
  for (const [d, result] of results.entries())
    for (const [party, [min, max]] of Object.entries(bands)) {
      const { rate } = result[party]
      assert.ok(
        rate >= min && rate <= max,
        `${dungeons[d].name}, ${party}: ${rate}`,
      )
    }
})
// The class levels a player has at about the middle of their time in a dungeon, with
// random spells and talents of those open by then.
const levels = [2, 5, 8, 11, 14, 17]
const learned = dungeons.map(({ rank }, d) =>
  [2, 1, 0].map((tier) =>
    sample(runs, d, tier, { kit: kits[rank], lore: { level: levels[d] } }),
  ),
)
test('spells and talents are a clear but bounded advantage', () => {
  const gains = learned.map((list, d) =>
    list.map(({ rate }, i) => rate - results[d][['high', 'middle', 'low'][i]].rate),
  )
  for (const [d, [high, middle, low]] of gains.entries()) {
    const label = dungeons[d].name + ': ' + gains[d]
    assert.ok(high > 0.03 && high < 0.24, label)
    // Closer fights feel the difference more.
    assert.ok(middle > 0.03 && middle < 0.33, label)
    assert.ok(low > -0.01 && low < 0.35, label)
    // Even a learned party loses now and then.
    assert.ok(learned[d][0].rate < 0.95, label)
  }
  const mean = gains.reduce((n, [high]) => n + high, 0) / gains.length
  assert.ok(mean > 0.1 && mean < 0.2, mean)
})
test('no spell is a must and none does harm', () => {
  const none = Object.fromEntries(classes.map((_, type) => [type, []]))
  const mates = { tank: [1, 4], healer: [0, 4], damage: [0, 1] }
  const rate = (type, list) =>
    sample(runs, 5, 2, {
      kit: kits[4],
      types: [type, ...mates[classes[type].duty]],
      lore: { level: 17, talents: null, spells: { ...none, [type]: list } },
    }).rate
  for (const type of classes.keys()) {
    const base = rate(type, [])
    for (const id of spellsOf(type)) {
      const gain = rate(type, [id]) - base
      assert.ok(gain > -0.05 && gain < 0.15, spells[id].name + ' ' + gain)
    }
  }
})
test('underpowered parties fall at different points', () => {
  for (const [d, { middle, low }] of results.entries()) {
    const falls = middle.falls.map((n, i) => n + low.falls[i])
    const total = falls.reduce((a, b) => a + b)
    assert.ok(
      Math.max(...falls) / total <= 0.6,
      `${dungeons[d].name}: ${falls}`,
    )
  }
})
test('every class is worth hiring within its role', () => {
  for (const [d, { high }] of results.entries()) {
    const rates = classes.map((_, type) => {
      const list = high.runs.filter((r) => r.types.includes(type))
      return list.filter((r) => r.won).length / list.length
    })
    for (const [type, { name, duty }] of classes.entries()) {
      const label = name + ' in ' + dungeons[d].name + ': ' + rates[type]
      const peers = rates.filter((_, i) => classes[i].duty === duty)
      assert.ok(rates[type] > 0.58, label)
      assert.ok(Math.max(...peers) - rates[type] < 0.16, label)
    }
  }
})
test('no other mix of roles beats one of each', () => {
  for (const [d, r] of results.entries())
    for (const party of ['noTank', 'noHealer', 'reckless', 'twoTanks'])
      assert.ok(
        r[party].rate < r.high.rate - 0.07,
        `${dungeons[d].name}, ${party}: ${r[party].rate}`,
      )
})
test('handing out potions beats automatic drinking', () => {
  const mean = (party) =>
    results.reduce((n, r) => n + r[party].rate, 0) / results.length
  assert.ok(mean('hand') > mean('high') + 0.02)
  for (const { hand, high } of results) assert.ok(hand.rate >= high.rate - 0.01)
})
test('waves take a few rounds and the boss somewhat longer', () => {
  for (const { high } of results) {
    const won = high.runs.filter((r) => r.won)
    for (const wave of [0, 1, 2, 3]) {
      const mean = won.reduce((n, r) => n + r.rounds[wave], 0) / won.length
      assert.ok(mean > 3 && mean < (wave === 3 ? 11 : 8), wave + ': ' + mean)
    }
  }
})
test('a first kill funds another recommended party even after a wipe', () => {
  const recipes = Object.fromEntries(formulas.map((f) => [f.id, f.inputs]))
  const market = start(0)
  for (const [d, { high }] of results.entries()) {
    const { hire, name } = dungeons[d]
    for (const run of high.runs) {
      assert.equal(run.s.gold, run.gold)
      if (!run.won && !run.wave) {
        assert.equal(run.gold, 0)
        continue
      }
      const needs = {}
      for (const id of run.used)
        for (const [k, n] of Object.entries(recipes[id]))
          needs[k] = (needs[k] || 0) + n
      // Check actual opening buyouts, then reference prices for later ranks.
      const inputs = d
        ? cost(needs) * retail
        : Object.entries(needs).reduce(
            (total, [id, n]) =>
              total +
              (id === 'bottle'
                ? price(id) * n
                : quoteUnits(market, id, n).total),
            0,
          )
      const bill = 3 * hire + inputs
      if (!d) assert.ok(startingGold >= 2 * bill)
      assert.ok(run.gold > bill, name + ' ' + run.gold + ' vs ' + bill)
    }
  }
})
test('rerolls stay cheap in early dungeons and get expensive in late ones', () => {
  const first = dungeons.map((_, dungeon) =>
    rerollCost({ dungeon, rerolls: dungeons.map(() => 0) }),
  )
  assert.ok(first[0] < 200)
  assert.ok(first.every((n, d) => !d || n > first[d - 1]))
  assert.ok(first[5] > first[0] * 20)
})
