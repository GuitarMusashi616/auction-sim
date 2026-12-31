// Class levels, and what they open at the trainers: spells, talents and the spells
// a recruit takes along. Nothing here can change during a run.
import { classes } from './items.js'
import { gatesOf, lessonFee, maxRank, spells } from './spells.js'
import { rows, talents, talentsOf } from './talents.js'

export const highest = 20
// Spells and talents hold the rank or points of everything learned. Loadout is what
// the next recruit of the class starts with.
export const novices = () =>
  classes.map(() => ({ xp: 0, spells: {}, talents: {}, loadout: [] }))

// Experience from one level to the next, and in total up to a level.
const step = (level) => 10 * Math.round((20 + 14 * level + 1.6 * level ** 2) / 10)
export const totals = [0, 0]
for (let n = 1; n < highest; n++) totals.push(totals[n] + step(n))
export const classLevel = (s, type) =>
  totals.findLastIndex((n) => (s.mastery?.[type].xp || 0) >= n)
// How far a class is on its way to the next level. Need is 0 at the highest.
export function progress(s, type) {
  const level = classLevel(s, type)
  return {
    level,
    have: s.mastery[type].xp - totals[level],
    need: level < highest ? totals[level + 1] - totals[level] : 0,
  }
}
// What a beaten enemy is worth, by dungeon. Bosses count twice.
const worth = [10, 16, 26, 42, 60, 84]
export const lesson = (d, boss) => worth[d] * (boss ? 2 : 1)
// Every class in the party learns from a beaten enemy, the fallen as well.
export function practice(s, types, amount) {
  if (!s.mastery) return
  for (const type of new Set(types)) {
    const record = s.mastery[type],
      gained = Math.min(amount, totals[highest] - record.xp)
    if (s.fight && gained) {
      s.fight.taught ??= {}
      s.fight.taught[type] ??= { from: classLevel(s, type), xp: 0 }
      s.fight.taught[type].xp += gained
    }
    record.xp += gained
  }
}
// What the classes learned during the run, for the report.
export const taught = (s) =>
  Object.entries(s.fight.taught).map(([type, { from, xp }]) => ({
    type: Number(type),
    xp,
    from,
    to: classLevel(s, Number(type)),
  }))

// What the trainer has to say about a spell: its next rank and why it has to wait.
export function offerOf(s, id) {
  const { type } = spells[id]
  const rank = s.mastery[type].spells[id] || 0
  if (rank === maxRank) return { rank }
  const level = gatesOf(id)[rank]
  return {
    rank,
    level,
    fee: lessonFee(level),
    locked: classLevel(s, type) < level,
  }
}
export function learn(s, id) {
  if (s.fight || !spells[id]) return
  const { rank, fee, locked } = offerOf(s, id)
  if (rank === maxRank || locked || s.gold < fee) return
  s.gold -= fee
  s.mastery[spells[id].type].spells[id] = rank + 1
  brief(s)
  return rank
    ? spells[id].name + ' is now rank ' + (rank + 1) + '.'
    : 'Learned ' + spells[id].name + '.'
}

const spent = (record) => Object.values(record.talents).reduce((a, b) => a + b, 0)
export function pointsOf(s, type) {
  const used = spent(s.mastery[type])
  return { used, left: classLevel(s, type) - 1 - used }
}
// Each point costs a little more than the one before.
export const pointFee = (s, type) => 150 * (pointsOf(s, type).used + 1)
// Why a talent takes no point right now, or undefined when only coins matter.
export function hurdle(s, id) {
  const { type, max, at, needs } = talents[id]
  const { talents: held } = s.mastery[type]
  const { used, left } = pointsOf(s, type)
  if ((held[id] || 0) >= max) return 'Complete'
  if (used < rows[at[0]]) return `Needs ${rows[at[0]]} points in the tree`
  if (needs && (held[needs] || 0) < talents[needs].max)
    return 'Needs all of ' + talents[needs].name
  if (left < 1) return 'No points left'
}
export function spend(s, id) {
  if (s.fight || !talents[id] || hurdle(s, id)) return
  const { type, name } = talents[id],
    fee = pointFee(s, type)
  if (s.gold < fee) return
  s.gold -= fee
  const { talents: held } = s.mastery[type]
  held[id] = (held[id] || 0) + 1
  brief(s)
  return `${name} ${held[id]} of ${talents[id].max}.`
}
// Gives back every point but no coins.
export function reset(s, type) {
  if (s.fight || !spent(s.mastery[type])) return
  s.mastery[type].talents = {}
  brief(s)
  return classes[type].name + ' talents reset.'
}
export const treeOf = (type) =>
  rows.map((open, row) => ({
    open,
    list: talentsOf(type).filter((id) => talents[id].at[0] === row),
  }))

// The recruit's level at which each slot for a spell opens.
export const openings = [1, 8, 15, 25, 31]
export const spellSlots = (m) => openings.filter((lv) => m.lv >= lv).length
// Recruits carry their own copy of what their class has learned, because the fight
// and its playback only see the recruits. Nothing is noted where nothing is learned.
const note = (m, key, value) => {
  if (Object.keys(value).length) m[key] = structuredClone(value)
  else delete m[key]
}
function inform(s, m) {
  const { spells: known, talents: held } = s.mastery[m.type]
  note(m, 'talents', held)
  note(m, 'ranks', known)
  const kept = (m.spells || []).filter((id) => known[id])
  note(m, 'spells', kept.slice(0, spellSlots(m)))
}
export function brief(s) {
  for (const m of s.parties.flat()) inform(s, m)
}
// A new hire takes over the last loadout of the class, as far as the slots go.
export function welcome(s, m) {
  if (!s.mastery) return
  m.spells = s.mastery[m.type].loadout.slice(0, spellSlots(m))
  inform(s, m)
}
const member = (s, i) => (s.fight ? null : s.parties[s.dungeon][i])
// Keeps what a recruit with fewer slots had no room for at the end of the list.
function remember(s, m, gone) {
  const record = s.mastery[m.type],
    now = m.spells || []
  const rest = record.loadout.filter((id) => id !== gone && !now.includes(id))
  record.loadout = [...now, ...rest].slice(0, openings.length)
}
export function ready(s, i, id) {
  const m = member(s, i)
  if (!m || spells[id]?.type !== m.type || !s.mastery[m.type].spells[id]) return
  const list = m.spells || []
  if (list.includes(id) || list.length >= spellSlots(m)) return
  m.spells = [...list, id]
  remember(s, m)
}
export function unready(s, i, id) {
  const m = member(s, i)
  if (!m?.spells?.includes(id)) return
  note(m, 'spells', m.spells.filter((other) => other !== id))
  remember(s, m, id)
}
// Moves a spell one place ahead, so that it is tried earlier.
export function sooner(s, i, id) {
  const list = member(s, i)?.spells,
    at = list?.indexOf(id)
  if (!(at > 0)) return
  ;[list[at - 1], list[at]] = [list[at], list[at - 1]]
  remember(s, member(s, i))
}
