import test from 'node:test'
import assert from 'node:assert/strict'
import {
  start,
  startingGold,
  openLots,
  quoteUnits,
  purchaseUnits,
  coins,
  advance,
  purchase,
  list,
  cancelListing,
  shop,
} from './town.js'
import { add, rand } from './core.js'
import {
  train,
  study,
  recipe,
  cast,
  finish,
  repair,
  slots,
  gates,
  rankFees,
  visiblePlans,
  jobs,
  plans,
} from './crafts.js'
import { classes, equipment, formulas, goods, proficient } from './items.js'
import {
  enter,
  step,
  hire,
  equip,
  level,
  dungeons,
  consume,
} from './combat.js'

test('currency, limited merchant stock, timed refill and sale discount', () => {
  const s = start()
  assert.equal(coins(10203), '1g 2s 3c')
  shop(s, 'herb', true)
  shop(s, 'herb', true)
  assert.equal(s.inv.herb, 1)
  shop(s, 'herb', false)
  assert.ok(s.gold < startingGold)
  advance(s)
  assert.equal(s.stock.herb, 1)
})
test('bulk bids reserve copper once and buyout credits the deposit', () => {
  const s = start(),
    lot = s.lots.find((l) => l.qty > 1),
    gold = (s.gold = 20000)
  purchase(s, lot.key, lot.min)
  purchase(s, lot.key, lot.min + 5)
  assert.equal(s.gold, gold - lot.min - 5)
  purchase(s, lot.key, 0, true)
  purchase(s, lot.key, 0, true)
  advance(s)
  assert.equal(s.gold, gold - lot.buy)
  assert.equal(s.inv[lot.id], lot.qty)
})
test('a new player can learn, buy ingredients and craft with every profession', () => {
  for (const j of jobs.keys()) {
    const s = start()
    train(s, j)
    const p = visiblePlans(s, j, true).findLast((p) => p.level === 1)
    study(s, p.id)
    for (const [id, qty] of Object.entries(p.inputs))
      purchaseUnits(s, id, qty, quoteUnits(s, id, qty).total)
    cast(s, p.id, 0)
    finish(s, 5000)
    assert.equal(s.inv[p.id], 1)
    assert.ok(s.gold > 0)
  }
})
// Replaces the seeded grain lots so that prices are easy to follow.
function grainMarket() {
  const s = start()
  s.lots = s.lots.filter((l) => l.id !== 'grain')
  const lot = (key, qty, buy) => {
    const min = Math.ceil(buy / 2)
    const l = { id: 'grain', key, qty, buy, min, interest: 0 }
    s.lots.push(l)
    return l
  }
  return {
    s,
    dear: lot(9001, 1, 400),
    cheap: lot(9002, 3, 1000),
    mid: lot(9003, 2, 700),
  }
}
test('buying one unit splits the cheapest lot without changing its full price', () => {
  const { s, cheap } = grainMarket()
  let spent = 0
  for (const left of [2, 1, 0]) {
    const { total } = quoteUnits(s, 'grain', 1)
    purchaseUnits(s, 'grain', 1, total)
    spent += total
    assert.equal(s.gold, startingGold - spent)
    assert.equal(s.inv.grain, 3 - left)
    if (!left) continue
    assert.equal(cheap.qty, left)
    assert.equal(cheap.buy, 1000 - spent)
    assert.ok(cheap.min > 0 && cheap.min < cheap.buy)
  }
  assert.equal(spent, 1000)
  assert.ok(!s.lots.includes(cheap))
})
test('larger orders fill across lots from the cheapest unit up', () => {
  const { s, dear, cheap, mid } = grainMarket()
  assert.equal(quoteUnits(s, 'grain', 4).total, 1350)
  assert.match(purchaseUnits(s, 'grain', 4, 1350), /^Bought 4/)
  assert.equal(s.gold, startingGold - 1350)
  assert.equal(s.inv.grain, 4)
  assert.ok(!s.lots.includes(cheap))
  assert.deepEqual([mid.qty, mid.buy, dear.qty, dear.buy], [1, 350, 1, 400])
})
test('rejected unit orders leave coins, items and lots unchanged', () => {
  const { s } = grainMarket()
  const reject = (qty, total) => {
    const before = JSON.stringify(s)
    assert.doesNotMatch(purchaseUnits(s, 'grain', qty, total), /^Bought/)
    assert.equal(JSON.stringify(s), before)
  }
  reject(7, 2100)
  for (const qty of [0, -1, 1.5, NaN, '2']) reject(qty, 334)
  reject(1, 1)
  s.gold = 2099
  reject(6, 2100)
  s.gold = 2100
  purchaseUnits(s, 'grain', 6, 2100)
  assert.equal(s.gold, 0)
  assert.equal(s.inv.grain, 6)
  assert.equal(openLots(s, 'grain').length, 0)
})
test('unit orders never draw from a lot holding the player’s bid', () => {
  const { s, cheap } = grainMarket()
  purchase(s, cheap.key, 600)
  const copy = { ...cheap }
  assert.equal(quoteUnits(s, 'grain', 4), undefined)
  assert.equal(quoteUnits(s, 'grain', 3).total, 1100)
  purchaseUnits(s, 'grain', 3, 1100)
  assert.deepEqual(cheap, copy)
  assert.equal(s.gold, startingGold - 600 - 1100)
  purchase(s, cheap.key, 0, true)
  assert.equal(s.gold, startingGold - 1000 - 1100)
  assert.equal(s.inv.grain, 6)
})
test('losing bids refunded, winning bids and sales settle once', () => {
  const s = start()
  const [a, b] = s.lots
  const gold = (s.gold = 20000)
  a.interest = 9
  purchase(s, a.key, a.min)
  purchase(s, b.key, b.buy - 1)
  s.seed = 42
  advance(s)
  advance(s)
  assert.equal(s.gold, gold - b.buy + 1)
  assert.equal(s.inv[b.id], b.qty)
  list(s, b.id, 1, 1, 2)
  const key = s.listings[0].key
  cancelListing(s, key)
  cancelListing(s, key)
  assert.equal(s.inv[b.id], b.qty)
  list(s, b.id, b.qty, 1, 2)
  const old = s.gold
  advance(s)
  advance(s)
  assert.equal(s.gold, old + 2)
  assert.equal(s.inv[b.id], 0)
})
test('profession slots, timed casts, rank gates, study and gray recipes', () => {
  const s = start()
  assert.deepEqual(s.skills, {})
  train(s, 0)
  train(s, 1)
  train(s, 2)
  assert.deepEqual(Object.keys(s.skills), ['0', '1'])
  train(s, 0)
  assert.equal(s.skills[0].rank, 0)
  assert.equal(s.known.length, 0)
  assert.equal(visiblePlans(s, 0, false).length, 0)
  study(s, 'stew_0')
  add(s, 'herb', 30)
  add(s, 'grain', 30)
  for (let i = 0; i < 4; i++) {
    cast(s, 'stew_0', 0)
    cast(s, 'stew_0', 0)
    const end = s.cast.end
    finish(s, end - 1)
    assert.equal(s.inv.stew_0 || 0, i)
    finish(s, end)
    finish(s, end)
  }
  assert.equal(s.inv.stew_0, 4)
  assert.equal(s.inv.herb, 26)
  assert.equal(slots(s), 3)
  train(s, 4)
  assert.ok(s.skills[4])
  assert.ok(!study(s, 'stew_1'))
  s.skills[0].level = 49
  train(s, 0)
  assert.equal(s.skills[0].rank, 0)
  s.skills[0].level = 50
  s.gold = 1e4
  assert.equal(visiblePlans(s, 0, true).length, 4)
  train(s, 0)
  study(s, 'stew_1')
  assert.ok(recipe(s, 'stew_1').ready)
  assert.equal(recipe(s, 'stew_0').chance, 0)
})
test('every profession can train through Master without a skill dead end', () => {
  for (const j of jobs.keys()) {
    const s = start()
    s.cleared = 5
    s.gold = 1e7
    for (let rank = 0; rank < 5; rank++) {
      const before = s.gold
      train(s, j)
      assert.equal(s.gold, before - rankFees[rank])
      assert.equal(s.skills[j].rank, rank)
      const lessons = visiblePlans(s, j, true)
      const taught = (top) =>
        formulas.filter((f) => f.j === j && f.rank <= top).length
      assert.equal(lessons.length, taught(rank))
      assert.ok(taught(rank) - taught(rank - 1) >= 4)
      assert.equal(visiblePlans(s, j, false).length, taught(rank - 1))
      // Two recipes open the rank, and practice never runs dry before the next.
      const opening = lessons.filter(
        (p) => p.rank === rank && p.level === gates[rank],
      )
      assert.equal(opening.length, 2)
      const end = gates[rank + 1] ?? 235
      for (let tries = 0; s.skills[j].level < end; tries++) {
        assert.ok(tries < 200)
        const available = lessons.filter(
          (p) => p.rank === rank && p.level <= s.skills[j].level,
        )
        for (const p of available) {
          const money = s.gold,
            known = s.known.includes(p.id)
          study(s, p.id)
          assert.ok(p.fee > 0)
          assert.equal(s.gold, money - (known ? 0 : p.fee))
        }
        const p = available.at(-1)
        for (const [id, n] of Object.entries(p.inputs)) add(s, id, n)
        cast(s, p.id, 0)
        finish(s, 5000)
      }
      assert.equal(visiblePlans(s, j, false).length, taught(rank))
    }
  }
})
test('skill rolls award at most one point, with no fractional XP', () => {
  const s = start()
  train(s, 0)
  study(s, 'stew_0')
  for (const [level, color, chance] of [
    [1, 'orange', 100],
    [13, 'yellow', 85],
    [26, 'green', 50],
    [41, 'gray', 0],
  ]) {
    for (const seed of [0, 900, 1700]) {
      s.skills[0].level = level
      s.seed = seed
      const roll = rand({ seed }) * 100
      const p = recipe(s, 'stew_0')
      assert.equal(p.chance, chance)
      assert.equal(p.color, color)
      add(s, 'grain', 1)
      add(s, 'herb', 1)
      cast(s, 'stew_0', 0)
      finish(s, 5000)
      assert.equal(s.skills[0].level, level + Number(roll < chance))
    }
  }
})
test('wipe keeps drops, damaged gear and a repair path', () => {
  const s = start()
  s.offers[0].type = 0
  hire(s, 0)
  add(s, 'sword_0', 1)
  equip(s, 0, 'sword_0')
  enter(s)
  s.fight.hp = 1
  step(s)
  step(s)
  s.team[0].hp = 1
  step(s)
  assert.equal(s.report.won, false)
  assert.equal(s.report.loot.length, 1)
  assert.deepEqual(s.broken, ['sword_0'])
  const gold = s.gold
  repair(s, true)
  assert.equal(s.inv.sword_0, 0)
  repair(s, false)
  assert.equal(s.gold, gold - 250)
  assert.equal(s.inv.sword_0, 1)
})
test('parties in Master gear clear each dungeon and collect four rewards', () => {
  for (let dungeon = 0; dungeon < dungeons.length; dungeon++)
    for (const types of [
      [0, 1, 2],
      [3, 4, 5],
    ]) {
      const s = start()
      Object.assign(s, { dungeon, cleared: dungeon })
      s.team = types.map((type) => ({ type, lv: level(dungeon), gear: {} }))
      for (const [m, type] of types.entries())
        for (const slot of equipment) {
          const { id } = formulas.findLast(
            ({ id, rank }) =>
              rank === 4 && goods[id].slot === slot && proficient(type, id),
          )
          add(s, id, 1)
          equip(s, m, id)
          assert.equal(s.team[m].gear[slot], id, classes[type].name)
        }
      add(s, 'roast_4', 1)
      consume(s, 'roast_4')
      enter(s)
      for (let n = 0; n < 100 && s.fight; n++) step(s)
      assert.equal(s.cleared, dungeon + 1)
      assert.equal(s.report.loot.length, 4)
    }
})
test('unaffordable lessons and promotions leave coins and skills unchanged', () => {
  const s = start()
  train(s, 0)
  s.gold = 99
  study(s, 'stew_0')
  assert.deepEqual(s.known, [])
  assert.equal(s.gold, 99)
  s.skills[0].level = 50
  s.gold = rankFees[1] - 1
  train(s, 0)
  study(s, 'stew_1')
  assert.equal(s.skills[0].rank, 0)
  assert.deepEqual(s.known, [])
  assert.equal(s.gold, rankFees[1] - 1)
})

test('later professions can fill both starting slots and craft at their stations', () => {
  const s = start()
  const pair = ['Enchanting', 'Leatherworking'].map((job) => jobs.indexOf(job))
  for (const j of [...pair, 1]) train(s, j)
  assert.deepEqual(Object.keys(s.skills).map(Number), pair)
  for (const j of pair) {
    const { id } = visiblePlans(s, j, true)[0]
    for (const [k, n] of Object.entries(plans[id].inputs)) add(s, k, n)
    study(s, id)
    assert.deepEqual(
      visiblePlans(s, j, false).map((p) => p.id),
      [id],
    )
    cast(s, id, 0)
    finish(s, 4000)
    assert.equal(s.inv[id], 1)
    assert.equal(s.skills[j].level, 2)
  }
})
