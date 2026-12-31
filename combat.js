import { rand, add, count, log } from './core.js'
import { classes, goods, weapons } from './items.js'
import { dungeons, duties, foeFor, foes, grit, waves } from './dungeons.js'
import { duty, missing, post, stats, team } from './party.js'
import { cooldown, sip } from './supplies.js'
import { spoils } from './loot.js'
import {
  apply,
  breathe,
  calm,
  choose,
  drain,
  fester,
  frailty,
  pay,
  prime,
  recover,
  refill,
  settle,
  soak,
  suffer,
  uplift,
  wane,
  weakness,
} from './casting.js'
import { lesson, practice, taught } from './mastery.js'
import { amountOf, effectsOf } from './spells.js'
import { pointsIn, raised, talentBonus } from './talents.js'

// Class skills. Guard and toxin always work and the others cost mana. Taunt is
// the number of rounds between two taunts, and basic scales the attacks of a
// caster without a spell.
const skills = {
  guard: { taunt: 4, armor: 0.1 },
  heal: { basic: 0.6, amount: 1.5 },
  aim: { basic: 0.85, power: 1.6, crit: 45 },
  shield: { basic: 0.8, power: 1, amount: 1.6 },
  burst: { basic: 0.6, power: 1.7 },
  toxin: { poison: 0.12 },
}
// Healing and shields cause less threat than damage.
const help = 0.2
const skill = (m) => skills[classes[m.type].skill]
export const manaCost = (m) => 3 + Math.round(m.lv * 0.35)
export const alive = (s) => team(s).filter((m) => m.hp > 0)
// The share of poison that lasts into the next round, so stacks level off.
const linger = 0.4
// Enemies grow stronger every round after this one, so no fight can drag on.
const patience = 10
// How far a member must exceed the threat of the one under attack to take over.
const margin = 1.2
// Rounds between two automatic potions, for the whole party together.
const lull = 5

export function enter(s) {
  const party = team(s)
  if (!party.length || s.fight) return
  // Tanks walk in front.
  party.sort((a, b) => (duty(b) === 'tank') - (duty(a) === 'tank'))
  for (const m of party) {
    const { health, mana } = stats(m)
    Object.assign(m, { hp: health, mana, shield: 0, poison: 0, wait: 0 })
    prime(m)
  }
  s.fight = { turn: 0, gold: 0, loot: [], cheer: 0 }
  spawn(s, 0)
}
function spawn(s, wave) {
  const { health, attack } = dungeons[s.dungeon]
  const kind = foeFor(s.dungeon, wave)
  // No two enemies of a kind are equally strong.
  const vigor = 1 + dungeons[s.dungeon].swing * (rand(s) * 2 - 1)
  const hp = Math.round(
    health * foes[kind].health * waves[wave].health * vigor,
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
    auto: 0,
    events: [],
  })
  for (const m of team(s)) Object.assign(m, { threat: 0, taunt: 0 })
  calm(s.fight)
  s.fight.focus = front(s)
}
// Leaves the camp for the next wave.
export function march(s) {
  if (s.fight?.camp) spawn(s, s.fight.wave + 1)
}
function rest(s) {
  Object.assign(s.fight, { camp: true, cheer: 0, fed: false, events: [] })
  calm(s.fight)
  for (const m of team(s)) {
    Object.assign(m, { shield: 0, poison: 0, wait: 0, threat: 0 })
    prime(m)
    refill(m)
  }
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
  if (s.fight.taught) s.report.classes = taught(s)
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
  // The next party finds every role on offer again.
  if (missing(s.offers[s.dungeon]).length) post(s, s.dungeon)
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
//   taunt         i forces the enemy to turn around
//   strike        by attacks for n, with miss, crit, cast, the mana it cost and the
//                 threat by has afterward. A spell adds its id, force and pool what
//                 is left to pay with, and parts the damage of several hits
//   heal, shield  by casts n on i
//   venom         poison takes n from the enemy and left remains
//   hit, crit     the enemy takes n from i, of which a shield absorbs some, and
//                 leaves venom behind. Blow counts its strikes, and sweep marks
//                 one that reaches everybody
//   dodge         i avoids a blow
//   poison        poison takes n from i and left remains
//   focus         the enemy will attack i next
// Spells and talents add these, with the id of the spell where there is one:
//   boon, bane    by gives i, or the enemy, something that lasts for some rounds
//   dot           a wound takes n from the enemy
//   mend          i regains n, over time or from the damage it dealt
//   well          i regains n mana
//   stunned       the enemy loses its turn
const threat = (m) => m.threat || 0
export const menace = (m, n) =>
  (m.threat = Math.round(
    threat(m) +
      n * duties[duty(m)].threat * (1 + talentBonus(m, 'threat') / 100),
  ))
// A tank leads the party into a wave, or else the toughest member.
function front(s) {
  const party = team(s)
  const tough = (m) => (duty(m) === 'tank' ? 1e9 : 0) + stats(m).health
  return party.indexOf(alive(s).reduce((a, b) => (tough(b) > tough(a) ? b : a)))
}
// How close a member is to being attacked, from 0 to 1.
export function pull(party, focus, i) {
  if (i === focus) return 1
  const limit = threat(party[focus] || {}) * margin
  return threat(party[i]) && Math.min(1, threat(party[i]) / (limit || 1))
}
// The enemy stays with one member until another exceeds the margin.
function look(s) {
  const f = s.fight,
    party = team(s)
  const top = alive(s).reduce((a, b) => (threat(b) > threat(a) ? b : a))
  const held = party[f.focus]
  if (f.grip && held?.hp > 0) return
  if (held?.hp > 0 && threat(top) <= threat(held) * margin) return
  f.focus = party.indexOf(top)
  f.events.push({ i: f.focus, kind: 'focus' })
}
// A taunt matches the highest threat and turns the enemy at once.
function taunt(s, m) {
  const f = s.fight
  if (!skill(m).taunt || m.taunt || duty(team(s)[f.focus]) === 'tank') return
  m.taunt = skill(m).taunt
  m.threat = Math.max(...alive(s).map(threat))
  turnTo(s, m)
}
// Turns the enemy at once. By marks a taunt that is a spell.
export function turnTo(s, m, by) {
  const f = s.fight
  f.focus = team(s).indexOf(m)
  const e = { i: f.focus, kind: 'taunt', threat: threat(m) }
  f.events.push(by == null ? e : { ...e, by })
}
// Without a hand to help, one member drinks at a time, the neediest first.
function quench(s, kit) {
  const f = s.fight
  if (s.manual || f.auto) return
  const share = (m) => m.hp / kit.get(m).health
  const hurt = alive(s)
    .filter((m) => share(m) < 0.35)
    .sort((a, b) => share(a) - share(b))
  const spent = alive(s).filter((m) => kit.get(m).mana && m.mana < manaCost(m))
  for (const [slot, list] of Object.entries({ health: hurt, mana: spent }))
    for (const m of list) {
      const drunk = sip(s, m, slot)
      if (!drunk) continue
      f.auto = lull
      f.events.push({ i: team(s).indexOf(m), kind: slot, n: drunk.power })
      return
    }
}
// The attack in every turn. X is a multiple of the member's attack.
function hit(s, m, own, strike, { x, crit = 0, pure = false, times = 1 }) {
  const f = s.fight
  const { spread = 0, venom = 1 } = weapons[goods[m.gear.weapon]?.type] || {}
  const { armor = 0, dodge = 0 } = foes[f.foe]
  if (rand(s) * 100 < dodge) {
    strike.miss = true
    return
  }
  const parts = Array.from({ length: times }, () => {
    const lucky = rand(s) * 100 < own.crit + crit
    const swing = 1 + spread * (rand(s) * 2 - 1)
    const force = own.attack * swing * (lucky ? 2 * (1 + talentBonus(m, 'crush') / 100) : 1) * x
    strike.crit ||= lucky
    // Spells, fire and poison ignore armor.
    return Math.round(force / (1 + (pure ? 0 : armor)) * frailty(f))
  })
  parts[0] += own.fire
  strike.n = parts.reduce((a, b) => a + b)
  if (times > 1) strike.parts = parts
  f.damage += strike.n
  f.crit ||= strike.crit
  let poison = own.attack * (skill(m).poison || 0)
  if (poison)
    poison += Math.max((poison * talentBonus(m, 'skill')) / 100, pointsIn(m, 'skill'))
  const toxin = (own.poison + poison) * venom
  f.venom += toxin
  strike.threat = menace(m, strike.n + toxin / (1 - linger))
  drain(s, m, own, strike)
}
// A learned spell. Those that hit nobody still come with a plain attack.
function conjure(s, m, kit, id) {
  const own = kit.get(m),
    { basic = 1 } = skill(m)
  const cost = pay(m, id)
  taunt(s, m)
  const strike = { by: team(s).indexOf(m), kind: 'strike', n: 0, cast: true, cost, threat: threat(m), spell: id }
  s.fight.events.push(strike)
  const e = effectsOf(id, m.ranks[id]).find((e) => e.do === 'hit')
  hit(s, m, own, strike, e ? { ...e, x: amountOf(m, id, e, own.attack) / own.attack } : { x: basic })
  apply(s, m, kit, id, strike)
  settle(m, strike)
}
// One member's turn. Spells need mana. Heals and shields wait until they help.
function act(s, m, kit) {
  const f = s.fight,
    own = kit.get(m),
    trick = skill(m)
  breathe(m)
  const spell = choose(s, m, kit)
  if (spell) return conjure(s, m, kit, spell)
  const { basic = 1, crit = 0, power = basic, amount } = trick
  const more = 1 + talentBonus(m, 'skill') / 100
  const share = (ally) => ally.hp / kit.get(ally).health
  const weakest = alive(s).sort((a, b) => share(a) - share(b))[0]
  // A shield goes to whoever is about to be attacked, then to the weakest.
  const ward = [team(s)[f.focus], weakest].find((m) => m.hp > 0 && !m.shield)
  const useful =
    trick === skills.heal
      ? share(weakest) < 0.75
      : trick === skills.shield
        ? !!ward
        : own.mana > 0
  const cast = useful && m.mana >= manaCost(m)
  const by = team(s).indexOf(m),
    cost = cast ? manaCost(m) : 0
  m.mana -= cost
  taunt(s, m)
  const strike = { by, kind: 'strike', n: 0, cast, cost, threat: threat(m) }
  f.events.push(strike)
  if (cast && amount) {
    let n = raised(
      own.attack * amount,
      talentBonus(m, 'skill'),
      pointsIn(m, 'skill'),
    )
    const heals = trick === skills.heal,
      ally = heals ? weakest : ward
    if (heals) {
      n = Math.min(n, kit.get(ally).health - ally.hp)
      ally.hp += n
    } else ally.shield = n
    strike.threat = menace(m, n * help)
    f.events.push({
      i: team(s).indexOf(ally),
      kind: classes[m.type].skill,
      n,
      by,
    })
  }
  hit(s, m, own, strike, {
    x: cast ? (amount ? power : power * more) : basic,
    crit: cast ? crit : 0,
    pure: cast && trick === skills.burst,
  })
  settle(m, strike)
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
  const n = Math.max(
    1,
    Math.round(hit * (1 - (skill(m).armor || 0)) * soak(m, own)),
  )
  const absorbed = Math.min(m.shield, n)
  m.shield -= absorbed
  m.hp = Math.max(0, m.hp - n + absorbed)
  const left = Math.round(n * venom)
  m.poison += left
  const kind = lucky ? 'crit' : 'hit'
  const blow = { i, kind, n, absorbed, venom: left, ...manner }
  suffer(m, own, blow)
  f.events.push(blow)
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
  for (const [m, own] of kit) {
    own.attack *= 1 + f.cheer / 100
    uplift(m, own)
  }
  // Older saves have no threat in a fight that already began.
  f.focus ??= front(s)
  quench(s, kit)
  for (const m of alive(s)) act(s, m, kit)
  fester(s)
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
    practice(s, team(s).map((m) => m.type), lesson(s.dungeon, boss))
    return
  }
  const chill = alive(s).reduce((n, m) => n + kit.get(m).frost, 0)
  const cold = (2 * grit(s.dungeon)) / (2 * grit(s.dungeon) + chill)
  const raw =
    f.attack * cold * weakness(f) * 1.1 ** Math.max(0, f.round - patience)
  const { strikes = 1, sweep } = foes[f.foe]
  if (f.dazed) f.events.push({ kind: 'stunned' })
  for (let n = 0; n < (f.dazed ? 0 : strikes); n++) {
    const targets = alive(s)
    if (!targets.length) break
    if (!(team(s)[f.focus].hp > 0)) look(s)
    f.target ??= f.focus
    const wide = !!sweep && f.round % sweep === 0
    for (const m of wide ? targets : [team(s)[f.focus]])
      wound(s, m, raw, kit.get(m), { blow: n, sweep: wide })
  }
  for (const m of alive(s))
    if (m.poison) {
      m.hp = Math.max(0, m.hp - m.poison)
      const n = m.poison
      m.poison = Math.round(n * linger)
      f.events.push({ i: team(s).indexOf(m), kind: 'poison', n, left: m.poison })
    }
  delete f.dazed
  recover(s, kit)
  wane(s)
  f.auto = Math.max(0, (f.auto || 0) - 1)
  for (const m of team(s)) {
    m.wait = Math.max(0, cooldown(m) - 1)
    m.taunt = Math.max(0, (m.taunt || 0) - 1)
  }
  if (alive(s).length) look(s)
  else conclude(s, false)
}
