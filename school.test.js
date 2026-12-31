import test from 'node:test'
import assert from 'node:assert/strict'
import { classes } from './items.js'
import { start } from './town.js'
import { learn, practice, ready, spend } from './mastery.js'
import { school, teachers, wings } from './school.js'
import { spells, spellsOf } from './spells.js'
import { talents, talentsOf } from './talents.js'

const join = (a, fn) => a.map(fn).join('')
const kit = {
  join,
  btn: (a, label, v = '', off = false) => `<button data-a="${a}" data-v="${v}" ${off ? 'disabled' : ''}>${label}</button>`,
  coins: (n) => n + 'c',
  title: (t) => `<h2>${t}</h2>`,
}
const { trainer, book, loadout, gains, about } = school(kit)
const clean = (html) => {
  assert.ok(html && !/undefined|NaN|\[object/.test(html), html)
  return html
}
test('every class has one trainer in one wing', () => {
  const taught = wings.flatMap(([, , list]) => list).sort()
  assert.deepEqual(taught, [...classes.keys()])
  assert.equal(teachers.length, classes.length)
})
test('trainers, spell book and loadout show every stage of learning', () => {
  const s = start(0)
  s.gold = 1e8
  for (const type of classes.keys()) {
    s.parties[0][0] = { type, tier: 2, lv: 33, gear: {} }
    const [first] = spellsOf(type)
    // The book starts empty and fills up.
    const known = () => clean(book(s, type)).match(/data-spell/g)?.length || 0
    assert.equal(known(), 0)
    assert.match(clean(trainer(s, type, 'spells')), new RegExp(`data-a="learn" data-v="${first}"`))
    assert.ok(!trainer(s, type, 'talents').includes('data-a="talent"'))
    clean(loadout(s, 0))
    practice(s, [type], 1e6)
    for (const id of spellsOf(type)) for (let i = 0; i < 3; i++) learn(s, id)
    assert.equal(known(), 7)
    for (const id of spellsOf(type)) ready(s, 0, id)
    assert.equal(loadout(s, 0).match(/data-a="sooner"/g).length, 4)
    spend(s, talentsOf(type)[0])
    clean(trainer(s, type, 'talents'))
    clean(trainer(s, type, 'spells'))
  }
})
test('tooltips explain every spell and talent, with points for a recruit', () => {
  const s = start(0)
  for (const [id, { type }] of Object.entries(spells)) {
    const m = { type, lv: 20, gear: {} }
    assert.match(clean(about({ spell: id, rank: 2 }, s)), /Rank 2 · .*Cooldown/)
    assert.ok(!clean(about({ spell: id, rank: 2 }, s, m)).includes('% of attack'))
  }
  for (const id of Object.keys(talents)) clean(about({ spell: id }, s))
})
test('the report lists class experience and new levels', () => {
  const html = clean(gains({ classes: [{ type: 0, xp: 50, from: 1, to: 2 }] }))
  assert.match(html, /warrior.*\+50.*Level 2/)
  assert.equal(gains({}), '')
})
