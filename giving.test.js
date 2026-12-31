import test from 'node:test'
import assert from 'node:assert/strict'
import { goods } from './items.js'
import { stats } from './party.js'
import { drink } from './supplies.js'
import { follow, pickUp, potion, refusal } from './giving.js'

const potions = (slot) => Object.keys(goods).filter((id) => goods[id].slot === slot)
const [weak, strong] = potions('health')
const [dew] = potions('mana')
const meal = potions('food')[0]
const member = (type) => {
  const m = { type, tier: 0, lv: 5, gear: {} }
  const { health, mana } = stats(m)
  return Object.assign(m, { hp: health, mana })
}
const run = (belt) => ({
  dungeon: 0,
  belt,
  fight: {},
  parties: [[member(0), member(4)]],
})

test('a picked potion is followed when the belt moves up', () => {
  const s = run([weak, dew, strong])
  let pick = pickUp(s, null, 2)
  assert.deepEqual(pick, { id: strong, i: 2 })
  s.belt.shift()
  pick = follow(s, pick)
  assert.deepEqual(pick, { id: strong, i: 1 })
  s.parties[0][0].hp = 1
  drink(s, pick.i, s.parties[0][0])
  assert.deepEqual(s.belt, [dew])
  assert.equal(follow(s, pick), null)
})
test('an equal potion takes the place of one that was used up', () => {
  const s = run([strong, dew, dew, strong])
  const pick = pickUp(s, null, 0)
  s.belt.shift()
  assert.deepEqual(follow(s, pick), { id: strong, i: 2 })
})
test('a pick ends with a second click and with the run', () => {
  const s = run([weak, dew])
  const pick = pickUp(s, null, 0)
  assert.equal(pickUp(s, pick, 0), null)
  assert.deepEqual(pickUp(s, pick, 1), { id: dew, i: 1 })
  assert.equal(pickUp(s, null, 5), null)
  s.fight = null
  assert.equal(follow(s, pick), null)
})
test('members who cannot drink say why', () => {
  const [warrior, mage] = run([]).parties[0]
  assert.equal(refusal(warrior, 'health'), 'Full')
  assert.equal(refusal(warrior, 'mana'), 'No mana')
  mage.mana = 0
  assert.equal(refusal(mage, 'mana'), undefined)
  warrior.hp = 1
  assert.equal(refusal(warrior, 'health'), undefined)
  warrior.wait = 3
  assert.equal(refusal(warrior, 'health'), '3 rounds')
  warrior.wait = 0
  const seen = { ...warrior }
  warrior.hp = 0
  assert.equal(refusal(warrior, 'health'), 'Fallen')
  // The blow that fells them has not landed on screen yet.
  assert.equal(refusal(warrior, 'health', seen), 'Waiting')
})
test('only health and mana potions are handed out', () => {
  assert.ok(potion(weak) && potion(dew))
  assert.ok(!potion(meal) && !potion('herb') && !potion(undefined))
})
