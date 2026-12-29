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
