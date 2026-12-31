// Turns the events of a finished round into a timeline that the health panels and
// the 3D scene both follow. The rules are always one step ahead of the screen, so
// nothing here can change a result.
import { classes, goods, weapons } from './items.js'
import { foes } from './dungeons.js'
import { stats } from './party.js'
// What is on screen right now. Show is a round being played back, trip a walk
// through the portal, and gifts are potions the player just handed out. Dusk is set
// when a scene ended in the dark, so that the next one starts there.
export const live = { show: null, trip: null, gifts: [], dusk: false }
const now = () => performance.now() / 1000
// Seconds since the start, at a pace that may change along the way.
export function clock(rate = 1) {
  let from = now(),
    done = 0
  return {
    get t() {
      return done + (now() - from) * rate
    },
    get rate() {
      return rate
    },
    pace(next) {
      if (next === rate) return
      done = this.t
      from = now()
      rate = next
    },
    skip(t) {
      done = Math.max(done, t)
      from = now()
    },
  }
}
// Seconds each kind of turn takes, and when its blows land.
const turns = {
  leap: { time: 0.9, hits: [0.48] },
  storm: { time: 0.9, hits: [0.42], help: 0.56 },
  pierce: { time: 0.9, hits: [0.54] },
  hammer: { time: 0.9, hits: [0.52], help: 0.62 },
  fireball: { time: 0.9, hits: [0.56] },
  vanish: { time: 0.9, hits: [0.44, 0.58] },
  // Without a skill a hero only uses the weapon.
  swing: { time: 0.72, hits: [0.36] },
  stab: { time: 0.66, hits: [0.32] },
  shoot: { time: 0.7, hits: [0.4] },
  zap: { time: 0.7, hits: [0.4] },
  punch: { time: 0.66, hits: [0.32] },
  // Spells that hit more than once, and what falls from the sky.
  volley: { time: 0.9, hits: [0.34, 0.62] },
  flurry: { time: 0.8, hits: [0.26, 0.5] },
  stars: { time: 0.9, hits: [0.4, 0.53, 0.66] },
  comet: { time: 0.9, hits: [0.6] },
  // Monsters.
  strike: { time: 0.8, hits: [0.38] },
  double: { time: 0.8, hits: [0.26, 0.52] },
  sweep: { time: 0.8, hits: [0.42] },
}
const skills = ['leap', 'storm', 'pierce', 'hammer', 'fireball', 'vanish']
const basics = {
  sword: 'swing',
  axe: 'swing',
  mace: 'swing',
  dagger: 'stab',
  bow: 'shoot',
  gun: 'shoot',
  staff: 'zap',
  wand: 'zap',
}
// Spells that need more than the usual attack. The others add their effects from
// charms.js to it.
const forms = {
  finish: 'leap',
  tide: 'storm',
  twin: 'volley',
  seeker: 'pierce',
  rebuke: 'hammer',
  toll: 'hammer',
  hallow: 'hammer',
  cinder: 'fireball',
  stars: 'stars',
  comet: 'comet',
  cuts: 'flurry',
  smoke: 'vanish',
  throat: 'vanish',
}
// Warriors and rogues have no spell to cast. Their move marks a critical hit.
const special = (type, { cast, crit }) =>
  cast || (crit && !classes[type].bonus.mana)
// How long a fall is watched before anything else happens.
const fall = 1.15
const defeat = 1.7
// Before is the fight and the party as they were, after what became of them.
export function perform(before, after) {
  const { fight, party } = structuredClone(before)
  const { events } = after.fight
  const beats = [],
    cues = []
  const cue = (at, e, more) => cues.push({ at, ...e, ...more })
  let t = 0,
    // When the monster falls, if it does.
    end = null,
    left = fight.hp
  const doomed = !(after.fight.hp > 0)
  const strikes = events.filter((e) => e.kind === 'strike')
  // Drinks and taunts that come before the next strike.
  let early = []
  for (const [k, e] of events.entries()) {
    if (['health', 'mana', 'taunt'].includes(e.kind) && e.by == null) early.push(e)
    if (e.kind !== 'strike') continue
    const m = party[e.by]
    // What the turn does for allies, to the enemy or back to the attacker.
    const helps = []
    for (let j = k + 1; events[j]?.by === e.by; j++)
      if (['strike', 'dot'].includes(events[j].kind)) break
      else helps.push(events[j])
    const spend = { kind: 'spend', i: e.by, n: e.cost, threat: e.threat, spell: e.spell, force: e.force, pool: e.pool }
    if (end != null) {
      // The monster is down. Whatever else the rules did shows as it falls.
      const late = [...early, ...helps]
      late.forEach((e, j) => cue(end + 0.3 + 0.15 * j, e))
      cue(end + 0.8, spend)
      early = []
      continue
    }
    const type = goods[m.gear.weapon]?.type
    const skill = special(m.type, e)
    const plain = basics[type] || 'punch'
    const move = e.spell ? forms[e.spell] || plain : skill ? skills[m.type] : plain
    const { time, hits, help: when = hits[0] } = turns[move]
    const beat = {
      by: e.by,
      start: t,
      time,
      move,
      skill,
      hits: hits.map((h) => t + h),
      miss: !!e.miss,
      crit: !!e.crit,
      ranged: !!weapons[type]?.ranged,
      spell: e.spell,
      // Several at once follow each other closely.
      helps: helps.map((e, j) => ({ ...e, at: t + when + 0.05 * j })),
    }
    beats.push(beat)
    early.forEach((e, j) => cue(t + 0.04 + 0.12 * j, e))
    early = []
    cue(t + 0.24, spend)
    for (const e of beat.helps) cue(e.at, e)
    // A move with two cuts deals its damage in two parts.
    let rest = e.n
    beat.hits.forEach((at, j) => {
      const last = j === hits.length - 1
      const n = last ? rest : (e.parts?.length === hits.length ? e.parts[j] : Math.round(e.n * 0.45))
      rest -= n
      if (!e.miss || last) cue(at, e, { n, foe: true })
      left -= n
      if (end == null && !(left > 0)) end = at
    })
    t += time
  }
  const venom = events.find((e) => e.kind === 'venom')
  if (venom && end == null) {
    const at = Math.max(0, t - 0.06)
    cue(at, venom, { foe: true })
    if (!(left - venom.n > 0) && venom.n) end = at
  }
  for (const [j, e] of events.filter((e) => e.kind === 'dot').entries()) {
    const at = Math.max(0, t - 0.06 + 0.04 * j)
    // The threat still counts when the wound itself comes too late.
    if (end != null) cue(end + 0.9, e, { n: 0 })
    else {
      cue(at, e, { foe: true })
      left -= e.n
      if (!(left > 0)) end = at
    }
  }
  if (doomed) {
    end ??= t
    // A blow that kills early still gets its whole swing.
    const { start = 0, time = 0 } = beats.at(-1) || {}
    return finish(Math.max(end + fall, start + time), 'win')
  }
  // The monster's turn.
  const blows = events.filter((e) => ['hit', 'crit', 'dodge'].includes(e.kind))
  const { strikes: count = 1 } = foes[fight.foe]
  const wide = blows.some((e) => e.sweep)
  const move = wide ? 'sweep' : count > 1 ? 'double' : 'strike'
  const { time, hits } = turns[move]
  const beat = {
    foe: true,
    start: t,
    time,
    move,
    kind: fight.foe,
    hits: hits.map((h) => t + h),
    targets: hits.map((_, k) => blows.filter((e) => e.blow === k).map((e) => e.i)),
    crit: blows.some((e) => e.kind === 'crit'),
    dodges: blows.filter((e) => e.kind === 'dodge').map((e) => [e.blow, e.i]),
  }
  if (blows.length) beats.push(beat)
  for (const e of events.filter((e) => e.kind === 'stunned')) cue(t + 0.1, e)
  // A blast rolls over the party from front to back.
  for (const e of blows) cue(beat.hits[e.blow] + (wide ? 0.05 * e.i : 0), e)
  for (const e of events.filter((e) => e.kind === 'poison'))
    cue(t + time - 0.12 + 0.05 * e.i, e)
  for (const e of events.filter((e) => e.kind === 'mend' && e.spell))
    // Always after the poison of the same member.
    cue(t + time - 0.11 + 0.05 * e.i, e)
  t += time
  for (const e of events.filter((e) => e.kind === 'focus')) cue(t, e)
  const wiped = after.party.every((m) => !(m.hp > 0))
  return finish(wiped ? t + defeat : t, wiped ? 'loss' : null)

  function finish(time, outcome) {
    // Equal times keep the order of the rules.
    cues.sort((a, b) => a.at - b.at)
    // Marks the blow that brings a member down, so the scene can prepare for it.
    const trial = structuredClone({ fight, party })
    for (const e of cues) {
      const stood = trial.party[e.i]?.hp > 0
      tell(trial, e)
      if (stood && !(trial.party[e.i].hp > 0)) e.fatal = true
    }
    return {
      fight,
      party,
      beats,
      cues,
      time,
      outcome,
      end,
      clock: clock(),
      told: 0,
    }
  }
}
// Applies one cue to the copy of the fight on screen.
export function tell(show, e) {
  const { fight, party } = show
  const m = party[e.i]
  const total = m && stats(m)
  if (e.foe) fight.hp = Math.max(0, fight.hp - e.n) || 0
  if (e.kind === 'venom') fight.poison = e.left
  if (e.kind === 'spend') m.mana = e.pool ?? m.mana - e.n
  if (m && e.force != null) m.force = e.force
  if (e.kind === 'spend' || e.kind === 'taunt') m.threat = e.threat
  if (e.kind === 'focus' || e.kind === 'taunt') fight.focus = e.i
  if (e.by != null && e.threat != null && party[e.by]) party[e.by].threat = e.threat
  if (e.kind === 'boon') m.boons = [...(m.boons || []), e]
  if (e.kind === 'bane') fight.banes = [...(fight.banes || []), e]
  if (['health', 'heal', 'mend'].includes(e.kind))
    m.hp = Math.min(total.health, m.hp + e.n)
  if (e.kind === 'mana') m.mana = Math.min(total.mana, m.mana + e.n)
  if (e.kind === 'shield') m.shield = e.n
  if (e.kind === 'hit' || e.kind === 'crit' || e.kind === 'poison') {
    const { absorbed = 0 } = e
    m.shield -= absorbed
    m.hp = Math.max(0, m.hp - e.n + absorbed)
    m.poison = e.kind === 'poison' ? e.left : m.poison + e.venom
  }
}
// Tells everything that is due and returns it.
export function advance(show, t = show.clock.t) {
  const from = show.told
  while (show.cues[show.told]?.at <= t) tell(show, show.cues[show.told++])
  return show.cues.slice(from, show.told)
}
// The seconds until something has to happen.
export const wait = (show) => {
  const { t, rate } = show.clock
  return Math.max(0, (show.cues[show.told]?.at ?? show.time) - t) / rate
}
export const over = (show) => show.clock.t >= show.time
