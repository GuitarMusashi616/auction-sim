// What every scene shares: the current view, per-frame updates and small props.
import * as T from './assets/engine.js'
import { disk, glow, group, mesh, once, part, put, shadow, stage, brass } from './models.js'
// Written by world.js and read by the scenes. Turn is when the last round began.
// A scene may direct the camera by setting camera to { eye, look, fov } and cover
// the screen by raising veil from 0 to 1. Look develops the picture: exposure,
// bloom, saturation, contrast and vignette, each 1 by default. All three reset when
// a scene is rebuilt.
export const view = {
  current: null,
  hover: null,
  focus: null,
  turn: 0,
  camera: null,
  veil: 0,
  look: {},
}
export const pointer = new T.Vector2()
export const updates = [],
  targets = [],
  labels = []
// Geometry, materials and textures made for the current scene only. They are
// disposed of when the next scene is up.
export const belongings = []
export const own = (thing) => (belongings.push(thing), thing)
export const clamp = T.MathUtils.clamp
export function fire(root, x, y, z, size) {
  const base = group(x, y, z, size, root)
  const material = once(
    'flame',
    () =>
      new T.ShaderMaterial({
        uniforms: { clock: { value: 0 } },
        transparent: true,
        side: T.DoubleSide,
        depthWrite: false,
        vertexShader: `varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
        fragmentShader: `varying vec2 st;uniform float clock;
 void main(){
 float y=st.y;
 float x=st.x-.5+.09*sin(y*6.-clock*4.)*y+.042*sin(clock*8.+y*13.);
 float v=length(vec2(x*mix(1.86,5.,y),y-.32));
 float f=1.-smoothstep(.25,.62,v);
 vec3 c=mix(vec3(1.,.19,.01),vec3(1.,.89,.42),f*f);
 gl_FragColor=vec4(c,f);
 }`,
      }),
  )
  const flame = put(base, new T.Mesh(disk, material))
  glow(base, 0, 0, 0.017, 0.45, 0.65, 0xff8724, 0.38)
  updates.push((t) => {
    const f = Math.sin(t * 8 + x * 47) + Math.sin(t * 13 + z * 39)
    material.uniforms.clock.value = t
    flame.scale.set(0.123, 0.192 + f * 0.026, 1)
    flame.rotation.z = 0.11 * f
  })
}
export function light(x, y, z, c, intensity, range, flame = false) {
  const o = put(stage, new T.PointLight(c, intensity, range, 1.65), x, y, z)
  if (flame)
    updates.push(
      (t) =>
        (o.intensity =
          intensity *
          (1 + 0.06 * Math.sin(t * 7 + x) + 0.03 * Math.sin(t * 12))),
    )
}
export function candles(x, y, z, size = 1) {
  const g = group(x, y, z, size)
  mesh('Candles', 0, 0, 0, 1, g)
  shadow(g, 0, 0.006, 0, 0.85, 0.55)
  for (let i = 0; i < 3; i++) fire(g, (i - 1) * 0.164, 0.373 + 0.062 * i, 0, 1)
  if (z > 0)
    light(x, y + 0.53 * size, z + 0.05, 0xff922d, 1.25 * size, 2.4, true)
}
export function archway(x, y, z, r, color, width) {
  for (let i = 0; i < 21; i++) {
    const a = (Math.PI * (i + 0.5)) / 21
    part(
      stage,
      'box',
      i === 10 ? brass : color,
      x + r * Math.cos(a),
      y + r * Math.sin(a),
      z,
      width,
      r * 0.148,
      i === 10 ? 0.35 : 0.3,
    ).rotation.z = a
  }
}
export function interactive(rig, selector, height) {
  rig.userData.selector = selector
  targets.push(rig)
  labels.push({ rig, height, selector })
}
