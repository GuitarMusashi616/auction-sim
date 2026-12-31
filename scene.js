// What every scene shares: the current view, per-frame updates and small props.
import * as T from './assets/engine.js'
import { handheld } from './device.js'
import { glow, once, piece, put, stage } from './models.js'
// Written by world.js and read by the scenes. Turn is when the last round began.
// A scene may direct the camera by setting camera to { eye, look, fov } and cover
// the screen by raising veil from 0 to 1. Look develops the picture: exposure,
// bloom, saturation, contrast and vignette, each 1 by default. All three reset when
// a scene is rebuilt. On phones, framing.js needs to know who should be visible: arrange
// moves people to their places for an upright screen or any other and sets shot to
// { eye, look, cast, head, roof }. Key is the light that casts shadows and fill the even light
// that people and other models without baked light receive. Covered is true while a
// panel hides the whole scene, which then hardly moves.
export const view = {
  current: null,
  hover: null,
  focus: null,
  turn: 0,
  camera: null,
  arrange: null,
  shot: null,
  veil: 0,
  look: {},
  key: null,
  fill: null,
  covered: false,
}
// The size of the window. Asking the browser for it can lay out the page again, so
// world.js notes it down.
export const pane = { w: globalThis.innerWidth, h: globalThis.innerHeight }
export const pointer = new T.Vector2()
export const updates = [],
  targets = [],
  labels = []
// Geometry, materials and textures made for the current scene only. They are
// disposed of when the next scene is up.
export const belongings = []
export const own = (thing) => (belongings.push(thing), thing)
export const clamp = T.MathUtils.clamp
// Flames are cards that turn to the camera about the upright axis. Shape narrows a
// flame to a candle's teardrop, and every one flickers on its own.
const flicker = { value: 0 }
// Phones lose the sine of large numbers, which a running clock leads to. Noise may repeat
// after so many cells without anyone noticing.
const WRAP = handheld ? 'p=mod(p,97.);' : ''
const flame = (candle) =>
  once(
    'flame' + candle,
    () =>
      new T.ShaderMaterial({
        uniforms: { clock: flicker },
        defines: candle ? { CANDLE: 1 } : {},
        transparent: true,
        depthWrite: false,
        blending: T.CustomBlending,
        blendSrc: T.OneFactor,
        blendDst: T.OneMinusSrcAlphaFactor,
        // Phones draw all flames at once. See fold.js.
        vertexShader: `varying vec2 st;varying float seed;void main(){
 st=uv;
 #ifdef USE_INSTANCING
 mat4 modelMatrix=instanceMatrix;
 #endif
 vec4 at=modelMatrix*vec4(0.,0.,0.,1.);
 seed=fract(sin(dot(at.xz,vec2(12.98,78.23)))*437.5)*40.;
 vec2 size=vec2(length(modelMatrix[0].xyz),length(modelMatrix[1].xyz));
 vec3 to=normalize(vec3(cameraPosition.x-at.x,0.,cameraPosition.z-at.z));
 vec3 side=vec3(to.z,0.,-to.x);
 at.xyz+=side*position.x*size.x+vec3(0.,position.y*size.y,0.);
 gl_Position=projectionMatrix*viewMatrix*at;}`,
        fragmentShader: `varying vec2 st;varying float seed;uniform float clock;
 float hash(vec2 p){${WRAP}return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 float smoothed(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);}
 float tongue(vec2 p){return smoothed(p)*.6+smoothed(p*2.1+7.)*.28+smoothed(p*4.3)*.12;}
 void main(){
 float t=clock+seed,x=st.x*2.-1.,y=st.y;
 #ifdef CANDLE
 x+=(smoothed(vec2(t*1.7,y*1.3))-.5)*.7*y*y;
 float w=.5*sqrt(max(0.,y*1.25))*(1.-smoothstep(.1,.97,y));
 float d=abs(x)/max(w,.001);
 float f=(1.-smoothstep(.5,1.,d))*smoothstep(.0,.08,y);
 vec3 c=mix(vec3(1.,.36,.06),vec3(1.,.74,.36),1.-smoothstep(0.,.75,d))*mix(9.,5.,y);
 c=mix(vec3(.16,.3,1.)*1.1,c,smoothstep(.02,.24,y));
 f*=mix(.5,1.,smoothstep(.05,.3,y));
 #else
 x+=(tongue(vec2(x*1.4+seed,y*1.6-t*1.5))-.5)*.95*y;
 float n=tongue(vec2(x*2.6+seed,y*2.1-t*2.3));
 float edge=(1.-abs(x))*1.5-y*.35;
 float heat=edge+n*1.15-y*1.42-.42;
 heat*=smoothstep(0.,.09,y);
 float f=smoothstep(.02,.3,heat);
 vec3 c=mix(vec3(.75,.055,.004),vec3(1.,.3,.03),smoothstep(.05,.42,heat));
 c=mix(c,vec3(1.,.7,.28),smoothstep(.38,.95,heat))*mix(1.6,5.5,smoothstep(.1,.9,heat));
 #endif
 gl_FragColor=vec4(c*f,f*.72);
 #include <colorspace_fragment>
 }`,
      }),
  )
const clockwork = (t) => (flicker.value = t)
function kindle(root, x, y, z, w, h, candle) {
  if (!updates.includes(clockwork)) updates.push(clockwork)
  const card = put(root, new T.Mesh(raised, flame(candle)), x, y, z)
  card.material.userData.flock = true
  card.scale.set(w, h, 1)
  card.userData.airy = true
  return card
}
// A plane that stands on its lower edge.
const raised = new T.PlaneGeometry(1, 1).translate(0, 0.5, 0)
// Size 1 is a candle about 20 cm tall. Y is the middle of the flame.
export function fire(root, x, y, z, size) {
  kindle(root, x, y - 0.09 * size, z, 0.125 * size, 0.2 * size, false)
  glow(root, x, y, z + 0.017, 0.36 * size, 0.44 * size, 0xff7a24, 0.13)
}
function steam(root, x, y, z) {
  for (let i = 0; i < 5; i++) {
    const puff = glow(root, x, y, z, 0.4, 0.4, 0xd8c6a8, 0.05)
    updates.push((t) => {
      const u = (t * 0.16 + i * 0.2) % 1
      puff.position.set(
        x + 0.13 * Math.sin(i * 2.4 + u * 3),
        y + u * 0.75,
        z + 0.08 * Math.cos(i * 1.7 + u * 2),
      )
      puff.scale.setScalar(1.3 * Math.sin(Math.PI * u) * (0.4 + 0.5 * u))
    })
  }
}
// A dome with a painted sky. Colors run from the zenith to the horizon. Sun is the
// direction of the sun or moon, disk its size, clouds and stars go from 0 to 1.
export function sky({
  top,
  side,
  haze,
  light: shine,
  sun,
  disk = 0.02,
  clouds = 0.5,
  cloud = 0xffffff,
  stars = 0,
}) {
  if (!updates.includes(clockwork)) updates.push(clockwork)
  const color = (c) => ({ value: new T.Color(c) })
  const dome = put(
    stage,
    new T.Mesh(
      own(new T.SphereGeometry(1, 48, 32)),
      own(
        new T.ShaderMaterial({
          side: T.BackSide,
          depthWrite: false,
          uniforms: {
            top: color(top),
            side: color(side),
            haze: color(haze),
            shine: color(shine),
            cloud: color(cloud),
            sun: { value: new T.Vector3(...sun).normalize() },
            disk: { value: disk },
            clouds: { value: clouds },
            stars: { value: stars },
            clock: flicker,
          },
          vertexShader: `varying vec3 way;void main(){way=position;
 vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position*50.,1.);gl_Position=p.xyww;}`,
          fragmentShader: `varying vec3 way;uniform vec3 top,side,haze,shine,cloud,sun;uniform float disk,clouds,stars,clock;
 float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
 float soft(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);}
 float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*soft(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
 void main(){
  vec3 d=normalize(way);
  float up=max(0.,d.y),near=max(0.,dot(d,sun));
  vec3 c=mix(haze,side,smoothstep(0.,.16,up));
  c=mix(c,top,smoothstep(.1,.75,up));
  c+=shine*(.16*pow(near,8.)+.34*pow(near,90.));
  if(stars>0.){
   vec2 g=vec2(atan(d.z,d.x)*42.,d.y*62.),i=floor(g),f=fract(g)-.5;
   float n=hash(i);vec2 o=(vec2(hash(i+7.),hash(i+13.))-.5)*.6;
   c+=stars*step(.86,n)*smoothstep(.09,.0,length(f-o))*(.4+.6*sin(clock*(1.+n*2.)+n*90.))*2.2*smoothstep(.03,.25,up)*fract(n*37.);
  }
  float edge=distance(d,sun);
  c+=shine*smoothstep(disk,disk*.88,edge)*3.*(stars>0.?.72+.36*soft(d.xy*60.):1.);
  // Clouds are drawn on a sheet overhead, lit from the side of the sun.
  vec2 p=d.xz/(d.y+.16)*1.15+clock*.004;
  float n=fbm(p),lit=fbm(p+normalize(sun.xz+.001)*.16);
  float body=smoothstep(.62-clouds*.28,.86-clouds*.22,n);
  vec3 puff=cloud*(.62+.75*clamp((n-lit)*3.+.45,0.,1.))+shine*.12*pow(near,6.);
  c=mix(c,puff,body*smoothstep(.015,.2,up)*.92);
  gl_FragColor=vec4(c,1.);
 }`,
        }),
      ),
    ),
  )
  dome.frustumCulled = false
  dome.renderOrder = -1
  dome.userData.airy = true
}
// A shaft of light with dust turning in it. From and to are points, width is across.
export function beam(from, to, width, color, power = 0.2, dust = 60) {
  const a = new T.Vector3(...from),
    b = new T.Vector3(...to)
  const long = a.distanceTo(b)
  const shaft = own(
    new T.ShaderMaterial({
      uniforms: {
        clock: flicker,
        tint: { value: new T.Color(color).multiplyScalar(power) },
      },
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      blending: T.AdditiveBlending,
      vertexShader: `varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `varying vec2 st;uniform vec3 tint;uniform float clock;
 void main(){
 float x=st.x*2.-1.;
 float soft=pow(max(0.,1.-x*x),2.)*smoothstep(0.,.55,st.y)*smoothstep(1.,.9,st.y);
 float rays=.72+.2*sin(st.x*23.+clock*.21)+.14*sin(st.x*57.-clock*.13);
 gl_FragColor=vec4(tint*soft*rays,1.);
 }`,
    }),
  )
  if (!updates.includes(clockwork)) updates.push(clockwork)
  const way = b.clone().sub(a).normalize()
  const card = own(new T.PlaneGeometry(1, 1))
  const mesh = put(stage, new T.Mesh(card, shaft))
  mesh.position.copy(a).lerp(b, 0.5)
  mesh.scale.set(width, long, 1)
  // Upright along the shaft, and as square to the default camera as it allows.
  const up = way.clone().negate(),
    out = new T.Vector3(0, 0, 1).addScaledVector(up, -up.z).normalize()
  mesh.setRotationFromMatrix(
    new T.Matrix4().makeBasis(new T.Vector3().crossVectors(up, out), up, out),
  )
  if (!dust) return
  const spots = new Float32Array(dust * 3)
  for (let i = 0; i < dust; i++) {
    const t = Math.random(),
      k = Math.random() - 0.5
    spots[i * 3] = a.x + (b.x - a.x) * t + k * width * 0.7
    spots[i * 3 + 1] = a.y + (b.y - a.y) * t
    spots[i * 3 + 2] =
      a.z + (b.z - a.z) * t + (Math.random() - 0.5) * width * 0.7
  }
  const cloud = own(new T.BufferGeometry())
  cloud.setAttribute('position', new T.BufferAttribute(spots, 3))
  const speck = own(
    new T.ShaderMaterial({
      uniforms: {
        clock: flicker,
        tint: { value: new T.Color(color).multiplyScalar(0.5 + power * 2) },
      },
      transparent: true,
      depthWrite: false,
      blending: T.AdditiveBlending,
      vertexShader: `varying float shine;uniform float clock;void main(){
 vec3 p=position;float s=dot(position,vec3(31.,17.,23.));
 p+=.16*vec3(sin(clock*.13+s),sin(clock*.09+s*1.7),cos(clock*.11+s*.7));
 shine=.35+.65*pow(.5+.5*sin(clock*.5+s*3.),3.);
 vec4 at=modelViewMatrix*vec4(p,1.);
 gl_PointSize=max(1.5,projectionMatrix[1][1]*7./-at.z);
 gl_Position=projectionMatrix*at;}`,
      fragmentShader: `varying float shine;uniform vec3 tint;void main(){
 float d=length(gl_PointCoord-.5);
 gl_FragColor=vec4(tint*shine*smoothstep(.5,.05,d),1.);}`,
    }),
  )
  const motes = put(stage, new T.Points(cloud, speck))
  motes.frustumCulled = false
}
// Builds a model from a hall file with the lights and flames that belong to it.
export function place(name, x = 0, y = 0, z = 0, size = 1, root = stage) {
  const base = piece(name, x, y, z, size, root)
  for (const m of base.markers) {
    const [u, v, w] = m.at
    if (m.kind === 'candle') {
      kindle(base, u, v - 0.026, w, 0.042, 0.088, true)
      glow(base, u, v + 0.012, w + 0.02, 0.34, 0.34, 0xff8c34, 0.13)
    } else if (m.kind === 'fire') fire(base, u, v, w, 1.35 * m.size)
    else if (m.kind === 'steam') steam(base, u, v, w)
    else if (m.kind === 'halo')
      glow(base, u, v, w, m.size, m.size, new T.Color('#' + m.color).getHex(), m.power)
    else if (m.kind === 'beam')
      beam(m.at, m.to, m.width, '#' + m.color, m.power, m.dust)
    else if (m.kind === 'sun') {
      view.key.position.copy(new T.Vector3(u, v, w).setLength(9))
      view.key.color.set('#' + m.color)
      view.key.intensity = m.power
    } else if (m.kind === 'light')
      light(
        x + u * size, y + v * size, z + w * size,
        new T.Color('#' + m.color).getHex(), m.power, m.reach, m.flame,
      )
  }
  return base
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
export function interactive(rig, selector, height) {
  rig.userData.selector = selector
  rig.userData.tall = height
  targets.push(rig)
  const label = { rig, height, selector }
  labels.push(label)
  return label
}
