import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { add, rand } from './core.js'
import { classes, goods } from './items.js'
import { dungeons, level } from './dungeons.js'
import { drink, eat, pack } from './supplies.js'
import { equip, stats, team } from './party.js'
import { enter, march, step } from './combat.js'
import { kits, outfit } from './simulate.js'

const file = new URL('./combat.fixture.json', import.meta.url)
const supplies = Object.keys(goods).filter((id) => goods[id].power)
// Plays one seeded run and calls seen before and after every round.
function play(seed, d, seen) {
  const s = {
    seed: seed * 7919 + d * 104729,
    dungeon: d,
    day: 1,
    gold: 0,
    inv: {},
    log: [],
    skills: {},
    belt: [],
    broken: [],
    cleared: d,
    fight: null,
    parties: dungeons.map(() => []),
    offers: [],
    rerolls: dungeons.map(() => 0),
    manual: seed % 5 === 0,
  }
  const tier = seed % 3
  // Every class takes part, alone, in pairs and as a full party.
  const types = Array.from({ length: 1 + (seed % 4 ? 2 : seed % 3) }, (_, i) =>
    (seed + i * (1 + (seed % 2))) % classes.length,
  )
  s.parties[d] = types.map((type) => ({ type, tier, lv: level(d, tier), gear: {} }))
  const kit = kits[Math.min(kits.length - 1, dungeons[d].rank + (seed % 2))]
  for (const [i, type] of types.entries())
    if (seed % 7)
      for (const id of outfit(s, type, kit, 9)) {
        add(s, id, 1)
        equip(s, i, id)
      }
  for (let i = 0; i < 8; i++) {
    const id = supplies[Math.floor(rand(s) * supplies.length)]
    add(s, id, 1)
    pack(s, id)
  }
  enter(s)
  for (let n = 0; s.fight; n++) {
    assert.ok(n < 900)
    if (s.fight.camp) {
      eat(s, s.belt.findIndex((id) => goods[id].slot === 'food'))
      march(s)
    }
    if (s.manual && rand(s) < 0.2) drink(s, 0)
    const party = team(s),
      fight = s.fight
    const before = structuredClone({ fight, party })
    step(s)
    seen(s, before, { fight, party })
  }
  return s
}
const seeds = Array.from({ length: 24 }, (_, i) => i + 1)
// Everything a round changes. The events are cut down to those the old code had.
const plain = (key, value) =>
  key === 'events'
    ? value
        .filter((e) => !['strike', 'venom'].includes(e.kind))
        .map(({ i, kind, n }) => ({ i, kind, n }))
    : value
function trace(d) {
  return seeds.map((seed) => {
    const hash = createHash('sha256')
    let rounds = 0
    const s = play(seed, d, (s) => {
      rounds++
      hash.update(JSON.stringify(s, plain))
    })
    const { won, wave, gold, loot, fallen } = s.report
    return [
      Number(won),
      wave,
      rounds,
      gold,
      loot.length,
      fallen.length,
      s.seed,
      hash.digest('hex').slice(0, 16),
    ]
  })
}
if (process.env.RECORD)
  writeFileSync(
    file,
    '{\n' + [...dungeons.keys()].map((d) => `"${d}": [\n${trace(d).map((r) => JSON.stringify(r)).join(',\n')}\n]`).join(',\n') + '\n}\n',
  )

// The fixture was written by the code from before rounds were recorded.
test('seeded runs in every dungeon match the rules from before playback', () => {
  const expected = JSON.parse(readFileSync(file))
  for (const d of dungeons.keys()) assert.deepEqual(trace(d), expected[d])
})
test('the recorded events add up to everything a round changed', () => {
  const kinds = new Set()
  for (const d of dungeons.keys())
    for (const seed of seeds)
      play(seed, d, (s, before, { fight: f, party }) => {
        // A finished wave only makes way for the camp or the report.
        if (f.turn === before.fight.turn) return
        const sum = (list, key = 'n') => list.reduce((n, e) => n + e[key], 0)
        const of = (...kind) => f.events.filter((e) => kind.includes(e.kind))
        for (const { kind } of f.events) kinds.add(kind)
        assert.equal(sum(of('strike', 'venom')), f.damage)
        assert.equal(before.fight.hp - f.hp, Math.min(before.fight.hp, f.damage))
        assert.equal(of('strike').some((e) => e.crit), f.crit)
        // One strike for everyone who stood at the start, in marching order.
        assert.deepEqual(
          of('strike').map((e) => e.by),
          [...party.keys()].filter((i) => before.party[i].hp > 0),
        )
        for (const [i, m] of party.entries()) {
          const old = before.party[i],
            { health, mana } = stats(m)
          let { hp, shield } = old
          for (const e of f.events.filter((e) => e.i === i)) {
            if (e.kind === 'health') hp = Math.min(health, hp + e.n)
            if (e.kind === 'heal') hp += e.n
            if (e.kind === 'shield') shield = e.n
            if (['hit', 'crit', 'poison'].includes(e.kind)) {
              shield -= e.absorbed || 0
              hp = Math.max(0, hp - e.n + (e.absorbed || 0))
            }
          }
          assert.equal(hp, m.hp)
          assert.equal(shield, m.shield)
          const drunk = sum(of('mana').filter((e) => e.i === i))
          const spent = sum(of('strike').filter((e) => e.by === i), 'cost')
          assert.equal(Math.min(mana, old.mana + drunk) - spent, m.mana)
        }
      })
  assert.deepEqual([...kinds].sort(), [
    'crit',
    'dodge',
    'heal',
    'health',
    'hit',
    'mana',
    'poison',
    'shield',
    'strike',
    'venom',
  ])
})
