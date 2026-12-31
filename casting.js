// What spells and talents do in a fight. Combat.js runs the round and asks here
// which spell a recruit uses. Recruits without either never touch any of this.
//   m.force   rage or energy, for classes that use them
//   m.rests   rounds until each spell is ready again
//   m.boons   what helps a member for some rounds, and f.banes what ails the enemy
//   f.grip    who the enemy is forced to attack, f.dazed whether it loses its turn
//             and f.steady how long it cannot lose another one
import { foes } from './dungeons.js'
import { duty, stats, team } from './party.js'
import { alive, manaCost, menace, pull, turnTo } from './combat.js'
import { amountOf, costOf, effectsOf, resourceOf, spells, waitOf } from './spells.js'
import { pointsIn, talentBonus } from './talents.js'

export const full = 100
// Rage for an attack and for a blow taken, with more for a hard one.
const anger = { strike: 10, hit: 6, pain: 40 }
// Energy that returns each round.
const breath = 25
// Rounds an enemy cannot be stunned again.
const wary = 5
// Healing and shields cause less threat than damage.
const help = 0.2

// Fresh for a wave: no rage, all energy, every spell ready.
export function prime(m) {
  delete m.boons
  if (!m.spells?.length) return
  m.rests = {}
  if (resourceOf(m) === 'rage') m.force = 0
  if (resourceOf(m) === 'energy') m.force = full
}
export function calm(f) {
  for (const key of ['banes', 'grip', 'dazed', 'steady']) delete f[key]
}
const boost = (m, n) => (m.force = Math.min(full, Math.round(m.force + n)))
function vent(m, n) {
  if (m.force == null || resourceOf(m) !== 'rage') return
  boost(m, n * (1 + talentBonus(m, 'fury') / 100))
}
// What comes back by itself at the start of a turn.
export function breathe(m) {
  if (m.force != null && resourceOf(m) === 'energy')
    boost(m, breath + talentBonus(m, 'breath'))
}
// What a camp gives back to those who have the talent for it.
export function refill(m) {
  const { mana } = stats(m)
  const n = Math.max(Math.round((mana * talentBonus(m, 'flow')) / 100), pointsIn(m, 'flow'))
  if (m.hp > 0) m.mana = Math.min(mana, m.mana + n)
}
// Boons change the stats of a round, and at once when they are new.
function lift(own, { do: what, n }) {
  if (what === 'rally') own.attack *= 1 + n / 100
  if (what === 'keen') own.crit += n
  if (what === 'evade') own.dodge += n
}
export function uplift(m, own) {
  for (const boon of m.boons || []) lift(own, boon)
}
const sum = (list, what) =>
  (list || []).reduce((n, e) => n + (e.do === what ? e.n : 0), 0)
// Everything that softens a blow, as the share that gets through.
export const soak = (m, own) =>
  (1 - sum(m.boons, 'wall') / 100) *
  (1 - talentBonus(m, 'guard') / 100) *
  (m.hp < own.health * 0.35 ? 1 - talentBonus(m, 'grit') / 100 : 1)
// Of several spells that weaken or expose the enemy only the strongest counts.
const most = (list, what) =>
  (list || []).reduce((n, e) => (e.do === what ? Math.max(n, e.n) : n), 0)
export const frailty = (f) => 1 + most(f.banes, 'expose') / 100
export const weakness = (f) => 1 - most(f.banes, 'weaken') / 100
// Adds the state after a turn to its strike, for the screen.
export function settle(m, strike) {
  vent(m, strike.crit ? anger.strike * 1.5 : anger.strike)
  if (m.force != null) strike.force = m.force
  if (m.talents || m.spells) strike.pool = m.mana
}
export function suffer(m, own, blow) {
  if (m.force == null) return
  vent(m, anger.hit + (anger.pain * blow.n) / own.health)
  blow.force = m.force
}

const active = (list, id) => list?.some((e) => e.spell === id)
// Who a spell is for.
function audience(s, m, kit, e) {
  const share = (ally) => ally.hp / kit.get(ally).health
  if (e.all) return alive(s)
  if (e.self) return [m]
  const weakest = alive(s).sort((a, b) => share(a) - share(b))[0]
  if (e.do !== 'shield') return [weakest]
  // Like the paladin's own shield, first for whoever is about to be attacked.
  const next = [team(s)[s.fight.focus], weakest].find((m) => m.hp > 0 && !m.shield)
  return next ? [next] : []
}
// Whether the first effect of a spell helps right now.
function useful(s, m, kit, id, e) {
  const f = s.fight,
    left = f.hp - f.damage,
    own = kit.get(m)
  const share = (ally) => ally.hp / kit.get(ally).health
  const hunted = team(s)[f.focus] === m
  // Nothing that needs time is worth it on an enemy that falls at once.
  const lasts = left > own.attack * 3
  if (left <= 0 && !['heal', 'hot'].includes(e.do)) return false
  if (e.do === 'hit') return !e.below || left / f.max < e.below
  if (e.do === 'dot') return lasts && !active(f.banes, id)
  if (e.do === 'weaken') return lasts && most(f.banes, 'weaken') < e.n
  if (e.do === 'expose') return lasts && most(f.banes, 'expose') < e.n
  if (e.do === 'stun') return lasts && !f.steady && !f.dazed
  if (e.do === 'rally' || e.do === 'keen') return lasts && !active(m.boons, id)
  if (e.do === 'wall') return hunted && lasts && !active(m.boons, id)
  if (e.do === 'mana') return m.mana < own.mana * 0.55
  if (e.do === 'taunt')
    return (
      !hunted ||
      team(s).some((ally, i) => ally !== m && ally.hp > 0 && pull(team(s), f.focus, i) > 0.7)
    )
  if (e.do === 'fade')
    return (
      (hunted && alive(s).length > 1) ||
      pull(team(s), f.focus, team(s).indexOf(m)) > 0.7 ||
      !!foes[f.foe].sweep
    )
  const list = audience(s, m, kit, e)
  if (e.do === 'hot')
    return list.filter((ally) => share(ally) < 0.9 && !active(ally.boons, id)).length > (e.all ? 1 : 0)
  if (e.do === 'shield')
    return e.all
      ? !team(s)[f.focus].shield && (!!foes[f.foe].sweep || share(team(s)[f.focus]) < 0.8)
      : e.self
        ? !m.shield && (hunted || !!foes[f.foe].sweep)
        : list.length > 0
  // One heal for everybody has to be needed by more than one.
  return e.all
    ? list.filter((ally) => share(ally) < 0.8).length > 1
    : share(list[0]) < (e.below ?? 0.7)
}
// The first spell in the order of the slots that is ready, paid for and of use.
// A healer looks after the badly hurt before anything else.
export function choose(s, m, kit) {
  const purse = m.force ?? m.mana
  const urgent =
    duty(m) === 'healer' && alive(s).some((ally) => ally.hp < kit.get(ally).health * 0.6)
  return (m.spells || []).find(
    (id) =>
      !m.rests?.[id] &&
      purse >= costOf(m, id, manaCost(m)) &&
      (!urgent || spells[id].effects[0].do === 'heal') &&
      useful(s, m, kit, id, effectsOf(id, m.ranks[id])[0]),
  )
}
export function pay(m, id) {
  const cost = costOf(m, id, manaCost(m))
  if (m.force == null) m.mana -= cost
  else m.force -= cost
  m.rests ??= {}
  // The turn after a spell belongs to the class skill or the weapon.
  for (const other of m.spells) m.rests[other] = Math.max(2, m.rests[other] || 0)
  m.rests[id] = waitOf(m, id)
  return cost
}
// Everything a spell does besides hitting. Events follow the strike they belong to.
export function apply(s, m, kit, id, strike) {
  const f = s.fight,
    own = kit.get(m),
    by = team(s).indexOf(m)
  const say = (kind, e) => f.events.push({ kind, by, ...e })
  const points = (e) => amountOf(m, id, e, own.attack)
  const bane = (e, n) => {
    if (strike.miss) return
    f.banes ??= []
    f.banes.push({ do: e.do, spell: id, n, rounds: e.rounds, by })
    say('bane', { spell: id, do: e.do, n, rounds: e.rounds })
  }
  const boon = (ally, e, n) => {
    ally.boons ??= []
    ally.boons.push({ do: e.do, spell: id, n, rounds: e.rounds, by })
    lift(kit.get(ally), e)
    say('boon', { i: team(s).indexOf(ally), spell: id, do: e.do, n, rounds: e.rounds })
  }
  for (const e of effectsOf(id, m.ranks[id])) {
    if (e.do === 'dot') bane(e, points(e))
    if (e.do === 'weaken' || e.do === 'expose') bane(e, e.n)
    if (e.do === 'stun' && !strike.miss) {
      f.dazed = true
      f.steady = wary + 1
      say('bane', { spell: id, do: 'stun', rounds: 1 })
    }
    if (e.do === 'taunt') {
      turnTo(s, m, by)
      f.grip = { i: by, rounds: e.rounds }
      strike.threat = m.threat
    }
    if (['wall', 'evade', 'keen'].includes(e.do)) boon(m, e, e.n)
    if (e.do === 'rally') for (const ally of e.all ? alive(s) : [m]) boon(ally, e, e.n)
    if (e.do === 'hot') for (const ally of audience(s, m, kit, e)) boon(ally, e, points(e))
    if (e.do === 'fade') strike.threat = m.threat = Math.round((m.threat || 0) * (1 - e.n / 100))
    if (e.do === 'mana') {
      const n = Math.min(own.mana - m.mana, Math.round((own.mana * e.n) / 100))
      m.mana += n
      say('well', { i: by, n })
    }
    if (e.do !== 'heal' && e.do !== 'shield') continue
    for (const ally of audience(s, m, kit, e)) {
      const i = team(s).indexOf(ally)
      const n =
        e.do === 'heal'
          ? Math.min(points(e), kit.get(ally).health - ally.hp)
          : Math.max(points(e), ally.shield)
      if (e.do === 'heal') ally.hp += n
      else ally.shield = n
      if (!n) continue
      strike.threat = menace(m, n * help)
      say(e.do, { i, n })
    }
  }
}
// Some of the damage comes back as health.
export function drain(s, m, own, strike) {
  const n = Math.min(
    own.health - m.hp,
    Math.round((strike.n * talentBonus(m, 'drain')) / 100),
  )
  if (!(n > 0)) return
  m.hp += n
  const by = team(s).indexOf(m)
  s.fight.events.push({ kind: 'mend', i: by, by, n })
}
// Wounds that keep working on the enemy after the party has acted.
export function fester(s) {
  const f = s.fight
  for (const { do: what, n, by, spell, rounds } of f.banes || []) {
    if (what !== 'dot') continue
    const m = team(s)[by],
      dealt = Math.round(n * frailty(f))
    f.damage += dealt
    f.events.push({ kind: 'dot', by, spell, n: dealt, left: rounds - 1, threat: menace(m, dealt) })
  }
}
// Healing over time, for whoever still stands at the end of the round.
export function recover(s, kit) {
  for (const m of alive(s))
    for (const { do: what, n, by, spell } of m.boons || []) {
      const healed = what === 'hot' ? Math.min(n, kit.get(m).health - m.hp) : 0
      if (!(healed > 0)) continue
      m.hp += healed
      s.fight.events.push({
        kind: 'mend',
        i: team(s).indexOf(m),
        by,
        spell,
        n: healed,
        threat: menace(team(s)[by], healed * help),
      })
    }
}
const age = (list) =>
  list?.map((e) => ({ ...e, rounds: e.rounds - 1 })).filter((e) => e.rounds > 0)
export function wane(s) {
  const f = s.fight
  if (f.banes) f.banes = age(f.banes)
  if (f.steady) f.steady--
  if (f.grip && --f.grip.rounds < 1) delete f.grip
  for (const m of team(s)) {
    if (m.boons) m.boons = age(m.boons)
    for (const id in m.rests || {}) if (m.rests[id]) m.rests[id]--
  }
}
