import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import {
  start,
  syncMarket,
  purchase,
  capacity,
  setVolume,
  list,
} from './town.js'
import { stats, hire, equip, dismiss } from './party.js'
import { equipment, ids } from './items.js'
import { picture } from './art.js'

test('every item has its own illustration', () => {
  const places = 'bank castle anvil stall portal bag bottle'.split(' ')
  const all = [...new Set([...ids, ...places])]
  const images = all.map(picture)
  // Every picture is a place of its own in a file that exists.
  for (const html of images) {
    const [, file] = html.match(/url\((assets\/icons\/\d+\.webp)\);--at:[\d.]+% [\d.]+%"/)
    assert.ok(existsSync(new URL(file, import.meta.url)), file)
  }
  assert.equal(new Set(images).size, all.length)
  assert.throws(() => picture('nothing'))
})
test('depleted material, gear, rare lots and hearthstones take 10, 15, 30 and 120 minutes to recover', () => {
  const s = start(0)
  s.gold = 1e7
  for (const [id, minutes] of [
    ['grain', 10],
    ['rifle_1', 15],
    ['crystal', 30],
    ['hearthstone', 120],
  ]) {
    const lots = () => s.lots.filter((l) => l.id === id)
    const cap = capacity(s, id)
    for (const l of lots()) purchase(s, l.key, 0, true)
    assert.equal(lots().length, 0)
    const end = s.updated + minutes * 60000
    // One look settles at most half an hour.
    while (s.updated + 6e5 < end) syncMarket(s, s.updated + 6e5)
    syncMarket(s, end - 1)
    assert.equal(lots().length, cap - 1)
    syncMarket(s, end)
    assert.equal(lots().length, cap)
  }
})
test('market settings preserve escrow, settle once, scale restock and survive reload', () => {
  const s = start(0)
  const lot = s.lots.filter((l) => l.id === 'grain').at(-1)
  purchase(s, lot.key, lot.buy - 1)
  setVolume(s, 0.5)
  assert.equal(s.lots.filter((l) => l.id === 'grain').length, 3)
  assert.ok(s.lots.includes(lot))
  s.speed = 2
  syncMarket(s, 29999)
  assert.equal(s.inv.grain, undefined)
  const resumed = JSON.parse(JSON.stringify(s))
  assert.equal(syncMarket(resumed, 30000).results.length, 1)
  assert.equal(resumed.inv.grain, lot.qty)
  assert.equal(syncMarket(resumed, 30000).results.length, 0)
  list(resumed, 'grain', 1, 1, 2)
  const gold = resumed.gold
  setVolume(resumed, 2)
  syncMarket(resumed, 86400000)
  assert.equal(resumed.gold, gold + 2)
  assert.equal(resumed.lots.filter((l) => l.id === 'grain').length, 12)
})
test('fresh recruits fight barehanded and return every equipped item when dismissed', () => {
  const s = start()
  s.offers[0][0].type = 0
  hire(s, 0)
  const m = s.parties[0][0],
    { health, attack } = stats(m)
  assert.deepEqual(m.gear, {})
  assert.equal(attack, 1)
  const kit = [
    'sword_3',
    'mail_3',
    'bracers_3',
    'goggles_3',
    'pack_3',
    'ward_3',
    'ember_3',
    'sigil_3',
    'seal_3',
  ]
  for (const id of kit) {
    s.inv[id] = 1
    equip(s, 0, id)
  }
  assert.ok(stats(m).attack > 10)
  assert.ok(stats(m).health > health + 100)
  assert.ok(equipment.every((slot) => m.gear[slot]))
  dismiss(s, 0)
  assert.ok(kit.every((id) => s.inv[id] === 1))
})
