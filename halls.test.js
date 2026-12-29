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
  migrateSkills,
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
  study(s, 'stew')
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
  s.skills[0].level = 49
  train(s, 0)
  assert.equal(s.skills[0].rank, 0)
  s.skills[0].level = 50
  assert.equal(visiblePlans(s, 0, true).length, 4)
  train(s, 0)
  study(s, 'pie')
  assert.ok(recipe(s, 'pie').ready)
  assert.equal(recipe(s, 'stew').chance, 0)
})
test('every profession can train through Master without a skill dead end', () => {
  for (let j = 0; j < 6; j++) {
    const s = start()
    s.cleared = 5
    s.gold = 1e7
    for (let rank = 0; rank < 5; rank++) {
      const before = s.gold
      train(s, j)
      assert.equal(s.gold, before - rankFees[rank])
      assert.equal(s.skills[j].rank, rank)
      const lessons = visiblePlans(s, j, true)
      assert.equal(lessons.length, 4 * (rank + 1))
      assert.equal(visiblePlans(s, j, false).length, rank * 4)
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
      assert.equal(visiblePlans(s, j, false).length, 4 * (rank + 1))
    }
  }
})
test('skill rolls award at most one point, with no fractional XP', () => {
  const s = start()
  train(s, 0)
  study(s, 'stew')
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
      const p = recipe(s, 'stew')
      assert.equal(p.chance, chance)
      assert.equal(p.color, color)
      add(s, 'grain', 1)
      add(s, 'herb', 1)
      cast(s, 'stew', 0)
      finish(s, 5000)
      assert.equal(s.skills[0].level, level + Number(roll < chance))
    }
  }
})
test('old progression keeps trained recipes and pending crafts through one migration', () => {
  const s = start()
  s.skills[0] = { rank: 1, level: 2, xp: 0 }
  s.known = ['stew', 'pie']
  s.cast = { id: 'pie', end: 5000, xp: 100 }
  migrateSkills(s)
  migrateSkills(s)
  assert.equal(s.skills[0].level, 50)
  assert.equal(visiblePlans(s, 0, false).length, 2)
  finish(s, 5000)
  assert.equal(s.skills[0].level, 51)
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
test('unaffordable lessons and promotions leave coins and skills unchanged', () => {
  const s = start()
  train(s, 0)
  s.gold = 99
  study(s, 'stew')
  assert.deepEqual(s.known, [])
  assert.equal(s.gold, 99)
  s.skills[0].level = 50
  s.gold = rankFees[1] - 1
  train(s, 0)
  study(s, 'pie')
  assert.equal(s.skills[0].rank, 0)
  assert.deepEqual(s.known, [])
  assert.equal(s.gold, rankFees[1] - 1)
})

test('Alchemy and Enchanting can fill both starting slots and craft at their stations', () => {
  const s = start()
  train(s, 4)
  train(s, 5)
  train(s, 1)
  assert.deepEqual(Object.keys(s.skills), ['4', '5'])
  add(s, 'herb', 3)
  add(s, 'ore', 1)
  for (const [j, id] of [
    [4, 'tea'],
    [5, 'rune'],
  ]) {
    assert.equal(visiblePlans(s, j, true).length, 4)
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
