// Plays sounds and music. It watches the clicks, the fight on screen and the current
// place by itself, and sounds.js says what belongs to what. Without audio in the
// browser nothing here does anything.
import { handheld } from './device.js'
import { live } from './playback.js'
import { view } from './scene.js'
import { plans } from './crafts.js'
import {
  ambience,
  click,
  effects,
  everyday,
  file,
  kit,
  lead,
  music,
  score,
  setting,
  track,
} from './sounds.js'
const key = 'ember-exchange-sound'
// The player's choice, with volumes from 0 to 1.
export const volume = { music: 0.6, effects: 0.8, mute: false }
try {
  const saved = JSON.parse(localStorage.getItem(key))
  for (const id of ['music', 'effects'])
    if (saved?.[id] >= 0 && saved[id] <= 1) volume[id] = saved[id]
  volume.mute = !!saved?.mute
} catch {}
let ctx, main, buses
const audible = (id) => (volume.mute ? 0 : volume[id])
export function setVolume(id, value) {
  volume[id] = value
  try {
    localStorage.setItem(key, JSON.stringify(volume))
  } catch {}
  if (!ctx) return
  // Loudness follows the square of the slider more closely than the slider itself.
  for (const [id, bus] of Object.entries(buses))
    bus.gain.setTargetAtTime(audible(id) ** 2, ctx.currentTime, 0.04)
}
// Browsers allow sound only after a gesture, so nothing is made before the first.
function wake() {
  if (navigator.userActivation && !navigator.userActivation.isActive) return
  try {
    if (!ctx) build()
    if (ctx.state !== 'running' && !document.hidden) ctx.resume().catch(() => {})
  } catch {
    ctx = null
  }
}
for (const name of ['pointerdown', 'pointerup', 'touchend', 'keydown', 'click'])
  addEventListener(name, wake, true)
function build() {
  const Context = window.AudioContext || window.webkitAudioContext
  if (!Context) return
  // Phones on silent stay silent, and other apps may go on playing.
  if (handheld && navigator.audioSession)
    try {
      navigator.audioSession.type = 'ambient'
    } catch {}
  const made = new Context()
  // Calls and the lock screen interrupt the sound. The next touch wakes it, and what
  // happened in between is not told afterwards.
  made.onstatechange = () => {
    if (made.state === 'running') return
    before = null
    crossing = 0
  }
  // Catches the peaks when many sounds fall together.
  main = made.createDynamicsCompressor()
  main.threshold.value = -8
  main.ratio.value = 12
  main.attack.value = 0.002
  main.release.value = 0.15
  main.connect(made.destination)
  buses = {}
  for (const id of ['music', 'effects']) {
    buses[id] = made.createGain()
    buses[id].gain.value = audible(id) ** 2
    buses[id].connect(main)
  }
  ctx = made
  prepare()
}
document.addEventListener('visibilitychange', () => {
  if (!ctx) return
  if (document.hidden) ctx.suspend().catch(() => {})
  else ctx.resume().catch(() => {})
  // What happened out of sight is not told afterwards.
  before = null
  crossing = 0
})
// A minute of music takes 23 MB once decoded, which is a lot for a phone. At half the
// rate it takes half, and small speakers lose little. Loops stay without a gap, unlike
// those of an audio element.
const long = /\/(music|ambience)\//
let coarse
function decoder(path) {
  if (!handheld || !long.test(path)) return ctx
  try {
    return (coarse ||= new OfflineAudioContext(2, 1, 24000))
  } catch {
    return ctx
  }
}
// Files, decoded once. A file that fails is tried again the next time.
const buffers = new Map()
function fetched(path) {
  if (!buffers.has(path))
    buffers.set(
      path,
      fetch(path)
        .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(Error(r.status))))
        .then((data) => new Promise((yes, no) => decoder(path).decodeAudioData(data, yes, no)))
        .then((buffer) => (buffers.set(path, buffer), buffer))
        .catch(() => (buffers.delete(path), null)),
    )
  return buffers.get(path)
}
const files = (name) =>
  Array.from({ length: effects[name][0] }, (_, k) => file(name, k))
const warm = (names) => {
  if (ctx && audible('effects')) names.flatMap(files).forEach(fetched)
}
// One after the other, so that the music does not have to wait.
async function prepare() {
  for (const path of everyday.flatMap(files)) await fetched(path)
}
// Effects. At most this many sound at once, and the same one not twice in a moment.
const crowd = 16
const playing = new Set()
const recent = new Map()
const now = () => performance.now() / 1000
function start(buffer, name, { wait, rate, gain, side }) {
  if (playing.size >= crowd) return
  const source = ctx.createBufferSource(),
    level = ctx.createGain()
  source.buffer = buffer
  // No two swings sound quite the same.
  source.playbackRate.value = rate * (0.95 + 0.1 * Math.random())
  level.gain.value = effects[name][1] * gain * (0.85 + 0.3 * Math.random())
  source.connect(level)
  let out = level
  if (side && ctx.createStereoPanner) {
    out = ctx.createStereoPanner()
    out.pan.value = side * 0.3
    level.connect(out)
  }
  out.connect(buses.effects)
  playing.add(source)
  source.onended = () => (playing.delete(source), out.disconnect())
  source.start(ctx.currentTime + wait)
}
// Plays an effect by its name in sounds.js, after wait seconds.
export function sound(name, { wait = 0, rate = 1, gain = 1, side = 0 } = {}) {
  if (!effects[name] || ctx?.state !== 'running' || !audible('effects')) return
  const due = now() + wait
  if (Math.abs(due - (recent.get(name)?.due ?? -1)) < 0.05) return
  const count = effects[name][0]
  // Any recording but the last one.
  const last = recent.get(name)?.k ?? 0
  const k = count > 1 ? (last + 1 + Math.floor(Math.random() * (count - 1))) % count : 0
  recent.set(name, { due, k })
  const play = (buffer) => {
    const left = due - now()
    // A sound that loads too long has missed its moment.
    if (buffer && left > -0.25 && ctx.state === 'running')
      start(buffer, name, { wait: Math.max(0, left), rate, gain, side })
  }
  const buffer = fetched(file(name, k))
  if (buffer.then) buffer.then(play)
  else play(buffer)
}
// Two players, one for the music and one for the ambience below it. Both remember
// where each piece stopped and go on from there.
const fade = 1
const kept = handheld ? 1 : 2
function deck(kind, bus, list, level) {
  const places = new Map(),
    order = []
  let current = null,
    wanted = null
  function stop() {
    if (!current) return
    const { name, source, gain, from, began } = current
    const t = ctx.currentTime
    const { time } = list[name]
    if (time) places.set(name, (from + t - began) % time)
    gain.gain.cancelScheduledValues(t)
    gain.gain.setValueAtTime(gain.gain.value, t)
    gain.gain.linearRampToValueAtTime(0, t + fade)
    source.stop(t + fade + 0.05)
    current = null
  }
  // Decoded music is large, so only the last two pieces stay.
  function keep(path) {
    if (order.includes(path)) order.splice(order.indexOf(path), 1)
    order.push(path)
    if (order.length > kept) buffers.delete(order.shift())
  }
  return function play(name, { anew = false, after } = {}) {
    if (name === wanted) return
    wanted = name
    stop()
    if (!name || !list[name]) return
    const path = track(kind, name)
    Promise.resolve(fetched(path)).then((buffer) => {
      if (buffer) keep(path)
      if (wanted !== name || current) return
      // Nothing came, so a later look tries again.
      if (!buffer) return setTimeout(() => wanted === name && (wanted = null), 5000)
      const { time } = list[name]
      const source = ctx.createBufferSource(),
        gain = ctx.createGain()
      const t = ctx.currentTime
      const from = (!anew && places.get(name)) || 0
      source.buffer = buffer
      if (time) {
        source.loop = true
        source.loopStart = lead
        source.loopEnd = lead + time
      } else source.onended = () => current?.source === source && after?.()
      gain.gain.setValueAtTime(time ? 0 : level, t)
      gain.gain.linearRampToValueAtTime(level, t + fade)
      source.connect(gain).connect(buses[bus])
      source.start(t, time ? lead + from : 0)
      current = { name, source, gain, from, began: t }
    })
  }
}
const tune = deck('music', 'music', music, 0.8)
const air = deck('ambience', 'effects', ambience, 0.5)
let finished = null
function settle() {
  const next = setting(view.current, !!live.show)
  // After the piece for a victory or a defeat, the hall has its own music again.
  const { report } = next
  if (report && report === finished) next.tune = 'portal'
  tune(audible('music') ? next.tune : null, {
    anew: next.tune === 'boss',
    after: () => (finished = report),
  })
  air(audible('effects') ? next.air : null)
}
// The sounds of a round are handed over shortly before they are due, so that they
// follow the clock when its pace changes.
let show, notes
const ahead = 0.12
function follow() {
  if (live.show !== show) {
    show = live.show
    notes = show ? score(show, view.current.s.dungeon) : []
  }
  if (!show) return
  const { t, rate } = show.clock
  while (notes[0]?.at <= t + ahead * rate) {
    const { at, name, ...rest } = notes.shift()
    const wait = (at - t) / rate
    if (wait > -0.15) sound(name, { ...rest, wait: Math.max(0, wait) })
  }
}
// What can be heard about the state, to compare it with the next look.
function look() {
  const { room, panel, s } = view.current
  const { trip } = live
  return {
    room,
    panel,
    trip,
    leg: trip?.leg,
    skipped: trip?.skipped,
    gold: s.gold,
    cast: s.cast,
    level: Object.values(s.skills).reduce((n, k) => n + k.level, 0),
    listed: s.listings.length,
    report: s.report,
    wave: s.fight && !s.fight.camp ? s.fight.wave : null,
    gift: live.gifts.at(-1),
  }
}
let before = null
// When the party reaches the portal.
let crossing = 0
// The last button pressed and its sound, until the outcome is known.
let pressed = null
const jobOf = (cast) => (cast.salvage ? 5 : plans[cast.id]?.j)
function listen() {
  const next = look(),
    old = before
  before = next
  const { s } = view.current
  if (next.wave != null && next.wave !== old?.wave) {
    warm(kit(s.parties[s.dungeon], s.dungeon))
    if (old && next.wave === 3) sound('horn', { wait: 0.2 })
  }
  if (!old) return
  const { a, name } = pressed || {}
  pressed = null
  if (next.room !== old.room) sound('steps')
  else if (next.panel !== old.panel && next.panel !== 'report' && !next.trip)
    sound(!next.panel ? 'close' : old.panel ? 'page' : 'open')
  if (next.trip && (next.trip !== old.trip || next.leg !== old.leg)) {
    const { kind, leg, time } = next.trip
    if (kind === 'enter' && !leg) {
      warm(kit(s.parties[s.dungeon], s.dungeon))
      crossing = now() + time - 1.1
    }
    if (kind === 'home' && leg) sound('portal', { wait: 0.1, gain: 0.7 })
  }
  if (crossing && (!next.trip || next.skipped || now() > crossing - ahead)) {
    crossing = 0
    sound('portal')
  }
  // The state on screen is a copy during a fight, so the casts are told by id.
  if (next.cast && next.cast.start !== old.cast?.start)
    sound(next.cast.salvage ? 'shatter' : 'craft-' + jobOf(next.cast))
  if (!next.cast && old.cast) sound('made-' + jobOf(old.cast))
  if (next.level > old.level && a !== 'train') sound('skill', { wait: 0.25 })
  if (next.gift && next.gift !== old.gift && name !== 'eat') sound('drink')
  if (next.listed > old.listed) sound('gavel')
  // Most buttons that cost money have a sound of their own.
  if (next.gold < old.gold && !name) sound(a === 'bid' ? 'bid' : 'pay')
  if (next.report?.fled && next.report !== old.report) sound('hearth')
  // Money that comes without a click was paid by the auction house.
  if (next.gold > old.gold && (!a || a === 'stack') && next.report === old.report && !live.show)
    sound('earn')
}
const ready = () => view.current && ctx?.state === 'running' && !document.hidden
function watch() {
  if (ready()) {
    settle()
    listen()
  }
  pressed = null
}
setInterval(watch, 120)
setInterval(() => ready() && follow(), 40)
document.addEventListener(
  'click',
  (e) => {
    const b = e.target.closest?.('[data-a]')
    if (!b || b.disabled) return
    const { a, item, v } = b.dataset
    const name = click(a, item || v)
    if (name) sound(name)
    pressed = { a, name }
    // The game has answered the click by then.
    setTimeout(watch)
  },
  true,
)
