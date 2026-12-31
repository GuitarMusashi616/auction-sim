// The hall with the portal, where a party gathers before a run, and the walk
// through it in both directions.
import * as T from './assets/engine.js'
import { team } from './party.js'
import { nightfall } from './halls.js'
import { once, put, stage } from './models.js'
import { interactive, light, pane, place, updates, view } from './scene.js'
import { figure } from './figures.js'
import { frame, orbit } from './framing.js'
import { live } from './playback.js'
import { NOISE, V, bell, calm, ease, fx, seg } from './effects.js'
import { outfitFor } from './wardrobe.js'
// The light that falls through the portal comes from the other side.
const lights = [0xffa04e, 0xa9b56e, 0x6fa3b5, 0x9ab47c, 0xe0b27c, 0x9aa6dc]
const cover = document.querySelector('#veil')
const middle = { x: 0, y: 2.195, z: -2.828, r: 1.51 }
// Covers the screen, in the dark or in the light of a dungeon.
export function shade(amount, dungeon) {
  view.veil = amount
  if (!amount) return
  const tint = new T.Color(dungeon == null ? 0x060405 : lights[dungeon])
  if (dungeon != null) tint.lerp(new T.Color(0xffffff), 0.35).multiplyScalar(calm() ? 0.25 : 0.8)
  cover.style.background = '#' + tint.getHexString()
}
// Moves the feet, with a clip where there is one.
export function step(u, busy, o, t, speed = 1) {
  if (busy !== u.walking) {
    u.walking = busy
    const length = u.play?.(busy ? 'walk' : 'idle', { speed: busy ? 1.25 * speed : 1, fade: 0.2 })
    if (length) u.moving = true
  }
  if (!busy || u.moving) return
  const a = t * 9.5 * speed
  o.y += 0.05 * Math.abs(Math.sin(a))
  o.roll += 0.035 * Math.sin(a)
  o.arm += 0.3 * Math.sin(a)
  o.off -= 0.3 * Math.sin(a)
  o.lean += 0.06
}
// The surface: slow currents that draw together toward a far, bright place.
function water(key, glowing) {
  const m = once(
    key,
    () =>
      new T.ShaderMaterial({
        uniforms: {
          time: { value: 0 },
          open: { value: 1 },
          stir: { value: 0 },
          far: { value: new T.Color(glowing) },
        },
        transparent: true,
        side: T.DoubleSide,
        vertexShader:
          'varying vec2 v;varying vec3 e;void main(){v=position.xy;vec4 w=modelMatrix*vec4(position,1.);e=transpose(mat3(modelMatrix))*(cameraPosition-w.xyz);gl_Position=projectionMatrix*viewMatrix*w;}',
        fragmentShader:
          `varying vec2 v;varying vec3 e;uniform float time,open,stir;uniform vec3 far;` +
          NOISE +
          `float current(vec2 p,float twist,float t){float r=length(p);float a=twist*(1.-r)*(1.-r)*2.6+t*.16;p=mat2(cos(a),-sin(a),sin(a),cos(a))*p;
  return fbm(p*2.3+fbm(p*3.1+t*.13)*1.5+vec2(0.,t*.05));}
 void main(){
 float r=length(v)/max(open,.001);if(r>1.)discard;
 // Layers further back shift against the view and give the surface depth.
 vec2 lean=-e.xy/max(.4,abs(e.z))*.2;
 float near=current(v,1.,time),mid=current(v*1.25+lean,1.5,time*.8+9.),deep=current(v*1.7+lean*2.2,2.1,time*.6+23.);
 float thread=pow(1.-abs(near*2.-.95),7.);
 vec3 c=mix(vec3(.008,.014,.035),vec3(.035,.1,.19),smoothstep(.3,.75,deep));
 float hole=exp(-r*r*(3.4-2.*stir));
 c=mix(c,far*far*(.1+.85*smoothstep(.35,.75,deep)+stir*1.4),clamp(hole*1.25,0.,1.));
 c+=mix(vec3(.05,.14,.24),far*.12,hole)*smoothstep(.42,.8,mid)*(.3+.7*r);
 c+=mix(vec3(.24,.45,.62),far,hole)*thread*(.05+.34*r*r)*(1.+stir);
 float rim=smoothstep(.8,1.,r+(near-.5)*.14);
 c+=mix(vec3(.22,.5,.75),far,.25)*rim*rim*(.7+1.1*near);
 c*=1.-.3*smoothstep(.985,1.,r);
 gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`,
      }),
  )
  m.uniforms.far.value.set(glowing)
  m.uniforms.open.value = 1
  m.uniforms.stir.value = 0
  return m
}
const circle = () => once('circle', () => new T.CircleGeometry(1, 72))
// Where people come out in a dungeon. Returns a function that opens and closes it.
export function passage(at) {
  const { dungeon } = view.current.s
  const material = water('passage', 0x9ccbe8)
  const o = put(stage, new T.Mesh(circle(), material), at.x, at.y + 1.32, at.z)
  o.rotation.y = 1.12
  return (open) => {
    const t = performance.now() / 1000
    o.visible = open > 0.01
    o.position.x = at.x
    o.scale.set(0.82 * (0.35 + 0.65 * open), 1.3 * open, 1)
    material.uniforms.time.value = (t % 3600) * 1.6
    material.uniforms.stir.value = 0.5
    if (!o.visible) return
    const axis = V(Math.sin(1.12), 0, Math.cos(1.12))
    fx.glow('gate', V(at.x + 0.1, at.y + 1.3, at.z + 0.1), 3.4 * open, 0x8fc4e6, 0.35 * open)
    fx.sparks('gatemotes', (t * 0.8) % 1, { n: 40, at: V(at.x, at.y + 1.2, at.z), aim: axis.clone().multiplyScalar(0.6), reach: 1.3, delay: 0.6, size: 0.018, hot: 0xffffff, cool: 0x8fc4e6, power: 2.4 * open })
    fx.shine(V(at.x + 0.6, 1.4, at.z + 0.6), 0x9ccbe8, 13 * open, 6)
  }
}
// The height of the steps in front of the portal, measured once.
let steps
function measure() {
  const at = Array.from({ length: 30 }, (_, i) => 0.8 - i * 0.13),
    heights = at.map(() => -1)
  const box = new T.Box3(),
    way = new T.Box3(V(0, -1, at.at(-1)), V(0, 1.1, at[0])),
    [a, b, c] = [V(), V(), V()]
  stage.updateMatrixWorld(true)
  stage.traverse((o) => {
    if (!o.isMesh || o.isInstancedMesh || o.userData.joined || o.userData.airy || o.material.transparent) return
    const { geometry: g, matrixWorld } = o,
      { position } = g.attributes
    if (!g.boundingBox) g.computeBoundingBox()
    if (!box.copy(g.boundingBox).applyMatrix4(matrixWorld).intersectsBox(way)) return
    const corner = (v, i) => v.fromBufferAttribute(position, g.index ? g.index.getX(i) : i).applyMatrix4(matrixWorld)
    // One look at each triangle, because every ray would look at all of them.
    for (let i = 0; i < (g.index ?? position).count; i += 3) {
      corner(a, i)
      corner(b, i + 1)
      corner(c, i + 2)
      const area = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z)
      // Rays from above pass the undersides.
      const under = matrixWorld.determinant() * area > 0
      if (!area || under || Math.min(a.x, b.x, c.x) > 0 || Math.max(a.x, b.x, c.x) < 0) continue
      at.forEach((z, k) => {
        const p = ((c.x - b.x) * (z - c.z) - (b.z - c.z) * c.x) / area,
          q = ((a.x - c.x) * (z - c.z) - (c.z - a.z) * c.x) / area
        if (p < 0 || q < 0 || p + q > 1) return
        const y = p * a.y + q * b.y + (1 - p - q) * c.y
        if (y <= 1.1) heights[k] = Math.max(heights[k], y)
      })
    }
  })
  return heights.map((y) => (y > -1 ? y : 0))
}
function footing() {
  const heights = (steps ??= measure())
  return (z) => {
    const f = Math.max(0, Math.min(28.99, (0.8 - z) / 0.13)),
      i = Math.floor(f)
    return T.MathUtils.lerp(heights[i], heights[i + 1], ease(f - i))
  }
}
export function portalHall(s) {
  fx.begin()
  const water = gate(lights[s.dungeon])
  const ground = footing()
  const crew = team(s)
  // The portal shines from behind, so a second light picks out the faces.
  light(-0.6, 2.5, 4, 0xffdfc2, 24, 8)
  const people = crew.flatMap((m, i) => {
    // The fallen of the last run stay behind.
    if (m.hp <= 0) return []
    const x = (i - (crew.length - 1) * 0.5) * 1.32
    const made = figure(outfitFor(m), { x, z: 0.61, size: 0.904, phase: i })
    made.rig.rotation.y = -x * 0.24
    interactive(made.rig, `.recruit[data-v="${i}"]`, made.height / made.rig.scale.y + 0.16)
    return [{ ...made, x, wide: x, z: 0.61, base: made.rig.rotation.y }]
  })
  view.arrange = (tall) => {
    for (const [i, u] of people.entries()) {
      u.x = u.wide * (tall ? 0.7 : 1)
      u.base = -u.x * 0.24
      // Upright, the one in the middle steps forward.
      u.z = tall && people.length > 2 && i === 1 ? 1.1 : 0.61
      if (live.trip) continue
      u.rig.position.x = u.x
      u.rig.position.z = u.z
      u.rig.rotation.y = u.base
    }
    view.shot = {
      eye: V(0, tall ? 2.7 : 2.186, 6.68),
      look: V(0, 1.47, 0),
      head: 40,
      cast: people.length
        ? people.map(({ rig, height, x, z }) => ({ at: V(x, 0, z), wide: 1, low: tall ? 0 : 0.5, high: height || 1.85 * rig.scale.y }))
        : [{ at: V(0, 0.6, middle.z), wide: 3.2, low: 0, high: 3.2 }],
    }
  }
  // Set by the first frame, because shaders may take a while to compile.
  let built
  const dusk = live.dusk
  live.dusk = false
  updates.push(() => {
    fx.clear()
    const { trip } = live
    const now = performance.now() / 1000
    built ??= now
    if (!trip) {
      if (dusk) shade(1 - seg(now - built, 0, 0.7))
      else view.veil = 0
      if (view.camera) settle(now)
      return
    }
    const home = trip.kind === 'home',
      t = trip.clock.t
    // The first half of a trip home still happens in the dungeon.
    if (home && !trip.leg) return
    const wait = home ? 0.15 : 0.12
    people.forEach((u, k) => {
      const lane = [0.11, 0, 0.22][k % 3]
      const start = wait + lane,
        end = start + (home ? 1.7 : 2)
      const q = seg(t, start, end)
      const f = home ? 1 - q * (1.6 - 0.6 * q) : q * q * (1.45 - 0.45 * q)
      const z = u.z + (-3.75 - u.z) * f
      const o = { y: 0, roll: 0, arm: 0, off: 0, lean: 0 }
      step(u, q > 0 && q < 1, o, t + k * 0.27, home ? 1.05 : 1.15)
      u.rig.position.set(u.x * (1 - 0.62 * ease(f)), ground(z) + o.y, z)
      // They face the portal on the way in and the hall on the way out.
      u.rig.rotation.set(o.lean, home ? u.base * (1 - f) : u.base + (Math.PI - u.base) * ease(seg(t, start - 0.12, start + 0.3)), o.roll)
      if (u.arms && !u.moving) {
        u.arms[0].rotation.x -= o.arm
        u.arms[1].rotation.x -= o.off
      }
      u.rig.visible = z > middle.z - 0.35
      // The surface rings where somebody passes.
      const pass = (u.pass ??= z < middle.z !== home ? null : t)
      if (pass != null) {
        const at = V(u.rig.position.x, u.rig.position.y + 0.95, middle.z + 0.05)
        const p = t - pass
        fx.ring('pass' + k, seg(p, 0, 0.9), { at, size: 1.25, axis: V(0, 0, 1), tint: 0xa9d4ee, power: 1.9, wide: 0.12, seed: k })
        fx.sparks('drops' + k, seg(p, 0, 0.8), { n: 40, at, aim: V(0, 0.2, 0.6), reach: 1.1, fall: 0.8, size: 0.02, hot: 0xffffff, cool: 0x9fcbe6, power: 2.8 })
        fx.shine(at.clone().setZ(middle.z + 0.8), 0xa9d4ee, 16 * bell(seg(p, -0.05, 0.6)), 6)
      }
    })
    const near = home ? 1 - ease(seg(t, 0, 1.6)) : ease(seg(t, 0.2, trip.time))
    water.uniforms.stir.value = near
    fx.sparks('pull', (now * 0.7) % 1, { n: 60, at: V(middle.x, middle.y, middle.z + 0.2), inward: 1, flat_: 0, reach: 2.6, delay: 0.7, size: 0.016, hot: 0xffffff, cool: 0x9fcbe6, power: 2.4 * near })
    // The camera follows them up the steps and into the light.
    const { yaw = 0, pitch = 0, zoom = 1 } = view.orbit || {},
      wide = Math.max(1, 1.61 / (pane.w / pane.h))
    const far = 6.68 * zoom * wide,
      keep = 1 - near
    const { eye, look } = frame.on
      ? orbit(view.shot)
      : { eye: V(Math.sin(yaw) * far * keep, 2.186 + pitch * 6 * keep, Math.cos(yaw) * far), look: V(0, 1.47, 0) }
    if (!calm()) {
      eye.lerp(V(0, 2.2, home ? 1.5 : -1.35), home ? near * 0.8 : near)
      look.lerp(V(0, 2.12, -4), near)
    }
    view.camera = { eye, look, fov: 36 + (calm() ? 0 : 7 * near), lens: { free: calm() ? 0 : near } }
    shade(home ? 1 - seg(t, 0.02, 0.55) : seg(t, trip.time - 0.5, trip.time - 0.05), s.dungeon)
  })
  // After the walk the camera is handed back to the player.
  let end
  function settle(now) {
    end ??= now
    if (now - end > 0.05) view.camera = null
  }
}
export function gate(far = lights[0]) {
  place('Gate')
  nightfall()
  const surface = water('portal', far)
  const { x, y, z, r } = middle
  put(stage, new T.Mesh(circle(), surface), x, y, z, r)
  updates.push((t) => (surface.uniforms.time.value = t))
  light(0, 2, -2.064, 0x7fb8e8, 8, 6)
  return surface
}
