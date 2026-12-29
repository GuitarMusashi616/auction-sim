import test from 'node:test'
import assert from 'node:assert/strict'
import { init, act, tick, render } from './workshop.js'

function start() {
  const s = { day:1, gold:180, inv:{ore:60, coal:30}, log:[], market:{orders:[]} }
  init(s)
  return s
}

test('practice unlocks training, daily allowance and fees are enforced', () => {
  const s = start()
  const craft = () => act(s, 'craft', {id:'blade'})
  const learn = () => act(s, 'learn', {id:'mail'})
  learn()
  act(s, 'craft', {id:'mail'})
  act(s, 'craft', {id:'cloak'})
  assert.equal(s.workshop.spent, 0)
  for (let i=0; i<4; i++) craft()
  assert.deepEqual(s.inv, {ore:54, coal:27, blade:3})
  tick(s)
  craft()
  craft()
  s.gold = 34
  learn()
  assert.equal(s.workshop.learned.includes('mail'), false)
  s.gold++
  learn()
  learn()
  assert.equal(s.gold, 0)
  assert.equal(s.workshop.learned.includes('mail'), true)
  s.inv.crystal = 1
  act(s, 'craft', {id:'mail'})
  assert.equal(s.inv.mail, 1)
  assert.equal(s.inv.crystal, 0)
})

test('artisans train independently and stop when unfunded, out of materials or paused', () => {
  const s = start()
  const hire = () => act(s, 'hire-artisan', {job:'Smithing'})
  hire()
  assert.equal(s.gold, 180)
  for (let i=0; i<2; i++) act(s, 'craft', {id:'blade'})
  hire()
  hire()
  assert.equal(s.gold, 148)
  act(s, 'assign-artisan', {id:'mail'})
  tick(s)
  assert.equal(s.gold, 148)
  act(s, 'assign-artisan', {id:'blade'})
  for (let i=0; i<10; i++) tick(s)
  assert.equal(s.inv.blade, 17)
  assert.equal(s.workshop.xp.Smithing, 2)
  assert.equal(s.gold, 133)
  tick(s)
  assert.equal(s.inv.blade, 20)
  s.gold = 1
  tick(s)
  assert.equal(s.inv.blade, 21)
  assert.equal(s.gold, 0)
  s.gold = 5
  s.inv.coal = 0
  tick(s)
  assert.equal(s.gold, 5)
  s.inv.coal = 3
  act(s, 'pause-artisan', {job:'Smithing'})
  tick(s)
  assert.equal(s.gold, 5)
})

test('margin accounts for order depth and stock replacement', () => {
  const s = start()
  s.market.orders = [
    {id:'ore',side:'sell',price:5,qty:1}, {id:'ore',side:'sell',price:8,qty:1},
    {id:'coal',side:'sell',price:4,qty:1}, {id:'blade',side:'buy',price:22,qty:1}
  ]
  assert.match(render(s), /Inputs 17g · Bid 22g/)
  s.market.orders.shift()
  assert.match(render(s), /Inputs — · Bid 22g/)
})

function marketStart() {
  const s = start()
  s.inv = {}
  s.market = {
    volume:{ore:0, coal:0}, turnover:{ore:0, coal:0},
    agents:[{name:'Miner', gold:0}],
    orders:[
      {id:'ore', price:1, qty:3, owner:'You', side:'sell'},
      {id:'ore', price:5, qty:1, owner:'Miner', side:'sell'},
      {id:'ore', price:8, qty:1, owner:'Miner', side:'sell'},
      {id:'coal', price:4, qty:1, owner:'Miner', side:'sell'}
    ]
  }
  return s
}

test('one-click purchasing uses multiple asks, excludes own listings and buys only missing materials', () => {
  const s = marketStart()
  s.gold = 17
  assert.match(render(s), /Buy missing inputs · 17g/)
  act(s, 'buy-inputs', {id:'blade', price:'17'})
  assert.deepEqual(s.inv, {ore:2, coal:1})
  assert.equal(s.gold, 0)
  assert.equal(s.market.agents[0].gold, 17)
  assert.equal(s.market.orders.length, 1)
  assert.equal(s.workshop.spent, 0)
  assert.match(render(s), /Craft one/)
  const partial = marketStart()
  partial.inv.ore = 1
  assert.match(render(partial), /Buy missing inputs · 9g/)
  act(partial, 'buy-inputs', {id:'blade', price:'9'})
  assert.deepEqual(partial.inv, {ore:2, coal:1})
  assert.equal(partial.gold, 171)
})

test('a failed basket leaves all balances and orders untouched', () => {
  for (const failure of ['gold', 'stock', 'stale']) {
    const s = marketStart()
    if (failure === 'gold') s.gold = 16
    if (failure === 'stock') s.market.orders.pop()
    const before = structuredClone(s)
    act(s, 'buy-inputs', {id:'blade', price:failure === 'stale' ? '15' : '17'})
    assert.deepEqual(s, before)
  }
})
