import { rand, add, count, log } from './core.js'
import { classes, goods, weapons } from './items.js'
import { dungeons, foeFor, foes, grit, waves } from './dungeons.js'
import { stats, team } from './party.js'
import { sip } from './supplies.js'
import { spoils } from './loot.js'

// Class skills. Guard and toxin always work and the others cost mana. Threat
// draws attacks, and basic scales the attacks of a caster without a spell.
const skills = {
  guard: { threat: 3, armor: 0.2 },
  heal: { basic: 0.6, amount: 0.33 },
  aim: { basic: 0.8, power: 1.5, crit: 30 },
  shield: { basic: 0.8, power: 1, threat: 1.5, amount: 0.8 },
  burst: { basic: 0.6, power: 1.6 },
  toxin: { poison: 0.23 },
}
const skill = (m) => skills[classes[m.type].skill]
export const manaCost = (m) => 3 + Math.round(m.lv * 0.35)
const alive = (s) => team(s).filter((m) => m.hp > 0)
// The share of poison that lasts into the next round, so stacks level off.
const linger = 0.4
// Enemies grow stronger every round after this one, so no fight can drag on.
const patience = 10

export function enter(s) {
  const party = team(s)
  if (!party.length || s.fight) return
  for (const m of party) {
    const { health, mana } = stats(m)
    Object.assign(m, { hp: health, mana, shield: 0, poison: 0, drunk: [] })
  }
  s.fight = { turn: 0, gold: 0, loot: [], cheer: 0 }
  spawn(s, 0)
}
function spawn(s, wave) {
  const { health, attack } = dungeons[s.dungeon]
  const kind = foeFor(s.dungeon, wave)
  // No two enemies of a kind are equally strong.
  const vigor = 1 + dungeons[s.dungeon].swing * (rand(s) * 2 - 1)
  const opening = wave === 0 ? (dungeons[s.dungeon].openingHealth ?? 1) : 1
  const hp = Math.round(
    opening * health * foes[kind].health * waves[wave].health * vigor,
  )
  Object.assign(s.fight, {
    wave,
    foe: kind,
    vigor,
    camp: false,
    hp,
    max: hp,
    attack: attack * foes[kind].attack * waves[wave].attack * vigor,
    poison: 0,
    round: 0,
    damage: 0,
    crit: false,
    target: null,
    events: [],
  })
}
// Leaves the camp for the next wave.
export function march(s) {
  if (s.fight?.camp) spawn(s, s.fight.wave + 1)
}
function rest(s) {
  Object.assign(s.fight, { camp: true, cheer: 0, fed: false, events: [] })
  for (const m of team(s)) Object.assign(m, { shield: 0, poison: 0, drunk: [] })
}
// Every kill pays. Equipment and supplies only come home after a victory or a
// retreat.
function conclude(s, won, fled = false) {
  const { loot, gold, wave } = s.fight
  const party = team(s)
  const gear = party.flatMap((m) => Object.values(m.gear))
  const fallen = party.filter((m) => m.hp <= 0).map((m) => m.type)
  s.report = {
    won,
    dungeon: s.dungeon,
    wave,
    loot,
    gold,
    gear,
    belt: [...s.belt, ...party.flatMap((m) => Object.values(m.potions ?? {}))],
    fallen,
  }
  if (fled) s.report.fled = true
  s.gold += gold
  for (const { id, qty } of loot) add(s, id, qty)
  if (won || fled) {
    for (const id of s.report.belt) add(s, id, 1)
    s.broken.push(...gear)
  }
  if (won) {
    s.cleared = Math.max(s.cleared, s.dungeon + 1)
    s.rerolls[s.dungeon] = 0
  }
  s.belt = []
  s.parties[s.dungeon] = []
  s.fight = null
  const end = won ? ' cleared' : fled ? ' · Retreated' : ' · Party lost'
  log(s, dungeons[s.dungeon].name + end)
}
// A hearthstone brings the party home from a camp with everything it carries. The
// next one only works after half an hour. s.hearth is when that is over.
const cooling = 30 * 60000
export const hearthLeft = (s, now) =>
  Math.min(cooling, Math.max(0, (s.hearth || 0) - now))
export function retreat(s, now) {
  if (!s.fight?.camp || !count(s, 'hearthstone') || hearthLeft(s, now)) return
  add(s, 'hearthstone', -1)
  s.hearth = now + cooling
  conclude(s, false, true)
}
// Every round leaves a list of events in the order they happened, which the scene
// plays back. By is the member who acts and i the member it happens to:
//   health, mana  i drinks a potion worth n
//   strike        by attacks for n, with miss, crit, cast and the mana it cost
//   heal, shield  by casts n on i
//   venom         poison takes n from the enemy and left remains
//   hit, crit     the enemy takes n from i, of which a shield absorbs some, and
//                 leaves venom behind. Blow counts its strikes, and sweep marks
//                 one that reaches everybody
//   dodge         i avoids a blow
//   poison        poison takes n from i and left remains
// One member's turn. Spells need mana. Heals and shields wait until they help.
function act(s, m, kit) {
  const f = s.fight,
    own = kit.get(m),
    trick = skill(m)
  const { basic = 1, crit = 0, power = basic, amount, poison = 0 } = trick
  const { spread = 0, venom = 1 } = weapons[goods[m.gear.weapon]?.type] || {}
  const { armor = 0, dodge = 0 } = foes[f.foe]
  const share = (ally) => ally.hp / kit.get(ally).health
  const weakest = alive(s).sort((a, b) => share(a) - share(b))[0]
  const useful =
    trick === skills.heal
      ? share(weakest) < 0.75
      : trick === skills.shield
        ? !weakest.shield
        : own.mana > 0
  const cast = useful && m.mana >= manaCost(m)
  const by = team(s).indexOf(m),
    cost = cast ? manaCost(m) : 0
  m.mana -= cost
  const strike = { by, kind: 'strike', n: 0, cast, cost }
  f.events.push(strike)
  if (cast && amount) {
    let n = Math.round(own.attack * amount)
    if (trick === skills.heal) {
      n = Math.min(n, kit.get(weakest).health - weakest.hp)
      weakest.hp += n
    } else weakest.shield = n
    f.events.push({
      i: team(s).indexOf(weakest),
      kind: classes[m.type].skill,
      n,
      by,
    })
  }
  if (rand(s) * 100 < dodge) {
    strike.miss = true
    return
  }
  const spell = cast && trick === skills.burst
  const lucky = rand(s) * 100 < own.crit + (cast ? crit : 0)
  const swing = 1 + spread * (rand(s) * 2 - 1)
  const force = own.attack * swing * (lucky ? 2 : 1) * (cast ? power : basic)
  // Spells, fire and poison ignore armor.
  strike.n = Math.round(force / (1 + (spell ? 0 : armor))) + own.fire
  strike.crit = lucky
  f.damage += strike.n
  f.crit ||= lucky
  f.venom += (own.poison + own.attack * poison) * venom
}
function wound(s, m, raw, own, manner) {
  const f = s.fight,
    { crit = 8, venom = 0 } = foes[f.foe]
  const i = team(s).indexOf(m)
  if (rand(s) * 100 < Math.min(50, own.dodge))
    return f.events.push({ i, kind: 'dodge', ...manner })
  const lucky = rand(s) * 100 < crit
  const scale = grit(s.dungeon)
  const hit =
    (raw * (0.8 + rand(s) * 0.4) * (lucky ? 2 : 1) * scale) /
    (scale + own.armor)
  const n = Math.max(1, Math.round(hit * (1 - (skill(m).armor || 0))))
  const absorbed = Math.min(m.shield, n)
  m.shield -= absorbed
  m.hp = Math.max(0, m.hp - n + absorbed)
  const left = Math.round(n * venom)
  m.poison += left
  const kind = lucky ? 'crit' : 'hit'
  f.events.push({ i, kind, n, absorbed, venom: left, ...manner })
}
// A threatening member is hit more often.
function aim(s, targets) {
  const threat = (m) => skill(m).threat || 1
  let roll = rand(s) * targets.reduce((n, m) => n + threat(m), 0)
  return targets.find((m) => (roll -= threat(m)) < 0) || targets[0]
}
// One round. The party acts first, then the enemy strikes back.
export function step(s) {
  const f = s.fight
  if (!f || f.camp) return
  if (f.hp <= 0) return f.wave === 3 ? conclude(s, true) : rest(s)
  f.turn++
  f.round++
  Object.assign(f, {
    damage: 0,
    venom: 0,
    crit: false,
    target: null,
    events: [],
  })
  const kit = new Map(team(s).map((m) => [m, stats(m)]))
  for (const own of kit.values()) own.attack *= 1 + f.cheer / 100
  for (const m of alive(s)) {
    const { health, mana } = kit.get(m)
    const drinks = s.manual
      ? []
      : [
          m.hp < health * 0.4 && 'health',
          mana && m.mana < manaCost(m) && 'mana',
        ]
    for (const slot of drinks) {
      const drunk = slot && sip(s, m, slot)
      if (drunk)
        f.events.push({ i: team(s).indexOf(m), kind: slot, n: drunk.power })
    }
    act(s, m, kit)
  }
  f.damage += f.poison
  const left = Math.round(f.poison * linger + f.venom)
  if (f.poison || left) f.events.push({ kind: 'venom', n: f.poison, left })
  f.poison = left
  f.hp = f.hp > f.damage ? f.hp - f.damage : 0
  if (!f.hp) {
    const boss = f.wave === 3
    f.loot.push(...spoils(s, boss))
    f.gold += Math.round(
      dungeons[s.dungeon].coins * [0.4, 0.2, 0.2, 0.2][f.wave],
    )
    return
  }
  const chill = alive(s).reduce((n, m) => n + kit.get(m).frost, 0)
  const cold = (2 * grit(s.dungeon)) / (2 * grit(s.dungeon) + chill)
  const raw = f.attack * cold * 1.1 ** Math.max(0, f.round - patience)
  const { strikes = 1, sweep } = foes[f.foe]
  for (let n = 0; n < strikes; n++) {
    const targets = alive(s)
    if (!targets.length) break
    const target = aim(s, targets)
    f.target ??= team(s).indexOf(target)
    const wide = !!sweep && f.round % sweep === 0
    for (const m of wide ? targets : [target])
      wound(s, m, raw, kit.get(m), { blow: n, sweep: wide })
  }
  for (const m of alive(s))
    if (m.poison) {
      m.hp = Math.max(0, m.hp - m.poison)
      const n = m.poison
      m.poison = Math.round(n * linger)
      f.events.push({ i: team(s).indexOf(m), kind: 'poison', n, left: m.poison })
    }
  if (!alive(s).length) conclude(s, false)
}
