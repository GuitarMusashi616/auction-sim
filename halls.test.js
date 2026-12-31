import { spoils } from './loot.js'
import { equip, hire, team } from './party.js'
import { enter, march, step } from './combat.js'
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
  payout,
  auctionValue,
  materialCost,
  auctionable,
  draft,
  lotTotal,
  amend,
} from './town.js'
import { add, rand } from './core.js'
import {
  train,
  study,
  recipe,
  cast,
  finish,
  slots,
  gates,
  rankFees,
  visiblePlans,
  jobs,
  plans,
  disenchant,
  salvage,
  salvageable,
} from './crafts.js'
import { essences, formulas, goods } from './items.js'

test('currency, limited merchant stock, timed refill and sale discount', () => {
  const s = start()
  assert.equal(coins(10203), '1g 2s 3c')
  s.stock.herb = 1
  shop(s, 'herb', true)
  assert.equal(s.inv.herb, undefined)
  const max = s.stock.bottle
  for (let i = 0; i <= max; i++) shop(s, 'bottle', true)
  assert.equal(s.inv.bottle, max)
  shop(s, 'bottle', false)
  assert.ok(s.gold < startingGold)
  advance(s)
  assert.equal(s.stock.bottle, 1)
})
test('merchants buy a whole stack for the same coins as one by one', () => {
  const s = start(0)
  add(s, 'ore', 12)
  add(s, 'junk', 3)
  const before = JSON.stringify(s)
  for (const qty of [13, 0, -1, 1.5, NaN]) assert.ok(!shop(s, 'ore', false, qty))
  assert.equal(JSON.stringify(s), before)
  assert.equal(shop(s, 'ore', false, 12), 'Sold 12 × Iron ore')
  assert.equal(shop(s, 'junk', false), 'Sold Cracked fang')
  assert.equal(shop(s, 'junk', false, 2), 'Sold 2 × Cracked fang')
  assert.equal(s.gold, startingGold + 12 * payout('ore') + 3 * payout('junk'))
  assert.deepEqual([s.inv.ore, s.inv.junk], [0, 0])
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
      if (id === 'bottle') shop(s, id, true)
      else if (essences.includes(id)) {
        // The only source is gear, such as Tarn's plain bands.
        shop(s, 'bands_0_common', true)
        disenchant(s, 'bands_0_common', 0)
        finish(s, 5000)
        assert.equal(s.inv[id], qty)
      }
      else purchaseUnits(s, id, qty, quoteUnits(s, id, qty).total)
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
test('lot prices follow the quantity and keep a typed price per unit', () => {
  const lot = draft('ore')
  const totals = () => ['qty', 'min', 'buy'].map((k) => lotTotal(lot, k))
  const [, min, buy] = totals()
  amend(lot, 'qty', 2)
  assert.deepEqual(totals(), [2, 2 * min, 2 * buy])
  amend(lot, 'qty', 3)
  amend(lot, 'min', 100)
  assert.deepEqual(totals(), [3, 100, 3 * buy])
  amend(lot, 'qty', 6)
  assert.deepEqual(totals(), [6, 200, 6 * buy])
  // Rounding on the way never adds up.
  for (const qty of [1, 7, 2, 3]) amend(lot, 'qty', qty)
  assert.deepEqual(totals(), [3, 100, 3 * buy])
  // A field that is empty or half typed changes nothing.
  for (const n of [0, -1, 1.5, NaN])
    for (const k of ['qty', 'min', 'buy']) amend(lot, k, n)
  assert.deepEqual(totals(), [3, 100, 3 * buy])
})
test('auction value and material cost follow the market', () => {
  const s = start(0)
  s.market.fair.grain = 6
  s.market.fair.herb = 5
  assert.equal(auctionValue(s, 'grain'), 60)
  assert.equal(materialCost(s, { grain: 2, herb: 1 }), 170)
  assert.deepEqual(['junk', 'ore'].map(auctionable), [false, true])
  add(s, 'junk', 1)
  assert.match(list(s, 'junk', 1, 1, 2), /^Check/)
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
test('a known recipe stays usable when its level has moved up', () => {
  const s = start()
  train(s, 0)
  const { id, inputs } = visiblePlans(s, 0, true).find((p) => p.level > 1)
  for (const [k, n] of Object.entries(inputs)) add(s, k, n)
  study(s, id)
  assert.ok(!recipe(s, id).ready)
  s.known.push(id)
  cast(s, id, 0)
  finish(s, 5000)
  assert.equal(s.inv[id], 1)
  assert.equal(s.skills[0].level, 2)
})
test('a seasoned player can learn every profession', () => {
  const s = start()
  s.made = 16
  for (const j of jobs.keys()) train(s, j)
  assert.equal(Object.keys(s.skills).length, 6)
  s.made = 400
  for (const j of jobs.keys()) train(s, j)
  assert.equal(Object.keys(s.skills).length, jobs.length)
  assert.equal(slots(s), jobs.length)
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
// A cook who knows stew and holds ingredients for the given number of them.
function kitchen(n, level = 1) {
  const s = start(0)
  train(s, 0)
  study(s, 'stew_0')
  s.skills[0].level = level
  add(s, 'grain', n)
  add(s, 'herb', n)
  return s
}
test('a batch takes the time of one craft and uses its ingredients at the start', () => {
  const s = kitchen(7)
  add(s, 'herb', 5)
  const { most, duration } = recipe(s, 'stew_0')
  assert.equal(most, 7)
  for (const qty of [8, 0, -1, 1.5, NaN]) cast(s, 'stew_0', 0, qty)
  assert.ok(!s.cast)
  cast(s, 'stew_0', 100, most)
  assert.deepEqual(s.cast, {
    id: 'stew_0',
    start: 100,
    end: 100 + duration,
    qty: 7,
  })
  assert.deepEqual([s.inv.grain, s.inv.herb], [0, 5])
  finish(s, 99 + duration)
  assert.equal(s.inv.stew_0, undefined)
  assert.equal(finish(s, 100 + duration), 'Made 7 × Hearty stew · Cooking +7')
  assert.ok(!finish(s, 1e9))
  assert.deepEqual([s.inv.stew_0, s.made, s.skills[0].level], [7, 7, 8])
  assert.equal(recipe(s, 'stew_0').most, 0)
})
test('a batch gives the same progress as crafting one by one', () => {
  for (const seed of [1, 42, 900]) {
    const batch = kitchen(80),
      single = kitchen(80)
    batch.seed = single.seed = seed
    cast(batch, 'stew_0', 0, 80)
    finish(batch, 5000)
    for (let i = 0; i < 80; i++) {
      cast(single, 'stew_0', 0)
      finish(single, 5000)
    }
    for (const k of ['inv', 'skills', 'made', 'seed'])
      assert.deepEqual(batch[k], single[k])
    // Gray recipes teach nothing, so the skill stops there.
    assert.equal(batch.skills[0].level, 41)
  }
})
test('crafts from saves without an amount finish as one item', () => {
  const s = kitchen(0)
  s.cast = { id: 'stew_0', start: 0, end: 4000, chance: 100 }
  assert.equal(finish(s, 4000), 'Made Hearty stew · Cooking +1')
  assert.deepEqual([s.inv.stew_0, s.made, s.skills[0].level], [1, 1, 2])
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

test('a new guild can hire, craft, fight and fund the next party after a wipe', () => {
  const s = start(0)
  train(s, 1)
  train(s, 4)
  for (const id of ['dagger_0', 'draught_0']) {
    study(s, id)
    for (const [k, n] of Object.entries(plans[id].inputs)) {
      if (k === 'bottle') shop(s, k, true)
      else purchaseUnits(s, k, n, quoteUnits(s, k, n).total)
    }
    cast(s, id, 0)
    finish(s, 5000)
  }
  for (const [tier, type] of [5, 2, 0].entries()) {
    s.offers[0][tier].type = type
    hire(s, tier)
  }
  equip(s, 0, 'dagger_0')
  equip(s, 0, 'draught_0')
  for (const [i, id] of [
    [1, 'bow_0_common'],
    [2, 'sword_0_common'],
    [0, 'jerkin_0_common'],
    [1, 'jerkin_0_common'],
    [2, 'mail_0_common'],
    [1, 'salve'],
    [2, 'salve'],
  ]) {
    shop(s, id, true)
    equip(s, i, id)
  }
  assert.ok(team(s).every((m) => m.gear.weapon))
  assert.equal(s.skills[1].level, 2)
  assert.equal(s.skills[4].level, 2)
  enter(s)
  while (s.fight && !s.fight.camp) step(s)
  assert.ok(s.fight?.camp)
  march(s)
  s.fight.attack = 1e6
  while (s.fight && !s.fight.camp) step(s)
  assert.equal(s.report.won, false)
  assert.ok(s.gold > startingGold)
  assert.ok(s.report.loot.length)
})

test('merchant inventory never overlaps monster drops or NPC auctions', () => {
  const s = start(0)
  for (const id of Object.keys(s.stock))
    assert.ok(!s.lots.some((l) => l.id === id))
  for (const dungeon of s.parties.keys()) {
    s.dungeon = dungeon
    for (let i = 0; i < 500; i++) {
      for (const { id } of spoils(s, true)) assert.ok(!(id in s.stock), id)
    }
  }
})

// An enchanter with one item in the backpack.
function enchanter(id, level, rank = 0) {
  const s = start(0)
  s.skills[5] = { level, rank }
  s.inv = { [id]: 1 }
  return s
}
test('disenchanting takes time, destroys the item and leaves the essence of its rank', () => {
  const id = 'sword_1_common'
  const s = enchanter(id, 50, 1)
  disenchant(s, id, 1000)
  assert.equal(s.inv[id], 0)
  assert.ok(s.cast.salvage)
  // Nothing else can be made or destroyed meanwhile, and a reload changes nothing.
  add(s, 'cap_0_common', 1)
  disenchant(s, 'cap_0_common', 1000)
  assert.equal(s.inv.cap_0_common, 1)
  const copy = JSON.parse(JSON.stringify(s))
  const { end } = s.cast
  assert.ok(end - 1000 === salvage(s, id).duration)
  assert.equal(finish(s, end - 1), undefined)
  for (const g of [s, copy]) {
    assert.match(finish(g, end), /^Disenchanted: 1 × Bright filings · Enchanting \+1$/)
    assert.equal(finish(g, end), undefined)
    assert.equal(g.inv.filings, 1)
    assert.equal(g.skills[5].level, 51)
    assert.equal(g.cast, null)
    assert.equal(g.made, 0)
  }
})
test('disenchanting needs the profession, the skill and unworn gear without a rune', () => {
  const refuse = (s, id) => {
    const before = JSON.stringify(s)
    disenchant(s, id, 0)
    assert.equal(JSON.stringify(s), before, id)
  }
  const none = start(0)
  add(none, 'sword_0', 1)
  refuse(none, 'sword_0')
  refuse(enchanter('sword_1_common', 49), 'sword_1_common')
  // Skill alone does not replace the rank.
  refuse(enchanter('sword_1_common', 60), 'sword_1_common')
  refuse(enchanter('sword_4', 223, 4), 'sword_4')
  for (const id of ['ember_0', 'stew_0', 'ore', 'hearthstone', 'ash'])
    refuse(enchanter(id, 235, 4), id)
  const s = enchanter('sword_0', 235, 4)
  s.inv = {}
  s.broken = ['sword_0']
  refuse(s, 'sword_0')
})
test('better gear needs more skill and time and leaves more, and weak gear stops teaching', () => {
  const s = enchanter('sword_0', 1)
  const gear = Object.keys(goods).filter(salvageable)
  assert.ok(gear.length > 200)
  const yields = (id) => {
    const { essence, better, least, most, odds } = salvage(s, id)
    const extra = better ? goods[better].base * odds * 0.01 : 0
    return ((least + most) / 2) * goods[essence].base + extra
  }
  const steps = {}
  for (const id of gear) {
    const { rank, rarity } = goods[id]
    const p = salvage(s, id)
    steps[rank * 5 + rarity] = [p.level, p.duration, yields(id)]
    assert.equal(p.essence, essences[rank])
    // Worth less than the item, so nobody buys gear only to break it.
    assert.ok(yields(id) < goods[id].base, id)
  }
  for (const [n, now] of Object.entries(steps))
    for (const next of [Number(n) + 1, Number(n) + 5])
      if (steps[next] && (next % 5 || next - n === 5))
        assert.ok(steps[next].every((v, i) => v > now[i]), n + ' ' + next)
  for (const [level, color, chance] of [
    [1, 'orange', 100],
    [13, 'yellow', 85],
    [26, 'green', 50],
    [41, 'gray', 0],
  ]) {
    s.skills[5].level = level
    const p = salvage(s, 'sword_0_common')
    assert.deepEqual([p.color, p.chance], [color, chance])
  }
  // Common gear of every rank opens with the rank itself.
  for (const [rank, level] of gates.entries())
    assert.equal(salvage(s, 'sword_' + rank + '_common').level, level)
})
test('the yields shown are the yields given', () => {
  for (const id of ['robe_0', 'sword_2', 'sword_3', 'sword_4']) {
    const s = enchanter(id, 300, 4)
    const p = salvage(s, id)
    let sum = 0,
      extra = 0
    const n = 2000
    for (let i = 0; i < n; i++) {
      s.inv = { [id]: 1 }
      disenchant(s, id, 0)
      finish(s, 1e4)
      const got = s.inv[p.essence]
      assert.ok(got >= p.least && got <= p.most)
      sum += got
      extra += s.inv[p.better] || 0
    }
    assert.ok(Math.abs(sum / n - (p.least + p.most) / 2) < 0.1, id)
    assert.ok(Math.abs((extra / n) * 100 - p.odds) < 4, id)
  }
})
