// The fights and the camps between them. Each round is a list of turns with fixed
// contact moments, made by playback.js. This file moves the figures, the camera
// and the numbers to them, and moves.js draws the attacks.
import * as T from './assets/engine.js'
import { classes, goods } from './items.js'
import { team } from './party.js'
import { glow, group, part } from './models.js'
import { areas, arena, flames, grounds, howl, spots, upright } from './arenas.js'
import { fire, light, pane, targets, updates, view } from './scene.js'
import { clips } from './actor.js'
import { creature } from './creatures.js'
import { figure } from './figures.js'
import { frame, lens as phoneLens, orbit, under } from './framing.js'
import { live } from './playback.js'
import { V, bell, calm, clamp, ease, fx, rush, seg } from './effects.js'
import { acting, mend, moves, pose, sip, ward } from './moves.js'
import { charm, tintOf } from './charms.js'
import { spells } from './spells.js'
import { passage, shade, step } from './portal.js'
import { enchanted, outfitFor } from './wardrobe.js'
// Where the camera rests. The rest of the scene is built for this view.
const eye = V(0.1, 2.1, 7.6),
  look = V(-0.3, 1.36, -0.4)
const facing = 1.28
const now = () => performance.now() / 1000
// A person or monster together with everything the moves need to know about it.
function stand(made, { home, face, size }) {
  const rig = made.rig || made.root
  const u = {
    ...made,
    rig,
    home,
    face,
    height: made.height || 1.85 * size,
    girth: 0.42,
    at: () => V(rig.position.x, rig.position.y, rig.position.z),
    // A point on the side that faces the enemy and the camera.
    chest: (f) =>
      V(home.x + (face > 0 ? 1 : -1) * u.girth * 0.45, Math.min(1.75, u.height * f), home.z + 0.22),
    hand: () => u.grip?.[0]?.clone() || V(rig.position.x + 0.42 * size, 1.18 * size, rig.position.z + 0.1),
    // The upper end of a staff.
    tip: () => u.grip?.[1]?.clone() || V(rig.position.x + 0.5 * size, 2 * size, rig.position.z + 0.06),
  }
  return u
}
function socket(u, up) {
  // Without a skeleton, the weapon hangs from the first arm.
  const s = u.grasp || u.arms?.[0].children.find((o) => o.isGroup && o.position.z > 0.4)
  return s && V(0, up, 0).applyMatrix4(s.matrixWorld)
}
// Models without clips bend at the joints they have.
function bend(u, o, clipped) {
  const { rig, home, face, arms } = u
  rig.visible = o.show
  rig.position.set(home.x + o.x, o.y, home.z + o.z)
  // Without a skeleton the whole body has to lean. With one, the clip does it.
  const k = clipped ? 0.25 : 1
  rig.rotation.set(0, face + o.spin, 0)
  rig.rotateX(o.lean * k)
  rig.rotateZ(o.roll * k)
  rig.scale.setScalar(u.scale)
  if (clipped) return
  rig.scale.y *= 1 - o.squash
  rig.scale.x *= 1 + o.squash * 0.35
  u.chop = o.chop * 0.42
  if (!arms) return
  arms[0].rotation.x -= o.arm
  arms[1].rotation.x -= o.off
}
function clip(u, name, options) {
  const length = u.play?.(name, options) || 0
  if (length) u.moving = true
  return length
}
// Lets a click on the figure count as one on the button over the member's card,
// which is only there while a potion waits for someone to drink it.
function answer(u, i, tall = 1.02) {
  const selector = `.give[data-v="${i}"]`
  u.rig.userData.selector = selector
  u.rig.userData.tall = u.height * tall
  targets.push(u.rig)
  return (t) => {
    const button = document.querySelector(selector)
    if (!button) return
    const over = view.hover === u.rig
    button.classList.toggle('lit', over)
    const near = over || button.matches(':hover, :focus-visible')
    const tint = button.matches('.mana') ? 0x7db4ee : 0x9fd88a
    const at = u.at(),
      power = near ? 1 : 0.6
    fx.ring('call' + i, calm() ? 0.5 : (t * 0.8) % 1, { at, size: 1, tint, power: 2.4 * power })
    fx.ward('call' + i, 0.56, { at, height: u.height * tall, tint, power: 0.36 * power, time: t })
  }
}
// One round's worth of clips, worked out once when it begins.
function rehearse(show, heroes, foe) {
  const list = []
  const add = (at, u, name, speed = 1) => list.push({ at, u, name, speed })
  for (const b of show.beats) {
    const u = b.foe ? foe : heroes[b.by]
    let free = b.start
    for (const [name, k, shift = 0] of acting[b.move]) {
      const contact = b.hits[k] + shift,
        { hit } = clips[name]
      const speed = Math.max(1, hit / Math.max(0.12, contact - free))
      add(contact - hit / speed, u, name, speed)
      free = contact + 0.06
    }
  }
  for (const e of show.cues) {
    if (e.kind === 'dodge') add(e.at - 0.14, heroes[e.i], 'dodge')
    if (e.kind === 'strike') {
      if (e.miss) add(e.at - 0.14, foe, 'dodge')
      else if (e.at !== show.end && !(e.at > show.end && show.end != null)) add(e.at, foe, 'hurt')
    }
    if (['hit', 'crit', 'poison'].includes(e.kind)) {
      if (e.fatal) add(e.at, heroes[e.i], 'fall')
      else if (e.kind !== 'poison') add(e.at, heroes[e.i], 'hurt')
    }
  }
  if (show.end != null) add(show.end + 0.02, foe, 'fall')
  return list.sort((a, b) => a.at - b.at)
}
// Turns outlive their round, because smoke and embers take longer to settle.
let serial = 0
const after = 2.3
function cast(show, heroes, foe, dungeon) {
  return show.beats.map((b, k) => {
    const id = 'run' + (serial++ % 9)
    const hero = heroes[b.by]
    const m = b.foe ? null : show.party[b.by]
    const marks = b.foe && b.targets.map((list) => heroes[list[0]]).filter(Boolean)
    // Each turn has its own set of effects, so that turns can overlap.
    const own = Object.fromEntries(
      Object.entries(fx).map(([key, f]) => [key, (name, ...rest) => f(id + name, ...rest)]),
    )
    const rune = m?.gear?.weaponRune
    const hurt = b.foe && show.cues.filter((e) => e.blow != null)
    return {
      show,
      beat: b,
      who: b.foe ? foe : hero,
      play: moves[b.move],
      c: {
        id,
        fx: own,
        memo: {},
        salt: ((serial * 7) % 23) + k,
        u: b.foe ? foe : hero,
        foe: b.foe ? marks[0] : foe,
        marks,
        kind: b.kind,
        type: goods[m?.gear?.weapon]?.type,
        aura: m && enchanted(m.gear),
        rune: rune && Object.keys(goods[rune].stats)[0],
        crit: b.crit,
        miss: b.miss || (b.foe && b.move === 'strike' && b.dodges.length > 0),
        crits: new Set(b.foe ? hurt.filter((e) => e.kind === 'crit').map((e) => e.blow) : []),
        dodges: new Set(b.foe ? b.dodges.map(([blow]) => blow) : []),
        hits: b.hits.map((at) => at - b.start),
        ground: grounds[dungeon],
        flame: b.kind === 5 && dungeon === 1 ? howl : flames[dungeon],
      },
    }
  })
}
// Numbers rise from whoever they belong to. They are plain elements above the
// picture, so they stay sharp.
// What kind of wound a spell leaves.
const wounds = Object.fromEntries(
  Object.values(spells).map(({ id, effects }) => [id, effects.find((e) => e.do === 'dot')?.kind]),
)
const words = {
  strike: (e) => (e.miss ? ['miss', 'Miss'] : [e.crit ? 'deal crit' : 'deal', e.n]),
  venom: (e) => ['venom', e.n],
  hit: (e) => ['take', e.n - e.absorbed],
  crit: (e) => ['take crit', e.n - e.absorbed],
  dodge: () => ['miss', 'Dodge'],
  poison: (e) => ['venom', e.n],
  heal: (e) => ['heal', '+' + e.n],
  health: (e) => ['heal', '+' + e.n],
  mana: (e) => ['mana', '+' + e.n],
  shield: (e) => ['shield', e.n],
  taunt: () => ['taunt', 'Taunt'],
  dot: (e) => ['venom ' + wounds[e.spell], e.n],
  mend: (e) => ['heal', '+' + e.n],
  well: (e) => ['mana', '+' + e.n],
  stunned: () => ['miss', 'Stunned'],
}
function numbers(show) {
  const list = []
  const put = (e, [style, text], shift = 0) =>
    text && list.push({ show, at: e.at + shift, i: e.i, kind: e.kind, style, text, el: null })
  for (const e of show.cues) {
    // Names the skill and what it cost, over the one who cast it.
    if (e.kind === 'spend' && e.spell) put(e, ['spend', spells[e.spell].name])
    else if (e.kind === 'spend' && e.n) {
      const { skill } = classes[show.party[e.i].type]
      put(e, ['spend', skill[0].toUpperCase() + skill.slice(1) + ' −' + e.n])
    }
    // A spell that taunts already shows its name there.
    if (e.kind === 'taunt' && e.by != null) continue
    if (!words[e.kind] || (['venom', 'dot', 'well'].includes(e.kind) && !e.n)) continue
    put(e, words[e.kind](e))
    if (e.absorbed) put(e, ['shield', e.absorbed], 0.06)
  }
  // Numbers over the same head step aside for each other.
  const last = {}
  for (const n of list) {
    const key = n.i ?? 'foe',
      before = last[key]
    n.lane = before && n.at - before.at < 0.5 ? (before.lane + 1) % 4 : 0
    last[key] = n
  }
  return list
}
const lens = new T.PerspectiveCamera()
function float(list, unit) {
  const box = document.querySelector('.floats')
  if (!box) return
  const { w, h } = pane
  if (frame.on) phoneLens(lens, view.camera.lens)
  else {
    lens.clearViewOffset()
    lens.aspect = w / h
    lens.fov = view.camera.fov
  }
  lens.position.copy(view.camera.eye)
  lens.lookAt(view.camera.look)
  lens.updateProjectionMatrix()
  lens.updateMatrixWorld()
  for (const n of list) {
    const age = n.age()
    if (age < 0 || age > 1.15) {
      n.el?.remove()
      n.el = null
      continue
    }
    if (!n.el || n.el.parentNode !== box) {
      n.el?.remove()
      n.el = box.appendChild(document.createElement('b'))
      n.el.className = n.style
      n.el.textContent = n.text
    }
    const u = unit(n)
    // Stays where it began, even when the body falls away below it.
    n.top ??= u.fallen < now() - 0.5 ? 0.7 : Math.min(2.1, u.height * 0.8)
    const p = V(u.home.x, n.top, u.home.z).project(lens)
    const side = [0, 1, -1, 2][n.lane] * (frame.on ? 34 : 46) * (u.face > 0 ? 1 : -1)
    // Names are wider than numbers.
    const edge = n.style === 'spend' ? 62 : 40
    // Out fast, hang, then drift away.
    // Names stay above the numbers over the same head.
    const rise = (n.style === 'spend' ? 26 : 0) + 34 * rush(seg(age, 0, 0.22)) + 26 * seg(age, 0.3, 1.15)
    const swell = calm() ? 1 : 1 + 0.75 * (1 - seg(age, 0, 0.13)) ** 2
    const x = clamp((p.x + 1) * 0.5 * w + side, edge, w - edge),
      y = (1 - p.y) * 0.5 * h
    // Below the cards, with room for the number itself.
    const top = frame.on ? under(x, y, edge) + 34 : h * 0.31
    n.x = x
    n.y = Math.max(top, y - rise)
    // Little space makes the numbers of neighbors meet. Later ones go below.
    if (frame.on)
      for (const m of list) {
        if (m === n) break
        if (m.el && Math.abs(m.x - x) < edge * 1.5 && Math.abs(m.y - n.y) < 24) n.y = m.y + 24
      }
    n.el.style.transform = `translate(${x.toFixed(1)}px,${n.y.toFixed(1)}px) translate(-50%,-100%) scale(${swell.toFixed(3)})`
    n.el.style.opacity = Math.min(1, age * 14) * (1 - seg(age, 0.78, 1.15))
  }
}
// The camera of the arena. It drifts toward the one who acts and settles again,
// around the view the player has turned and zoomed to. It stands back for a tall
// enemy, whose head would end up behind the panels.
function director(height = 0) {
  const tall = clamp((height - 2.1) / 0.8, 0, 1.2)
  const at = { x: 0, z: 0, push: 0 },
    speed = { x: 0, z: 0, push: 0 }
  let last = now()
  return (goal, shake) => {
    const t = now(),
      dt = Math.min(0.05, t - last)
    last = t
    // A damped spring starts and ends softly.
    for (const k of ['x', 'z', 'push']) {
      const pull = 62 * (goal[k] - at[k]) - 15 * speed[k]
      speed[k] += pull * dt
      at[k] += speed[k] * dt
    }
    if (calm()) at.push = at.x = shake = 0
    if (frame.on) {
      // Everyone fills the screen already, so the camera only leans toward the action.
      const { eye: from, look: aim } = orbit(view.shot)
      const lean = clamp(at.x, -2, 2) * 0.1 * at.push
      aim.x += lean
      from.x += lean + shake * 0.045 * Math.sin(t * 83)
      from.y += 0.014 * Math.sin(t * 0.88) + shake * 0.05 * Math.sin(t * 71)
      view.camera = { eye: from, look: aim, fov: 34, lens: { longer: 1 + 0.05 * at.push } }
      return
    }
    const { yaw = 0, pitch = 0, zoom = 1 } = view.orbit || {}
    const x = clamp(at.x, -3.4, 2.6)
    const aim = look
      .clone()
      .lerp(V(x * 0.62, 1.38, at.z * 0.3), 0.55 * at.push)
      .add(V(0, 0.4 * tall, 0))
    const from = eye
      .clone()
      .add(V(clamp(x * 0.42, -1, 0.9) * at.push, 0.4 * tall - 0.34 * at.push, 1.6 * tall - 1.45 * at.push))
    from.sub(aim).applyAxisAngle(V(0, 1, 0), yaw)
    from.y += pitch * 6
    from.multiplyScalar(zoom * Math.max(1, 1.55 / (pane.w / pane.h))).add(aim)
    from.y = Math.max(0.5, from.y + 0.014 * Math.sin(t * 0.88))
    from.x += shake * 0.045 * Math.sin(t * 83)
    from.y += shake * 0.05 * Math.sin(t * 71)
    view.camera = { eye: from, look: aim, fov: 34 }
  }
}
export function fight(s) {
  // Numbers of the last scene would hang in the air of this one.
  document.querySelector('.floats')?.replaceChildren()
  arena(s.dungeon)
  fx.begin()
  if (s.fight.camp) return camp(s)
  const { dungeon, fight: f } = s
  const crew = team(s)
  const heroes = crew.map((m, i) => {
    const [x, z] = spots.party[i]
    let u
    const made = figure(outfitFor(m), { x, z, size: 1, phase: i * 1.7, swinging: () => u?.chop || 0 })
    u = stand(made, { home: V(x, 0, z), face: facing, size: 1 })
    u.scale = made.rig.scale.x
    u.height = made.height || 1.95 * u.scale
    u.settle?.('ready')
    if (!(m.hp > 0)) {
      u.fallen = -Infinity
      clip(u, 'fall', { speed: 99, fade: 0 })
    }
    return u
  })
  const answers = heroes.map((u, i) => answer(u, i))
  const [x, z] = spots.foe
  const made = creature(dungeon, f.foe, { x, z })
  const foe = stand(made, { home: V(x, 0, z), face: -1.28, size: 1 })
  foe.scale = foe.rig.scale.x
  const size = new T.Box3().setFromObject(foe.rig).getSize(V())
  foe.height = Math.min(size.y, foe.height)
  foe.girth = clamp((size.x + size.z) * 0.21, 0.5, 1.15) + clamp(Math.max(size.x, size.z) - 2.6, 0, 1.2) * 0.5
  foe.settle?.('ready')
  if (!(f.hp > 0)) foe.fallen = -Infinity
  const door = V(-4.35, 0, 0.1)
  const gate = live.trip && passage(door)
  view.arrange = (tall) => {
    const at = tall ? upright : spots
    heroes.forEach((u, i) => u.home.set(at.party[i][0], 0, at.party[i][1]))
    foe.home.set(at.foe[0] + (tall ? 0.5 * (foe.girth - 0.5) : 0), 0, at.foe[1])
    door.x = tall ? -2.9 : -4.35
    view.shot = {
      eye: V(0.1, tall ? 4.4 : 2.1, 7.6),
      look: V(-0.1, 1.2, -0.2),
      cast: [
        ...heroes.map((u) => ({ at: u.home, wide: 1.05, low: 0, high: Math.min(2.1, u.height) })),
        { at: foe.home, wide: Math.max(1.3, foe.girth * 2.1), low: 0, high: Math.max(1.2, Math.min(2.8, made.height || foe.height)) },
      ],
    }
  }
  const boss = f.wave === 3
  const direct = director(made.height)
  let show = null,
    runs = [],
    score = [],
    floats = [],
    gifts = 0
  let built
  updates.push((t) => {
    built ??= now()
    fx.clear()
    if (live.show && live.show !== show) {
      show = live.show
      runs = runs.filter((r) => r.show.clock.t - r.beat.start < after + 1)
      runs.push(...cast(show, heroes, foe, dungeon))
      score = rehearse(show, heroes, foe)
      floats = floats.filter((n) => n.el).concat(
        numbers(show).map((n) => ({ ...n, age: () => (n.show.clock.t - n.at) / Math.max(1, n.show.clock.rate * 0.7) })),
      )
    }
    const c = show?.clock.t ?? 0,
      rate = show?.clock.rate ?? 1
    // Clips start when their time has come. Late ones are dropped, except falls.
    while (score[0]?.at <= c) {
      const { at, u, name, speed } = score.shift()
      if (name === 'fall') u.fallen = now() - (c - at) / rate
      if (name === 'fall' || c - at < 0.3) clip(u, name, { speed: speed * rate, fade: name === 'hurt' ? 0.05 : 0.1 })
    }
    const poses = new Map([...heroes, foe].map((u) => [u, pose()]))
    let shake = 0,
      stop = false,
      turn = null
    for (const r of runs) {
      const age = r.show.clock.t - r.beat.start
      if (age < 0 || age > after) continue
      r.play(age, r.c, poses.get(r.who))
      if (age < r.beat.time) turn = r
      for (const hit of r.c.hits) {
        const since = age - hit
        if (since > 0 && since < 0.075) stop = true
        const force = r.beat.skill || r.beat.move === 'sweep' ? 1 : r.beat.crit ? 0.8 : 0.35
        if (since > 0 && !r.c.miss) shake = Math.max(shake, force * Math.exp(-since * 13))
      }
      // Help for an ally is part of the healer's turn.
      const { helps = [], spell } = r.beat
      helps.forEach((e, k) => {
        const lend = { heal: mend, shield: ward, well: sip, boon: { hot: mend, rally: sip }[e.do] }[e.kind]
        lend?.(r.c.id + 'help' + k, r.show.clock.t - e.at + 0.05, heroes[e.i], tintOf(spell))
      })
      if (spell) charm(spell, age, r.c)
    }
    if (show) react(show, c, heroes, foe, poses)
    for (const g of live.gifts) {
      const u = heroes[g.i]
      const age = now() - g.at
      sip('gift' + g.i + g.kind, age, u, g.kind === 'mana' ? 0x7db4ee : 0x9fd88a)
      if (!g.seen) {
        g.seen = true
        const [style, text] = words[g.kind](g)
        floats.push({ i: g.i, style, text, lane: gifts++ % 3, el: null, age: () => now() - g.at })
      }
    }
    // What still ails or guards someone between the blows.
    const { parties, fight: seen } = view.current.s
    const ail = (id, u, m) => {
      if (!m || u.fallen) return
      if (m.poison > 0)
        fx.sparks('ail' + id, (t * 0.55 + u.home.x) % 1, { n: 12, at: u.at().add(V(0, u.height * 0.3, 0)), reach: u.girth * 1.1, rise: u.height * 0.5, delay: 0.6, size: 0.024, streak: 0.2, hot: 0xc8ea84, cool: 0x5f9a26, power: 1.1 })
      if (m.shield > 0) fx.ward('guard' + id, 0.56, { at: u.at(), height: u.height * 1.02, tint: 0xffce7a, power: 0.08, time: t })
    }
    heroes.forEach((u, i) => ail(i, u, parties[dungeon][i]))
    ail('foe', foe, seen)
    const trip = live.trip && walkIn(live.trip, heroes, poses, gate, door)
    for (const [u, o] of poses) {
      if (u.fallen) topple(u, o)
      if (u.mixer) u.mixer.timeScale = stop && !calm() ? 0.06 : 1
      bend(u, o, u.moving)
      // Where the weapon really was drawn, for the effects of the next frame.
      if (u.grasp) u.grasp.updateWorldMatrix(true, false)
      else u.rig.updateWorldMatrix(true, true)
      u.grip = [socket(u, 0), socket(u, 0.95)]
    }
    for (const show of answers) show(t)
    const goal = { x: 0, z: 0, push: 0 }
    if (turn) {
      const { beat, who, c: k } = turn,
        age = show.clock.t - beat.start
      const target = beat.move === 'sweep' ? heroes[1] || heroes[0] : k.foe
      const f = 0.25 + 0.45 * ease(seg(age, k.hits[0] - 0.22, k.hits[0] + 0.05))
      goal.x = who.rig.position.x * (1 - f) + target.home.x * f
      goal.z = who.rig.position.z * (1 - f) + target.home.z * f
      // A boss needs room above its head.
      goal.push = (beat.skill || beat.crit ? 1 : 0.7) * (boss ? 0.45 : 1)
    } else if (show?.outcome) {
      // Stay with whoever is falling.
      const down = show.outcome === 'win' ? foe : heroes[0]
      Object.assign(goal, { x: down.home.x, z: down.home.z, push: boss ? 0.4 : 0.8 })
    }
    direct(goal, shake)
    float(floats, (n) => (n.i == null || ['strike', 'venom', 'dot'].includes(n.kind) ? foe : heroes[n.i]))
    floats = floats.filter((n) => n.age() < 1.3)
    // The arena opens from the dark and closes before a camp or a defeat report.
    if (trip == null) {
      const shut = show?.outcome && !(show.outcome === 'win' && f.wave === 3)
      const dark = Math.max(1 - seg(now() - built, 0, 0.5), shut ? seg(c, show.time - 0.32, show.time) : 0)
      shade(live.trip ? 0 : gate ? 0 : dark)
      live.dusk = !!shut
    }
  })
}
// Blows push whoever they hit, and dodges step aside.
function react(show, t, heroes, foe, poses) {
  for (const e of show.cues) {
    if (e.at > t + 0.2) break
    const mine = e.kind === 'strike',
      since = t - e.at
    if (since > 0.8 || !words[e.kind]) continue
    const u = mine ? foe : heroes[e.i],
      o = poses.get(u)
    if (!o) continue
    const away = u.face > 0 ? -1 : 1
    if (e.miss || e.kind === 'dodge') {
      const f = bell(seg(since, -0.17, 0.3))
      o.z -= 0.5 * f
      o.x += away * 0.35 * f
      o.lean -= 0.18 * f
      o.squash += 0.05 * f
    } else if (since > 0 && ['strike', 'hit', 'crit'].includes(e.kind)) {
      const k = Math.exp(-since * 8) * Math.min(1, since * 40) * (e.crit || e.kind === 'crit' ? 1.5 : 1)
      o.x += away * 0.2 * k
      o.lean -= 0.2 * k
      o.roll += away * 0.07 * k
      o.squash += 0.05 * k
    } else if (since > 0 && since < 0.9 && (e.kind === 'health' || e.kind === 'mana'))
      sip('sip' + e.i + e.kind, since, u, e.kind === 'mana' ? 0x7db4ee : 0x9fd88a)
  }
}
// Falls over backward and raises dust. Models with a clip do it themselves.
function topple(u, o) {
  const t = now() - u.fallen,
    away = u.face > 0 ? -1 : 1
  const drop = u.moving ? 0.75 : 0.55
  if (!u.moving) {
    const f = Math.min(1, seg(t, 0, drop) ** 2.2 + 0.05 * bell(seg(t, drop, drop + 0.22)))
    o.lean = -1.5 * f + 0.05 * bell(seg(t, drop, drop + 0.2))
    o.y = 0.2 * f
    o.x += away * 0.45 * f
    o.arm = 1.1 * f
    o.off = 1.3 * f
  }
  const g = grounds[view.current.s.dungeon]
  fx.puffs('drop' + u.home.x, seg(t, drop - 0.05, drop + 1), { n: 16, at: V(u.home.x + away * u.height * 0.4, 0.06, u.home.z), reach: 1.1 * u.girth + 0.5, flat_: 1, size: 0.34, rise: 0.15, density: 0.45, shade: g.shade, tint: g.dust })
}
// Both ends of a visit: out of the portal on arrival, back into it after a win.
function walkIn(trip, heroes, poses, gate, door) {
  const t = trip.clock.t,
    { kind, time } = trip
  const alive = heroes.filter((u) => !u.fallen)
  const home = kind === 'home'
  if (home && trip.leg !== 0) return 1
  if (!gate) {
    // The way home opens where the party came in.
    trip.gate ??= passage(door)
    gate = trip.gate
  }
  gate(home ? ease(seg(t, 0, 0.35)) : 1 - ease(seg(t, time - 0.75, time - 0.15)))
  alive.forEach((u, k) => {
    const o = poses.get(u)
    const start = home ? 0.12 + 0.07 * (heroes.length - k) : 0.1 + 0.2 * k,
      end = home ? time - 0.12 : start + 1.35
    const q = seg(t, start, end)
    const far = door.x - 0.15 - u.home.x,
      side = 0.1 - u.home.z
    const f = home ? q * q * (1.6 - 0.6 * q) : 1 - q * (1.7 - 0.7 * q)
    o.x += far * f
    o.z += side * f
    const busy = q > 0 && q < 1
    step(u, busy, o, t + k * 0.21, home ? 1.5 : 1)
    if (home) o.spin -= 2.9 * ease(seg(t, start - 0.12, start + 0.14))
    // Nobody is seen before the portal lets them through.
    if (u.home.x + o.x < door.x + 0.05) o.show = false
  })
  shade(home ? seg(t, time - 0.35, time - 0.02) : 1 - seg(t, 0, 0.5), view.current.s.dungeon)
  return 1
}
// The party rests around a fire between fights. Fallen members are missing.
function camp(s) {
  const [x, z] = spots.camp
  const place = areas[s.dungeon].camp
  if (place) place(group(x, 0, z))
  else bonfire(group(x, 0, z, 1.15))
  const crew = team(s)
  const heroes = crew.map((m, i) => {
    if (m.hp <= 0) return
    const side = i - (crew.length - 1) / 2
    const back = side ? 0.05 : -0.95
    // The one in the middle sits beside the pot instead of behind it.
    const x = side ? side * 1.4 : 0.5
    const { rig, settle, height } = figure(outfitFor(m), {
      x,
      z: back,
      size: 1,
      phase: i * 1.7,
    })
    settle?.('rest')
    rig.rotation.y = side ? -side * 0.95 : -0.35
    const home = V(x, 0, back)
    return { rig, home, height: height || 1.95 * rig.scale.x, face: 1, at: () => home.clone() }
  })
  const answers = heroes.map((u, i) => u && answer(u, i, 0.72))
  const direct = director()
  view.arrange = (tall) => {
    const there = heroes.filter(Boolean)
    view.shot = {
      eye: V(0.1, tall ? 2.5 : 2, 6.1),
      look: V(0, 0.9, 0),
      // The fire counts as well.
      cast: [...there.map((u) => ({ at: u.home, wide: 1.25, low: 0, high: 1.3 })), { at: V(x, 0, z), wide: 1.2, low: 0, high: 1.5 }],
    }
  }
  let built
  let floats = [],
    lane = 0
  updates.push((t) => {
    built ??= now()
    fx.clear()
    for (const show of answers) show?.(t)
    for (const g of live.gifts) {
      const u = heroes[g.i]
      if (!u) continue
      sip('gift' + g.i + g.kind, now() - g.at, u, g.kind === 'mana' ? 0x7db4ee : 0x9fd88a)
      if (g.seen) continue
      g.seen = true
      const [style, text] = words[g.kind](g)
      floats.push({ i: g.i, style, text, lane: lane++ % 2, el: null, age: () => now() - g.at })
    }
    direct({ x: 0, z: 0, push: 0.8 }, 0)
    float(floats, (n) => heroes[n.i])
    floats = floats.filter((n) => n.age() < 1.3)
    // A hearthstone closes the camp from here.
    const { trip } = live
    if (trip) shade(seg(trip.clock.t, trip.time - 0.8, trip.time - 0.05), s.dungeon)
    else shade(1 - seg(now() - built, 0, 0.6))
  })
}
function bonfire(pit) {
  for (let i = 0; i < 9; i++) {
    const a = (i * Math.PI) / 4.5
    const [x, z] = [0.5 * Math.cos(a), 0.42 * Math.sin(a)]
    part(pit, 'rock', stone, x, 0.06, z, 0.13, 0.11, 0.12)
  }
  for (const k of [-1, 0, 1]) {
    const log = part(pit, 'tube', oak, k * 0.05, 0.11, 0, 0.06, 0.78, 0.06)
    log.rotation.set(Math.PI / 2 - 0.12, 0, k * 1.05)
  }
  for (let i = 0; i < 7; i++) {
    const a = i * 2.4
    const size = 3.6 + (i % 3)
    fire(pit, 0.13 * Math.cos(a), 0.36, 0.13 * Math.sin(a), size)
  }
  glow(pit, 0, 0.4, 0.05, 2.1, 1.6, 0xff6d24, 0.38)
  light(0, 0.95, 0.5, 0xff7a26, 7, 5.5, true)
}
