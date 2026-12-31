import test from 'node:test'
import assert from 'node:assert/strict'
import {
  classes,
  cost as worthOf,
  equipment,
  essences,
  formulas,
  goods,
  hosts,
  ids,
  proficient,
  rarities,
  reagents,
  starters,
  statNames,
  weapons,
} from './items.js'
import { add, count } from './core.js'
import { gates, jobs, plans } from './crafts.js'
import { equip, obstacle, stats, unequip } from './party.js'
import { dungeons } from './dungeons.js'
import { spoils } from './loot.js'
import { enter, step } from './combat.js'
import {
  capacity,
  counters,
  introduce,
  purchaseUnits,
  quoteUnits,
  setVolume,
  start,
  syncMarket,
  tradable,
  list,
} from './town.js'

const heroes = classes.map((_, hero) => hero)
const gear = ids.filter((id) => equipment.includes(goods[id].slot))
const strength = ({ stats, power }) => stats || { power }

test('every good has a rarity, a value and a valid stat block', () => {
  const types = new Set(classes.flatMap((c) => [...c.armor, ...c.weapons]))
  for (const id of ids) {
    const { name, base, rarity, slot, type, stats, power } = goods[id]
    assert.ok(
      name && Number.isInteger(base) && base > 0 && rarities[rarity],
      id,
    )
    if (type) assert.ok(types.has(type), id)
    if (gear.includes(id)) {
      assert.ok(Object.keys(stats).length, id)
      for (const [k, n] of Object.entries(stats))
        assert.ok(statNames.includes(k) && Number.isInteger(n) && n > 0, id)
    } else assert.ok(!slot || power > 0, id)
    if (slot === 'weapon') assert.ok(weapons[type].spread > 0, id)
  }
  const names = ids.map((id) => goods[id].name)
  assert.equal(new Set(names).size, names.length)
  assert.ok(weapons.axe.spread > weapons.sword.spread * 3)
})
test('no item is cheaper and at least as good as another for the same class and slot', () => {
  for (const hero of heroes) {
    const mana = classes[hero].bonus.mana
    for (const a of ids)
      for (const b of ids) {
        const [cheap, dear] = [goods[a], goods[b]]
        if (!cheap.slot || cheap.slot !== dear.slot || a === b) continue
        if (cheap.base > dear.base) continue
        if (!proficient(hero, a) || !proficient(hero, b)) continue
        const [x, y] = [strength(cheap), strength(dear)]
        const useful = Object.keys({ ...x, ...y }).filter(
          (k) => k !== 'mana' || mana,
        )
        const beaten = useful.every((k) => (x[k] || 0) >= (y[k] || 0))
        const twins =
          cheap.base === dear.base && useful.every((k) => x[k] === y[k])
        assert.ok(
          !beaten || twins,
          `${a} makes ${b} pointless for the ${classes[hero].name}`,
        )
      }
  }
})
test('rarity rises with rank and with the cost of a recipe', () => {
  const share = (rank, rarity) => {
    const list = formulas.filter((f) => f.rank === rank)
    return (
      list.filter((f) => goods[f.id].rarity === rarity).length / list.length
    )
  }
  assert.ok(share(0, 1) > 0.5 && share(0, 1) + share(0, 2) === 1)
  assert.ok(share(1, 2) > 0.5 && share(2, 2) > 0.5)
  assert.equal(share(3, 3), 1)
  assert.ok(share(4, 3) > 0.5 && share(4, 3) + share(4, 4) === 1)
  for (const j of jobs.keys())
    for (let rank = 0; rank < 5; rank++) {
      const list = formulas.filter((f) => f.j === j && f.rank === rank)
      const cost = ({ inputs }) =>
        Object.entries(inputs).reduce((v, [k, n]) => v + goods[k].base * n, 0)
      for (const [i, f] of list.entries()) {
        assert.ok(goods[f.id].base > cost(f), f.id)
        if (!i) continue
        assert.ok(cost(f) >= cost(list[i - 1]), f.id)
        assert.ok(goods[f.id].rarity >= goods[list[i - 1].id].rarity, f.id)
      }
      assert.ok(goods[list.at(-1).id].masterwork)
    }
})
test('some profession fills every slot for every class at every rank', () => {
  for (const hero of heroes)
    for (const slot of equipment)
      for (let rank = 0; rank < 5; rank++)
        assert.ok(
          formulas.some(
            ({ id }) =>
              goods[id].rank === rank &&
              goods[id].slot === slot &&
              proficient(hero, id),
          ),
          `${classes[hero].name} has no ${slot} at rank ${rank}`,
        )
})
test('professions only make their own goods', () => {
  const made = (job) =>
    [
      ...new Set(
        formulas
          .filter((f) => jobs[f.j] === job)
          .map(({ id }) => goods[id].type || goods[id].slot || id),
      ),
    ].sort()
  assert.deepEqual(made('Cooking'), ['food'])
  assert.deepEqual(made('Alchemy'), ['health', 'mana'])
  assert.deepEqual(made('Blacksmithing'), [
    'axe',
    'dagger',
    'mace',
    'mail',
    'plate',
    'sword',
  ])
  assert.deepEqual(made('Engineering'), ['gun', 'head', 'trinket'])
  assert.deepEqual(made('Tailoring'), ['back', 'cloth'])
  assert.deepEqual(made('Leatherworking'), ['bow', 'leather'])
  assert.deepEqual(made('Enchanting'), [
    'armorRune',
    'hearthstone',
    'staff',
    'wand',
    'weaponRune',
    'wristRune',
  ])
  assert.equal(jobs.indexOf('Leatherworking'), 6)
})
test('starter gear covers a weapon, chest and wrists for every class', () => {
  const stock = Object.keys(counters[1])
  assert.ok(starters.every((id) => stock.includes(id)))
  for (const hero of heroes)
    for (const slot of ['weapon', 'armor', 'wrist'])
      assert.ok(
        starters.some(
          (id) =>
            goods[id].slot === slot &&
            goods[id].rarity === 0 &&
            proficient(hero, id),
        ),
        classes[hero].name + ' ' + slot,
      )
})
test('NPC auctions never offer common or uncommon equipment and supplies', () => {
  const s = start(0)
  setVolume(s, 3)
  const allowed = () =>
    s.lots.every(
      ({ id }) => id !== 'junk' && (!goods[id].slot || goods[id].rarity >= 2),
    )
  assert.ok(allowed())
  syncMarket(s, 86400000)
  assert.ok(allowed())
  assert.ok(
    ids
      .filter((id) => goods[id].slot && goods[id].rarity >= 2)
      .every((id) => tradable.includes(id)),
  )
  add(s, 'sword_0', 1)
  add(s, 'junk', 1)
  assert.equal(list(s, 'sword_0', 1, 1, 2), 'Lot listed.')
  assert.doesNotMatch(list(s, 'junk', 1, 1, 2), /listed/)
})
test('scarce reagents can be bought and every recipe has a source of ingredients', () => {
  const s = start(0)
  const sold = new Set([...tradable, ...counters.flatMap(Object.keys)])
  for (const { inputs } of Object.values(plans))
    assert.ok(
      Object.keys(inputs).every((id) => sold.has(id) || essences.includes(id)),
    )
  for (const [i, id] of reagents.entries()) {
    const used = Object.values(plans).filter((p) => p.inputs[id])
    assert.ok(used.length)
    assert.ok(used.every((p) => p.rank === i + 2 && goods[p.id].masterwork))
    assert.equal(capacity(s, id), 1)
    assert.ok(goods[id].base > goods.crystal.base * 2)
    s.gold = 1e6
    purchaseUnits(s, id, 1, quoteUnits(s, id, 1).total)
    assert.equal(count(s, id), 1)
  }
})
test('essences come from disenchanting alone and every enchant binds its own', () => {
  const s = start(0)
  for (const [rank, id] of essences.entries()) {
    assert.equal(goods[id].rarity, rank)
    assert.ok(!rank || goods[id].base > goods[essences[rank - 1]].base)
    assert.ok(!tradable.includes(id) && !counters.some((c) => id in c))
    // Yet a player may sell them.
    add(s, id, 1)
    assert.equal(list(s, id, 1, 1, 2), 'Lot listed.')
    for (const p of Object.values(plans)) {
      const rune = hosts[goods[p.id].slot] || p.id === 'hearthstone'
      assert.equal(!!p.inputs[id], !!rune && p.rank === rank, p.id)
    }
  }
  for (const dungeon of dungeons.keys())
    for (let i = 0; i < 500; i++)
      for (const { id } of spoils({ dungeon, seed: i }, true))
        assert.ok(!essences.includes(id) && id !== 'hearthstone')
})
test('a hearthstone costs more than an early dungeon pays and less than a late outfit', () => {
  const { base, rarity } = goods.hearthstone
  assert.ok(base * 10 > 28000 && base * 10 < 32000)
  assert.equal(rarity, 4)
  const { inputs, level, j, rank } = plans.hearthstone
  assert.ok(inputs[essences[4]] && inputs.heart)
  assert.ok(level >= gates[4] + 20)
  assert.deepEqual([jobs[j], rank], ['Enchanting', 4])
  const outfit = equipment.map((slot) =>
    Math.min(
      ...formulas
        .filter((f) => f.rank === 4 && goods[f.id].slot === slot)
        .map((f) => goods[f.id].base),
    ),
  )
  const price = (seed) => {
    const s = { ...start(0), seed, lots: [] }
    introduce(s, 'hearthstone')
    return quoteUnits(s, 'hearthstone', 1).total
  }
  for (const seed of Array.from({ length: 200 }, (_, i) => i * 997)) {
    const cost = price(seed)
    assert.ok(cost > dungeons[2].coins, cost)
    assert.ok(cost < 3 * outfit.reduce((a, b) => a + b) * 10, cost)
  }
  assert.ok(worthOf(inputs) < base)
})
// A party with one member of each given class.
function party(...types) {
  const s = start(0)
  s.parties[0] = types.map((type) => ({ type, tier: 1, lv: 10, gear: {} }))
  return s
}
test('equip refuses other classes’ gear and enchants without their item', () => {
  const s = party(...heroes)
  for (const id of gear) {
    s.inv = { [id]: 1 }
    for (const hero of heroes) {
      const m = s.parties[0][hero],
        host = hosts[goods[id].slot]
      equip(s, hero, id)
      const fits = proficient(hero, id) && !host
      assert.equal(m.gear[goods[id].slot], fits ? id : undefined)
      assert.equal(!obstacle(m, id), fits)
      unequip(s, hero, goods[id].slot)
      assert.equal(count(s, id), 1)
    }
  }
  s.inv = { sword_0: 1, staff_1: 1, ember_0: 1 }
  equip(s, 4, 'sword_0')
  assert.deepEqual(s.parties[0][4].gear, {})
  assert.equal(obstacle(s.parties[0][4], 'sword_0'), 'Sword')
  assert.equal(obstacle(s.parties[0][4], 'ember_0'), 'Needs weapon')
})
test('swapping keeps an enchant and removing its item returns both', () => {
  const s = party(0)
  s.inv = { sword_0: 1, axe_1: 1, ember_0: 1 }
  for (const id of ['sword_0', 'ember_0', 'axe_1']) equip(s, 0, id)
  assert.deepEqual(s.parties[0][0].gear, {
    weapon: 'axe_1',
    weaponRune: 'ember_0',
  })
  assert.equal(count(s, 'sword_0'), 1)
  unequip(s, 0, 'weapon')
  assert.deepEqual(s.parties[0][0].gear, {})
  assert.deepEqual(s.inv, { sword_0: 1, axe_1: 1, ember_0: 1 })
})
// Average damage dealt and taken per round by a lone member.
function trial(type, kit, rounds = 400) {
  const s = party(type)
  const m = s.parties[0][0]
  for (const id of kit) {
    add(s, id, 1)
    equip(s, 0, id)
  }
  assert.equal(Object.keys(m.gear).length, kit.length)
  enter(s)
  let dealt = 0,
    taken = 0,
    dodged = 0,
    blows = []
  for (let i = 0; i < rounds; i++) {
    Object.assign(s.fight, { hp: 1e6, max: 1e6, poison: 0, round: 0 })
    Object.assign(m, { hp: 1e6, mana: 0 })
    step(s)
    const { damage, crit, events } = s.fight
    dealt += damage / rounds
    taken += (1e6 - m.hp) / rounds
    dodged += events.some((e) => e.kind === 'dodge')
    if (!crit) blows.push(damage)
  }
  const spread = Math.max(...blows) - Math.min(...blows)
  return { dealt, taken, dodged: dodged / rounds, spread }
}
test('armor, dodge, fire, frost and weapon spread change a fight', () => {
  const bare = trial(0, ['sword_2']),
    armored = trial(0, ['sword_2', 'plate_2']),
    axe = trial(0, ['axe_2'])
  assert.ok(armored.taken < bare.taken * 0.8)
  assert.ok(axe.spread > bare.spread * 2)
  const chilled = trial(0, ['sword_2', 'rime_2'])
  assert.ok(chilled.taken < bare.taken * 0.92)
  const burning = trial(0, ['sword_2', 'ember_2'])
  assert.ok(burning.dealt > bare.dealt + goods.ember_2.stats.fire * 0.7)
  const nimble = trial(5, ['sword_2', 'jerkin_2', 'cap_2'])
  assert.ok(nimble.dodged > bare.dodged + 0.05)
})
test('only classes with mana cast, and mana gear does nothing for the others', () => {
  for (const [hero, { bonus }] of classes.entries()) {
    const m = { type: hero, lv: 5, gear: { back: 'pack_4' } }
    assert.equal(stats(m).mana > 0, bonus.mana > 0)
  }
})
