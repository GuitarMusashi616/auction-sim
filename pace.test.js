import test from 'node:test'
import assert from 'node:assert/strict'
import { governor, guess } from './pace.js'

const loads = [1.32, 1.12, 0.95, 0.94, 0.8, 0.68, 0.6, 0.51, 0.43, 0.365, 0.3, 0.25]
const floor = 8
// Plays a phone. Cost tells how many milliseconds a load takes at a time in seconds. The
// browser asks for the next frame at a refresh, once the last picture is done.
function play(seconds, { cost, hz = 60, noise = () => 0, at = 3, calm, g = governor({ loads, floor, at, calm }) }) {
  const log = [],
    { state } = g
  let ms = 1000,
    ready = 0,
    changes = 0,
    key = state.at + ' ' + state.calm,
    last
  while (ms < 1000 + seconds * 1000) {
    const t = (ms - 1000) / 1000,
      beat = 1000 / (typeof hz === 'function' ? hz(t) : hz)
    if (g.tick(ms)) {
      // Two pictures may wait in line before the browser stops asking.
      ready = Math.max(ready, ms) + cost(loads[state.at], t) + noise(t)
      log.push({ t, gap: last == null ? 0 : ms - last, at: state.at, calm: state.calm })
      last = ms
    }
    const now = state.at + ' ' + state.calm
    if (now !== key) changes++
    key = now
    const free = Math.max(ms + beat, ready - beat)
    ms += Math.ceil((free - ms) / beat - 1e-6) * beat
  }
  const tail = log.filter((x) => x.t > seconds - 10)
  return { g, state, changes, log, fps: tail.length / 10, tail }
}
const linear = (whole, base = 2) => (load) => base + (whole - base) * load
let seed = 5
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647

test('a fast phone climbs to the best picture and stays there', () => {
  const r = play(120, { cost: linear(9) })
  assert.deepEqual({ ...r.state }, { at: 0, calm: false })
  assert.ok(r.fps > 59)
  assert.equal(r.changes, 3)
})
test('a phone at 45 frames lowers the resolution until it holds 60', () => {
  const r = play(60, { cost: linear(24) })
  assert.equal(r.state.calm, false)
  assert.ok(r.fps > 57, String(r.fps))
  assert.ok(r.log.find((x) => x.t > 4).at > 3, 'reacts within seconds')
  // It tries the next step up now and then, ever less often.
  const late = play(600, { cost: linear(24) })
  const turns = late.log.filter((x, i, l) => i && x.t > 300 && x.at !== l[i - 1].at).length
  assert.ok(turns <= 6, String(turns))
})
test('a slow phone settles at a steady 30 with a sharper picture', () => {
  const r = play(90, { cost: linear(60) })
  assert.equal(r.state.calm, true)
  assert.ok(Math.abs(r.fps - 30) < 1, String(r.fps))
  assert.ok(r.tail.filter((x) => Math.abs(x.gap - 1000 / 30) > 1).length < 6)
})
test('a very slow phone reaches the bottom within seconds', () => {
  const r = play(20, { cost: linear(140) })
  assert.ok(r.log.find((x) => x.t > 6).at >= 9)
})
test('a display that runs at 30 is no reason to lower anything', () => {
  const r = play(90, { cost: linear(9), hz: 30 })
  assert.ok(r.state.at <= 3)
  assert.ok(r.log.every((x) => x.at <= 3))
  assert.ok(Math.abs(r.fps - 30) < 1)
  // Saving power begins and ends in the middle of the game.
  const s = play(120, { cost: linear(9), at: 0, hz: (t) => (t > 20 && t < 60 ? 30 : 60) })
  assert.ok(s.log.every((x) => x.at === 0))
  assert.ok(s.fps > 59)
})
test('noise and single hitches change nothing', () => {
  const r = play(120, { cost: linear(11), at: 0, noise: () => random() * 3 + (random() < 0.01 ? 25 : 0) })
  assert.equal(r.changes, 0)
  const s = play(30, { cost: linear(9), at: 0, noise: (t) => (t > 10 && t < 10.016 ? 400 : 0) })
  assert.equal(s.changes, 0)
})
test('it follows a phone that heats up and cools down', () => {
  const heat = (t) => (t < 60 ? 1 : t < 180 ? 1 + (t - 60) / 80 : t < 300 ? 2.5 : 1)
  const r = play(900, { cost: (load, t) => linear(12)(load) * heat(t), at: 0 })
  const hot = r.log.filter((x) => x.t > 270 && x.t < 290)
  assert.ok(hot[0].at > 1 || hot[0].calm)
  const pace = hot.length / 20
  assert.ok(pace > 56 || Math.abs(pace - 30) < 2, String(pace))
  assert.ok(r.state.at < hot[0].at || !r.state.calm, 'recovers')
  assert.ok(r.changes < 40, String(r.changes))
})
test('fast displays get 60 pictures, or all of them at 90', () => {
  const r = play(60, { cost: linear(7), at: 0, hz: 120 })
  assert.ok(Math.abs(r.fps - 60) < 1, String(r.fps))
  assert.equal(r.changes, 0)
  const s = play(60, { cost: linear(7), at: 0, hz: 90 })
  assert.ok(s.fps > 58)
  assert.equal(s.changes, 0)
  const slow = play(90, { cost: linear(60), hz: 120 })
  assert.equal(slow.state.calm, true)
  assert.ok(Math.abs(slow.fps - 30) < 2, String(slow.fps))
})
test('a busy processor leads to 30 frames instead of a blurred picture', () => {
  const r = play(60, { cost: () => 24 })
  assert.equal(r.state.calm, true)
  assert.ok(r.state.at <= 3, String(r.state.at))
  assert.ok(Math.abs(r.fps - 30) < 1.5, String(r.fps))
})
test('time in the background does not count', () => {
  const g = governor({ loads, floor, at: 2 })
  let ms = 0
  for (let i = 0; i < 300; i++) g.tick((ms += i % 30 ? 16.7 : 60000))
  assert.deepEqual({ ...g.state }, { at: 2, calm: false })
})
test('phones begin where their chip belongs', () => {
  const at = (name, more) => guess({ name, ...more })
  assert.ok(at('Adreno (TM) 750') < at('Adreno (TM) 650'))
  assert.ok(at('Adreno (TM) 650') < at('Adreno (TM) 610'))
  assert.ok(at('Mali-G715') < at('Mali-G78'))
  assert.ok(at('Mali-G78') < at('Mali-G52'))
  assert.equal(at('Apple GPU', { cores: 4 }), 0.45)
  assert.ok(at('Adreno (TM) 750', { memory: 2 }) >= 0.75)
  assert.equal(at('ANGLE (Google, Vulkan (SwiftShader Device))'), 1)
})
