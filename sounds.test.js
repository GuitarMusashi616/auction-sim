import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import {
  ambience,
  blast,
  click,
  effects,
  everyday,
  file,
  kit,
  music,
  score,
  setting,
  stroke,
  track,
  voice,
  wear,
} from './sounds.js'
import { classes, goods, ids, weapons } from './items.js'
import { dungeons, foeFor } from './dungeons.js'
import { perform } from './playback.js'
import { jobs } from './crafts.js'
import { wings } from './school.js'

const files = [
  ...Object.keys(effects).flatMap((name) =>
    Array.from({ length: effects[name][0] }, (_, k) => file(name, k)),
  ),
  ...Object.keys(music).map((name) => track('music', name)),
  ...Object.keys(ambience).map((name) => track('ambience', name)),
]
test('every named sound has a file and every file a name', () => {
  for (const f of files) assert.ok(existsSync(f), f)
  const found = ['effects', 'music', 'ambience'].flatMap((dir) =>
    readdirSync('assets/audio/' + dir).map((f) => `assets/audio/${dir}/${f}`),
  )
  assert.deepEqual(found.sort(), files.toSorted())
})
test('the sounds stay within 14 MB', () => {
  const size = files.reduce((n, f) => n + statSync(f).size, 0)
  assert.ok(size < 14e6, size + ' bytes')
})
test('every place, camp, fight and ending has music and ambience', () => {
  const heard = (view, playing) => {
    const { tune, air } = setting(view, playing)
    assert.ok(music[tune], tune)
    assert.ok(ambience[air], air)
    return tune
  }
  const halls = ['auction', 'trainers', 'masters', 'home', 'market', 'portal']
  for (const [room] of wings) heard({ room, s: { fight: null } })
  const tunes = halls.map((room) => heard({ room, s: { fight: null } }))
  // Both professions halls belong to one place.
  assert.equal(new Set(tunes).size, 5)
  const run = (more) => ({ room: 'portal', s: { dungeon: 0, ...more } })
  for (const dungeon of dungeons.keys())
    for (const wave of [0, 1, 2, 3])
      for (const camp of [false, true]) {
        const tune = heard(run({ dungeon, fight: { wave, camp } }))
        assert.equal(tune === 'camp', camp)
        assert.equal(tune === 'boss', !camp && wave === 3)
      }
  assert.equal(heard(run({ report: { won: true } })), 'victory')
  assert.equal(heard(run({ report: { won: false } })), 'defeat')
  assert.equal(heard(run({ report: { won: false, fled: true } })), 'retreat')
  // The last round is still on screen when the rules know how it ends.
  const last = run({ report: { won: false }, fight: { wave: 0 } })
  assert.equal(heard(last, true), 'battle')
})
test('every item, profession, move and button has a sound that exists', () => {
  for (const id of ids) assert.ok(everyday.includes(wear(id)), id)
  for (const name of everyday) assert.ok(effects[name], name)
  assert.equal(wear('sword_0'), 'blade')
  assert.equal(wear('robe_0'), 'cloth')
  assert.equal(wear('plate_0'), 'metal')
  for (const j of jobs.keys())
    for (const part of ['craft-', 'made-']) assert.ok(effects[part + j])
  const moves = 'leap storm pierce hammer fireball vanish swing stab shoot zap punch volley flurry stars comet'
  for (const move of moves.split(' '))
    for (const type of [undefined, ...Object.keys(weapons)]) {
      const { go, land, more = land } = stroke(move, type)
      for (const name of [go, land, more]) assert.ok(effects[name], move + ' ' + type)
    }
  assert.equal(stroke('shoot', 'gun').go, 'shot')
  assert.equal(stroke('shoot', 'bow').land, 'arrow')
  // Every sound given to a button exists, and the button does as well.
  const code = readFileSync('main.js', 'utf8')
  const planned = ['castall', 'disenchant', 'retreat', 'give']
  for (const a of new Set([...code.matchAll(/a === '(\w+)'/g)].map((m) => m[1])))
    assert.ok(!click(a) || effects[click(a)], a)
  for (const a of planned) assert.ok(!click(a) || effects[click(a)], a)
  for (const name of ['craft-0', 'made-6', 'shatter', 'gavel', 'drink'])
    assert.ok(everyday.includes(name), name)
  assert.equal(click('use', 'stew_0'), 'eat')
  assert.equal(click('use', 'draught_0'), 'tap')
})
test('every monster has a voice and every dungeon a blast', () => {
  for (const d of dungeons.keys())
    for (const wave of [0, 1, 2, 3]) {
      const foe = foeFor(d, wave)
      const { name } = voice(d, foe)
      for (const part of ['', '-hurt', '-falls']) assert.ok(effects[name + part])
      assert.ok(effects[blast(d, foe)])
    }
})
// A party of the given classes in the middle of a round.
const member = (type, weapon) => ({
  type,
  lv: 5,
  hp: 50,
  mana: 20,
  shield: 0,
  poison: 0,
  gear: weapon ? { weapon } : {},
})
const strike = (by, more) => ({ kind: 'strike', by, n: 10, cost: 0, ...more })
function round(events, { hp = 100, foe = 0, party }) {
  const fight = { hp, max: 100, foe, wave: 0, poison: 0 }
  return perform({ fight, party }, { fight: { ...fight, hp: hp - 60, events }, party })
}
test('a round sounds in order and lands its blows on time', () => {
  const party = [member(0, 'sword_0'), member(4, 'staff_0'), member(2, 'bow_0')]
  const show = round(
    [
      strike(0),
      strike(1, { cast: true, cost: 3 }),
      strike(2, { miss: true }),
      { kind: 'dodge', i: 2, blow: 0 },
    ],
    { party },
  )
  const list = score(show, 0)
  const named = (name) => list.filter((e) => e.name === name)
  assert.deepEqual(list, list.toSorted((a, b) => a.at - b.at))
  for (const e of list) assert.ok(effects[e.name] && e.at >= 0, e.name)
  assert.equal(named('cut')[0].at, show.beats[0].hits[0])
  assert.equal(named('blaze')[0].at, show.beats[1].hits[0])
  assert.ok(named('ignite')[0].at < named('blaze')[0].at)
  // A shot that misses flies past, and so does the blow that is dodged.
  assert.equal(named('arrow').length, 0)
  assert.equal(named('miss').length, 2)
  assert.equal(named('imp').length, 1)
})
test('a kill ends in a fall and the spoils', () => {
  const party = [member(5, 'dagger_0')]
  const show = round([strike(0, { n: 60, crit: true })], { hp: 60, party })
  const names = score(show, 0).map((e) => e.name)
  assert.equal(show.outcome, 'win')
  for (const name of ['crit', 'imp-falls', 'thud', 'earn'])
    assert.ok(names.includes(name), name)
  assert.ok(!names.includes('imp-hurt'))
})
test('everything a round can sound like is loaded before the fight', () => {
  for (const d of dungeons.keys())
    for (const [type, { bonus }] of classes.entries())
      for (const weapon of ids.filter((id) => goods[id].slot === 'weapon' && id.endsWith('_0')))
        for (const wave of [0, 3]) {
          const party = [member(type, weapon)]
          const ready = kit(party, d)
          const events = [
            strike(0, { cast: !!bonus.mana, crit: true }),
            { kind: 'heal', i: 0, n: 5 },
            { kind: 'venom', n: 5, left: 1 },
            { kind: 'crit', i: 0, n: 60, absorbed: 5, venom: 0, blow: 0, sweep: wave === 3 },
          ]
          const show = round(events, { foe: foeFor(d, wave), party })
          for (const { name } of score(show, d)) assert.ok(ready.includes(name), name)
        }
})
