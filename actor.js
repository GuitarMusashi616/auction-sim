// Plays the clips of a skinned model. Heroes and monsters share it.
import * as T from './assets/engine.js'
import { updates } from './scene.js'
// Length in seconds, the moment of contact, and whether the clip repeats.
export const clips = {
  idle: { time: 3, loop: true },
  ready: { time: 2, loop: true },
  walk: { time: 1.1, loop: true },
  run: { time: 0.7, loop: true },
  talk: { time: 3, loop: true },
  rest: { time: 3, loop: true },
  swing: { time: 0.8, hit: 0.36 },
  stab: { time: 0.6, hit: 0.24 },
  shoot: { time: 1, hit: 0.6 },
  cast: { time: 1, hit: 0.55 },
  raise: { time: 1, hit: 0.5 },
  leap: { time: 1, hit: 0.6 },
  attack: { time: 0.9, hit: 0.45 },
  special: { time: 1.2, hit: 0.7 },
  hurt: { time: 0.45 },
  dodge: { time: 0.5 },
  fall: { time: 1, stay: true },
}
// Root is a node of a loaded file with clips named after the keys above.
export function animate(root, animations, base = 'idle', phase = 0) {
  const mixer = new T.AnimationMixer(root)
  const actions = {}
  for (const clip of animations) {
    const action = (actions[clip.name] = mixer.clipAction(clip))
    if (clips[clip.name]?.loop) continue
    action.setLoop(T.LoopOnce)
    action.clampWhenFinished = true
  }
  let now, last
  // Returns the length of the clip in seconds, or 0 when the model lacks it.
  function play(name, { speed = 1, fade = 0.14 } = {}) {
    const next = actions[name]
    if (!next) return 0
    const { loop } = clips[name] || {}
    if (next === now && loop) return next.getClip().duration / speed
    next.reset().setEffectiveTimeScale(speed).setEffectiveWeight(1).play()
    if (now && now !== next) now.crossFadeTo(next, fade, false)
    now = next
    return next.getClip().duration / speed
  }
  mixer.addEventListener('finished', ({ action }) => {
    if (action === now && !clips[action.getClip().name]?.stay)
      play(resting.name)
  })
  const resting = { name: base }
  play(base, { fade: 0 })
  mixer.update(phase)
  updates.push((t) => {
    mixer.update(last == null ? 0 : T.MathUtils.clamp(t - last, 0, 0.1))
    last = t
  })
  // Settle changes the loop that follows a finished clip.
  const settle = (name) => {
    resting.name = name
    play(name)
  }
  // Current is the clip on screen, which differs from the last one asked for once
  // that has finished.
  const current = () => now?.getClip().name
  return { play, settle, mixer, current }
}
