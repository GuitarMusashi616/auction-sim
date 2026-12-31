import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync } from 'node:fs'
import { classes } from './items.js'
import { dungeons } from './dungeons.js'
import { team, stats } from './party.js'
import { enter, march, step } from './combat.js'
import { advance, perform } from './playback.js'
import { kits, run } from './simulate.js'
import { classLevel, novices, practice } from './mastery.js'
import { resourceOf, spells, spellsOf } from './spells.js'
import { savor } from './sounds.js'
import { start } from './town.js'

const mates = { tank: [1, 4], healer: [0, 4], damage: [0, 1] }
const none = Object.fromEntries(classes.map((_, type) => [type, []]))
// Runs with every round on record. Watch sees the state before and after each.
function plays(options, watch, seeds = 12) {
  for (const d of dungeons.keys())
    for (let seed = 1; seed <= seeds; seed++)
      run(seed * 7919 + d, d, 2, { kit: kits[dungeons[d].rank], watch, ...options })
}
test('every spell is used in its place and never without paying for it', () => {
  for (const id of Object.keys(spells)) {
    const { type } = spells[id]
    let used = 0
    const types = [type, ...mates[classes[type].duty]]
    plays({ types, lore: { level: 20, spells: { ...none, [type]: [id] } } }, (before, { fight, party }) => {
      for (const e of fight.events.filter((e) => e.spell === id && e.kind === 'strike')) {
        used++
        const old = before.party[e.by]
        // It was ready, and is not any more.
        assert.ok(!old.rests[id], id)
        assert.ok(!party[e.by].rests || party[e.by].rests[id] > 0 || !fight.hp || fight.camp, id)
      }
      for (const m of party) {
        if (m.force != null) assert.ok(m.force >= 0 && m.force <= 100, id)
        assert.ok(m.mana >= 0 && m.hp >= 0 && m.hp <= stats(m).health, id)
      }
    }, 20)
    assert.ok(used > 5, id + ' ' + used)
  }
})
test('spells follow the order of the slots and leave a turn to the class skill', () => {
  let casts = 0
  plays({ types: [5, 0, 1], lore: { level: 20, spells: { ...none, 5: ['cuts', 'fester'] }, talents: null } }, (before, { fight, party }) => {
    const by = party.findIndex((m) => m.type === 5),
      old = before.party[by]
    const strike = fight.events.find((e) => e.kind === 'strike' && e.by === by)
    if (!strike?.spell) return
    casts++
    const resting = Object.values(old.rests).filter((n) => n > 0)
    if (strike.spell === 'fester') assert.ok(old.rests.cuts > 0 || old.force < 70)
    assert.ok(resting.length < 2)
    if (fight.hp && fight.round > 1) assert.ok(Object.values(party[by].rests).every((n) => n > 0))
  })
  assert.ok(casts > 100)
})
test('everything spells do adds up and shows on screen exactly once', () => {
  const kinds = new Set(),
    ways = new Set()
  plays({ lore: { level: 18 } }, (before, after) => {
    const { fight: f, party } = after
    const sum = (list) => list.reduce((n, e) => n + e.n, 0)
    const of = (...list) => f.events.filter((e) => list.includes(e.kind))
    for (const e of f.events) kinds.add(e.kind)
    assert.equal(sum(of('strike', 'venom', 'dot')), f.damage)
    for (const { parts, n } of of('strike')) if (parts) assert.equal(parts.reduce((a, b) => a + b), n)
    // A stunned enemy hits nobody.
    if (of('stunned').length) assert.equal(of('hit', 'crit', 'dodge').length, 0)
    const show = perform(before, after)
    for (const { move } of show.beats) ways.add(move)
    const told = []
    for (let t = 0; t < show.time; t += 0.05) told.push(...advance(show, t))
    assert.ok(show.cues.every((e) => e.at <= show.time))
    told.push(...advance(show, show.time))
    assert.equal(told.length, show.cues.length)
    assert.equal(show.fight.hp, f.hp)
    assert.equal(show.fight.focus, f.focus)
    for (const [i, m] of party.entries())
      for (const key of ['hp', 'mana', 'shield', 'poison', 'force', 'threat'])
        assert.equal(show.party[i][key], m[key], key)
    for (const [i, b] of show.beats.entries()) {
      if (i) assert.ok(b.start >= show.beats[i - 1].start + 0.6)
      for (const at of b.hits) assert.ok(at > b.start && at < b.start + b.time)
    }
  }, 40)
  for (const kind of ['boon', 'bane', 'dot', 'mend', 'well', 'stunned', 'taunt', 'heal', 'shield'])
    assert.ok(kinds.has(kind), kind)
  for (const move of ['volley', 'flurry', 'stars', 'comet']) assert.ok(ways.has(move), move)
})
test('recruits without spells and talents fight as if there were none', () => {
  plays({ lore: { level: 1, spells: none } }, (before, { fight, party }) => {
    for (const m of party) assert.ok(!('force' in m) && !('boons' in m))
    assert.ok(!fight.events.some((e) => 'spell' in e || 'pool' in e))
  }, 4)
})
test('rage comes from fighting and energy from waiting', () => {
  const peak = { rage: 0, energy: 100 }
  plays({ types: [0, 1, 5], lore: { level: 20, spells: { ...none, 0: ['finish'], 5: ['cuts'] } } }, (before, { fight, party }) => {
    for (const m of [...party]) {
      const kind = resourceOf(m)
      if (kind === 'rage') peak.rage = Math.max(peak.rage, m.force)
      if (kind === 'energy' && m.hp > 0) peak.energy = Math.min(peak.energy, m.force)
    }
    if (fight.round !== 1 || before.fight.turn === fight.turn) return
    for (const m of before.party)
      if (m.force != null) assert.equal(m.force, resourceOf(m) === 'rage' ? 0 : 100)
  }, 4)
  assert.ok(peak.rage > 60)
  assert.ok(peak.energy < 60)
})
test('every beaten enemy teaches the classes of the party, won or lost', () => {
  let losses = 0
  for (let seed = 1; seed <= 60; seed++) {
    const s = start(0)
    s.seed = seed * 7919
    s.parties[0] = [0, 0, 1].map((type) => ({ type, tier: 2, lv: 8, gear: { weapon: type ? 'staff_0' : 'sword_0' } }))
    enter(s)
    let kills = 0
    while (s.fight) {
      const f = s.fight
      if (f.camp) march(s)
      else {
        const { hp } = f
        step(s)
        if (hp > 0 && !f.hp) kills++
      }
    }
    const boss = s.report.won ? 1 : 0
    assert.equal(s.mastery[0].xp, 10 * (kills + boss))
    assert.equal(s.mastery[1].xp, s.mastery[0].xp)
    assert.equal(s.mastery[2].xp, 0)
    if (kills) {
      const [first] = s.report.classes
      assert.deepEqual(first, { type: 0, xp: s.mastery[0].xp, from: 1, to: classLevel(s, 0) })
    }
    if (!s.report.won && kills) losses++
  }
  assert.ok(losses > 3)
})
test('a fight from an older save goes on without class levels or rage', () => {
  const s = start(0)
  s.parties[0] = [0, 5, 1].map((type) => ({ type, tier: 2, lv: 8, gear: { weapon: type === 1 ? 'staff_0' : 'sword_0' } }))
  enter(s)
  step(s)
  s.mastery = novices()
  practice(s, [0], 1e6)
  // Spells that reach a recruit who has never been primed do no harm either.
  for (const m of team(s)) Object.assign(m, { spells: spellsOf(m.type).slice(0, 2), ranks: Object.fromEntries(spellsOf(m.type).map((id) => [id, 1])) })
  for (let n = 0; s.fight; n++) {
    assert.ok(n < 500)
    s.fight.camp ? march(s) : step(s)
  }
  assert.ok(s.report)
})
// Record again after an intended change with RECORD=1 node --test casting.test.js
test('seeded runs with spells and talents match the recorded results', () => {
  const file = new URL('./casting.fixture.json', import.meta.url)
  const results = dungeons.map(({ rank }, d) =>
    Array.from({ length: 12 }, (_, i) => {
      const { won, wave, rounds, s } = run(i * 7919 + d, d, 2, { kit: kits[rank], lore: { level: 3 + 3 * d } })
      return [Number(won), wave, rounds.join('-'), s.seed].join(' ')
    }),
  )
  if (process.env.RECORD) writeFileSync(file, JSON.stringify(results, null, 1) + '\n')
  assert.deepEqual(results, JSON.parse(readFileSync(file)))
})
test('every spell has a look and a sound', () => {
  const code = readFileSync(new URL('./charms.js', import.meta.url), 'utf8')
  const table = code.slice(code.indexOf('const looks'), code.indexOf('export const tintOf'))
  const listed = [...table.matchAll(/^  (\w+): \[/gm)].map((m) => m[1])
  assert.deepEqual(listed.sort(), Object.keys(spells).sort())
  const quiet = Object.keys(spells).filter((id) => !savor(id) && spells[id].effects[0].do !== 'hit')
  // Heals and shields are heard when they arrive.
  for (const id of quiet) assert.ok(['heal', 'hot', 'shield'].includes(spells[id].effects[0].do), id)
})
