// Cinder Chasm: a ledge of basalt columns over a slow river of lava.
import * as T from '../assets/engine.js'
import { glow, group, once, stage } from '../models.js'
import { light } from '../scene.js'
import { spots } from '../arenas.js'
import { atmosphere, campfire, clock, color, flat, ground, haze, hazeCode, motes, noise, pieces, show, skin, veil } from './cavern.js'
export const needs = ['areas/0']
const air = haze({
  low: color(0x55301c, 0.4),
  high: 0x0d0c14,
  from: -1.5,
  to: 5.5,
  density: 0.04,
  glow: color(0x8a3a10, 0.4),
  toward: [0.06, -0.06, -1],
  spread: 22,
})
// Rock close to the lava glows in its cracks.
const melt = `
 float warm=smoothstep(-.7,-1.38,spot.y+.3*(coarse-.6)+.25*(texture2D(noiseMap,spot.xz*.3+spot.y*.4).g-.5));
 outgoingLight+=vec3(1.9,.2,.012)*warm*warm*warm;`
const parts = () =>
  once('cinder parts', () => {
    const p = pieces('areas/0')
    const shared = {
      base: p.tile_rock.material,
      over: p.tile_ash.material,
      air,
      source: [0.6, -1.6, -9],
      extra: { noiseMap: { value: noise } },
    }
    const rock = ground('cinder rock', { ...shared, scale: 0.5, upright: 0.55, overScale: 0.36, relief: 1.1, bend: 0.75, gain: 1.15, gloss: 0.8, last: melt })
    return { p, rock, prop: skin('cinder prop', p.camp.material, { air, light: [0, 0.5, 0.1], painted: true, reflect: 1 }) }
  })
const lava = () =>
  once(
    'cinder lava',
    () =>
      new T.ShaderMaterial({
        uniforms: { ...air, time: clock, noiseMap: { value: noise } },
        vertexShader: `attribute vec4 baked;varying vec4 lit;varying vec3 spot;
void main(){lit=baked;vec4 p=modelMatrix*vec4(position,1.);spot=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`,
        fragmentShader: `varying vec4 lit;varying vec3 spot;uniform float time;uniform sampler2D noiseMap;
${hazeCode}
// Heat at a point: plates of crust drift apart over the melt.
vec2 field(vec2 p,vec2 go){
 vec2 bend=(texture2D(noiseMap,p*.05+go*.01).rg-.5)*2.2;
 vec4 big=texture2D(noiseMap,(p+bend)*.052),mid=texture2D(noiseMap,(p+bend*.7)*.13+.37);
 float soft=texture2D(noiseMap,p*.031).r;
 float crust=smoothstep(.02,.34,big.b)*.7+smoothstep(.0,.3,mid.b)*.42;
 crust*=.62+.75*big.a*soft*2.;
 return vec2(crust,texture2D(noiseMap,p*.42).g);
}
void main(){
 vec2 go=(lit.rg*2.-1.);
 // Two phases of the same drift hide the reset.
 float a=fract(time*.045),b=fract(time*.045+.5);
 vec2 x=field(spot.xz-go*a*5.,go),y=field(spot.xz-go*b*5.+7.3,go);
 vec2 f=mix(x,y,abs(a*2.-1.));
 float shore=smoothstep(.75,.1,lit.b);
 float heat=1.-f.x+.22*(f.y-.5)-.32*shore+.05*sin(time*.6+spot.x*.7+spot.z*.4);
 heat=clamp(heat,0.,1.);
 vec3 c=mix(vec3(.018,.012,.013),vec3(.055,.03,.026),f.y);
 c+=vec3(.75,.055,.004)*smoothstep(.12,.5,heat);
 c+=vec3(2.6,.52,.03)*smoothstep(.38,.8,heat);
 c+=vec3(2.4,1.7,.35)*smoothstep(.72,1.,heat);
 gl_FragColor=vec4(hazed(c,spot),1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`,
      }),
  )
const fall = () =>
  once(
    'cinder fall',
    () =>
      new T.ShaderMaterial({
        uniforms: { ...air, time: clock, noiseMap: { value: noise } },
        side: T.DoubleSide,
        transparent: true,
        vertexShader: flat.replace('void', 'attribute vec4 baked;void').replace('st=uv', 'st=baked.rg'),
        fragmentShader: `varying vec2 st;varying vec3 spot;uniform float time;uniform sampler2D noiseMap;
${hazeCode}
void main(){
 float v=pow(st.y,.7);
 float sway=texture2D(noiseMap,vec2(st.x*.3,v*.12-time*.02)).r-.5;
 float x=st.x+sway*.22;
 float a=texture2D(noiseMap,vec2(x*.42,v*.3-time*.05)).r,b=texture2D(noiseMap,vec2(x*.9+a*.3,v*.55-time*.085)).g;
 float crust=texture2D(noiseMap,vec2(x*.23+.4,v*.34-time*.06)).b;
 float side=smoothstep(0.,.1+.3*a,st.x)*smoothstep(1.,.9-.3*a,st.x);
 float heat=clamp(a*.8+b*.7-.3+.35*smoothstep(.75,1.,st.y)-.3*(1.-side),0.,1.);
 heat*=.35+.65*smoothstep(.03,.3,crust+.25*b);
 vec3 c=vec3(.32,.03,.004)+vec3(2.8,.5,.03)*smoothstep(.12,.5,heat)+vec3(2.6,2.,.5)*smoothstep(.5,.85,heat);
 side=smoothstep(.1,.35,side)*smoothstep(.06,.2,st.y-.16*a+.25*abs(st.x-.5));
 gl_FragColor=vec4(mix(airAt(spot),c,.35+.65*airFade(spot)),side);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`,
      }),
  )
// Heat rises off the river in slow sheets.
const heat = () =>
  veil(
    'cinder heat',
    flat,
    `varying vec2 st;varying vec3 spot;uniform vec3 tint;
void main(){
 float n=texture2D(noiseMap,vec2(spot.x*.03+time*.004,spot.y*.045-time*.022)).r*texture2D(noiseMap,vec2(spot.x*.07-time*.006,spot.y*.07-time*.04)).r*2.4;
 float a=n*pow(1.-st.y,1.6)*smoothstep(0.,.12,st.y)*smoothstep(0.,.25,st.x)*smoothstep(1.,.75,st.x);
 gl_FragColor=vec4(tint*a,1.);}`,
    { tint: { value: color(0xff4a10, 0.11) } },
  )
export function build() {
  const { p, rock } = parts()
  atmosphere({
    background: 0x0b0a10,
    fog: 0x3a1408,
    density: 0.024,
    sky: 0xb9c2de,
    soil: 0xa8421a,
    fill: 0.85,
    key: 0xffdfc0,
    from: [-4.5, 7.5, 5.5],
    power: 2.9,
  })
  show(stage, p.ledge, rock)
  show(stage, p.chasm, rock, { receive: false })
  show(stage, p.rubble, rock, { cast: true })
  show(stage, p.lava, lava(), { receive: false })
  show(stage, p.fall, fall(), { receive: false })
  const sheet = once('cinder sheet', () => new T.PlaneGeometry(1, 1).translate(0, 0.5, 0))
  for (const [x, z, w, h] of [
    [0.5, -6, 19, 5],
    [1.5, -13, 16, 8],
    [2.5, -22, 18, 11],
  ]) {
    const o = new T.Mesh(sheet, heat())
    o.position.set(x, -1.5, z)
    o.scale.set(w, h, 1)
    stage.add(o)
  }
  // Bright haze where the fall meets the river.
  glow(stage, 3, -0.6, -27.5, 9, 5, 0xff6a20, 0.4)
  glow(stage, 3, 2.5, -28, 7, 13, 0xff5a18, 0.16)
  // The river lights backs and edges from below.
  light(-4.2, -0.3, -3.6, 0xff5a18, 16, 8, true)
  light(4.4, -0.3, -3.6, 0xff5a18, 16, 8, true)
  light(0.4, 0.4, -4.6, 0xff7a2c, 14, 8, true)
  stage.add(
    motes('cinder embers', 150, {
      box: [-11, -1.4, -20, 11, 0, 4],
      path: `float u=fract(time*(.05+.07*r.x)+r.y);p.y+=u*(4.+5.*r.z);p.x+=sin(time*.5+r.w*40.+u*5.)*.45+u*1.2;p.z+=cos(time*.4+r.x*40.)*.3;
 fade=smoothstep(0.,.1,u)*(1.-smoothstep(.55,1.,u))*(.55+.45*sin(time*(3.+5.*r.x)+r.y*50.));grow=.5+r.w;`,
      tint: color(0xff6a1c, 3.2),
      size: 0.034,
      soft: 1.2,
    }),
    motes('cinder ash', 90, {
      box: [-8, -1, -9, 8, 6, 4],
      path: `p.y=mod(p.y+1.-time*(.1+.12*r.x),7.)-1.;p.x+=sin(time*.35+r.w*30.)*.6;p.z+=cos(time*.28+r.y*30.)*.4;fade=.42*smoothstep(-1.,0.,p.y);grow=.6+r.z;`,
      tint: color(0x6d6468, 0.7),
      size: 0.022,
      blending: T.NormalBlending,
      seed: 3,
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
