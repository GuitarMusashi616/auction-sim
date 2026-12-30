// Ashen Cathedral: the nave after the fire, with ash still falling.
import * as T from '../assets/engine.js'
import { glow, put, stage } from '../models.js'
import { light, view } from '../scene.js'
import { begin, clock, flames, hearth, motes, painted, reflections, scatter, setting, shaft, sky } from './place.js'
export const needs = ['areas/4']
// Sunlight falls through the broken roof and the windows, toward the camera.
const sun = [4.6, 7.4, -9]
const heaven = `
 float h=max(d.y,0.);
 float near=max(0.,dot(d,toward));
 c=mix(vec3(1.3,.62,.26),vec3(.4,.32,.32),smoothstep(0.,.75,h));
 // Smoke rolls slowly past the windows.
 vec2 p=d.xy/(abs(d.z)+.2)*3.;
 float n=fbm(p*1.3+vec2(clock*.03,-clock*.02));
 float m=fbm(p*2.6+n*2.5-vec2(0.,clock*.05));
 c*=mix(.4,1.4,smoothstep(.3,.75,m));
 c+=vec3(2.4,1.25,.45)*pow(near,9.)*.8;`
// What is left of the stained glass, lit from behind.
function panes() {
  const mat = new T.ShaderMaterial({
    uniforms: { clock },
    side: T.DoubleSide,
    vertexShader: `attribute vec3 _mix;varying float own;varying vec3 at;
 void main(){own=_mix.x;vec4 p=modelMatrix*vec4(position,1.);at=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`,
    fragmentShader: `varying float own;varying vec3 at;uniform float clock;
 float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
 float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
 void main(){
  vec3 c=own<.38?vec3(1.,.5,.13):own<.62?vec3(.95,.2,.09):own<.8?vec3(.16,.34,.62):vec3(.95,.76,.42);
  // Soot, bubbles and light that shifts with the smoke outside.
  float dirt=noise(at.xy*7.)*.55+noise(at.xy*26.)*.45;
  c*=mix(.3,1.5,smoothstep(.2,.8,dirt));
  c*=.8+.4*noise(at.xy*.6+vec2(clock*.12,-clock*.07));
  gl_FragColor=vec4(c*1.55,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`,
  })
  return mat
}
// Coals that breathe under the fallen beams.
function coals(p) {
  const mesh = scatter(
    p.at_coals,
    p.coal,
    new T.ShaderMaterial({
      uniforms: { clock },
      vertexShader: `attribute vec2 about;varying float own;varying vec3 at;
 void main(){own=about.y;at=position*30.;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}`,
      fragmentShader: `varying float own;varying vec3 at;uniform float clock;
 void main(){
  float a=.5+.5*sin(clock*(.7+own)+own*40.+at.x*1.4+at.z);
  float k=smoothstep(-.2,1.2,a+.4*sin(at.y*3.+at.x*2.));
  gl_FragColor=vec4(mix(vec3(.05,.03,.025),vec3(2.6,.62,.1),k*k*(.35+.65*own)),1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`,
    }),
  )
  return mesh
}
// Three candles for each stand, some burned lower than others.
function candles(root, x, y, z) {
  const wax = (candles.wax ||= new T.MeshStandardMaterial({ color: 0xd9c6a0, emissive: 0xff8a3a, emissiveIntensity: 0.28, roughness: 0.6 }))
  ;[
    [-0.09, 0.03, 0.17],
    [0.08, 0.06, 0.11],
    [0.02, -0.09, 0.22],
  ].forEach(([dx, dz, h], i) => {
    const o = put(root, new T.Mesh(new T.CylinderGeometry(0.03, 0.036, h, 10), wax), x + dx, y + h / 2, z + dz)
    o.castShadow = true
    flames(root, x + dx, y + h - 0.02, z + dz, 0.08, 0.17 - i * 0.015, 1)
  })
  glow(root, x, y + 0.25, z, 1.5, 1.5, 0xff8a3c, 0.2)
}
const made = () =>
  setting('areas/4', (p) => {
    const { map: ash } = p.dust.material
    const stone = (about) => painted(p.floor.material, { over: ash, overTint: 0xe6e6ea, overSize: 0.6, wornTint: 0xffe2c0, ...about })
    const wood = (about) => painted(p.timber.material, { over: ash, overTint: 0xbfbab8, overSize: 0.7, wornTint: 0xc7bdb6, worn: 1.1, overTop: 0.36, vary: [0.6, 1.25], rough: 0.7, ...about })
    const wall = stone({ vary: [0.34, 1.16], worn: 0.5, overTop: 0.5, overAll: -0.06 })
    const burned = wood()
    const paint = {
      floor: stone({ vary: [0.46, 1.08], worn: 0.5, overTop: 0, rough: 0.62 }),
      dust: painted(p.dust.material, { vary: [0.95, 0.95], tint: 0xc9c4c2, relief: 1.1 }),
      walls: wall,
      piers: stone({ vary: [0.6, 1.1], worn: 0.6, overTop: 0.5, overAll: -0.06 }),
      altar: wall,
      rubble: wall,
      core: stone({ tint: 0x5b5450, vary: [1, 1] }),
      timber: burned,
      pews: wood({ tint: 0xc4a294, worn: 0.8 }),
      iron: wood({ tint: 0x8f8b90, metal: 0.6, rough: 0.5, relief: 0.4, overAll: -0.3 }),
      lead: wood({ tint: 0x504a48, relief: 0.2, overAll: -1 }),
      glass: panes(),
    }
    paint.camp = wall
    paint.campwood = wood({ tint: 0xffc39c, worn: 0.9, overAll: -0.25 })
    paint.campcloth = stone({ tint: 0xa08a78, relief: 0.35, overAll: -0.5, overTop: 0.3, vary: [0.5, 1.15], rough: 0.95 })
    paint.campiron = wood({ tint: 0xf0b878, metal: 0.85, rough: 0.38, relief: 0.25, overAll: -1, vary: [1.6, 2.1] })
    const still = new T.Group()
    const camp = []
    for (const [name, mat] of Object.entries(paint)) {
      const mesh = p[name]
      mesh.material = mat
      mesh.receiveShadow = true
      mesh.castShadow = !['floor', 'dust', 'glass', 'core', 'lead'].includes(name)
      if (name.startsWith('camp')) camp.push(mesh)
      else still.add(mesh)
    }
    still.add(
      coals(p),
      sky(heaven),
      // Ash: large flakes near the camera and fine dust beyond.
      motes({ count: 260, box: [-7, 0, -9, 14, 7, 15], wind: [0.1, -0.24, 0.05], size: 0.055, tint: [0xd8d0cc, 0.95], flutter: 0.4, soft: 0.45 }),
      motes({ count: 240, box: [-6, 0, -14, 12, 8, 17], wind: [0.05, -0.1, 0.04], size: 0.02, tint: [0xffd8a8, 1.1], glow: true }),
      motes({ count: 34, box: [-3.5, 0.1, -10.5, 8, 4.5, 8], wind: [0.1, 0.42, 0.05], size: 0.022, tint: [0xff8a34, 3], glow: true, flutter: 0.35 }),
      shaft([0.5, 6.2, -14.8], [-1.6, 0, -5.6], 1.9, 0xffb870, 0.62, 1.25),
      shaft([-2.9, 5.6, -14.8], [-4.4, 0, -6.6], 1.2, 0xffb870, 0.48, 1.3),
      shaft([3.6, 5.6, -14.8], [2.0, 0, -6.0], 1.2, 0xffb870, 0.48, 1.3),
      shaft([3.2, 9.6, -8.2], [0.2, -0.4, -2.2], 1.5, 0xffca90, 0.3, 1.4),
    )
    candles(still, -3.15, 1.54, -1.98)
    candles(still, 3.35, 1.54, -2.05)
    camp.push(motes({ count: 26, box: [-0.5, 0.35, -0.35, 1, 2.1, 1], wind: [0.06, 0.62, 0], size: 0.022, tint: [0xff9a3c, 3], glow: true, flutter: 0.12 }))
    return {
      still,
      camp,
      mirror: reflections({ top: 0x7c7470, side: 0x6e5f58, floor: 0x3a322e, lamps: [[0.1, 0.35, -1, 0xffb870, 12, 0.5], [0.4, 0.9, -0.5, 0xffe0b8, 8, 0.5], [-0.7, 0.3, 0.6, 0xffa050, 2, 0.6]] }),
    }
  })
export function build() {
  const { still, mirror } = made()
  begin({
    mirror,
    fog: 0x6f6764,
    density: 0.04,
    sun,
    shine: 0xffd6a8,
    power: 6.5,
    sky: 0xc8cde0,
    ground: 0x6e5a4e,
    fill: 1.35,
    // Light from the open side of the nave, where the camera stands.
    back: [0xffe6cc, 1.5, [-4, 5, 7]],
    gleam: 0x7a4418,
    toward: [0.1, 0.22, -1],
    box: 10,
  })
  light(-3.15, 1.9, -1.75, 0xff9448, 7, 6.5, true)
  light(3.35, 1.9, -1.8, 0xff9448, 7, 6.5, true)
  view.look = { exposure: 1.08, vignette: 0.8 }
  stage.add(still)
}
export function camp(root) {
  return hearth(root, made().camp)
}
