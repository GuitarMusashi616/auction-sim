// Particles, trails, shockwaves and light for the fights. Every effect is drawn
// from its progress alone, so it looks the same at any frame rate. Colors go above
// 1 where something glows, and bloom picks those up.
import * as T from './assets/engine.js'
import { once, stage } from './models.js'
export const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z)
export const clamp = T.MathUtils.clamp
export const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1)
export const ease = (x) => x * x * (3 - 2 * x)
export const rush = (x) => 1 - (1 - x) ** 3
export const bell = (x) => (x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x))
// Rises quickly and fades slowly.
export const flash = (x) => (x <= 0 || x >= 1 ? 0 : Math.min(1, x * 12) * (1 - x) ** 2)
export const rnd = (n) => {
  const x = Math.sin(n * 127.1 + 11.7) * 43758.5453
  return x - Math.floor(x)
}
// Some players ask their system for less motion.
const wish = matchMedia('(prefers-reduced-motion: reduce)')
let still = wish.matches
wish.addEventListener('change', () => (still = wish.matches))
export const calm = () => still
export const NOISE = `
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*noise(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
`
// Color comes out multiplied with its own cover, so one material can both glow
// (cover 0) and hide what is behind it (cover 1).
function matter(uniforms, vertexShader, body, order = 3) {
  const m = new T.ShaderMaterial({
    uniforms: Object.fromEntries(
      Object.entries(uniforms).map(([k, value]) => [
        k,
        { value: value?.isColor || value?.isVector3 ? value.clone() : value },
      ]),
    ),
    vertexShader,
    fragmentShader:
      NOISE +
      body +
      '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}',
    transparent: true,
    depthWrite: false,
    side: T.DoubleSide,
    blending: T.CustomBlending,
    blendSrc: T.OneFactor,
    blendDst: T.OneMinusSrcAlphaFactor,
  })
  m.userData.order = order
  return m
}
// Copies options into the uniforms of the same name. Colors may be numbers.
function pour(material, options) {
  const { uniforms } = material
  for (const [k, v] of Object.entries(options)) {
    const u = uniforms[k]
    if (!u) continue
    if (u.value?.isColor) u.value.set(v)
    else if (u.value?.isVector3) u.value.copy(v)
    else u.value = v
  }
}
const white = new T.Color(1, 1, 1),
  black = new T.Color(0, 0, 0)
// A cloud of quads with random numbers that the shaders turn into flight paths.
const cloud = (n) =>
  once('cloud' + n, () => {
    const g = new T.InstancedBufferGeometry()
    g.setAttribute(
      'position',
      new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3),
    )
    g.setIndex([0, 1, 2, 0, 2, 3])
    const fill = (k) =>
      new T.InstancedBufferAttribute(
        Float32Array.from({ length: n * 4 }, (_, i) => rnd(i * 1.37 + k)),
        4,
      )
    g.setAttribute('seed', fill(3))
    g.setAttribute('more', fill(77))
    g.instanceCount = n
    return g
  })
const flight = `
attribute vec4 seed,more;
uniform float q,reach,cone,fall,size,delay,inward,flat_,rise;uniform vec3 at,aim;
varying vec2 st;varying float age;varying vec4 lot;
vec3 ball(){float z=seed.x*2.-1.,a=seed.y*6.2832,r=sqrt(1.-z*z);return vec3(r*cos(a),z,r*sin(a));}
vec3 place(float u){
 vec3 d=ball();d.y*=1.-flat_;d=normalize(normalize(d+1e-4)*cone+aim+1e-4);
 float r=inward>.5?1.-u*u*(3.-2.*u):1.-pow(1.-u,2.7);
 vec3 p=d*reach*(.22+.95*seed.z*seed.z+.1)*r;
 if(inward>.5){float w=(1.-u)*2.2*(seed.w-.2);p.xz=mat2(cos(w),-sin(w),sin(w),cos(w))*p.xz;}
 p+=at;p.y+=rise*u-fall*u*u*(.55+.9*seed.w);
 if(inward<.5&&p.y<.03)p.y=.03+(.03-p.y)*.22;
 return p;
}
float life(){float b=more.x*delay;return clamp((q-b)/((1.-b)*(.5+.5*more.y)),0.,1.);}
`
const flying = {
  q: 0,
  reach: 1,
  cone: 1,
  fall: 0,
  size: 0.05,
  delay: 0,
  inward: 0,
  flat_: 0,
  rise: 0,
  at: V(),
  aim: V(),
}
const board =
  'varying vec2 st;void main(){st=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}'
// A quad that always faces the camera, turned by spin.
const facing = `varying vec2 st;uniform float spin;uniform vec2 scale;void main(){st=uv*2.-1.;vec4 c=modelViewMatrix*vec4(0.,0.,0.,1.);
 vec2 p=(uv*2.-1.)*scale;c.xy+=mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*p;gl_Position=projectionMatrix*c;}`
const plane = () => once('fxplane', () => new T.PlaneGeometry(2, 2))
const makers = {
  // Streaks of hot metal, embers, motes and drops.
  sparks: (n = 60) => ({
    geometry: cloud(n),
    material: matter(
      { ...flying, streak: 1, hot: white, cool: white, power: 3, twinkle: 0 },
      flight +
        `uniform float streak;void main(){
 st=position.xy;age=life();lot=more;
 vec3 p=place(age);
 vec4 a=viewMatrix*vec4(p,1.),b=viewMatrix*vec4(place(max(0.,age-.02)),1.);
 vec2 d=a.xy-b.xy;float v=length(d);d=v>1e-5?d/v:vec2(0.,1.);
 float s=size*(.35+1.1*more.z)*(inward>.5?sin(age*3.1416):1.-age*age);
 if(age<=0.||age>=1.)s=0.;
 a.xy+=d*position.y*s*(1.+streak*min(v*30.,9.))+vec2(-d.y,d.x)*position.x*s;
 gl_Position=projectionMatrix*a;}`,
      `varying vec2 st;varying float age;varying vec4 lot;uniform vec3 hot,cool;uniform float power,twinkle,q;void main(){
 float r=length(st);float a=exp(-r*r*4.5)-.012;if(a<=0.)discard;
 a*=1.-twinkle*(.5+.5*sin(q*40.+lot.w*30.));
 vec3 c=mix(hot,cool,smoothstep(.0,.65,age+lot.w*.25))*power*(1.-.55*age);
 gl_FragColor=vec4((c+vec3(1.)*exp(-r*r*22.)*power*.6*(1.-age))*a,0.);`,
      4,
    ),
  }),
  // Smoke, dust and flames. Heat makes a puff burn before it turns to smoke.
  puffs: (n = 18) => ({
    geometry: cloud(n),
    material: matter(
      {
        ...flying,
        size: 0.5,
        grow: 1.6,
        shade: black,
        tint: white,
        hot: white,
        cool: white,
        heat: 0,
        power: 3,
        density: 0.7,
      },
      flight +
        `uniform float grow;varying float over;void main(){
 age=life();lot=more;
 vec3 p=place(age);vec4 a=viewMatrix*vec4(p,1.);
 float s=size*(.55+.8*more.z)*(.35+(grow-.35)*(1.-pow(1.-age,2.2)));
 if(age<=0.||age>=1.)s=0.;
 float w=more.w*6.28+(more.x-.5)*age*2.4;st=position.xy;
 vec2 o=mat2(cos(w),-sin(w),sin(w),cos(w))*position.xy*s;a.xy+=o;a.z+=s*.4;over=p.y+o.y;
 gl_Position=projectionMatrix*a;}`,
      `varying vec2 st;varying float age;varying vec4 lot;varying float over;uniform vec3 shade,tint,hot,cool;uniform float heat,power,density;void main(){
 float r=length(st);
 float n=fbm(st*1.7+lot.xy*17.+vec2(0.,-age*1.1));
 float body=smoothstep(.96,.18,r+(n-.5)*.95);
 float gone=smoothstep(age*.95-.22,age*.95+.12,n+(1.-r)*.18);
 float a=body*gone*(1.-smoothstep(.55,1.,age));
 float h=heat*(1.-smoothstep(.1,.62,age+r*.22-(n-.5)*.5));
 vec3 flame=mix(cool,hot,smoothstep(.42,.95,n*.8+(1.-r)*.55-age*.6))*power;
 vec3 smoke=mix(shade,tint,clamp(.45+(n-.5)*1.7+.25*(1.-r),0.,1.));
 // Fades out toward the floor instead of being cut off by it.
 a*=density*smoothstep(-.04,.24,over);
 gl_FragColor=vec4(smoke*a*(1.-h)+flame*h*a,a*(1.-.75*h));`,
      2,
    ),
  }),
  // The path of a blade: a bright edge and streaks that wear away behind it.
  slash: () => ({
    geometry: once('fxarc', () => {
      const g = new T.PlaneGeometry(1, 1, 56, 6),
        p = g.attributes.position,
        uv = g.attributes.uv
      for (let i = 0; i < p.count; i++) {
        const a = (uv.getX(i) - 0.5) * 2.9,
          thick = Math.sin(Math.PI * clamp(uv.getX(i) * 0.94 + 0.03, 0, 1)) ** 0.6,
          r = 1 - (1 - uv.getY(i)) * 0.52 * thick
        // A slight cup, so that the arc keeps some width from every side.
        p.setXYZ(i, Math.cos(a) * r, Math.sin(a) * r, (1 - r) * 0.55)
      }
      return g
    }),
    material: matter(
      { q: 0, tint: white, power: 3, seed: 0 },
      'varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      `varying vec2 st;uniform float q,power,seed;uniform vec3 tint;void main(){
 float head=1.-pow(1.-clamp(q*2.1,0.,1.),2.);
 float d=head*1.06-st.x;if(d<0.)discard;
 // The front runs to a point at the outer edge.
 float tip=smoothstep(1.-d*7.-.08,1.-d*7.+.08,st.y);
 float grain=noise(vec2(st.y*19.+seed,st.x*2.6-q*2.))*.65+noise(vec2(st.y*47.,st.x*4.+seed))*.35;
 float tail=exp(-d*(1.6+q*3.));
 float worn=smoothstep(q*1.35-.42,q*1.35+.12,grain*.75+st.y*.35);
 float edge=smoothstep(.74,.985,st.y)*smoothstep(1.,.99,st.y);
 float a=(pow(st.y,2.4)*.5*(.35+grain)+edge)*tip*tail*worn*smoothstep(0.,.05,st.x)*(1.-smoothstep(.72,1.,q));
 float lead=exp(-d*26.)*(1.-smoothstep(.4,.55,q));
 vec3 c=tint*(.55+.8*grain)+vec3(1.)*(edge*.9+lead*.8);
 gl_FragColor=vec4(c*power*a,a*.12);`,
      4,
    ),
  }),
  // A shockwave in a plane, by default on the ground.
  ring: () => ({
    geometry: plane(),
    material: matter(
      { q: 0, tint: white, power: 1.6, wide: 0.24, seed: 0 },
      board,
      `varying vec2 st;uniform float q,power,wide,seed;uniform vec3 tint;void main(){
 float r=length(st),g=1.-pow(1.-q,2.4);
 float an=atan(st.y,st.x);
 float n=fbm(vec2(an*2.4+seed,r*5.-q*4.));
 float at=g*.93-(n-.5)*.12;
 float w=mix(.03,wide,g);
 float front=smoothstep(at,at-.05-.12*g,r),back=exp(-max(0.,at-r)/w);
 float ray=.35+.65*smoothstep(.3,.75,noise(vec2(an*9.+seed,q*2.)));
 float a=front*back*(1.-q)*(1.-q)*ray*(.4+n);
 gl_FragColor=vec4(tint*power*a*(1.+2.*exp(-max(0.,at-r)*30.)),0.);`,
      1,
    ),
  }),
  // The flash of contact: a hot core with uneven rays.
  flare: () => ({
    geometry: plane(),
    material: matter(
      { q: 0, tint: white, power: 4, spin: 0, scale: new T.Vector2(1, 1), rays: 1 },
      facing,
      `varying vec2 st;uniform float q,power,rays,spin;uniform vec3 tint;void main(){
 float r=length(st),an=atan(st.y,st.x);
 float ray=pow(noise(vec2(an*3.2+spin*7.,spin*3.)),2.5)*1.5+pow(abs(cos(an)),26.)*.8;
 float core=exp(-r*r*34.),arm=exp(-r*(3.+q*10.))*ray*rays*smoothstep(1.,.45,r);
 float k=(1.-q)*(1.-q);
 float haze=exp(-r*r*5.)*.09*smoothstep(1.,.6,r);
 gl_FragColor=vec4((tint*(arm+haze)+mix(tint,vec3(1.),.7)*core*1.4)*power*k,0.);`,
      5,
    ),
  }),
  // A soft light in the air.
  glow: () => ({
    geometry: plane(),
    material: matter(
      { power: 1, tint: white, spin: 0, scale: new T.Vector2(1, 1) },
      facing,
      `varying vec2 st;uniform float power;uniform vec3 tint;void main(){
 float r=length(st);float a=exp(-r*r*6.)-.0025;if(a<=0.)discard;
 gl_FragColor=vec4(tint*power*a+vec3(1.)*power*.5*exp(-r*r*60.),0.);`,
      4,
    ),
  }),
  // A ball of fire or light with a churning surface.
  orb: () => ({
    geometry: once('fxorb', () => new T.IcosahedronGeometry(1, 5)),
    material: matter(
      { time: 0, hot: white, cool: white, power: 3, rough: 0.28, burn: 0 },
      NOISE +
        `varying vec3 p,n,e;uniform float time,rough;void main(){
 float d=fbm(position.xy*2.3+vec2(position.z*1.7,-time*3.))-.5;
 p=position;vec3 at=position*(1.+d*rough*2.);vec4 m=modelViewMatrix*vec4(at,1.);
 n=normalize(normalMatrix*normal);e=normalize(-m.xyz);gl_Position=projectionMatrix*m;}`,
      `varying vec3 p,n,e;uniform vec3 hot,cool;uniform float time,power,burn;void main(){
 float f=abs(dot(n,e));
 float v=fbm(vec2(atan(p.z,p.x)*1.6,p.y*2.4-time*2.6)+p.xz)*1.25;
 float a=smoothstep(burn*1.2-.2,burn*1.2+.1,v+f*.2)*smoothstep(0.,.3,f);
 vec3 c=mix(cool,hot,smoothstep(.38,.85,v*.7+f*.45-burn*.5));
 gl_FragColor=vec4(c*power*a*(.55+v),a*.55*(1.-burn));`,
      4,
    ),
  }),
  // A column of light with drifting streaks.
  pillar: () => ({
    geometry: once('fxtube', () => new T.CylinderGeometry(1, 1.12, 1, 48, 1, true)),
    material: matter(
      { q: 0, tint: white, power: 1.6, time: 0 },
      'varying vec2 st;varying vec3 n,e;void main(){st=uv;vec4 m=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);e=normalize(-m.xyz);gl_Position=projectionMatrix*m;}',
      `varying vec2 st;varying vec3 n,e;uniform float q,power,time;uniform vec3 tint;void main(){
 float f=abs(dot(n,e));
 float s=noise(vec2(st.x*34.,st.y*1.6-time*2.4))*.6+noise(vec2(st.x*90.,st.y*2.-time*3.))*.4;
 float a=q*pow(f,1.7)*(.25+1.1*smoothstep(.35,.85,s))*pow(1.-st.y,.75);
 gl_FragColor=vec4(mix(tint,vec3(1.),.25*f)*power*a,0.);`,
    ),
  }),
  // A protective shell that closes from the ground up.
  ward: () => ({
    geometry: once('fxball', () => new T.SphereGeometry(1, 56, 36)),
    material: matter(
      { q: 0, tint: white, power: 1.5, time: 0 },
      'varying vec3 p,n,e;void main(){p=position;vec4 m=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);e=normalize(-m.xyz);gl_Position=projectionMatrix*m;}',
      `varying vec3 p,n,e;uniform float q,power,time;uniform vec3 tint;void main(){
 float rim=pow(1.-abs(dot(n,e)),3.4);
 float top=mix(-1.,1.12,smoothstep(0.,.3,q)),d=top-p.y;if(d<0.)discard;
 float veil=fbm(vec2(atan(p.z,p.x)*2.2,p.y*2.6-time*.5));
 float line=exp(-d*13.)*(1.-smoothstep(.28,.4,q));
 float glint=pow(max(0.,1.-abs(p.y*.8+p.x*.6-mix(-1.4,1.6,smoothstep(.3,.75,q)))*5.),2.);
 float out_=1.-smoothstep(.62,1.,q+veil*.15);
 float a=(rim*(.45+.8*veil)+.05*smoothstep(.45,.7,veil)+glint*.2*(.3+rim)+line*.45)*out_*smoothstep(-1.,-.55,p.y+.12);
 gl_FragColor=vec4(tint*power*a,a*.1);`,
      5,
    ),
  }),
  // Burnt or broken ground. The crack runs along x and glows while it cools.
  scar: () => ({
    geometry: plane(),
    material: matter(
      { q: 0, tint: white, power: 3, seed: 0, crack: 1, scorch: 0 },
      board,
      `varying vec2 st;uniform float q,power,seed,crack,scorch;uniform vec3 tint;
float jag(float x){float s=0.,a=.5;for(int i=0;i<4;i++){float k=floor(x),f=x-k;s+=a*(mix(hash(vec2(k,seed)),hash(vec2(k+1.,seed)),f)-.5);x=x*2.3+7.;a*=.5;}return s;}
vec2 cells(vec2 p){vec2 b=vec2(9.),i=floor(p);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=i+vec2(x,y);float d=length(g+vec2(hash(g+seed),hash(g+seed+9.))-p);if(d<b.x)b=vec2(d,b.x);else if(d<b.y)b.y=d;}return b;}
void main(){
 float fade=1.-smoothstep(.6,1.,q),cool=1.-smoothstep(.0,.5,q);
 vec3 c=vec3(0.);float a=0.;
 if(crack>.5){
  float x=st.x*.5+.5,run=smoothstep(0.,.12,q)*1.05;
  float open=smoothstep(run,run-.18,x)*smoothstep(0.,.05,x)*(1.-pow(x,4.));
  float y=st.y-jag(st.x*3.+seed)*.55*(.4+x);
  float w=.085*open*(.55+.9*noise(vec2(x*14.,seed)));
  float main_=smoothstep(w,w*.55,abs(y))*step(.004,w);
  vec2 v=cells(vec2(st.x*4.4,st.y*2.2)+seed);
  float side=smoothstep(.07,.02,v.y-v.x)*smoothstep(.62*open,.05,abs(y))*open;
  a=max(main_,side*.75);
  c=tint*power*cool*(smoothstep(w*.75,0.,abs(y))*main_*1.6+side*.5*smoothstep(.4,.0,abs(y)));
  c+=tint*power*.09*cool*open*exp(-abs(y)*5.);
 }
 float r=length(st),n=fbm(st*3.4+seed);
 float burn=scorch*smoothstep(.95,.15,r+(n-.5)*.8);
 c+=tint*power*.55*scorch*cool*cool*smoothstep(.5,.72,n)*smoothstep(.8,.2,r);
 a=max(a*.92,burn*.72)*fade;
 gl_FragColor=vec4(c*fade,a);`,
      1,
    ),
  }),
  // Bands that follow points in space and always face the camera.
  ribbon: (strands = 1, n = 24, look = 'trail') => {
    const g = new T.BufferGeometry(),
      count = strands * (n + 1) * 2
    g.setAttribute('position', new T.BufferAttribute(new Float32Array(count * 3), 3))
    g.setAttribute('along', new T.BufferAttribute(new Float32Array(count * 3), 3))
    g.setAttribute('band', new T.BufferAttribute(new Float32Array(count * 3), 3))
    const index = []
    for (let s = 0; s < strands; s++)
      for (let i = 0; i < n; i++) {
        const a = (s * (n + 1) + i) * 2
        index.push(a, a + 1, a + 2, a + 1, a + 3, a + 2)
      }
    g.setIndex(index)
    const body = {
      // A hot thread in a soft halo.
      bolt: `float r=abs(st.y);float k=exp(-r*26.)*2.6+exp(-r*7.)*.42+exp(-r*2.4)*.07;
 float a=k*fade*smoothstep(1.,.7,r);gl_FragColor=vec4(mix(tint,vec3(1.),exp(-r*20.)*.85)*power*a,0.);`,
      // A tail of fire or light that frays toward its end.
      trail: `float r=abs(st.y);float n=fbm(vec2(st.x*7.-time*7.,st.y*2.6+seed));
 float a=smoothstep(1.,.05,r+(n-.42)*1.3*(.35+st.x))*(1.-st.x)*smoothstep(0.,.07,st.x)*fade;
 vec3 c=mix(tint,hot,smoothstep(.35,1.,a*1.25-st.x*.35));gl_FragColor=vec4(c*power*a,a*.15);`,
      // A clean streak of air.
      streak: `float r=abs(st.y);float n=noise(vec2(st.x*3.,st.y*9.+seed));
 float a=(exp(-r*9.)+.35*smoothstep(.55,.9,n)*(1.-r))*smoothstep(0.,.06,st.x)*pow(1.-st.x,1.4)*fade;
 gl_FragColor=vec4(mix(tint,vec3(1.),exp(-r*16.)*.7)*power*a,0.);`,
    }[look]
    return {
      geometry: g,
      size: [strands, n],
      material: matter(
        { tint: white, hot: white, power: 3, fade: 1, time: 0, seed: 0 },
        `attribute vec3 along,band;varying vec2 st;varying float w;void main(){
 vec4 a=viewMatrix*vec4(position,1.);vec3 t=mat3(viewMatrix)*along;
 vec2 d=length(t.xy)>1e-5?normalize(t.xy):vec2(1.,0.);
 a.xy+=vec2(-d.y,d.x)*band.y*band.z;st=vec2(band.x,band.y);w=band.z;gl_Position=projectionMatrix*a;}`,
        `varying vec2 st;varying float w;uniform vec3 tint,hot;uniform float power,fade,time,seed;void main(){
 if(w<=0.)discard;${body}`,
        4,
      ),
    }
  },
}
// Writes strands of points into a ribbon. Widths is a function of 0 to 1.
function lay(mesh, strands, widths) {
  const { position, along, band } = mesh.geometry.attributes
  const [, n] = mesh.userData.size
  strands.forEach((points, s) => {
    for (let i = 0; i <= n; i++) {
      const p = points[Math.min(i, points.length - 1)],
        a = points[Math.max(0, Math.min(i, points.length - 1) - 1)],
        b = points[Math.min(points.length - 1, i + 1)],
        k = (s * (n + 1) + i) * 2,
        f = i / n
      for (const j of [0, 1]) {
        position.setXYZ(k + j, p.x, p.y, p.z)
        along.setXYZ(k + j, b.x - a.x, b.y - a.y, b.z - a.z)
        band.setXYZ(k + j, f, j ? 1 : -1, widths(f, s))
      }
    }
  })
  position.needsUpdate = along.needsUpdate = band.needsUpdate = true
}
// Broken stone, ice or metal, tumbling as solid pieces that cast shadows.
function shard(kind) {
  return once('shard' + kind, () => {
    const g =
      kind === 'ice'
        ? new T.CylinderGeometry(0, 0.34, 2, 5, 2).toNonIndexed()
        : new T.IcosahedronGeometry(1, 1)
    const p = g.attributes.position
    for (let i = 0; i < p.count; i++) {
      const v = V().fromBufferAttribute(p, i),
        k = Math.round(v.x * 9) * 7 + Math.round(v.y * 9) * 31 + Math.round(v.z * 9) * 113
      if (kind === 'ice') v.x += (rnd(k) - 0.5) * 0.1
      else v.multiply(V(1, 0.62, 0.8)).multiplyScalar(0.72 + 0.5 * rnd(k))
      p.setXYZ(i, v.x, v.y, v.z)
    }
    g.computeVertexNormals()
    return g
  })
}
const solids = {
  rock: (color) =>
    new T.MeshStandardMaterial({ color, roughness: 0.92, flatShading: true }),
  ice: (color) =>
    new T.MeshStandardMaterial({
      color,
      emissive: color,
      emissiveIntensity: 0.35,
      roughness: 0.12,
      flatShading: true,
    }),
}
const nowhere = new T.Matrix4().makeScale(0, 0, 0)
// Meshes stay in memory between fights, so that a move never waits for a shader.
const kept = new Map()
const used = new Set()
const beam = new T.PointLight(0xffffff, 0, 9, 1.6)
function take(key, make) {
  let o = kept.get(key)
  if (!o) {
    o = make()
    o.frustumCulled = false
    kept.set(key, o)
  }
  if (o.parent !== stage) stage.add(o)
  o.visible = true
  used.add(o)
  return o
}
function effect(kind, id, ...size) {
  const key = [kind, id, ...size].join()
  return take(key, () => {
    const made = makers[kind](...size)
    const o = new T.Mesh(made.geometry, made.material)
    o.renderOrder = made.material.userData.order
    o.userData.size = made.size
    return o
  })
}
const up = V(0, 1, 0),
  ahead = V(0, 0, 1)
let brightest = 0
// Functions that draw what only some moves need, for the same purpose.
export const warmers = []
export const fx = {
  // Adds the light to a new stage. It never leaves, because the number of lights
  // is part of every material's shader.
  begin() {
    used.clear()
    brightest = beam.intensity = 0
    stage.add(beam)
    // Draws one of each out of sight, so that their shaders are ready.
    fx.sparks('warm', 0.5, { at: V(0, -9, 0) })
    fx.puffs('warm', 0.5, { at: V(0, -9, 0) })
    for (const kind of ['slash', 'ring', 'flare', 'glow', 'orb', 'pillar', 'ward', 'scar'])
      effect(kind, 'warm').position.set(0, -9, 0)
    for (const look of ['bolt', 'trail', 'streak'])
      effect('ribbon', 'warm', 1, 24, look).position.set(0, -9, 0)
    for (const kind of ['rock', 'ice']) fx.pieces('warm', 1, kind, 0, (o) => o.position.set(0, -9, 0))
    for (const warm of warmers) warm()
  },
  // Call before drawing a frame. Whatever is not asked for again disappears.
  clear() {
    for (const o of used) o.visible = false
    used.clear()
    brightest = beam.intensity = 0
  },
  sparks(id, q, { n = 60, ...o }) {
    if (q <= 0 || q >= 1) return
    pour(effect('sparks', id, n).material, { ...flying, streak: 1, power: 3, twinkle: 0, q, ...o })
  },
  puffs(id, q, { n = 18, ...o }) {
    if (q <= 0 || q >= 1) return
    pour(effect('puffs', id, n).material, {
      ...flying,
      size: 0.5,
      grow: 1.6,
      heat: 0,
      density: 0.7,
      power: 3,
      q,
      ...o,
    })
  },
  slash(id, q, { at, turn = [0, 0, 0], size = 1, ...o }) {
    if (q <= 0 || q >= 1) return
    const m = effect('slash', id)
    m.position.copy(at)
    m.rotation.set(...turn, 'YXZ')
    m.scale.setScalar(size * (0.92 + 0.1 * q))
    pour(m.material, { power: 3, seed: 0, q, ...o })
  },
  ring(id, q, { at, size = 1, axis = up, ...o }) {
    if (q <= 0 || q >= 1) return
    const m = effect('ring', id)
    m.position.copy(at)
    if (axis === up) m.position.y += 0.03
    m.quaternion.setFromUnitVectors(ahead, axis)
    m.scale.setScalar(size)
    pour(m.material, { power: 1.6, wide: 0.24, seed: 0, q, ...o })
  },
  flare(id, q, { at, size = 1, stretch = 1, spin = 0, ...o }) {
    if (q <= 0 || q >= 1 || calm()) return
    const m = effect('flare', id)
    m.position.copy(at)
    const s = size * (0.7 + 0.5 * q)
    m.material.uniforms.scale.value.set(s * stretch, s)
    pour(m.material, { power: 4, rays: 1, spin, q, ...o })
  },
  glow(id, at, size, tint, power = 1) {
    if (power <= 0.001) return
    const m = effect('glow', id)
    m.position.copy(at)
    m.material.uniforms.scale.value.set(size, size)
    pour(m.material, { tint, power })
  },
  orb(id, at, size, o) {
    if (size <= 0.001) return
    const m = effect('orb', id)
    m.position.copy(at)
    m.scale.setScalar(size)
    pour(m.material, { power: 3, rough: 0.28, burn: 0, ...o })
    return m
  },
  pillar(id, q, { at, width = 0.8, height = 6, ...o }) {
    if (q <= 0) return
    const m = effect('pillar', id)
    m.position.set(at.x, at.y + height / 2, at.z)
    m.scale.set(width, height, width)
    pour(m.material, { power: 1.6, q, ...o })
  },
  ward(id, q, { at, height = 2, ...o }) {
    if (q <= 0 || q >= 1) return
    const m = effect('ward', id)
    m.position.set(at.x, at.y + height * 0.5, at.z)
    m.scale.set(height * 0.36, height * 0.56, height * 0.36)
    pour(m.material, { power: 1.5, q, ...o })
  },
  // From and to are two ends on the ground, or a middle with a size.
  scar(id, q, { from, to, at, size = 1, wide = 1, ...o }) {
    if (q <= 0 || q >= 1) return
    const m = effect('scar', id)
    if (to) {
      const d = to.clone().sub(from).setY(0)
      m.position.copy(from).addScaledVector(d, 0.5)
      m.rotation.set(-Math.PI / 2, 0, Math.atan2(-d.z, d.x))
      m.scale.set(d.length() / 2, wide, 1)
    } else {
      m.position.copy(at)
      m.rotation.set(-Math.PI / 2, 0, 0)
      m.scale.setScalar(size)
    }
    m.position.y = 0.018
    pour(m.material, { power: 3, seed: 0, crack: 1, scorch: 0, q, ...o })
  },
  // Lightning between two points. It jumps to a new shape many times a second.
  bolt(id, q, { from, to, jitter = 0.24, width = 0.16, branches = 3, seed = 0, ...o }) {
    if (q <= 0 || q >= 1) return
    const n = 22,
      m = effect('ribbon', id, 1 + branches, n, 'bolt'),
      s = Math.floor(q * 9) + seed * 31
    const d = to.clone().sub(from),
      long = d.length()
    const side = V().crossVectors(d, Math.abs(d.y) > long * 0.8 ? ahead : up).normalize(),
      over = V().crossVectors(side, d).normalize()
    // Two sizes of zigzag, both still at the ends.
    const kink = (f, k) => {
      const wave = (hz, seed) => {
        const x = f * hz,
          i = Math.floor(x)
        return T.MathUtils.lerp(rnd(i + seed), rnd(i + 1 + seed), x - i) - 0.5
      }
      return (wave(5, k + s * 7) * 1.5 + wave(15, k + s * 13) * 0.8) * Math.sin(Math.PI * f) ** 0.5
    }
    const spread = jitter * long * 0.55
    const main = Array.from({ length: n + 1 }, (_, i) =>
      from
        .clone()
        .addScaledVector(d, i / n)
        .addScaledVector(side, kink(i / n, 1) * spread)
        .addScaledVector(over, kink(i / n, 50) * spread),
    )
    const strands = [main]
    for (let b = 0; b < branches; b++) {
      const i = Math.floor((0.2 + 0.55 * rnd(b * 5 + s)) * n),
        start = main[i],
        way = d
          .clone()
          .multiplyScalar((0.18 + 0.2 * rnd(b + s * 3)) * (1 - i / n) + 0.08)
          .addScaledVector(side, (rnd(b + s) - 0.5) * long * 0.45)
          .addScaledVector(over, (rnd(b + s + 9) - 0.5) * long * 0.45)
      strands.push(
        Array.from({ length: n + 1 }, (_, i) =>
          start
            .clone()
            .addScaledVector(way, i / n)
            .addScaledVector(side, kink(i / n, b * 9) * spread * 0.4)
            .addScaledVector(over, kink(i / n, b * 9 + 4) * spread * 0.4),
        ),
      )
    }
    lay(m, strands, (f, s) => (s ? width * 0.5 * (1 - f) : width))
    // Flickers twice before it is gone.
    const fade = (1 - q) ** 1.2 * (0.6 + 0.4 * rnd(s))
    pour(m.material, { power: 3, fade, ...o })
  },
  // A tail behind something on a path. Head runs from 0 to 1, length is a share.
  trail(id, path, head, { long = 0.3, width = 0.2, look = 'trail', fade = 1, ...o }) {
    if (fade <= 0) return
    const n = 24,
      m = effect('ribbon', id, 1, n, look)
    const points = Array.from({ length: n + 1 }, (_, i) =>
      path(Math.max(0, head - (long * i) / n)),
    )
    lay(m, [points], (f) => width * (look === 'streak' ? 1 : 0.35 + 0.65 * Math.sin(Math.PI * Math.min(1, f * 1.3 + 0.18))))
    pour(m.material, { power: 3, seed: 0, time: 0, fade, ...o })
  },
  // Loose pieces. Put sets the position, rotation and scale of piece i and returns
  // false to hide it.
  pieces(id, n, kind, color, put) {
    const m = take(['pieces', id, n, kind].join(), () => {
      const o = new T.InstancedMesh(shard(kind), solids[kind](color), n)
      o.castShadow = o.receiveShadow = true
      return o
    })
    m.material.color.set(color)
    if (kind === 'ice') m.material.emissive.set(color)
    const o = once('fxdummy', () => new T.Object3D())
    for (let i = 0; i < n; i++) {
      const shown = put(o, i) !== false
      if (shown) o.updateMatrix()
      m.setMatrixAt(i, shown ? o.matrix : nowhere)
    }
    m.instanceMatrix.needsUpdate = true
  },
  // Any other model, made once.
  prop: (id, make) => take('prop' + id, make),
  // One light for all effects. The strongest of a frame gets it.
  shine(at, color, power, range = 7) {
    if (calm()) power = Math.min(power, 5)
    if (power <= brightest) return
    brightest = power
    beam.position.copy(at)
    beam.color.set(color)
    beam.intensity = power
    beam.distance = range
  },
}
