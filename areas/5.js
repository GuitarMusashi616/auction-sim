// Obsidian Spire: a platform of black glass in a storm, high above the clouds.
import * as T from '../assets/engine.js'
import { put, stage } from '../models.js'
import { updates, view } from '../scene.js'
import { NOISE, begin, calm, clock, hearth, motes, painted, reflections, setting, sky } from './place.js'
export const needs = ['areas/5']
const sun = [-6.5, 5.6, 3.2]
// A gap in the storm on the horizon lets pale evening light in.
const gap = [-0.18, 0.03, -1]
const flash = { value: 0 },
  strike = { value: new T.Vector3(0.3, 0.1, -1) }
// Distant lightning: a slow swell of light inside the clouds every 15 seconds or so.
// Never a hard flicker, and none at all for viewers who prefer less motion.
function lightning(t) {
  if (calm) return 0
  const n = Math.floor(t / 15),
    own = Math.abs((Math.sin(n * 91.7) * 4375.5) % 1)
  const age = t - n * 15 - 3 - own * 9
  strike.value.set(-0.75 + ((own * 7.3) % 1) * 1.5, 0.12, -1).normalize()
  const swell = (at, rise, fall) =>
    age < at ? 0 : Math.min(1, (age - at) / rise) * Math.exp(-Math.max(0, age - at - rise) / fall)
  return 0.6 * swell(0, 0.22, 0.3) + 0.75 * swell(0.65, 0.3, 0.7)
}
const heaven = `
 float h=max(d.y,0.);
 float near=max(0.,dot(d,toward));
 c=mix(vec3(.1,.145,.24),vec3(.035,.05,.1),smoothstep(0.,.45,h));
 c+=vec3(2.3,1.1,.42)*(pow(near,46.)*.8+pow(near,9.)*.13)*smoothstep(.17,.0,h);
 // The storm: heavy banks that turn slowly overhead.
 vec2 p=d.xz/(h+.12)+vec2(clock*.02,clock*.008);
 float n=fbm(p*.7);
 float m=fbm(p*1.7+n*2.6+vec2(clock*.012,0.));
 float bank=smoothstep(.34,.72,n*.5+m*.55);
 vec3 dark=mix(vec3(.1,.125,.19),vec3(.025,.034,.065),smoothstep(.02,.45,h));
 vec3 lit=mix(vec3(.17,.22,.33),vec3(.08,.11,.18),smoothstep(.02,.4,h))+vec3(1.2,.5,.17)*pow(near,16.)*smoothstep(.4,.05,h);
 vec3 storm=mix(lit,dark,smoothstep(.3,.68,m));
 c=mix(c,storm,bank*smoothstep(.03,.13,h));
 // Light inside the clouds, and the faint branch that causes it.
 float close=max(0.,dot(d,strike));
 c+=vec3(.75,.85,1.2)*flash*(pow(close,60.)*.55+pow(close,12.)*.07)*(.2+1.2*m);
 vec3 side=normalize(cross(strike,vec3(0.,1.,0.)));
 float x=dot(d,side)+.05*(noise(vec2(h*34.,strike.x*90.))-.5)+.016*(noise(vec2(h*130.,3.))-.5);
 float bolt=(smoothstep(.0035,.0008,abs(x))+.35*smoothstep(.02,.0,abs(x)))*step(0.,dot(d,strike));
 c+=vec3(.75,.9,1.25)*bolt*flash*smoothstep(.3,.2,h)*(.4+.6*noise(vec2(h*50.,1.)));`
// The tops of the clouds below: a rolling surface, shaded like something solid.
function clouds() {
  const geometry = new T.PlaneGeometry(150, 110, 150, 110)
  geometry.rotateX(-Math.PI / 2)
  geometry.translate(0, 0, -34)
  // Folded noise has round tops and narrow creases, like the heads of real clouds.
  const shape = `${NOISE}
 float puff(vec2 p){return abs(2.*noise(p)-1.);}
 float swell(vec2 q){
  vec2 p=q+vec2(clock*.22,clock*.07);
  float a=noise(p*.07),b=puff(p*.13+a*1.4),c=puff(p*.31+b*.5+vec2(clock*.015,0.));
  // Towers rise farther out, and the middle keeps clear of the spire.
  float tower=smoothstep(17.,55.,length(q-vec2(0.,-2.)))*smoothstep(.42,.8,noise(p*.06+4.));
  return a*2.3+b*2.2+c*1.15+tower*(2.2+1.3*b+.5*c);
 }`
  const mesh = new T.Mesh(
    geometry,
    new T.ShaderMaterial({
      uniforms: { clock, flash, strike, toward: { value: new T.Vector3(...gap).normalize() } },
      vertexShader: `varying vec3 at;uniform float clock;${shape}
 void main(){
  at=position;at.y=-5.1+swell(at.xz);
  gl_Position=projectionMatrix*viewMatrix*vec4(at,1.);
 }`,
      fragmentShader: `varying vec3 at;uniform float clock,flash;uniform vec3 strike,toward;${shape}
 float full(vec2 p){vec2 q=p+vec2(clock*.22,clock*.07);float w=.3*noise(q*.9);return swell(p)+.62*puff(q*.72+w+vec2(clock*.03,0.))+.32*puff(q*1.6+w)+.15*puff(q*3.7+w)+.1*fbm(q*3.);}
 void main(){
  vec2 p=at.xz;
  float far=length(at-cameraPosition),e=.14+far*.007;
  float h=full(p);
  vec3 n=normalize(vec3(h-full(p+vec2(e,0.)),e*1.1,h-full(p+vec2(0.,e))));
  float sunny=clamp(dot(n,normalize(vec3(-.62,.5,.2)))*.6+.42,0.,1.);
  float deep=smoothstep(1.6,5.2,h);
  vec3 c=mix(vec3(.02,.032,.07),vec3(.1,.14,.24),deep);
  c=mix(c,vec3(.36,.44,.62),sunny*sunny*(.12+.88*deep));
  vec3 ray=normalize(at-cameraPosition);
  float near=pow(max(0.,dot(ray,toward)),6.);
  // Low light from the gap catches the far side of every swell.
  c+=vec3(1.7,.86,.36)*near*(.1+.9*clamp(-n.z,0.,1.));
  c+=vec3(.7,.8,1.1)*flash*pow(max(0.,dot(ray,normalize(strike*vec3(1.,0.,1.)))),40.)*.3;
  c=mix(c,vec3(.1,.145,.24)+vec3(2.3,1.1,.42)*(pow(max(0.,dot(ray,toward)),46.)*.8+pow(max(0.,dot(ray,toward)),9.)*.13),.85*smoothstep(35.,120.,far));
  // The far side of a swell thins out instead of ending in a hard edge. Rows are
  // drawn from the back to the front, so what lies behind shows through.
  vec2 g=vec2(1.2,0.);
  vec3 broad=normalize(vec3(swell(p-g)-swell(p+g),2.4,swell(p-g.yx)-swell(p+g.yx)));
  float facing=dot(broad,-ray)+.16*(fbm(p*1.3+vec2(clock*.1,0.))-.5);
  gl_FragColor=vec4(c,smoothstep(-.02,.2+.1*smoothstep(60.,20.,far),facing));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`,
      transparent: true,
    }),
  )
  mesh.frustumCulled = false
  mesh.renderOrder = 1
  return mesh
}
// Torn cloud that the wind drags over the platform, behind and in front of the fight.
function wisps() {
  const count = 7
  const geometry = new T.InstancedBufferGeometry()
  const base = new T.PlaneGeometry(1, 1)
  geometry.index = base.index
  geometry.attributes.position = base.attributes.position
  geometry.attributes.uv = base.attributes.uv
  const at = [
    [-1, -0.2, -5.6, 15, 1.9, 0.6],
    [2, 0.1, -7.5, 18, 2.8, 0.7],
    [0, -0.35, -3.6, 13, 1.1, 0.34],
    [-7.4, 0.2, -1.2, 5.5, 2, 0.45],
    [7.6, 0.2, -1, 5.5, 2, 0.45],
    [0, 4.4, -9, 24, 3.2, 0.3],
    [0, -0.35, 3.7, 11, 0.75, 0.26],
  ]
  geometry.setAttribute('at', new T.InstancedBufferAttribute(new Float32Array(at.flatMap((a) => a.slice(0, 3))), 3))
  geometry.setAttribute('span', new T.InstancedBufferAttribute(new Float32Array(at.flatMap((a) => a.slice(3))), 3))
  geometry.instanceCount = count
  const mesh = new T.Mesh(
    geometry,
    new T.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { clock },
      vertexShader: `attribute vec3 at,span;varying vec2 st;varying float own,dense;
 void main(){st=uv;own=at.x*1.7+at.z;dense=span.z;
  gl_Position=projectionMatrix*viewMatrix*vec4(at+vec3(position.x*span.x,(position.y+.5)*span.y,0.),1.);}`,
      fragmentShader: `varying vec2 st;varying float own,dense;uniform float clock;${NOISE}
 void main(){
  vec2 p=vec2(st.x*4.5+own-clock*.32,st.y*1.7+own);
  float n=fbm(p+vec2(0.,fbm(p*.8)*.9));
  float a=smoothstep(.38,.78,n)*smoothstep(0.,.18,st.x)*smoothstep(1.,.82,st.x)*smoothstep(0.,.25,st.y)*smoothstep(1.,.35,st.y);
  gl_FragColor=vec4(vec3(.17,.225,.34),a*dense);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`,
    }),
  )
  mesh.frustumCulled = false
  mesh.renderOrder = 2
  return mesh
}
const made = () =>
  setting('areas/5', (p) => {
    const { map: frost } = p.iron.material
    // Volcanic glass: dark, sharp and shiny, with pale dust in the hollows.
    const glass = (about) =>
      painted(p.floor.material, { rough: 0.26, metal: 0.05, tint: 0xb9bdc9, gain: 0.8, over: frost, overTint: 0xa9b4c6, overSize: 0.55, overTop: 0.12, wornTint: 0xc4dcff, worn: 2.2, vary: [0.6, 1.25], ...about })
    const plain = (about) => painted(p.iron.material, { vary: [0.6, 1.2], ...about })
    const spike = glass({ rough: 0.2, overTop: 0.3, overAll: -0.12, worn: 3 })
    const paint = {
      floor: glass({ rough: 0.4, worn: 1.6, tint: 0xb4bccc, gain: 1 }),
      cliff: glass({ rough: 0.45 }),
      spikes: spike,
      splinters: spike,
      peaks: glass({ rough: 0.4, worn: 1.2 }),
      iron: plain({ tint: 0x8c7a6c, metal: 0.7, rough: 0.5 }),
      camp: glass({ rough: 0.3 }),
      campcoal: plain({ tint: 0x3a3230 }),
      campcloth: plain({ tint: 0xc08a5e, relief: 0.4, rough: 0.95 }),
      camphide: plain({ tint: 0xb98d66, relief: 0.35, rough: 0.9, worn: 0.35, vary: [0.7, 1.25] }),
      campwood: plain({ tint: 0x8a5f42, relief: 0.6 }),
    }
    paint.camphide.side = paint.campwood.side = T.DoubleSide
    const still = new T.Group()
    const camp = []
    for (const [name, mat] of Object.entries(paint)) {
      const mesh = p[name]
      mesh.material = mat
      mesh.receiveShadow = true
      mesh.castShadow = !['floor', 'cliff', 'peaks'].includes(name)
      if (name.startsWith('camp')) camp.push(mesh)
      else still.add(mesh)
    }
    still.add(
      sky(heaven, { flash, strike }, 'uniform float flash;uniform vec3 strike;'),
      clouds(),
      wisps(),
      // Ice carried by the wind, near and far.
      motes({ count: 190, box: [-8, 0, -8, 16, 6, 14], wind: [5.2, -1.3, 0.7], size: 0.17, tint: [0xd3e2fa, 0.62], flutter: 0.12, streak: 1, soft: 1 }),
      motes({ count: 130, box: [-9, 0, -10, 18, 6, 16], wind: [2.6, -0.5, 0.4], size: 0.028, tint: [0xdfeaff, 0.95], flutter: 0.3 }),
    )
    camp.push(motes({ count: 34, box: [-0.4, 0.3, -0.35, 1.6, 1.8, 1], wind: [0.75, 0.6, 0], size: 0.022, tint: [0xff9a3c, 3], glow: true, flutter: 0.14 }))
    return {
      still,
      camp,
      mirror: reflections({ top: 0x141c2e, side: 0x4a5e7e, floor: 0x222c3e, lamps: [[-0.18, 0.08, -1, 0xffd9a8, 1.6, 0.35], [-0.7, 0.6, 0.35, 0xe4efff, 9, 0.45], [0.8, 0.25, 0.5, 0x9db8e0, 3, 0.7]] }),
    }
  })
export function build() {
  const { still, mirror } = made()
  begin({
    mirror,
    fog: 0x3f4f6e,
    density: 0.02,
    sun,
    shine: 0xe2ecff,
    power: 3.6,
    sky: 0xa8bce2,
    ground: 0x66748c,
    fill: 1.7,
    // The gap on the horizon draws a warm line around everyone.
    back: [0xffd6b0, 0.75, [-1.6, 2.4, -8]],
    gleam: 0x5a3418,
    toward: gap,
    depths: [-0.9, -4.2, 0.96, 0],
    box: 10,
  })
  const far = put(stage, new T.DirectionalLight(0xc4d6ff, 0), 0, 5, -8)
  updates.push((t) => {
    flash.value = lightning(t)
    far.position.set(strike.value.x * 9, 5, -8)
    far.intensity = flash.value * 0.5
  })
  view.look = { exposure: 1.1, vignette: 0.85, saturation: 1.06 }
  stage.add(still)
}
export function camp(root) {
  return hearth(root, made().camp, { wide: 0.66, tall: 0.62, y: 0.14, power: 10 })
}
