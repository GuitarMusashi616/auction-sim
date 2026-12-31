import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { add, count, rand } from './core.js'
import { classes, equipment, goods, hosts, ids, proficient } from './items.js'
import { dungeons, duties, foes, level } from './dungeons.js'
import {
  choose,
  dismiss,
  duty,
  equip,
  hire,
  reroll,
  rerollCost,
  rerollsLeft,
  stats,
  team,
  unequip,
} from './party.js'
import {
  beltSize,
  cheers,
  cooldown,
  drink,
  eat,
  pack,
  unpack,
  use,
  pace,
  personal,
  thirsty,
} from './supplies.js'
import {
  enter,
  hearthLeft,
  manaCost,
  march,
  pull,
  retreat,
  step,
} from './combat.js'
import { findGear, odds } from './loot.js'
import { repair, repairCost } from './crafts.js'
import { labor, list, start, wages } from './town.js'
import { migrate } from './saves.js'

const reload = (s) => JSON.parse(JSON.stringify(s))
const gear = ids.filter((id) => equipment.includes(goods[id].slot))
const food = ids.filter((id) => goods[id].power)
// A party of champions with the given items packed, ready to enter.
function crew(types, belt = [], kit = []) {
  const s = start(0)
  s.parties[0] = types.map((type) => ({ type, tier: 2, lv: 9, gear: {} }))
  for (const [i, id] of kit.entries()) {
    add(s, id, 1)
    equip(s, i % types.length, id)
  }
  for (const id of belt) {
    add(s, id, 1)
    pack(s, id)
  }
  return s
}
// Beats the current wave without any risk.
function clear(s) {
  s.fight.hp = 1
  while (s.fight && !s.fight.camp) {
    for (const m of team(s)) if (m.hp > 0) m.hp = stats(m).health
    if (s.fight.hp > 1) s.fight.hp = 1
    step(s)
  }
}
const win = (s) => {
  while (s.fight) {
    clear(s)
    march(s)
  }
}
const lose = (s) => {
  while (s.fight) {
    if (s.fight.camp) march(s)
    for (const m of team(s)) m.hp = Math.min(m.hp, 1)
    s.fight.hp = 1e9
    step(s)
  }
}

test('offers rise in level and price, belong to one dungeon and refill their tier', () => {
  const s = start(0)
  s.gold = 1e7
  s.cleared = 5
  for (const d of dungeons.keys()) {
    const [low, mid, high] = s.offers[d]
    assert.deepEqual(
      [low, mid, high].map((m) => m.lv),
      dungeons[d].levels,
    )
    assert.ok(mid.cost > low.cost * 2 && high.cost > mid.cost * 2)
    assert.equal(new Set([low, mid, high].map(duty)).size, 3)
    if (d) assert.ok(high.cost > s.offers[d - 1][2].cost)
  }
  const before = reload(s.offers)
  choose(s, 3)
  choose(s, 0)
  assert.deepEqual(s.offers, before)
  const fee = s.offers[0][1].cost
  hire(s, 1)
  assert.equal(s.gold, 1e7 - fee)
  assert.equal(s.offers[0][1].lv, level(0, 1))
  assert.deepEqual(s.offers[0][0], before[0][0])
  // The party waits at its own dungeon.
  choose(s, 1)
  assert.equal(team(s).length, 0)
  choose(s, 0)
  assert.equal(team(s).length, 1)
  dismiss(s, 0)
  assert.equal(s.gold, 1e7 - fee)
})
test('a refill mostly brings a role the party lacks', () => {
  const s = start(0)
  s.gold = 1e9
  let fits = 0
  const seen = new Set()
  for (let i = 0; i < 400; i++) {
    s.parties[0] = []
    reroll(Object.assign(s, { rerolls: s.rerolls.map(() => 0) }))
    hire(s, 2)
    const next = duty(s.offers[0][2])
    seen.add(next)
    fits += next !== duty(team(s)[0])
  }
  assert.ok(fits > 330 && fits < 400)
  assert.equal(seen.size, 3)
})
test('every role is on offer again after a run', () => {
  const s = crew([0])
  for (const m of s.offers[0]) m.type = 4
  enter(s)
  lose(s)
  assert.equal(new Set(s.offers[0].map(duty)).size, 3)
})
test('tanks are sturdy, damage dealers hit hard and healers are fragile', () => {
  const s = crew([0, 1, 2, 3, 4, 5], [], ['sword_0', 'staff_0', 'bow_0', 'mace_0', 'wand_0', 'dagger_0'])
  const [warrior, shaman, ranger, paladin, mage, rogue] = team(s).map(stats)
  for (const tank of [warrior, paladin])
    for (const m of [shaman, ranger, mage, rogue]) {
      assert.ok(tank.health > m.health * 2)
      assert.ok(m.attack > tank.attack * 1.2)
    }
  for (const m of [ranger, mage, rogue]) assert.ok(m.attack > shaman.attack)
})
// Fights on without an end. Before is called with every round to come.
function spar(s, rounds, before) {
  for (let i = 0; i < rounds; i++) {
    Object.assign(s.fight, { attack: 0, hp: 1e6, round: 0 })
    before?.(i)
    step(s)
  }
}
const struck = (s) =>
  s.fight.events
    .filter((e) => ['hit', 'crit', 'dodge'].includes(e.kind))
    .map((e) => e.i)
test('the enemy attacks the member in focus and stays until threat passes the margin', () => {
  const s = crew([4, 3], [], ['staff_0', 'sword_0'])
  enter(s)
  // The tank walks in front, whoever was hired first.
  assert.deepEqual(team(s).map((m) => m.type), [3, 4])
  const [tank, mage] = team(s)
  assert.equal(s.fight.focus, 0)
  assert.deepEqual([tank.threat, mage.threat], [0, 0])
  spar(s, 1)
  assert.deepEqual(struck(s), [0])
  assert.ok(tank.threat && mage.threat)
  // More threat alone is not enough.
  mage.threat = 1e6
  tank.threat = 0.9e6
  assert.ok(pull(team(s), 0, 1) < 1)
  spar(s, 1)
  assert.equal(s.fight.focus, 0)
  mage.threat = 2e6
  assert.equal(pull(team(s), 0, 1), 1)
  spar(s, 1)
  // The enemy turns after its blow, so the next target shows in advance.
  assert.deepEqual(struck(s), [0])
  assert.equal(s.fight.focus, 1)
  assert.deepEqual(s.fight.events.at(-1), { i: 1, kind: 'focus' })
  spar(s, 1)
  assert.deepEqual(struck(s), [1])
  // Whoever falls loses the enemy to the next.
  mage.hp = 0
  spar(s, 1)
  assert.deepEqual(struck(s), [0])
  assert.equal(s.fight.focus, 0)
})
test('a warrior taunts the enemy back, but not every round', () => {
  const s = crew([0, 4], [], ['sword_0', 'staff_0'])
  enter(s)
  const mage = team(s)[1]
  const calls = []
  for (let i = 0; i < 9; i++) {
    mage.threat = 10 * (team(s)[0].threat + 1000)
    spar(s, 1)
    const taunted = s.fight.events.some((e) => e.kind === 'taunt')
    if (taunted) assert.deepEqual(struck(s), [0])
    calls.push(taunted)
  }
  assert.ok(calls.includes(true) && calls.includes(false))
  assert.ok(!calls.some((call, i) => call && calls[i + 1]))
})
test('each wave starts with no threat and the tank in front', () => {
  const s = crew([4, 0], [], ['staff_0', 'sword_0'])
  enter(s)
  spar(s, 2)
  s.fight.focus = 1
  clear(s)
  assert.ok(team(s).every((m) => !m.threat))
  march(s)
  assert.equal(s.fight.focus, 0)
})
test('a fight saved before roles goes on', () => {
  const s = crew([0, 4, 1], ['draught_0', 'cordial_0'], ['sword_0', 'staff_0'])
  enter(s)
  step(s)
  for (const key of ['focus', 'auto']) delete s.fight[key]
  for (const m of team(s)) {
    for (const key of ['wait', 'threat', 'taunt']) delete m[key]
    m.drunk = ['health']
    m.hp -= 1
  }
  const old = reload(s)
  assert.ok(thirsty(team(old)[0], 'health'))
  assert.equal(pull(team(old), old.fight.focus, 0), 0)
  drink(old, 0)
  for (let n = 0; old.fight; n++) {
    assert.ok(n < 500)
    old.fight.camp ? march(old) : step(old)
    for (const m of team(old))
      assert.ok(m.threat >= 0 && m.wait >= 0 && m.hp >= 0)
  }
  assert.ok(old.report)
})
test('rerolls rise in price, stop after three and return only with a victory', () => {
  const s = crew([0, 1])
  s.gold = 1e6
  let last = 0
  for (const left of [3, 2, 1]) {
    assert.equal(rerollsLeft(s), left)
    const cost = rerollCost(s),
      gold = s.gold
    assert.ok(cost > last)
    last = cost
    reroll(s)
    assert.equal(s.gold, gold - cost)
  }
  const offers = reload(s.offers)
  reroll(s)
  assert.deepEqual(s.offers, offers)
  enter(s)
  lose(s)
  assert.equal(rerollsLeft(s), 0)
  s.parties[0] = [{ type: 0, tier: 2, lv: 9, gear: {} }]
  enter(s)
  win(s)
  assert.equal(rerollsLeft(s), 3)
})
test('the belt holds eight supplies and returns what was packed', () => {
  const s = start(0)
  s.inv = { stew_0: 9, draught_0: 1, sword_0: 1 }
  for (let i = 0; i < 9; i++) pack(s, 'stew_0')
  assert.equal(s.belt.length, beltSize)
  assert.equal(count(s, 'stew_0'), 1)
  unpack(s, 0)
  pack(s, 'sword_0')
  assert.equal(s.belt.length, beltSize - 1)
  pack(s, 'draught_0')
  while (s.belt.length) unpack(s, 0)
  assert.deepEqual(s.inv, { stew_0: 9, draught_0: 1, sword_0: 1 })
})
test('waves lead to a camp without free healing, where one meal feeds everyone', () => {
  const s = crew([0, 3], ['stew_0', 'roast_0', 'loaf_0'])
  enter(s)
  use(s, 0)
  assert.equal(s.belt.length, 3)
  clear(s)
  assert.ok(s.fight.camp)
  const party = team(s)
  party[0].hp = 20
  party[1].hp = 10
  const frozen = JSON.stringify(s)
  step(s)
  assert.equal(JSON.stringify(s), frozen)
  eat(s, 1)
  const { power, rarity } = goods.roast_0
  assert.deepEqual(
    party.map((m) => m.hp),
    [20 + power, 10 + power],
  )
  assert.equal(s.fight.cheer, cheers[rarity])
  eat(s, 0)
  assert.equal(s.belt.length, 2)
  march(s)
  assert.equal(s.fight.wave, 1)
  assert.equal(s.fight.cheer, cheers[rarity])
  clear(s)
  assert.equal(s.fight.cheer, 0)
  // The fallen do not come back for dinner.
  party[1].hp = 0
  eat(s, 0)
  assert.equal(party[1].hp, 0)
  assert.ok(cheers.every((n, i) => !i || n > cheers[i - 1]))
})
test('potions refill their own pool, find the neediest and wait for a cooldown', () => {
  const s = crew(
    [0, 4, 1],
    ['draught_0', 'draught_0', 'cordial_0', 'cordial_0'],
  )
  enter(s)
  s.manual = true
  const [warrior, mage, shaman] = team(s)
  warrior.hp = 50
  mage.hp = 5
  mage.mana = 9
  shaman.mana = 2
  drink(s, 0)
  assert.equal(mage.hp, 5 + goods.draught_0.power)
  assert.equal(warrior.hp, 50)
  mage.hp = 5
  drink(s, 0)
  assert.equal(mage.hp, 5)
  assert.equal(warrior.hp, 50 + goods.draught_0.power)
  drink(s, 0)
  assert.equal(shaman.mana, 2 + goods.cordial_0.power)
  assert.equal(mage.mana, 9)
  assert.equal(warrior.mana, 0)
  assert.equal(s.belt.length, 1)
})
test('a drink of any kind starts the cooldown, which rounds and camps end', () => {
  const s = crew([4], ['draught_0', 'cordial_0', 'draught_0'])
  enter(s)
  s.manual = true
  const [mage] = team(s)
  const weaken = () => {
    Object.assign(s.fight, { attack: 0, hp: 1e6 })
    Object.assign(mage, { hp: 5, mana: 0 })
  }
  weaken()
  drink(s, 0)
  for (let left = pace; left; left--) {
    weaken()
    assert.equal(cooldown(mage), left)
    assert.ok(!thirsty(mage, 'health') && !thirsty(mage, 'mana'))
    drink(s, 0)
    assert.equal(s.belt.length, 2)
    step(s)
  }
  weaken()
  drink(s, 0)
  assert.equal(s.belt.length, 1)
  assert.equal(cooldown(mage), pace)
  clear(s)
  assert.ok(s.fight.camp && !cooldown(mage))
})
test('automatic potions save one member at a time, the neediest first', () => {
  const s = crew([0, 4, 1], ['draught_0', 'draught_0', 'draught_0'])
  enter(s)
  const drinks = []
  for (let i = 0; i < 9; i++) {
    Object.assign(s.fight, { attack: 0, hp: 1e6 })
    for (const [i, m] of team(s).entries())
      Object.assign(m, { hp: 9 - 3 * i, mana: 0 })
    step(s)
    const list = s.fight.events.filter((e) => e.kind === 'health')
    assert.ok(list.length < 2)
    if (list.length) drinks.push([i, list[0].i])
  }
  assert.equal(drinks.length, 2)
  assert.equal(drinks[0][0], 0)
  assert.ok(drinks[1][0] > pace)
  // The shaman holds the lowest share of health.
  assert.equal(drinks[0][1], 2)
})
test('members drink on their own when low unless told not to', () => {
  for (const manual of [false, true]) {
    const s = crew([0], ['draught_0'])
    s.manual = manual
    enter(s)
    team(s)[0].hp = 5
    s.fight.attack = 0
    step(s)
    assert.equal(s.belt.length, Number(manual))
  }
})
test('casters spend mana on their skills and fight weakly without it', () => {
  const deal = (type, mana) => {
    const s = crew([type, 0], [], [type === 2 ? 'bow_0' : 'staff_0'])
    enter(s)
    let total = 0
    const m = team(s).find((m) => m.type === type)
    const ally = team(s).find((other) => other !== m)
    for (let i = 0; i < 200; i++) {
      Object.assign(s.fight, { hp: 1e6, poison: 0, round: 0, attack: 0 })
      m.mana = mana ? 1000 : 0
      m.hp = 1000
      ally.hp = 10
      ally.shield = 0
      const before = m.mana
      step(s)
      assert.equal(before - m.mana, mana ? manaCost(m) : 0)
      const kind = { 1: 'heal', 3: 'shield' }[type]
      if (kind)
        assert.equal(
          s.fight.events.some((e) => e.kind === kind),
          mana,
        )
      total += s.fight.damage
    }
    return total
  }
  for (const type of [2, 4])
    assert.ok(deal(type, true) > deal(type, false) * 1.4)
  for (const type of [1, 3]) deal(type, true)
})
test('poison levels off instead of growing without end', () => {
  const s = crew([5], [], ['dagger_0', 'venom_0'])
  enter(s)
  const seen = []
  for (let i = 0; i < 60; i++) {
    Object.assign(s.fight, { hp: 1e6, round: 0, attack: 0 })
    team(s)[0].hp = 100
    step(s)
    seen.push(s.fight.poison)
  }
  assert.ok(seen[1] > seen[0])
  assert.ok(Math.max(...seen) < seen[0] * 2.2)
})
test('a wipe keeps every kill reward but destroys gear and supplies', () => {
  const s = crew([0, 5], ['stew_0', 'draught_0'], ['sword_0', 'dagger_0'])
  add(s, 'ore', 3)
  const inv = reload(s.inv),
    { gold } = s
  enter(s)
  clear(s)
  const found = s.fight.loot.length
  assert.ok(found)
  assert.deepEqual(s.inv, inv)
  lose(s)
  for (const { id, qty } of s.report.loot) add({ inv }, id, qty)
  assert.deepEqual(s.inv, inv)
  assert.ok(s.report.gold > 0)
  assert.equal(s.gold, gold + s.report.gold)
  assert.deepEqual([s.broken, s.belt, s.parties[0]], [[], [], []])
  assert.equal(s.cleared, 0)
  assert.equal(s.report.won, false)
  assert.deepEqual(s.report.gear.toSorted(), ['dagger_0', 'sword_0'])
  assert.equal(s.report.loot.length, found)
})
test('a victory pays out and leaves all worn gear damaged until it is repaired', () => {
  const s = crew([0, 5], ['stew_0', 'draught_0'], ['sword_0', 'dagger_0'])
  s.inv = {}
  const { gold } = s
  enter(s)
  while (s.fight.wave < 3) {
    clear(s)
    march(s)
  }
  // Even a fallen member's gear comes home.
  team(s)[1].hp = 0
  s.fight.hp = 1
  while (s.fight) {
    team(s)[0].hp = 99
    s.fight.hp = Math.min(s.fight.hp, 1)
    step(s)
  }
  assert.equal(s.report.won, true)
  assert.deepEqual(s.report.fallen, [5])
  assert.equal(s.gold, gold + s.report.gold)
  assert.equal(s.report.gold, dungeons[0].coins)
  for (const { id, qty } of s.report.loot) assert.ok(count(s, id) >= qty)
  assert.equal(count(s, 'stew_0'), 1)
  assert.deepEqual(s.broken.toSorted(), ['dagger_0', 'sword_0'])
  assert.equal(count(s, 'sword_0'), 0)
  assert.doesNotMatch(list(s, 'sword_0', 1, 1, 2), /listed/)
  // One at a time, by value, and cheaper for a blacksmith.
  const cost = repairCost(s, ['sword_0'])
  assert.ok(cost > repairCost(s, ['dagger_0']))
  const purse = s.gold
  repair(s, 'sword_0')
  assert.equal(s.gold, purse - cost)
  assert.equal(count(s, 'sword_0'), 1)
  repair(s, 'sword_0')
  assert.equal(count(s, 'sword_0'), 1)
  const full = repairCost(s)
  s.skills[1] = { level: 200, rank: 4 }
  assert.ok(repairCost(s) < full && repairCost(s) > full / 2)
  s.gold = 0
  repair(s)
  assert.equal(s.broken.length, 1)
  s.gold = 1000
  repair(s)
  assert.deepEqual(s.broken, [])
})
test('a retreat from camp brings everything home but clears nothing', () => {
  const s = crew([0, 5, 4], ['stew_0', 'draught_0'], ['sword_0', 'dagger_0'])
  add(s, 'dew', 1)
  equip(s, 2, 'dew')
  s.rerolls[0] = 2
  s.inv = { hearthstone: 2 }
  const { gold } = s
  const refuse = (now) => {
    const before = JSON.stringify(s)
    retreat(s, now)
    assert.equal(JSON.stringify(s), before)
  }
  refuse(0)
  enter(s)
  refuse(0)
  clear(s)
  // The fallen come home as well, as after a victory.
  team(s)[1].hp = 0
  s.inv.hearthstone = 0
  refuse(0)
  s.inv.hearthstone = 2
  retreat(s, 1000)
  assert.equal(s.fight, null)
  const { won, fled, fallen, loot, gear, belt } = s.report
  assert.deepEqual([won, fled, fallen], [false, true, [5]])
  assert.equal(count(s, 'hearthstone'), 1)
  assert.ok(s.report.gold > 0 && s.gold === gold + s.report.gold)
  for (const { id, qty } of loot) assert.ok(count(s, id) >= qty)
  assert.deepEqual(gear.toSorted(), ['dagger_0', 'sword_0'])
  assert.deepEqual(s.broken.toSorted(), ['dagger_0', 'sword_0'])
  for (const id of ['stew_0', 'draught_0', 'dew']) {
    assert.equal(count(s, id), 1)
    assert.ok(belt.includes(id))
  }
  assert.deepEqual([s.belt, s.parties[0]], [[], []])
  assert.equal(s.cleared, 0)
  assert.equal(s.rerolls[0], 2)
  // The next stone has to wait half an hour, also across a reload.
  s.parties[0] = [{ type: 0, tier: 2, lv: 9, gear: {} }]
  enter(s)
  clear(s)
  assert.equal(hearthLeft(reload(s), 1000), 1800000)
  refuse(1800999)
  // A clock set back never locks it for longer than that.
  assert.equal(hearthLeft(s, -1e9), 1800000)
  retreat(s, 1801000)
  assert.equal(s.fight, null)
  assert.equal(count(s, 'hearthstone'), 0)
})
test('reloading resumes the same run at the same point', () => {
  const s = crew([0, 4, 1], ['stew_0', 'draught_0'], ['sword_0', 'staff_0'])
  enter(s)
  let copy = reload(s)
  for (let i = 0; i < 400 && s.fight; i++) {
    for (const g of [s, copy]) {
      if (g.fight.camp) {
        eat(g, 0)
        march(g)
      } else step(g)
    }
    copy = reload(copy)
    assert.deepEqual(copy, reload(s))
  }
  assert.equal(s.fight, null)
})
test('broken numbers end a run instead of growing the save', () => {
  for (const spoil of [
    (s) => (s.fight.hp = NaN),
    (s) => (s.fight.attack = NaN),
  ]) {
    const s = crew([0])
    enter(s)
    spoil(s)
    let n = 0
    for (; s.fight && n < 1000; n++) s.fight.camp ? march(s) : step(s)
    assert.ok(n < 1000)
    assert.ok(s.report.loot.length < 20)
  }
})
test('dungeon gear follows the rarity odds and the rank of the dungeon', () => {
  const s = { seed: 5 }
  const n = 200000
  const seen = [0, 0, 0, 0, 0]
  for (let i = 0; i < n; i++) {
    const id = findGear(s, 3)
    seen[goods[id].rarity]++
    if (goods[id].rarity < 2) assert.equal(goods[id].rank, 3)
    assert.ok(!hosts[goods[id].slot])
  }
  for (const [i, chance] of odds.slice(0, 4).entries())
    assert.ok(Math.abs(seen[i] / n - chance) < chance * 0.25 + 1e-4, i)
  assert.ok(Math.abs(odds.reduce((a, b) => a + b) - 1) < 1e-9)
})
test('random play conserves every coin and item', () => {
  for (let seed = 1; seed <= 30; seed++) {
    let s = start(0)
    s.seed = seed * 7919
    s.gold = 1e7
    s.cleared = 5
    s.inv = {}
    const pick = (l) => l[Math.floor(rand(s) * l.length)]
    // What the player should own, adjusted by every rule that changes it.
    const own = {}
    const change = (id, n) => (own[id] = (own[id] || 0) + n)
    for (let i = 0; i < 90; i++) {
      const id = i % 3 ? pick(gear) : pick(food)
      add(s, id, 1)
      change(id, 1)
    }
    let purse = s.gold
    const check = () => {
      const held = { ...s.inv }
      const worn = s.parties.flat().flatMap((m) => Object.values(m.gear))
      for (const id of [...s.belt, ...s.broken, ...worn])
        held[id] = (held[id] || 0) + 1
      for (const id of new Set([...Object.keys(held), ...Object.keys(own)]))
        assert.equal(held[id] || 0, own[id] || 0, id)
      assert.equal(s.gold, purse)
      assert.ok(Object.values(s.inv).every((n) => n >= 0))
      for (const { type, gear } of s.parties.flat())
        for (const [slot, id] of Object.entries(gear)) {
          assert.equal(goods[id].slot, slot)
          assert.ok(proficient(type, id))
          assert.ok(!hosts[slot] || gear[hosts[slot]])
        }
    }
    const paid = (fn, cost) => {
      const before = s.gold
      fn()
      if (s.gold !== before) purse -= cost
    }
    for (let i = 0; i < 300; i++) {
      const roll = rand(s),
        slot = Math.floor(rand(s) * 3)
      if (roll < 0.08) {
        const { cost } = s.offers[s.dungeon][slot]
        paid(() => hire(s, slot), cost)
      } else if (roll < 0.5) equip(s, slot, pick(gear))
      else if (roll < 0.58) unequip(s, slot, pick([...equipment, 'name', '']))
      else if (roll < 0.62) dismiss(s, slot)
      else if (roll < 0.72) pack(s, pick(food))
      else if (roll < 0.76) unpack(s, slot)
      else if (roll < 0.8) choose(s, Math.floor(rand(s) * 6))
      else if (roll < 0.82) paid(() => reroll(s), rerollCost(s))
      else if (roll < 0.87) paid(() => repair(s), repairCost(s))
      else if (roll < 0.9) {
        const id = pick([...s.broken, 'sword_0'])
        paid(() => repair(s, id), repairCost(s, [id]))
      } else if (roll < 0.92) s = reload(s)
      else {
        enter(s)
        const lucky = rand(s) < 0.5
        for (let n = 0; s.fight; n++) {
          assert.ok(n < 500)
          // Party, belt, offers and dungeon are locked until the run is over.
          const frozen = reload(s)
          hire(s, slot)
          equip(s, slot, pick(gear))
          unequip(s, slot, 'weapon')
          dismiss(s, slot)
          pack(s, pick(food))
          unpack(s, 0)
          reroll(s)
          choose(s, slot)
          enter(s)
          assert.deepEqual({ ...s, seed: 0 }, { ...frozen, seed: 0 })
          const before = [...s.belt]
          if (rand(s) < 0.3) use(s, Math.floor(rand(s) * 8))
          if (lucky && s.fight.hp > 0) s.fight.hp = 1
          if (s.fight.camp && rand(s) < 0.2) {
            // Half of the parties have no stone and stay.
            const stone = rand(s) < 0.5
            s.hearth = 0
            if (stone) add(s, 'hearthstone', 1)
            retreat(s, 1e6)
            assert.equal(!s.fight, stone)
          } else if (s.fight.camp) march(s)
          else step(s)
          if (rand(s) < 0.1) s = reload(s)
          const after = s.fight ? s.belt : s.report.belt
          for (const id of after) before.splice(before.indexOf(id), 1)
          for (const id of before) change(id, -1)
          if (s.fight) check()
        }
        if (s.report) {
          purse += s.report.gold
          for (const { id, qty } of s.report.loot) change(id, qty)
        }
        if (s.report && !s.report.won && !s.report.fled)
          for (const id of [...s.report.gear, ...s.report.belt]) change(id, -1)
        s.report = null
      }
      check()
    }
  }
})
test('wages always allow a fresh start', () => {
  const s = start(0)
  s.gold = 0
  for (let i = 0; i < 10; i++) {
    labor(s)
    labor(s)
    s.day++
  }
  assert.equal(s.gold, 10 * wages)
  assert.ok(s.gold > 3 * dungeons[0].hire)
})
test('a phase 2 save keeps its party, gear and supplies when the rules change', () => {
  const old = JSON.parse(
    readFileSync(new URL('./save.fixture.json', import.meta.url)),
  )
  const owned = (s) => {
    const all = [...s.broken, ...(s.belt || [])]
    for (const m of s.parties?.flat() || s.team)
      all.push(...Object.values(m.gear))
    const sum = { ...s.inv }
    for (const id of all) sum[id] = (sum[id] || 0) + 1
    return Object.fromEntries(
      Object.entries(sum)
        .filter(([, n]) => n)
        .sort(),
    )
  }
  assert.ok(old.fight && old.team.length === 2 && old.boost.health)
  const s = migrate(reload(old))
  const expected = owned(old)
  // The prepared potion was still unused, while the stew was already eaten.
  expected.draught_0++
  assert.deepEqual(
    owned(s),
    Object.fromEntries(Object.entries(expected).sort()),
  )
  assert.equal(s.gold, old.gold)
  assert.equal(s.fight, null)
  assert.equal(s.parties.flat().length, 2)
  assert.ok(s.parties.flat().every((m) => m.lv && m.tier === 1))
  assert.equal(s.offers.length, dungeons.length)
  for (const k of ['team', 'food', 'boost']) assert.ok(!(k in s))
  assert.equal(migrate(s), s)
  // Prepared meals return as well, and the save is playable at once.
  const fed = migrate({ ...reload(old), food: 15, fight: null })
  assert.equal(count(fed, 'tart_0'), count(s, 'tart_0') + 1)
  s.dungeon = s.parties.findIndex((p) => p.length)
  enter(s)
  for (let n = 0; s.fight; n++) {
    assert.ok(n < 500)
    s.fight.camp ? march(s) : step(s)
  }
  assert.ok(s.report)
})
test('every enemy has a trait and every class a role', () => {
  assert.ok(foes.every((f) => f.name && f.trait))
  assert.ok(classes.every((c) => c.role && c.skill && duties[c.duty]))
})

test('personal doses follow the recruit, restore only missing points and leave shared stock alone', () => {
  const s = crew([0, 4], ['salve', 'dew'])
  const [warrior, mage] = team(s)
  const max = stats(mage)
  for (const id of ['dew', 'salve', 'draught_0']) add(s, id, 1)
  equip(s, 0, 'dew')
  assert.equal(count(s, 'dew'), 1)
  equip(s, 1, 'dew')
  equip(s, 1, 'salve')
  equip(s, 1, 'draught_0')
  assert.equal(count(s, 'salve'), 1)
  assert.deepEqual(stats(mage), max)
  enter(s)
  personal(s, 1, 'health')
  assert.equal(mage.potions.health, 'draught_0')
  mage.hp -= 2
  warrior.hp = 1
  assert.equal(personal(s, 1, 'health').power, 2)
  assert.equal(mage.hp, max.health)
  assert.equal(warrior.hp, 1)
  s.manual = true
  mage.mana = 0
  warrior.hp = stats(warrior).health
  Object.assign(s.fight, { attack: 0, hp: 1e6 })
  while (cooldown(mage)) step(s)
  assert.equal(mage.mana, 0)
  s.manual = false
  step(s)
  assert.equal(mage.mana, goods.dew.power - manaCost(mage))
  assert.ok(s.fight.events.some((e) => e.by === 1 && e.cast))
  assert.deepEqual(mage.potions, {})
  assert.deepEqual(s.belt, ['salve', 'dew'])
  assert.deepEqual(stats(mage), max)
})

test('unused personal potions return on dismissal or victory and are lost on defeat', () => {
  for (const end of [dismiss, win, lose]) {
    const s = crew([4])
    add(s, 'dew', 1)
    equip(s, 0, 'dew')
    if (end !== dismiss) enter(s)
    const copy = reload(s)
    copy.manual = true
    end(copy, 0)
    assert.equal(count(copy, 'dew'), Number(end !== lose))
    assert.ok(!copy.broken.includes('dew'))
    if (copy.report) assert.deepEqual(copy.report.belt, ['dew'])
  }
})

test('old shops refresh once while preserving active bids and existing hires', () => {
  const s = start(0)
  hire(s, 0)
  const party = reload(team(s))
  const lot = s.lots[0]
  lot.bid = lot.min
  lot.due = s.day + 2
  s.gold -= lot.bid
  const before = reload(lot)
  s.stock = { herb: 1 }
  s.offers[0][2].cost = 1600
  migrate(s)
  assert.deepEqual(team(s), party)
  assert.deepEqual(
    s.lots.find((l) => l.key === lot.key),
    before,
  )
  assert.equal(s.offers[0][2].cost, dungeons[0].hire)
  assert.ok(s.stock.bottle && !s.stock.herb)
  const saved = reload(s)
  assert.deepEqual(migrate(saved), reload(s))
})
test('a save from before the hearthstone gets one at auction and keeps its bids', () => {
  const s = start(0)
  s.lots = s.lots.filter((l) => l.id !== 'hearthstone')
  delete s.hearth
  const lot = s.lots[3]
  Object.assign(lot, { bid: lot.min, due: s.day + 2 })
  const { lots, stock, gold } = reload(s)
  migrate(s)
  assert.deepEqual(s.lots.slice(0, -1), lots)
  assert.equal(s.lots.at(-1).id, 'hearthstone')
  assert.deepEqual([s.stock, s.gold, s.hearth], [stock, gold, 0])
  // Once bought it stays gone until the auction restocks it.
  s.lots.pop()
  assert.deepEqual(migrate(reload(s)), reload(s))
})
