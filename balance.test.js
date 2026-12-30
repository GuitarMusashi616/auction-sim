import test from 'node:test'
import assert from 'node:assert/strict'
import { classes, formulas, retail, cost } from './items.js'
import { dungeons } from './dungeons.js'
import { rerollCost } from './party.js'
import { start, startingGold, price, quoteUnits } from './town.js'
import { kits, plain, sample } from './simulate.js'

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
}))
const bands = {
  high: [0.65, 0.85],
  middle: [0.2, 0.45],
  low: [0.03, 0.2],
  boosted: [0.45, 0.75],
  common: [0, 0.05],
  bare: [0, 0],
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
test('no class is useless or required', () => {
  for (const [d, { high }] of results.entries())
    for (const [type, { name }] of classes.entries()) {
      const rate = (list) => list.filter((r) => r.won).length / list.length
      const has = (r) => r.types.includes(type)
      const label = name + ' in ' + dungeons[d].name
      assert.ok(rate(high.runs.filter(has)) > 0.5, label)
      assert.ok(rate(high.runs.filter((r) => !has(r))) > 0.55, label)
    }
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
