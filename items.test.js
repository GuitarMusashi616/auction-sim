import test from 'node:test'
import assert from 'node:assert/strict'
import {
  classes,
  equipment,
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
import { add, count, rand } from './core.js'
import { jobs, plans, repair } from './crafts.js'
import {
  dismiss,
  dungeons,
  enter,
  equip,
  hire,
  obstacle,
  recruit,
  stats,
  step,
  unequip,
} from './combat.js'
import {
  capacity,
  counters,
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
          .map(({ id }) => goods[id].type || goods[id].slot),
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
    assert.ok(Object.keys(inputs).every((id) => sold.has(id)))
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
// A party with one member of each given class.
function party(...types) {
  const s = start(0)
  s.team = types.map((type) => ({ type, lv: 10, gear: {} }))
  return s
}
test('equip refuses other classes’ gear and enchants without their item', () => {
  const s = party(...heroes)
  for (const id of gear) {
    s.inv = { [id]: 1 }
    for (const hero of heroes) {
      const m = s.team[hero],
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
  assert.deepEqual(s.team[4].gear, {})
  assert.equal(obstacle(s.team[4], 'sword_0'), 'Sword')
  assert.equal(obstacle(s.team[4], 'ember_0'), 'Needs weapon')
})
test('swapping keeps an enchant and removing its item returns both', () => {
  const s = party(0)
  s.inv = { sword_0: 1, axe_1: 1, ember_0: 1 }
  for (const id of ['sword_0', 'ember_0', 'axe_1']) equip(s, 0, id)
  assert.deepEqual(s.team[0].gear, { weapon: 'axe_1', weaponRune: 'ember_0' })
  assert.equal(count(s, 'sword_0'), 1)
  unequip(s, 0, 'weapon')
  assert.deepEqual(s.team[0].gear, {})
  assert.deepEqual(s.inv, { sword_0: 1, axe_1: 1, ember_0: 1 })
})
test('random equipping, swapping, removal, dismissal and fights conserve every item', () => {
  for (let seed = 1; seed <= 40; seed++) {
    const s = start(0)
    s.seed = seed * 7919
    s.inv = {}
    const pick = (list) => list[Math.floor(rand(s) * list.length)]
    const stock = {}
    for (let i = 0; i < 60; i++) {
      const id = pick(gear)
      add(s, id, 1)
      stock[id] = (stock[id] || 0) + 1
    }
    const total = () => {
      const all = [...s.broken, ...s.team.flatMap((m) => Object.values(m.gear))]
      const sum = {}
      for (const id of all) sum[id] = (sum[id] || 0) + 1
      for (const id of gear) if (s.inv[id]) sum[id] = (sum[id] || 0) + s.inv[id]
      return sum
    }
    for (let i = 0; i < 400; i++) {
      s.gold = 1e6
      const member = Math.floor(rand(s) * 4)
      const roll = rand(s)
      if (roll < 0.1) hire(s, member)
      else if (roll < 0.7) equip(s, member, pick(gear))
      else if (roll < 0.9) unequip(s, member, pick([...equipment, 'name', '']))
      else if (roll < 0.95) dismiss(s, member)
      else if (roll < 0.97) repair(s, false)
      else {
        s.dungeon = Math.floor(rand(s) * dungeons.length)
        enter(s)
        // Equipment is locked in place until the fight is over.
        for (let n = 0; s.fight; n++) {
          assert.ok(n < 500)
          equip(s, member, pick(gear))
          unequip(s, member, pick(equipment))
          dismiss(s, member)
          step(s)
        }
      }
      assert.deepEqual(total(), stock)
      assert.ok(Object.values(s.inv).every((n) => n >= 0))
      for (const { type, gear } of s.team)
        for (const [slot, id] of Object.entries(gear)) {
          assert.equal(goods[id].slot, slot)
          assert.ok(proficient(type, id))
          assert.ok(!hosts[slot] || gear[hosts[slot]])
        }
    }
  }
})
// Average damage taken and dealt per round by a lone member.
function trial(type, kit, rounds = 400) {
  const s = party(type)
  for (const id of kit) {
    add(s, id, 1)
    equip(s, 0, id)
  }
  assert.equal(Object.keys(s.team[0].gear).length, kit.length)
  s.dungeon = 2
  enter(s)
  let dealt = 0,
    taken = 0,
    dodged = 0,
    blows = []
  for (let i = 0; i < rounds; i++) {
    s.fight.hp = s.fight.max = 1e6
    s.fight.poison = 0
    s.team[0].hp = 1e6
    s.team[0].mana = 0
    step(s)
    dealt += s.fight.damage / rounds
    taken += s.fight.hit / rounds
    dodged += !s.fight.hit
    if (!s.fight.crit) blows.push(s.fight.damage)
  }
  const spread = Math.max(...blows) - Math.min(...blows)
  return { dealt, taken, dodged: dodged / rounds, spread }
}
test('armor, dodge, crit, fire, frost and weapon spread change a fight', () => {
  const bare = trial(0, ['sword_2']),
    armored = trial(0, ['sword_2', 'plate_2']),
    axe = trial(0, ['axe_2'])
  assert.ok(armored.taken < bare.taken * 0.85)
  assert.ok(axe.spread > bare.spread * 2)
  const chilled = trial(0, ['sword_2', 'rime_2'])
  assert.ok(chilled.taken < bare.taken * 0.9)
  const burning = trial(0, ['sword_2', 'ember_2'])
  assert.ok(burning.dealt > bare.dealt + goods.ember_2.stats.fire * 0.7)
  const nimble = trial(5, ['sword_2', 'jerkin_2', 'cap_2'])
  assert.ok(nimble.dodged > bare.dodged + 0.05)
  const s = party(5)
  s.inv = { dagger_0: 1, venom_0: 1 }
  equip(s, 0, 'dagger_0')
  equip(s, 0, 'venom_0')
  s.dungeon = 5
  enter(s)
  s.team[0].hp = 1e6
  step(s)
  const stack = goods.venom_0.stats.poison * weapons.dagger.venom
  assert.equal(s.fight.poison, Math.round(stack))
  step(s)
  assert.equal(s.fight.poison, 2 * Math.round(stack))
})
test('only classes with mana cast, and mana gear does nothing for the others', () => {
  for (const [hero, { bonus }] of classes.entries()) {
    const m = { type: hero, lv: 5, gear: { back: 'pack_4' } }
    assert.equal(stats(m).mana > 0, bonus.mana > 0)
  }
})
test('recruits arrive with empty gear and different classes', () => {
  const s = start(0)
  recruit(s)
  assert.equal(new Set(s.offers.map((m) => m.type)).size, 3)
  assert.ok(s.offers.every((m) => !Object.keys(m.gear).length))
})
