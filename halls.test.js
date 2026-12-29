import test from 'node:test'
import assert from 'node:assert/strict'
import {
  start,
  coins,
  advance,
  purchase,
  list,
  cancelListing,
  shop,
} from './town.js'
import { add } from './core.js'
import {
  train,
  study,
  recipe,
  cast,
  finish,
  repair,
  slots,
  plans,
} from './crafts.js'
import {
  enter,
  step,
  hire,
  equip,
  recruit,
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
  assert.ok(s.gold < 18000)
  advance(s)
  assert.equal(s.stock.herb, 1)
})
test('bulk bids reserve copper once and buyout credits the deposit', () => {
  const s = start(),
    lot = s.lots.find((l) => l.qty > 1)
  purchase(s, lot.key, lot.min)
  purchase(s, lot.key, lot.min + 5)
  assert.equal(s.gold, 18000 - lot.min - 5)
  purchase(s, lot.key, 0, true)
  purchase(s, lot.key, 0, true)
  advance(s)
  assert.equal(s.gold, 18000 - lot.buy)
  assert.equal(s.inv[lot.id], lot.qty)
})
test('losing bids refunded, winning bids and sales settle once', () => {
  const s = start()
  const [a, b] = s.lots
  a.interest = 9
  purchase(s, a.key, a.min)
  purchase(s, b.key, b.buy - 1)
  s.seed = 42
  advance(s)
  advance(s)
  assert.equal(s.gold, 18000 - b.buy + 1)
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
test('profession slots, timed casts, rank gates, study and gray XP', () => {
  const s = start()
  assert.deepEqual(s.skills, {})
  train(s, 4)
  train(s, 0)
  train(s, 1)
  train(s, 2)
  assert.deepEqual(Object.keys(s.skills), ['0', '1'])
  train(s, 0)
  assert.equal(s.skills[0].rank, 0)
  add(s, 'herb', 30)
  add(s, 'grain', 30)
  for (let i = 0; i < 4; i++) {
    cast(s, 'stew', 0)
    cast(s, 'stew', 0)
    const end = s.cast.end
    finish(s, end - 1)
    assert.equal(s.inv.stew || 0, i)
    finish(s, end)
    finish(s, end)
  }
  assert.equal(s.inv.stew, 4)
  assert.equal(s.inv.herb, 26)
  assert.equal(slots(s), 3)
  train(s, 4)
  assert.ok(s.skills[4])
  assert.ok(!study(s, 'pie'))
  train(s, 0)
  study(s, 'pie')
  assert.ok(recipe(s, 'pie').ready)
  s.skills[0].level = 7
  assert.equal(recipe(s, 'stew').xp, 0)
})
test('each profession can reach master without XP dead ends', () => {
  for (let j = 0; j < 6; j++) {
    const s = start()
    s.cleared = 5
    s.gold = 100000
    train(s, j)
    for (const p of Object.values(plans).filter((p) => p.j === j)) {
      if (p.rank) {
        train(s, j)
        study(s, p.id)
      }
      assert.equal(s.skills[j].rank, p.rank)
      for (let i = 0; i < 16; i++) {
        for (const [k, n] of Object.entries(p.inputs)) add(s, k, n)
        cast(s, p.id, 0)
        finish(s, 5000)
      }
    }
    assert.ok(s.known.length === 5)
  }
})
test('wipe keeps drops, damaged gear and a repair path', () => {
  const s = start()
  hire(s, 0)
  add(s, 'blade', 1)
  equip(s, 0, 'blade')
  enter(s)
  s.fight.hp = 1
  step(s)
  step(s)
  s.team[0].hp = 1
  step(s)
  assert.equal(s.report.won, false)
  assert.equal(s.report.loot.length, 1)
  assert.deepEqual(s.broken, ['blade'])
  const gold = s.gold
  repair(s, true)
  assert.equal(s.inv.blade, 0)
  repair(s, false)
  assert.equal(s.gold, gold - 250)
  assert.equal(s.inv.blade, 1)
})
test('equipped teams can clear each dungeon and collect four rewards', () => {
  const s = start()
  for (let i = 0; i < dungeons.length; i++) {
    s.dungeon = i
    s.team = []
    s.gold = 200000
    recruit(s)
    for (let m = 0; m < 3; m++) {
      hire(s, 0)
      for (const id of ['cleaver', 'vest', 'star']) {
        add(s, id, 1)
        equip(s, m, id)
      }
    }
    add(s, 'supper', 1)
    consume(s, 'supper')
    enter(s)
    for (let n = 0; n < 60 && s.fight; n++) step(s)
    assert.equal(s.cleared, i + 1)
    assert.equal(s.report.loot.length, 4)
  }
})
