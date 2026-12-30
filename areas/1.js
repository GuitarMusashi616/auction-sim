// Howling Burrows: a den under the roots of an old tree, lit by the moon.
import * as T from '../assets/engine.js'
import { group, once, stage } from '../models.js'
import { light, updates } from '../scene.js'
import { spots } from '../arenas.js'
import { atmosphere, campfire, color, flat, ground, haze, hazeCode, motes, noise, pieces, show, skin, veil } from './cavern.js'
export const needs = ['areas/1']
const air = haze({
  low: color(0x2c4250, 0.42),
  high: color(0x16222c, 0.5),
  from: 0,
  to: 7,
  density: 0.042,
  glow: color(0x6f9fc0, 0.3),
  toward: [0.13, 0.02, -1],
  spread: 26,
})
// Where the moon falls, for the shine on roots and bones.
const moon = [-1.7, 6.5, -3.6]
// Fine roots and grass move in the draft. Alpha holds how far each point may swing.
const sway = (material, key, reach, side) => {
  const before = material.onBeforeCompile
  material.side = side
  material.onBeforeCompile = (shader) => {
    before(shader)
    shader.vertexShader =
      'uniform float time;' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
 transformed.xz+=vec2(sin(time*.9+position.x*1.7+position.z),cos(time*.7+position.z*1.9+position.x*.6))*baked.a*${reach.toFixed(3)};`,
      )
  }
  material.customProgramCacheKey = () => 'cavern sway ' + key
  return material
}
const parts = () =>
  once('burrow parts', () => {
    const p = pieces('areas/1')
    const bark = p.tile_bark.material,
      soil = p.tile_soil.material,
      moss = p.tile_moss.material
    const lit = { air, source: moon, reach: [5, 9], fill: 0.12, reflect: 0.25 }
    const skins = { air, light: moon, reach: [5, 9], fill: 0.12, reflect: 0.25 }
    return {
      p,
      wall: ground('burrow wall', { ...lit, base: soil, over: moss, scale: 0.34, overScale: 0.55, relief: 1.2, bend: 0.5, gain: 1.7, gloss: 0.1 }),
      earth: ground('burrow earth', { ...lit, base: soil, over: moss, scale: 0.4, overScale: 0.5, relief: 1.1, bend: 0.35, gain: 1.15, gloss: 0.15 }),
      roots: skin('burrow roots', bark, { ...skins, moss, bend: 0.6, gain: 1.3, gloss: 0.25 }),
      hang: sway(skin('burrow hang', bark, { ...skins, gain: 1.5 }), 'hang', 0.16, T.FrontSide),
      bones: skin('burrow bones', p.bones.material, { ...skins, painted: true, bend: 0.6, gain: 1.25 }),
      grass: sway(
        skin('burrow grass', {}, {
          ...skins,
          gain: 1.4,
          last: 'outgoingLight*=mix(vec3(.05,.062,.02),vec3(.36,.45,.17),smoothstep(0.,.33,lit.a));',
        }),
        'grass',
        0.09,
        T.DoubleSide,
      ),
      prop: skin('burrow prop', p.camp.material, { air, light: [0, 0.5, 0.1], painted: true, reflect: 1 }),
    }
  })
// A beam seen from the side: bright in the middle, with dust drifting through.
const shaft = () =>
  veil(
    'burrow shaft',
    `varying vec2 st;varying vec3 spot;varying float rim;
void main(){st=uv;vec4 p=modelMatrix*vec4(position,1.);spot=p.xyz;
 vec3 n=normalize(mat3(modelMatrix)*normal);rim=abs(dot(n,normalize(cameraPosition-p.xyz)));gl_Position=projectionMatrix*viewMatrix*p;}`,
    `varying vec2 st;varying vec3 spot;varying float rim;uniform vec3 tint;
void main(){
 float streak=texture2D(noiseMap,vec2(st.x*2.,.1+time*.006)).r*.8+texture2D(noiseMap,vec2(st.x*3.,.6-time*.004)).g*.3;
 float dust=.7+.6*texture2D(noiseMap,vec2(spot.x*.16+time*.008,spot.y*.13+time*.011)).g;
 float a=pow(rim,2.2)*smoothstep(.12,.85,streak)*dust*smoothstep(0.,.3,st.y)*smoothstep(1.,.8,st.y);
 gl_FragColor=vec4(tint*a,1.);}`,
    { tint: { value: color(0x9cc8e8, 0.55) } },
  )
// Low mist that parts around the fight.
const mist = () =>
  veil(
    'burrow mist',
    flat,
    `varying vec2 st;varying vec3 spot;uniform vec3 tint;
void main(){
 float a=texture2D(noiseMap,spot.xz*.045+vec2(time*.007,time*.002)).r,b=texture2D(noiseMap,spot.xz*.09-vec2(time*.009,-time*.004)+a*.2).r;
 float m=smoothstep(.42,.78,a*.55+b*.55)*smoothstep(-1.7,-3.6,spot.z)*smoothstep(0.,.18,st.x)*smoothstep(1.,.82,st.x)*smoothstep(1.,.8,st.y);
 gl_FragColor=vec4(tint*m,1.);}`,
    { tint: { value: color(0x7fa6bd, 0.12) } },
  )
// Something watches from the side burrows, blinks and moves on.
const eyes = () =>
  veil(
    'burrow eyes',
    flat,
    `varying vec2 st;varying vec3 spot;uniform vec3 tint;
void main(){vec2 p=(st-.5)*vec2(4.,2.);p.x=abs(p.x)-.95;p.y-=p.x*.35;
 float a=exp(-dot(p*vec2(3.4,5.),p*vec2(3.4,5.))*2.2);gl_FragColor=vec4(tint*a,1.);}`,
    { tint: { value: color(0xffb545, 2.6) } },
  )
const sky = () =>
  once(
    'burrow sky',
    () =>
      new T.ShaderMaterial({
        uniforms: { ...air },
        vertexShader: flat,
        fragmentShader: `varying vec2 st;varying vec3 spot;${hazeCode}
void main(){float d=length(st-.5)*2.;vec3 c=mix(vec3(.75,1.05,1.35),vec3(.2,.34,.5),smoothstep(.0,.9,d));
 gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`,
        side: T.DoubleSide,
      }),
  )
const cone = (key, top, bottom, height) =>
  once(key, () => new T.CylinderGeometry(top, bottom, height, 28, 1, true).translate(0, height / 2, 0))
export function build() {
  const m = parts(),
    { p } = m
  atmosphere({
    background: 0x05080b,
    fog: 0x1b2a33,
    density: 0.018,
    sky: 0xaec6da,
    soil: 0x6a4c30,
    fill: 1.05,
    key: 0xffe3c2,
    from: [-4.5, 7.5, 5.5],
    power: 2.5,
  })
  show(stage, p.den, m.wall, { receive: false })
  show(stage, p.earth, m.earth)
  show(stage, p.roots, m.roots, { receive: false })
  show(stage, p.hang, m.hang, { receive: false })
  show(stage, p.bones, m.bones)
  show(stage, p.stones, m.earth)
  show(stage, p.grass, m.grass, { receive: false })
  // The night sky above both openings.
  const round = once('burrow round', () => new T.CircleGeometry(1, 32).rotateX(Math.PI / 2))
  for (const [x, y, z, r] of [
    [-1.9, 9.9, -3.9, 1.7],
    [3, 14.9, -16.4, 3.2],
  ]) {
    const o = new T.Mesh(round, sky())
    o.position.set(x, y, z)
    o.scale.setScalar(r)
    stage.add(o)
  }
  for (const [key, x, z, top, bottom, high, lean] of [
    ['burrow beam', -1.1, -3.15, 0.75, 1.5, 9, 0.085],
    ['burrow beam in', -1.0, -3.2, 0.3, 0.75, 9, 0.095],
    ['burrow beam far', 2.4, -15.6, 1.7, 3.4, 14, 0.04],
    ['burrow beam far in', 2.9, -15.4, 0.8, 1.6, 14, 0.03],
  ]) {
    const o = new T.Mesh(cone(key, top, bottom, high), shaft())
    o.position.set(x, -0.1, z)
    o.rotation.z = lean
    stage.add(o)
  }
  const sheet = once('burrow sheet', () => new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2))
  for (const [y, z] of [
    [0.16, -8],
    [0.36, -9],
    [0.62, -11],
  ]) {
    const o = new T.Mesh(sheet, mist())
    o.position.set(0, y, z)
    o.scale.set(24, 1, 17)
    stage.add(o)
  }
  const pairs = [
    [-7.9, 0.95, -6.6, 0.5, 0.45],
    [-8.6, 0.55, -7.5, 0.4, 0.35],
    [8.2, 0.75, -6.1, -0.5, 0.42],
    [-2.6, 1.0, -15, 0.1, 0.4],
  ].map(([x, y, z, turn, size]) => {
    const o = new T.Mesh(
      once('burrow plane', () => new T.PlaneGeometry(1, 1)),
      eyes(),
    )
    o.position.set(x, y, z)
    o.rotation.y = turn
    o.scale.set(size, size * 0.5, 1)
    stage.add(o)
    return { o, x, size }
  })
  updates.push((t) =>
    pairs.forEach(({ o, x, size }, i) => {
      const cycle = (t * 0.11 + i * 0.37) % 1,
        blink = Math.abs(((t * 0.31 + i * 0.6) % 1) - 0.5) < 0.018
      o.visible = cycle < 0.62 && !blink
      o.position.x = x + Math.sin(t * 0.4 + i * 2) * 0.12
      o.scale.y = size * 0.5 * Math.min(1, Math.min(cycle, 0.62 - cycle) * 16)
    }),
  )
  // Moonlight on shoulders from behind, and the faint warmth of the side burrows.
  light(-1.2, 3.1, -2.4, 0x9fd0ff, 20, 8)
  light(4.6, 2.6, -2.6, 0x8fbdf0, 11, 7)
  stage.add(
    motes('burrow dust', 120, {
      box: [-2.6, 0.1, -4.3, 0.5, 5, -2.2],
      path: `p.x+=sin(time*.13+r.x*30.)*.5;p.y=.1+mod(p.y-time*(.02+.04*r.y),5.);p.z+=cos(time*.11+r.z*30.)*.4;fade=(.35+.65*sin(time*.6+r.w*40.)*sin(time*.6+r.w*40.));grow=.6+r.x;`,
      tint: color(0xbfe0f5, 0.9),
      size: 0.018,
      soft: 1.2,
    }),
    motes('burrow flies', 26, {
      box: [-7, 0.3, -9, 7, 2.6, -1.8],
      path: `p+=vec3(sin(time*.31+r.x*40.)*1.1,sin(time*.43+r.y*40.)*.45,cos(time*.27+r.z*40.)*.9);fade=smoothstep(.2,.9,sin(time*(.7+r.x)+r.w*40.));`,
      tint: color(0xd8e06a, 1.7),
      size: 0.036,
      soft: 1.8,
      seed: 4,
    }),
    motes('burrow crumbs', 22, {
      box: [-5, 4.4, -6, 5, 5.4, -1.5],
      path: `float u=fract(time*(.07+.05*r.x)+r.y);p.y-=5.6*u*u*4.;fade=step(u,.5);`,
      tint: color(0x54402c, 0.9),
      size: 0.02,
      soft: 0.4,
      blending: T.NormalBlending,
      seed: 6,
    }),
  )
}
export function camp(root) {
  const { p, prop } = parts()
  const [x, z] = spots.camp
  const base = group(x, 0, z, 1, root)
  show(base, p.camp, prop, { cast: true })
  campfire(root, x, 0.05, z, 1)
}
