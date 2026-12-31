import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { rand } from './core.js'
import { classes } from './items.js'
import { dungeons, level } from './dungeons.js'
import { dismiss, hire } from './party.js'
import { start } from './town.js'
import { migrate } from './saves.js'
import {
  classLevel,
  highest,
  hurdle,
  learn,
  lesson,
  offerOf,
  openings,
  pointFee,
  pointsOf,
  practice,
  progress,
  ready,
  reset,
  sooner,
  spellSlots,
  spend,
  treeOf,
  unready,
} from './mastery.js'
import { costOf, effectsOf, gatesOf, lessonFee, maxRank, spells, spellsOf, tell, waitOf } from './spells.js'
import { explain, rows, talentBonus, talents, talentsOf } from './talents.js'

const types = [...classes.keys()]
const reload = (s) => JSON.parse(JSON.stringify(s))
function rich(xp = 1e6) {
  const s = start(0)
  s.gold = 1e8
  practice(s, types, xp)
  return s
}
const recruit = (s, type, lv) => {
  s.parties[0].push({ type, tier: 0, lv, gear: {} })
  return s.parties[0].length - 1
}

test('every class has spells and talents of its own with different names', () => {
  const names = [...Object.values(spells), ...Object.values(talents)].map((x) => x.name)
  assert.equal(new Set(names).size, names.length)
  const ids = [...Object.keys(spells), ...Object.keys(talents)]
  assert.equal(new Set(ids).size, ids.length)
  for (const type of types) {
    assert.equal(spellsOf(type).length, 7)
    assert.equal(talentsOf(type).length, 8)
    // The first spell can be learned at once.
    assert.equal(gatesOf(spellsOf(type)[0])[0], 1)
  }
})
test('ranks ask for higher levels, cost more and are never weaker', () => {
  for (const id of Object.keys(spells)) {
    const gates = gatesOf(id)
    assert.equal(gates.length, maxRank)
    for (const [i, gate] of gates.entries()) {
      assert.ok(gate <= highest && (!i || gate > gates[i - 1]), id)
      assert.ok(!i || lessonFee(gate) > lessonFee(gates[i - 1]))
      for (const [k, effect] of effectsOf(id, i + 1).entries())
        for (const [key, n] of Object.entries(effect)) {
          assert.ok(n !== undefined, id + ' ' + key)
          if (i && typeof n === 'number') assert.ok(n >= effectsOf(id, i)[k][key], id)
        }
    }
    const texts = [1, 2, 3].map((rank) => tell(id, rank).join())
    assert.equal(new Set(texts).size, maxRank, id)
    assert.ok(texts.every((text) => !/undefined|NaN/.test(text)), texts[0])
  }
})
test('classes gain levels from beaten enemies up to the cap', () => {
  const s = start(0)
  assert.ok(types.every((type) => classLevel(s, type) === 1))
  // One or two runs through the first dungeon give the first levels.
  const run = 3 * lesson(0) + lesson(0, true)
  practice(s, [0, 0, 1], run)
  assert.deepEqual([0, 1, 2].map((type) => classLevel(s, type)), [2, 2, 1])
  practice(s, [0], run)
  assert.equal(classLevel(s, 0), 3)
  const { have, need } = progress(s, 0)
  assert.ok(have >= 0 && have < need)
  // The last level takes dozens of runs, even in the hardest dungeon.
  let runs = 0
  while (classLevel(s, 2) < highest) {
    practice(s, [2], 3 * lesson(5) + lesson(5, true))
    runs++
  }
  assert.ok(runs > 12 && runs < 40, runs)
  practice(s, [2], 1e9)
  assert.deepEqual(progress(s, 2), { level: highest, have: 0, need: 0 })
})
test('spells need a class level and coins, once for every rank', () => {
  const s = start(0)
  const before = reload(s)
  assert.equal(learn(s, 'gash'), undefined)
  assert.equal(learn(s, 'nonsense'), undefined)
  assert.deepEqual(reload(s), before)
  const { fee } = offerOf(s, 'jeer')
  assert.equal(learn(s, 'jeer'), 'Learned Jeer.')
  assert.equal(s.gold, before.gold - fee)
  assert.equal(learn(s, 'jeer'), undefined)
  practice(s, [0], 1e6)
  s.gold = offerOf(s, 'jeer').fee - 1
  assert.equal(learn(s, 'jeer'), undefined)
  s.gold = 1e6
  for (const rank of [2, 3]) assert.equal(learn(s, 'jeer'), `Jeer is now rank ${rank}.`)
  assert.equal(learn(s, 'jeer'), undefined)
  assert.deepEqual(offerOf(s, 'jeer'), { rank: 3 })
})
test('talents follow rows, requirements, points and coins', () => {
  const s = start(0)
  assert.equal(pointsOf(s, 0).left, 0)
  assert.equal(spend(s, 'hide'), undefined)
  practice(s, [0], 1e6)
  assert.equal(pointsOf(s, 0).left, highest - 1)
  assert.match(hurdle(s, 'voice'), /4 points/)
  s.gold = 1e5
  for (let i = 1; i <= 4; i++) {
    const fee = pointFee(s, 0)
    const { gold } = s
    assert.equal(spend(s, 'hands'), `Heavy Hands ${i} of 4.`)
    assert.equal(s.gold, gold - fee)
  }
  assert.equal(hurdle(s, 'hands'), 'Complete')
  for (let i = 0; i < 4; i++) spend(s, i < 3 ? 'boil' : 'voice')
  assert.equal(hurdle(s, 'scars'), 'Needs all of Thick Skin')
  assert.equal(hurdle(s, 'edge'), undefined)
  s.gold = 0
  assert.equal(spend(s, 'edge'), undefined)
  s.gold = 77
  assert.ok(reset(s, 0))
  assert.equal(s.gold, 77)
  assert.deepEqual(pointsOf(s, 0), { used: 0, left: highest - 1 })
  assert.equal(reset(s, 0), undefined)
})
test('no order of spending fills a whole tree or gets stuck early', () => {
  for (const type of types)
    for (let seed = 1; seed <= 20; seed++) {
      const s = rich()
      s.seed = seed
      for (;;) {
        const open = talentsOf(type).filter((id) => !hurdle(s, id))
        if (!open.length) break
        spend(s, open[Math.floor(rand(s) * open.length)])
      }
      assert.equal(pointsOf(s, type).left, 0)
      assert.ok(treeOf(type).flatMap((r) => r.list).some((id) => hurdle(s, id) !== 'Complete'))
    }
  for (const { at, needs, type } of Object.values(talents)) {
    assert.ok(at[0] < rows.length && at[1] < 4)
    if (!needs) continue
    // The line between them stays in one column and crosses nothing.
    const above = talents[needs]
    assert.ok(above.type === type && above.at[0] < at[0] && above.at[1] === at[1])
    for (const id of talentsOf(type)) {
      const [row, column] = talents[id].at
      assert.ok(column !== at[1] || row <= above.at[0] || row >= at[0])
    }
  }
})
test('every talent does something and says what', () => {
  const names = (id) => spells[id].name
  for (const [id, { max, type, gives }] of Object.entries(talents)) {
    const m = { type, talents: { [id]: max } }
    for (const [key, n] of Object.entries(gives)) assert.equal(talentBonus(m, key), n * max)
    const lines = explain(id, max, names)
    assert.equal(lines.length, Object.keys(gives).length)
    assert.ok(lines.every((line) => /\d/.test(line) && !/undefined/.test(line)), lines.join())
  }
  const m = { type: 0, talents: { drill: 4 } }
  assert.ok(costOf(m, 'finish', 0) < spells.finish.cost)
  assert.equal(waitOf({ type: 1, talents: { elders: 1 } }, 'tide'), spells.tide.wait - 1)
})
test('recruits get more slots with their level', () => {
  const slots = dungeons.map((_, d) => [0, 1, 2].map((tier) => spellSlots({ lv: level(d, tier) })))
  assert.equal(spellSlots({ lv: 3 }), 1)
  assert.equal(spellSlots({ lv: 33 }), openings.length)
  for (const row of slots) assert.deepEqual(row, row.toSorted())
})
test('recruits take along learned spells of their class in a chosen order', () => {
  const s = rich()
  for (const id of ['jeer', 'gash', 'brace', 'stream']) learn(s, id)
  const i = recruit(s, 0, 13),
    m = s.parties[0][i]
  for (const id of ['jeer', 'jeer', 'stream', 'warcry', 'gash', 'brace']) ready(s, i, id)
  assert.deepEqual(m.spells, ['jeer', 'gash', 'brace'])
  sooner(s, i, 'brace')
  sooner(s, i, 'jeer')
  assert.deepEqual(m.spells, ['jeer', 'brace', 'gash'])
  unready(s, i, 'gash')
  assert.equal(m.spells.length, 2)
  assert.equal(s.mastery[0].loadout.length, 2)
  // Ranks and talents reach recruits who are already hired.
  learn(s, 'jeer')
  spend(s, 'hide')
  assert.equal(m.ranks.jeer, 2)
  assert.deepEqual(m.talents, { hide: 1 })
  reset(s, 0)
  assert.ok(!('talents' in m))
})
test('a new hire starts with the last loadout of the class', () => {
  const s = rich()
  for (const id of ['jeer', 'gash', 'brace']) learn(s, id)
  const champion = recruit(s, 0, 33)
  for (const id of ['brace', 'jeer', 'gash']) ready(s, champion, id)
  // A recruit with one slot changes only the first place.
  const novice = recruit(s, 0, 3)
  ready(s, novice, 'gash')
  assert.deepEqual(s.mastery[0].loadout, ['gash', 'brace', 'jeer'])
  dismiss(s, 0)
  dismiss(s, 0)
  s.offers[0][2] = { type: 0, tier: 2, lv: 9, cost: 1, gear: {} }
  hire(s, 2)
  assert.deepEqual(s.parties[0][0].spells, ['gash', 'brace'])
  assert.equal(s.parties[0][0].ranks.brace, 1)
})
test('nothing can be learned, reset or swapped during a run', () => {
  const s = rich()
  learn(s, 'jeer')
  learn(s, 'gash')
  spend(s, 'hide')
  const i = recruit(s, 0, 33)
  ready(s, i, 'jeer')
  ready(s, i, 'gash')
  s.fight = {}
  const before = reload(s)
  learn(s, 'brace')
  spend(s, 'hide')
  reset(s, 0)
  unready(s, i, 'jeer')
  sooner(s, i, 'gash')
  ready(s, i, 'brace')
  assert.deepEqual(reload(s), before)
})
test('old saves start with nothing learned', () => {
  const old = JSON.parse(readFileSync(new URL('./save.fixture.json', import.meta.url)))
  for (const s of [migrate(old), migrate({ ...start(0), mastery: undefined })]) {
    assert.ok(types.every((type) => classLevel(s, type) === 1))
    assert.ok(learn({ ...s, gold: 1e4, fight: null }, 'jeer'))
  }
})
