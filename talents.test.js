import test from 'node:test'
import assert from 'node:assert/strict'
import { classes } from './items.js'
import { dungeons, level } from './dungeons.js'
import { stats } from './party.js'
import { manaCost, menace } from './combat.js'
import { breathe, prime, refill, settle, soak } from './casting.js'
import { kits, run } from './simulate.js'
import { amountOf, costOf, effectsOf, gatesOf, spells, spellsOf, waitOf } from './spells.js'
import { rows, talents } from './talents.js'

// About the class level in the middle of each dungeon, as in balance.test.js.
const levels = [2, 5, 8, 11, 14, 17]
const mates = { tank: [1, 4], healer: [0, 4], damage: [0, 1] }
const sum = (list, f) => list.reduce((n, x) => n + f(x), 0)
// Recruits of a class with the usual gear of a dungeon, one for each tier.
function recruits(type, d) {
  let found
  return [0, 1, 2].map((tier) => {
    run(d * 31 + tier, d, tier, {
      kit: kits[dungeons[d].rank],
      types: [type, ...mates[classes[type].duty]],
      watch: (before) => (found ??= before.party.find((m) => m.type === type)),
    })
    const m = structuredClone(found)
    found = null
    assert.equal(m.lv, level(d, tier))
    return m
  })
}
// All damage in the opening rounds of some runs, which moves with chances as well.
const dealt = (type, d, force) => {
  let total = 0
  for (let seed = 1; seed <= 60; seed++)
    run(seed, d, 1, {
      kit: kits[dungeons[d].rank],
      types: [type, ...mates[classes[type].duty]],
      lore: { level: levels[d], force: { [type]: force }, spells: Object.fromEntries(classes.map((_, t) => [t, []])) },
      watch: (before, { fight }) => {
        if (fight.round > 2 || fight.wave) return
        total += sum(fight.events, (e) => (e.kind === 'venom' ? e.left : e.kind === 'strike' ? e.n : ['heal', 'shield'].includes(e.kind) ? e.n : 0))
      },
    })
  return total
}
// What a player gets out of each kind of effect, as a number that a point moves up.
function worth(m, d, key) {
  const own = stats(m)
  const known = spellsOf(m.type).filter((id) => gatesOf(id)[0] <= levels[d])
  const amounts = (what, list = known) =>
    list.flatMap((id) =>
      effectsOf(id, 1).filter((e) => e.x && what.includes(e.do)).map((e) => amountOf(m, id, e, own.attack)),
    )
  const total = (list) => {
    // Nothing learned yet that this could improve.
    return list.length ? sum(list, Number) : null
  }
  if (key in own) return own[key]
  if (key === 'blow') return total(amounts(['hit']))
  if (key === 'lasting') return total(amounts(['dot']))
  if (key === 'healing') return total(amounts(['heal', 'hot']))
  if (key === 'warding') return total(amounts(['shield']))
  if (key in spells) return total(amounts(['hit', 'dot'], [key]))
  if (key === 'thrift') return -total(known.map((id) => costOf(m, id, manaCost(m))))
  if (key === 'haste') return -total(known.map((id) => waitOf(m, id)))
  if (key === 'threat') return menace({ ...m, threat: 0 }, own.attack * 3)
  const body = { ...m, hp: own.health, mana: 0, spells: known }
  if (key === 'flow') {
    refill(body)
    return body.mana
  }
  if (key === 'fury' || key === 'breath') {
    prime(body)
    body.force = 0
    if (key === 'fury') settle(body, {})
    else breathe(body)
    return body.force
  }
  // The lightest usual blow of the dungeon still loses a point of damage.
  const blow = dungeons[d].attack * 0.4
  if (key === 'guard') return -Math.round(blow * soak(body, own))
  if (key === 'grit') return -Math.round(blow * soak({ ...body, hp: 1 }, own))
  if (key === 'drain') return Math.round((own.attack * talents.leech.gives.drain * (m.talents.leech || 0)) / 100)
}
test('every point of every talent changes a number for a recruit of its time', () => {
  for (const [id, { type, max, at, gives }] of Object.entries(talents)) {
    // The first dungeon in which the row can be open.
    const d = levels.findIndex((lv) => lv > rows[at[0]])
    for (const m of recruits(type, d)) {
      let felt = 0
      for (const [key, n] of Object.entries(gives)) {
        if (key === 'skill' || key === 'crush') continue
        const label = `${talents[id].name}, ${key}, level ${m.lv}: `
        const values = Array.from({ length: max + 1 }, (_, k) => worth({ ...m, talents: { [id]: k } }, d, key))
        if (values[0] == null) continue
        felt++
        for (let k = 1; k <= max; k++)
          assert.ok((values[k] - values[k - 1]) * Math.sign(n) > 0, label + values)
      }
      assert.ok(felt || gives.skill || gives.crush, talents[id].name)
    }
  }
})
test('every point in a class skill or in critical hits adds to what a party does', () => {
  for (const [id, { type, max, at, gives }] of Object.entries(talents)) {
    if (!gives.skill && !gives.crush) continue
    const d = levels.findIndex((lv) => lv > rows[at[0]])
    const values = Array.from({ length: max + 1 }, (_, k) => dealt(type, d, { [id]: k }))
    for (let k = 1; k <= max; k++) assert.ok(values[k] > values[k - 1], talents[id].name + ' ' + values)
  }
})
test('a point in attack, health or armor adds at least two percent', () => {
  for (const { name, gives } of Object.values(talents))
    for (const key of ['attack', 'health', 'armor'])
      if (gives[key]) assert.ok(gives[key] >= 2 && gives[key] <= 4, name)
})
