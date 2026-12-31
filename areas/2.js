// Drowned Mines: timber walkways through a flooded shaft.
import * as T from '../assets/engine.js'
import { glow, group, once, stage } from '../models.js'
import { light, updates } from '../scene.js'
import { handheld } from '../device.js'
import { graphics, mirrors } from '../renderer.js'
import { spots } from '../arenas.js'
import { atmosphere, campfire, clock, color, flat, ground, haze, hazeCode, motes, noise, pieces, show, skin, veil } from './cavern.js'
export const needs = ['areas/2']
const WATER = -0.52
// Where water falls from the shaft.
const FALL = [-4.1, -6.0]
const air = haze({
  low: color(0x173c3a, 0.3),
  high: color(0x0d1c1f, 0.55),
  from: -0.5,
  to: 5.5,
  density: 0.04,
  glow: color(0xb0703a, 0.16),
  toward: [0.12, 0, -1],
  spread: 40,
})
const lamps = [
  [-2.62, 3.35, -3.0, 0.58],
  [2.72, 3.2, -3.0, 0.72],
  [1.55, 2.5, -9.3, 0.34],
  [0.55, 2.45, -15.9, 0.34],
  [2.0, 2.5, -23.9, 0.34],
  [4.05, 1.5, -7.5, 0.3],
]
// Light thrown up by the moving water plays over rock and timber.
const ripple = (wet) => `
 float high=spot.y+.52;
 float a=texture2D(noiseMap,spot.xz*.16+spot.y*.13+time*.012).b,b=texture2D(noiseMap,spot.zx*.19-spot.y*.11-time*.015).b;
 float web=pow(1.-min(1.,abs(a-b)*3.6),6.)*exp(-high*.62)*smoothstep(-.02,.1,high);
 outgoingLight+=diffuseColor.rgb*bounce*vec3(1.1,2.1,1.8)*web*reachOut;
 outgoingLight*=mix(vec3(${wet}),vec3(1.),smoothstep(.0,.42,high+.16*(b-.5)));`
const parts = () =>
  once('mine parts', () => {
    const p = pieces('areas/2')
    const from = { air, reach: [5, 9], fill: 0.12, reflect: 0.45 }
    const extra = { noiseMap: { value: noise } }
    const near = 'float reachOut=mix(1.,.45,reach);'
    const lit = { ...from, light: [0.4, 2.9, -4] }
    return {
      p,
      rock: ground('mine rock', {
        ...from,
        base: p.tile_rock.material,
        over: p.tile_rock.material,
        overTint: color(0x86bfa6, 1.1),
        overSlope: [-0.6, 0.1],
        source: [0.4, 2.6, -4.5],
        scale: 0.36,
        overScale: 0.36,
        relief: 1.1,
        bend: 0.75,
        gain: 1.6,
        gloss: 0.32,
        wet: 0.75,
        last: near + ripple('.5,.62,.58'),
      }),
      wood: skin('mine wood', p.tile_wood.material, { ...lit, extra, bend: 0.4, gain: 1.05, gloss: 0.35, last: 'float reachOut=.3;' + ripple('.34,.42,.36') }),
      gear: skin('mine gear', p.gear.material, { ...lit, extra, painted: true, gain: 1.25, gloss: 0.6, reflect: 0.7, last: 'float reachOut=.4;' + ripple('.4,.5,.44') }),
      lamp: skin('mine lamp', p.lamp.material, { ...lit, painted: true, shine: 5, fill: 1.6, reflect: 1 }),
      prop: skin('mine prop', p.camp.material, { air, light: [0, 0.6, 0.1], painted: true, reflect: 1 }),
    }
  })
// Dark water that mirrors the lamps. Drops leave rings on it.
const water = () =>
  once('mine water', () => {
    const o = new T.Reflector(new T.PlaneGeometry(34, 42), {
      textureWidth: 896,
      textureHeight: 504,
      clipBias: 0.003,
      multisample: 0,
      shader: {
        name: 'mine water',
        uniforms: { tDiffuse: { value: null }, color: { value: null }, textureMatrix: { value: null } },
        vertexShader: `uniform mat4 textureMatrix;varying vec4 st;varying vec3 spot;
void main(){st=textureMatrix*vec4(position,1.);vec4 p=modelMatrix*vec4(position,1.);spot=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`,
        fragmentShader: `uniform sampler2D tDiffuse,noiseMap;uniform float time;varying vec4 st;varying vec3 spot;
${hazeCode}
float rand(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}
vec2 ring(vec2 to,float age,float wide){
 float d=length(to)+1e-4,x=d-age*wide;
 return to/d*sin(x*34.)*exp(-x*x*90.)*(1.-age)*(1.-age);
}
vec2 drops(vec2 p){
 vec2 sum=vec2(0.);
 for(int i=0;i<2;i++){
  vec2 q=p/2.1+float(i)*3.7,cell=floor(q);
  float r=rand(cell+float(i)*9.),beat=time*(.22+.2*r)+r*7.;
  vec2 at=vec2(rand(cell+floor(beat)),rand(cell-floor(beat)))*.4+.3;
  sum+=ring((q-cell-at)*2.1,fract(beat),.62)*step(.45,r);
 }
 return sum;
}
void main(){
 vec2 p=spot.xz;
 vec2 a=texture2D(noiseMap,p*.11+vec2(time*.009,time*.004)).rg,b=texture2D(noiseMap,p*.23-vec2(time*.007,-time*.012)).rg;
 vec2 tilt=(a+b-1.)*.1+drops(p)*.11;
 vec2 to=p-vec2(${FALL[0].toFixed(1)},${FALL[1].toFixed(1)});
 float away=length(to);
 tilt+=to/away*sin(away*11.-time*7.)*.09*exp(-away*.75);
 vec3 eye=normalize(cameraPosition-spot);
 vec3 up=normalize(vec3(tilt.x,1.,tilt.y));
 vec4 at=st;at.xy+=tilt*vec2(.9,1.9)*min(at.w,9.)*.32;
 vec3 mirror=texture2DProj(tDiffuse,at).rgb;
 float skim=pow(1.-max(dot(eye,up),0.),2.2);
 float murk=texture2D(noiseMap,p*.05+a*.04).r;
 vec3 deep=mix(vec3(.003,.018,.019),vec3(.01,.052,.047),murk);
 deep+=vec3(.05,.16,.15)*exp(-away*.6);
 vec3 c=deep*(1.-skim)+mirror*vec3(.95,1.,.94)*mix(.25,1.35,skim);
 float foam=smoothstep(.5,.75,texture2D(noiseMap,to*.5+time*.05).g)*exp(-away*2.6);
 c+=vec3(.2,.3,.3)*foam;
 gl_FragColor=vec4(hazed(c,spot),mix(.8,1.,skim));
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`,
      },
    })
    // The mirror copies its settings, so the shared ones go in afterwards.
    Object.assign(o.material.uniforms, { ...air, time: clock, noiseMap: { value: noise } })
    o.material.transparent = true
    o.rotation.x = -Math.PI / 2
    o.position.set(0, WATER, -13)
    // The mirror draws the place a second time. Lower settings draw it smaller,
    // and the lowest only every third frame. So do phones.
    const reflect = o.onBeforeRender
    o.onBeforeRender = () => {}
    let level,
      frame = 0
    o.reflect = (...scene) => {
      if (level !== graphics.level) {
        level = graphics.level
        const size = { low: 0.4, medium: 0.65 }[level] || 1
        o.getRenderTarget().setSize(Math.round(896 * size), Math.round(504 * size))
        frame = 0
      }
      o.updateWorldMatrix(true, false)
      if (!(handheld || level === 'low') || frame++ % 3 === 0) reflect.apply(o, scene)
    }
    mirrors.push(o)
    return o
  })
const stream = () =>
  veil(
    'mine stream',
    flat,
    `varying vec2 st;varying vec3 spot;
void main(){
 float fall=st.y*st.y*.6+st.y*.5;
 float a=texture2D(noiseMap,vec2(st.x*.5,fall*.7+time*.55)).r,b=texture2D(noiseMap,vec2(st.x*1.5+.3,fall*1.6+time*.8)).g;
 float w=smoothstep(.36,.72,a*.6+b*.5)*smoothstep(0.,.3,st.x)*smoothstep(1.,.7,st.x);
 gl_FragColor=vec4(vec3(.24,.38,.4)*w*smoothstep(1.,.85,st.y),1.);}`,
    {},
  )
const mist = () =>
  veil(
    'mine mist',
    flat,
    `varying vec2 st;varying vec3 spot;uniform vec3 tint;
void main(){
 float n=texture2D(noiseMap,vec2(spot.x*.035+time*.005,spot.y*.09-time*.003)).r*texture2D(noiseMap,vec2(spot.x*.08-time*.007,spot.y*.15)).r*2.6;
 gl_FragColor=vec4(tint*n*pow(1.-st.y,1.7)*smoothstep(0.,.1,st.y)*smoothstep(0.,.25,st.x)*smoothstep(1.,.75,st.x),1.);}`,
    { tint: { value: color(0x4f9c94, 0.09) } },
  )
export function build() {
  const m = parts(),
    { p } = m
  atmosphere({
    background: 0x050b0c,
    fog: 0x14302f,
    density: 0.02,
    sky: 0xa4cfcc,
    soil: 0x5b4630,
    fill: 1.0,
    key: 0xffe0b4,
    from: [-4.5, 7.5, 5.5],
    power: 2.5,
  })
  show(stage, p.rock, m.rock, { receive: false })
  show(stage, p.wood, m.wood)
  show(stage, p.gear, m.gear)
  stage.add(water())
  // Lamps swing a little on their chains.
  const link = once('mine link', () => new T.CylinderGeometry(0.009, 0.009, 1, 5).translate(0, 0.5, 0))
  const dark = once('mine dark', () => new T.MeshStandardMaterial({ color: 0x2a211b, roughness: 0.7, metalness: 0.5 }))
  lamps.forEach(([x, y, z, drop], i) => {
    const hook = group(x, y + drop, z)
    const lamp = new T.Mesh(p.lamp.geometry, m.lamp)
    p.lamp.matrixWorld.decompose(lamp.position, lamp.quaternion, lamp.scale)
    lamp.position.y -= drop
    lamp.scale.multiplyScalar(1.25)
    hook.add(lamp)
    const chain = new T.Mesh(link, dark)
    chain.position.y = -drop
    chain.scale.y = drop
    hook.add(chain)
    glow(hook, 0, -drop - 0.36, 0.02, 1.5, 1.5, 0xff9a45, 0.34)
    updates.push((t) => {
      hook.rotation.z = 0.045 * Math.sin(t * 1.15 + i * 2.1) + 0.015 * Math.sin(t * 2.7 + i)
      hook.rotation.x = 0.03 * Math.cos(t * 0.95 + i * 1.3)
    })
  })
  light(-2.62, 2.95, -2.7, 0xffa048, 17, 9, true)
  light(2.72, 2.8, -2.7, 0xffa048, 17, 9, true)
  light(-3.6, 2.4, -5.4, 0x8fe0dc, 12, 9)
  const tall = once('mine fall', () => new T.CylinderGeometry(0.1, 0.34, 1, 12, 1, true).translate(0, 0.5, 0))
  for (const k of [0.62, 1]) {
    const o = new T.Mesh(tall, stream())
    o.position.set(FALL[0], WATER, FALL[1])
    o.rotation.y = k * 2
    o.scale.set(k, 9, k)
    stage.add(o)
  }
  const sheet = once('mine sheet', () => new T.PlaneGeometry(1, 1).translate(0, 0.5, 0))
  for (const [x, z, w, h] of [
        [0.5, -7.6, 17, 2.8],
    [1, -13, 12, 3.4],
    [1.8, -20, 12, 4],
  ]) {
    const o = new T.Mesh(sheet, mist())
    o.position.set(x, WATER - 0.1, z)
    o.scale.set(w, h, 1)
    stage.add(o)
  }
  stage.add(
    motes('mine drips', 46, {
      box: [-6.5, 4.2, -9, 6.5, 5, -2.4],
      path: `float u=fract(time*(.16+.2*r.x)+r.y);p.y-=pow(u*1.75,2.)*4.9;fade=step(${WATER.toFixed(2)},p.y)*smoothstep(0.,.05,u);`,
      tint: color(0xaee6df, 1.1),
      size: 0.02,
      soft: 0.8,
    }),
    motes('mine splash', 34, {
      box: [FALL[0] - 0.12, WATER, FALL[1] - 0.12, FALL[0] + 0.12, WATER, FALL[1] + 0.12],
      path: `float u=fract(time*(1.1+.7*r.x)+r.y);float a=r.z*6.28;p.xz+=vec2(cos(a),sin(a))*u*(.25+.5*r.w);p.y+=u*(1.-u)*(1.1+1.4*r.x);fade=1.-u;`,
      tint: color(0xbfeae6, 0.8),
      size: 0.026,
      soft: 1,
      seed: 3,
    }),
    motes('mine dust', 60, {
      box: [-6, 0, -8, 6, 4, 1],
      path: `p.x+=sin(time*.12+r.x*30.)*.7;p.y+=sin(time*.1+r.y*30.)*.4;p.z+=cos(time*.09+r.z*30.)*.5;fade=.4+.4*sin(time*.5+r.w*40.);`,
      tint: color(0xd8c79a, 0.55),
      size: 0.014,
      soft: 1.2,
      seed: 8,
    }),
  )
}
export function camp(root) {
  const { p, prop } = parts()
  const [x, z] = spots.camp
  const base = group(x, 0, z, 1, root)
  show(base, p.camp, prop, { cast: true })
  campfire(root, x, 0.27, z, 0.95)
}
