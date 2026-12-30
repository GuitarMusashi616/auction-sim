import test from 'node:test'
import assert from 'node:assert/strict'
import { classes, formulas, goods, reagents, cost } from './items.js'
import { dungeons } from './dungeons.js'
import { rerollCost } from './party.js'
import { repairCost } from './crafts.js'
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
test('a run costs more coins than it returns and materials close most of the gap', () => {
  const recipes = Object.fromEntries(formulas.map((f) => [f.id, f.inputs]))
  for (const [d, { high }] of results.entries()) {
    const { hire, name, coins } = dungeons[d]
    const mean = (fn) => high.runs.reduce((n, r) => n + fn(r), 0) / runs
    const craft = (list) =>
      list.reduce((n, id) => n + cost(recipes[id]), 0) * 100
    const supplies = mean(
      (r) =>
        craft(r.used.filter((id) => goods[id].power)) -
        (r.won ? craft(r.belt) : 0),
    )
    const repairs = mean((r) => (r.won ? repairCost(r.s, r.gear) : 0))
    const losses = mean((r) => (r.won ? 0 : craft(r.gear)))
    const spent = 3 * hire + supplies + repairs + losses
    const earned = mean((r) => (r.won ? r.gold : 0))
    assert.ok(3 * hire + supplies + repairs > earned * 1.5, name)
    // A win covers its repairs, with a little left over for a recipe.
    const wins = high.runs.filter((r) => r.won)
    const bill = wins.reduce((n, r) => n + repairCost(r.s, r.gear), 0)
    const left = coins - bill / wins.length
    assert.ok(left > -0.1 * coins && left < 0.35 * coins, name + ': ' + left)
    // Reagents count at their usual auction price.
    const loot = mean((r) =>
      r.won
        ? r.loot.reduce(
            (n, { id, qty }) =>
              n + qty * goods[id].base * (reagents.includes(id) ? 270 : 90),
            0,
          )
        : 0,
    )
    const closed = loot / (spent - earned)
    assert.ok(closed > 0.5 && closed < 1.1, name + ': ' + closed)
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
