// Finds how much a phone can draw, from nothing but the times at which the browser asks
// for frames. It knows no graphics, so that a test can feed it made-up phones.
//
// Loads lists the pixels of every step, from the best picture to the plainest. At 60
// frames a second it goes down as far as the step called floor. Below that a steady 30
// with a sharper picture looks better, which is what calm means.
const swift = 1000 / 60,
  slow = 1000 / 30
export function governor({ loads, at = 0, calm = false, floor = loads.length - 1 }) {
  const end = loads.length - 1
  // The first step that is no heavier than a load.
  const fitting = (load, last = end) => {
    const i = loads.findIndex((l) => l <= load * 1.001)
    return i < 0 || i > last ? last : i
  }
  const state = { at: Math.max(0, Math.min(end, at)), calm }
  let last,
    drawn,
    // The time between two refreshes of the display.
    beat = swift,
    // Ticks left out to see how fast the display goes when nothing is drawn.
    probe = 0,
    probed = -Infinity,
    seen = [],
    times = [],
    spent = 0,
    settle = 0,
    strikes = 0,
    good = 0,
    // How long all has to go well before the next step up. Every failure doubles it.
    wait = 6000,
    trial = null,
    fall = null,
    stuck = 0,
    pause = 60000
  const goal = () => Math.max(state.calm ? slow : swift, beat)
  function clear() {
    times = []
    spent = 0
  }
  function move(to, ms) {
    Object.assign(state, to)
    // Frames that are still on their way belong to the step before.
    settle = ms + 250
    strikes = good = 0
    clear()
  }
  function lower(over, usual, ms) {
    const load = loads[state.at]
    if (trial) {
      move(trial.from, ms)
      trial = null
      wait = Math.min(wait * 2.5, 300000)
      return
    }
    wait = Math.max(wait, 15000)
    // When far fewer pixels do not help, something else holds up the frames. The sharp
    // picture comes back then, at an even pace.
    fall ??= { at: state.at, usual }
    if (load <= loads[fall.at] * 0.62 && usual > fall.usual * 0.92) {
      if (state.calm) {
        stuck = ms + pause
        pause *= 2
      }
      move({ at: fall.at, calm: true }, ms)
      fall = null
      return
    }
    // What would fit into the time there is.
    const fits = load / Math.min(over, 4)
    if (state.calm) {
      if (state.at < end) move({ at: Math.max(state.at + 1, fitting(fits)) }, ms)
    } else if (state.at < floor && fits > loads[floor] * 0.6)
      move({ at: Math.max(state.at + 1, fitting(fits, floor)) }, ms)
    else {
      move({ calm: true, at: fitting(fits * 1.8) }, ms)
      fall = null
    }
  }
  function raise(ms) {
    const from = { ...state },
      load = loads[state.at]
    // Whoever draws this in a thirtieth of a second draws half of it in a sixtieth.
    // With a single step there is only the pace to change.
    if (state.calm && (load / 2 >= loads[floor] || !end) && beat < 22) move({ calm: false, at: fitting(load / 2, floor) }, ms)
    else if (state.at > 0) move({ at: state.at - 1 }, ms)
    else {
      good = 0
      return
    }
    trial = { from, since: ms }
  }
  function judge(ms) {
    times.sort((a, b) => a - b)
    const middle = times[times.length >> 1]
    // The slowest frame does not count, so that a hitch changes nothing.
    const most = times.slice(0, -1)
    const usual = most.reduce((a, b) => a + b, 0) / most.length,
      over = usual / goal()
    const length = spent
    clear()
    if (over <= 1.07) {
      strikes = 0
      good += length
      if (!trial) fall = null
      else if (ms - trial.since > 4000) {
        trial = null
        wait = Math.max(6000, wait * 0.6)
      }
      if (good >= wait && !trial) raise(ms)
      return
    }
    good = 0
    if (ms < stuck) return
    if (++strikes < 2 && over < 1.6 && !trial) return
    // Frames of twice the usual length may also mean that the display itself is slow, as
    // on an iPhone that saves power. Then there is nothing to gain.
    if (middle > beat * 1.5 && ms - probed > 30000) {
      probe = 2
      probed = ms
      seen = []
      return
    }
    lower(over, usual, ms)
  }
  return {
    state,
    // Leaves out everything until some time from now, such as loading.
    rest(ms, long = 1200) {
      settle = Math.max(settle, ms + long)
      strikes = 0
      clear()
    },
    // How long the present step has held.
    held: () => (trial ? 0 : good),
    // Call each time the browser asks for a frame. Says whether to draw it.
    tick(ms) {
      const step = ms - (last ?? ms - beat)
      last = ms
      if (!(step > 0)) return true
      // The page was in the background.
      if (step > 1000) {
        drawn = ms
        probe = 0
        this.rest(ms, 800)
        return true
      }
      if (step > 5 && step < beat * 0.8) {
        // Two in a row, because a late frame shortens the next one.
        if (seen.short) {
          beat = Math.max(step, seen.short)
          clear()
        }
        seen.short = seen.short ? 0 : step
      } else seen.short = 0
      if (probe) {
        seen.push(step)
        if (--probe) return false
        // The first gap still belongs to the last frame drawn.
        const idle = seen.at(-1)
        if (idle > beat * 1.5) beat = Math.min(idle, slow)
        drawn = ms
        clear()
        strikes = 1
        return true
      }
      const gap = drawn == null ? Infinity : ms - drawn
      // On fast displays some refreshes pass without a new picture.
      if (gap < goal() - beat * 0.6) return false
      drawn = ms
      if (ms < settle || gap === Infinity) return true
      times.push(gap)
      spent += gap
      if ((spent >= 700 && times.length >= 8) || (spent >= 1200 && times.length >= 4)) judge(ms)
      return true
    },
  }
}
// The step to begin with, from what a browser tells for free. Android names its graphics
// chip, iPhones say no more than Apple. Numbers go from 0 for the best to 1.
export function guess({ name = '', cores = 8, memory = 8 }) {
  if (/swiftshader|llvmpipe|software|basic render/i.test(name)) return 1
  const [, adreno] = name.match(/adreno \(tm\) (\d+)/i) || [],
    [, mali] = name.match(/mali-[gt](\d+)/i) || []
  let start = 0.45
  if (adreno) start = adreno >= 730 ? 0.2 : adreno >= 640 ? 0.45 : adreno >= 615 ? 0.7 : 0.9
  // Three digits are the newer family: G710 follows G78.
  else if (mali) start = mali >= 700 ? 0.3 : mali >= 600 ? 0.6 : mali >= 76 && mali < 100 ? 0.5 : mali >= 68 && mali < 72 ? 0.7 : mali >= 100 ? 0.85 : mali >= 72 ? 0.65 : 0.9
  else if (/immortalis|xclipse/i.test(name)) start = 0.25
  else if (/powervr|videocore|tegra/i.test(name)) start = 0.9
  // Apple gives neither, and Firefox no memory.
  if (memory <= 3 || (cores <= 4 && !/apple/i.test(name))) start = Math.max(start, 0.75)
  return start
}
