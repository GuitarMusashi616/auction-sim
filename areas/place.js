// Shared by areas 3 to 5: painted surfaces with baked light, plants, sky and motes.
// The models come from models/places.py, which describes what each vertex carries.
import * as T from '../assets/engine.js'
import { handheld } from '../device.js'
import { loaded } from '../load.js'
import { disk, group, put, stage } from '../models.js'
import * as scene from '../scene.js'
const { updates } = scene
export const clock = { value: 0 }
export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
export const color = (hex, k = 1) => new T.Color(hex).multiplyScalar(k)
export const NOISE = `
 float hash(vec2 p){${handheld ? 'p=mod(p,97.);' : ''}p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
 float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
 float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*noise(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s;}`
// Fog that takes the color of the sky behind it: warmer or brighter toward the sun,
// and thicker below a given height.
const haze = {
  toward: { value: new T.Vector3(0, 0, -1) },
  gleam: { value: new T.Color(0) },
  depths: { value: new T.Vector4(0, 0, 0, 0) },
}
const HAZE = `
 #ifdef USE_FOG
  vec3 ray=normalize(place-cameraPosition);
  float murk=1.-exp(-fogDensity*fogDensity*vFogDepth*vFogDepth);
  murk=max(murk,smoothstep(depths.x,depths.y,place.y)*depths.z);
  float near=pow(max(0.,dot(ray,toward)),3.);
  gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor+gleam*near,murk);
 #endif`
// Joins every patched material: world position, clock and haze.
function patch(mat, uniforms, edits) {
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms, haze, { clock })
    shader.vertexShader =
      'varying vec3 place;uniform float clock;' +
      edits.head +
      '\n' +
      shader.vertexShader
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (edits.vertex || ''))
        .replace(
          '#include <fog_vertex>',
          `#include <fog_vertex>
 vec4 there=vec4(transformed,1.);
 #ifdef USE_INSTANCING
  there=instanceMatrix*there;
 #endif
 place=(modelMatrix*there).xyz;`,
        )
    let f = shader.fragmentShader
    for (const [at, code] of edits.fragment)
      f = f.replace(`#include <${at}>`, `#include <${at}>\n` + code)
    shader.fragmentShader =
      'varying vec3 place;uniform float clock;uniform vec3 toward,gleam;uniform vec4 depths;' +
      NOISE +
      edits.head.replace(/attribute[^;]*;/g, '') +
      (edits.uniforms || '') +
      '\n' +
      f.replace('#include <fog_fragment>', HAZE)
  }
  mat.customProgramCacheKey = () => edits.key
  return mat
}
// Turns the light stored with a surface into the light that leaves it. Relief turned
// toward the sky catches more of it, which keeps shaded stone from looking flat.
const BAKED = (light) => `
 vec3 sheen=(viewMatrix*vec4(-.25,.86,.44,0.)).xyz;
 irradiance=${light}*clamp(1.+1.15*(dot(normal,sheen)-dot(nonPerturbedNormal,sheen)),.3,1.9);
 iblIrradiance=vec3(0.);
 #if defined(USE_ENVMAP)
  radiance*=clamp(dot(irradiance,vec3(.5)),0.,1.);
 #endif`
// About is { rough, metal, tint, vary, worn, over, overTint, overSize, overTop, relief, gain }.
// Over is a second texture, such as moss or ash, that settles by mask and on tops.
export function painted(source, about = {}) {
  const { map, normalMap } = source
  const {
    rough = 0.86,
    metal = 0,
    tint = 0xffffff,
    vary = [0.74, 1.16],
    worn = 0.5,
    wornTint = 0xfff0d8,
    over,
    overTint = 0xffffff,
    overSize = 0.5,
    overTop = 0.5,
    overAll = 0,
    relief = 1,
    gain = 1,
  } = about
  for (const m of [map, normalMap]) {
    m.wrapS = m.wrapT = T.RepeatWrapping
    m.anisotropy = 8
  }
  const mat = new T.MeshStandardMaterial({
    map,
    normalMap,
    normalScale: new T.Vector2(relief, relief),
    roughness: rough,
    metalness: metal,
    color: tint,
  })
  mat.shadowSide = T.DoubleSide
  return patch(
    mat,
    {
      vary: { value: new T.Vector2(...vary) },
      worn: { value: color(wornTint, worn) },
      over: { value: over || map },
      overTint: { value: color(overTint) },
      overAt: { value: new T.Vector4(overSize, overTop, over ? 1 : 0, overAll) },
      gain: { value: gain },
    },
    {
      key: 'painted',
      head: 'attribute vec3 _mix;attribute vec3 color;varying vec3 blend;varying vec3 bright;varying vec3 facing;',
      vertex:
        'blend=_mix;bright=color*color*6.2832;facing=mat3(modelMatrix)*objectNormal;',
      uniforms:
        'uniform vec2 vary;uniform vec3 worn,overTint;uniform sampler2D over;uniform vec4 overAt;uniform float gain;float covered;',
      fragment: [
        [
          'map_fragment',
          `float value=dot(sampledDiffuseColor.rgb,vec3(.3,.6,.1));
 float broad=noise(place.xz*.8+place.y*1.1)*.6+noise(place.xy*2.3+place.z*2.)*.4;
 diffuseColor.rgb*=mix(vary.x,vary.y,blend.x)*(.8+.42*broad);
 diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.09,1.,.88),blend.x*.8);
 diffuseColor.rgb+=worn*blend.y*sampledDiffuseColor.rgb*smoothstep(.02,.3,value+.12*broad);
 float top=clamp(normalize(facing).y,0.,1.);
 covered=overAt.z*smoothstep(.42,.72,blend.z+overAt.w+overAt.y*top*top+.7*(broad-.5)+.5*(.2-value)-.28*blend.y);
 vec3 cover=texture2D(over,(abs(facing.y)>.5?place.xz:vec2(place.x+place.z,place.y))*overAt.x).rgb*overTint;
 diffuseColor.rgb=mix(diffuseColor.rgb,cover*(.75+.5*broad),covered);`,
        ],
        [
          'normal_fragment_maps',
          'normal=normalize(mix(normal,nonPerturbedNormal,covered*.6));',
        ],
        [
          'roughnessmap_fragment',
          'roughnessFactor=mix(clamp(roughnessFactor+.35*(.3-value),.08,1.),.95,covered);',
        ],
        ['lights_fragment_maps', BAKED('bright*gain')],
      ],
    },
  )
}
// Leaves, grass and petals. They bend in the wind and let some sun through.
export function plant(low, high, { sway = 0.05, sky = 0xffffff, through = 0.35, rough = 0.8, sun = [0, 1, 0] } = {}) {
  const mat = new T.MeshStandardMaterial({ side: T.DoubleSide, roughness: rough })
  return patch(
    mat,
    {
      low: { value: color(low) },
      high: { value: color(high) },
      airy: { value: color(sky, 6.2832) },
      sway: { value: calm ? sway * 0.25 : sway },
      through: { value: through },
      sunny: { value: new T.Vector3(...sun).normalize() },
    },
    {
      key: 'plant',
      head: 'attribute vec3 _mix;attribute vec2 about;uniform float sway;varying vec3 blend;varying vec2 here;',
      vertex: `blend=_mix;here=about;
 vec4 root=modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.);
 float gust=sin(clock*1.1+root.x*.7+root.z*.5)+.45*sin(clock*2.7+root.x*2.1)+.18*sin(clock*6.+position.x*30.+root.z*9.);
 transformed.xz+=vec2(1.,.35)*gust*sway*(.25+_mix.y)*position.y*3.;`,
      uniforms: 'uniform vec3 low,high,airy,sunny;uniform float through;',
      fragment: [
        [
          'map_fragment',
          'diffuseColor.rgb=mix(low,high,clamp(blend.y*.6+here.y*.55-.1,0.,1.))*(.78+.4*blend.x);',
        ],
        [
          'lights_fragment_maps',
          `irradiance=airy*here.x*here.x*2.*(.55+.6*blend.y);iblIrradiance=vec3(0.);
 #if defined(USE_ENVMAP)
  radiance*=.25;
 #endif
 #if NUM_DIR_LIGHTS>0
  irradiance+=directionalLights[0].color*through*(.4+.6*pow(max(0.,dot(normalize(place-cameraPosition),sunny)),2.))*here.x;
 #endif`,
        ],
      ],
    },
  )
}
// The parts of a model file by name, with instances for its loose points.
const point = new T.Vector3(),
  way = new T.Vector3(),
  size = new T.Vector3(),
  turn = new T.Quaternion(),
  spin = new T.Quaternion(),
  matrix = new T.Matrix4(),
  up = new T.Vector3(0, 1, 0)
function parts(gltf) {
  const found = {}
  gltf.scene.updateMatrixWorld(true)
  gltf.scene.traverse((o) => {
    if (!o.geometry) return
    // The file keeps its own objects, so that it can be freed.
    const part = (found[o.name] = o.clone())
    o.matrixWorld.decompose(part.position, part.quaternion, part.scale)
    part.updateMatrixWorld(true)
  })
  return found
}
// What make builds from a file stays for as long as the player is in that area,
// however often the scene is rebuilt. Make returns { still, camp }: the group that
// is the place, and the list of things around its campfire. Mirror is optional.
const sets = new Map()
export function setting(name, make) {
  const file = loaded(name)
  let set = sets.get(name)
  if (set?.file !== file) {
    sets.set(name, (set = { ...make(parts(file)), file }))
    // The renderer's own shadow material remembers the last texture it saw and would
    // load it again after it was freed. These are freed together with the set.
    set.shades = [false, true].map(
      () => new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }),
    )
    for (const root of [set.still, ...set.camp])
      root.traverse((o) => {
        if (o.castShadow) o.customDepthMaterial = set.shades[+(o.material.alphaTest > 0)]
      })
  }
  scene.own?.({
    dispose() {
      if (set.still.parent) return
      if (sets.get(name) === set) sets.delete(name)
      set.mirror?.dispose()
      for (const shade of set.shades) shade.dispose()
      for (const root of [set.still, ...set.camp])
        root.traverse((o) => {
          o.geometry?.dispose()
          o.material?.map?.dispose()
          o.material?.dispose()
          if (o.isInstancedMesh) o.dispose()
        })
    },
  })
  return set
}
// What metal and glass reflect: a gradient and a few lamps, each [x, y, z, color,
// power, size] in directions from the middle.
export function reflections({ top, side, floor, lamps }) {
  const w = 128,
    h = 64
  const data = new Float32Array(w * h * 4)
  const [high, mid, low] = [top, side, floor].map((c) => color(c))
  const shine = lamps.map(([x, y, z, c, power, size]) => [
    new T.Vector3(x, y, z).normalize(),
    color(c, power),
    size,
  ])
  const d = new T.Vector3(),
    c = new T.Color()
  for (let i = 0; i < w * h; i++) {
    const a = (((i % w) + 0.5) / w - 0.5) * 2 * Math.PI,
      b = ((Math.floor(i / w) + 0.5) / h - 0.5) * Math.PI
    d.set(Math.cos(a) * Math.cos(b), Math.sin(b), Math.sin(a) * Math.cos(b))
    c.copy(mid).lerp(d.y > 0 ? high : low, Math.abs(d.y) ** 0.5)
    for (const [at, tint, size] of shine) {
      const k = 1 - Math.min(1, d.distanceTo(at) / size)
      c.r += tint.r * k
      c.g += tint.g * k
      c.b += tint.b * k
    }
    data.set([c.r, c.g, c.b, 1], i * 4)
  }
  const map = new T.DataTexture(data, w, h, T.RGBAFormat, T.FloatType)
  map.mapping = T.EquirectangularReflectionMapping
  map.needsUpdate = true
  return map
}
export function scatter(points, source, material, scale = 1) {
  const { position, _way, _mix } = points.geometry.attributes
  const geometry = source.geometry.clone()
  const mesh = new T.InstancedMesh(geometry, material, position.count)
  const about = new Float32Array(position.count * 2)
  // Small shapes are quantized too, so undo that on the way.
  const own = source.matrixWorld
  for (let i = 0; i < position.count; i++) {
    point.fromBufferAttribute(position, i).applyMatrix4(points.matrixWorld)
    way.fromBufferAttribute(_way, i).multiplyScalar(2).subScalar(1).normalize()
    turn.setFromUnitVectors(up, way)
    spin.setFromAxisAngle(up, _mix.getZ(i) * 6.283)
    size.setScalar(_mix.getX(i) * scale)
    matrix.compose(point, turn.multiply(spin), size).multiply(own)
    mesh.setMatrixAt(i, matrix)
    about[i * 2] = _mix.getY(i)
    about[i * 2 + 1] = (_mix.getZ(i) * 7.31) % 1
  }
  geometry.setAttribute('about', new T.InstancedBufferAttribute(about, 2))
  mesh.computeBoundingSphere()
  mesh.receiveShadow = true
  return mesh
}
// Starts an area: its own background, fog and lights instead of the shared ones.
export function begin({ fog, density, sun, shine, power, sky, ground, fill, back, gleam = 0, toward, depths = [0, 0, 0, 0], box = 9, mirror }) {
  for (const o of [...stage.children])
    if (o.isLight || o.isSprite) {
      stage.remove(o)
      if (o.isLight) o.dispose()
    }
  stage.background = color(fog)
  stage.fog = new T.FogExp2(fog, density)
  haze.gleam.value.set(gleam)
  haze.toward.value.set(...(toward || sun)).normalize()
  haze.depths.value.set(...depths)
  // People and monsters have no baked light. These two stand in for it.
  stage.add(new T.HemisphereLight(sky, ground, fill))
  if (back) put(stage, new T.DirectionalLight(back[0], back[1]), ...back[2])
  const key = put(stage, new T.DirectionalLight(shine, power), ...sun)
  key.position.setLength(18)
  key.castShadow = true
  Object.assign(key.shadow.camera, {
    left: -box,
    right: box,
    top: box * 0.8,
    bottom: -box * 0.7,
    near: 1,
    far: 40,
  })
  key.shadow.mapSize.set(2048, 2048)
  key.shadow.normalBias = 0.025
  key.shadow.bias = -0.0005
  if (mirror) {
    stage.environment = mirror
    stage.environmentIntensity = 0.6
  }
  updates.push((t) => (clock.value = t))
  return key
}
// A sky at infinite distance. Body sets c from the direction d.
const globe = new T.SphereGeometry(30, 32, 20)
export function sky(body, uniforms = {}, head = '') {
  const mat = new T.ShaderMaterial({
    side: T.BackSide,
    depthWrite: false,
    uniforms: { clock, ...haze, ...uniforms },
    vertexShader:
      'varying vec3 way;void main(){way=position;vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);gl_Position=p.xyww;}',
    fragmentShader: `varying vec3 way;uniform float clock;uniform vec3 toward,gleam;${NOISE}${head}
 void main(){vec3 d=normalize(way);vec3 c;${body}
 gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`,
  })
  const mesh = new T.Mesh(globe, mat)
  mesh.frustumCulled = false
  mesh.renderOrder = -1
  mesh.userData.airy = true
  return mesh
}
// Drifting specks in one draw call. Box is [x, y, z, width, height, depth], wind the
// distance covered each second. They wrap around inside the box.
export function motes({ count, box, wind, size = 0.03, tint, flutter = 0.3, soft = 1, glow = false, streak = 0 }) {
  const geometry = new T.BufferGeometry()
  const at = new Float32Array(count * 3),
    about = new Float32Array(count * 2)
  for (let i = 0; i < count; i++) {
    at.set([(i * 0.7549) % 1, (i * 0.5698) % 1, (i * 0.3437 + i * i * 0.0013) % 1], i * 3)
    about.set([(i * 0.618) % 1, (i * 0.4142) % 1], i * 2)
  }
  geometry.setAttribute('position', new T.BufferAttribute(at, 3))
  geometry.setAttribute('about', new T.BufferAttribute(about, 2))
  const tall = { value: 720 }
  const mat = new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: glow ? T.AdditiveBlending : T.NormalBlending,
    uniforms: {
      clock,
      tall,
      low: { value: new T.Vector3(...box.slice(0, 3)) },
      room: { value: new T.Vector3(...box.slice(3)) },
      wind: { value: new T.Vector3(...wind).multiplyScalar(calm ? 0.3 : 1) },
      size: { value: size },
      flutter: { value: flutter },
      tint: { value: color(tint[0], tint[1]) },
      soft: { value: soft },
      streak: { value: streak },
    },
    vertexShader: `attribute vec2 about;uniform float clock,tall,size,flutter;uniform vec3 low,room,wind;varying float seen;varying float turn;
 void main(){
  vec3 p=fract(position+wind*clock*(.6+.8*about.x)/room);
  // Fade out where a speck would jump from one side to the other.
  vec3 e=smoothstep(vec3(0.),vec3(.12),p)*smoothstep(vec3(1.),vec3(.88),p);
  p=low+p*room;
  p+=flutter*vec3(sin(clock*(.7+about.y)+about.x*40.),.4*sin(clock*1.3+about.y*50.),cos(clock*(.5+about.x)+about.y*30.));
  vec4 v=viewMatrix*vec4(p,1.);
  float px=size*(.45+1.1*about.y)*tall*projectionMatrix[1][1]*.5/max(.1,-v.z);
  seen=e.x*e.y*e.z*min(1.,px*px)*smoothstep(.6,1.6,-v.z);
  turn=about.x*6.28+clock*(about.y-.5)*3.;
  gl_PointSize=max(1.,min(px,60.));
  gl_Position=projectionMatrix*v;
 }`,
    fragmentShader: `uniform vec3 tint;uniform float soft,streak;varying float seen;varying float turn;
 void main(){
  vec2 q=gl_PointCoord-.5;
  float c=cos(turn),s=sin(turn);
  q=mix(mat2(c,-s,s,c)*q*vec2(1.,1.7),mat2(.94,-.34,.34,.94)*q*vec2(1.,14.),streak);
  float a=smoothstep(.5,.5-.5*soft,length(q));
  gl_FragColor=vec4(tint,a*seen);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`,
  })
  const points = new T.Points(geometry, mat)
  points.frustumCulled = false
  points.onBeforeRender = (renderer) => {
    const target = renderer.getRenderTarget()
    tall.value = target ? target.viewport.w : renderer.domElement.height
  }
  return points
}
// A beam of light through dusty air, seen from any side.
export function shaft(from, to, wide, tint, strength, spread = 1.5) {
  const a = new T.Vector3(...from),
    b = new T.Vector3(...to)
  const mesh = new T.Mesh(
    disk,
    new T.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      blending: T.AdditiveBlending,
      uniforms: {
        clock,
        a: { value: a },
        b: { value: b },
        wide: { value: new T.Vector2(wide, wide * spread) },
        tint: { value: color(tint, strength) },
      },
      vertexShader: `uniform vec3 a,b;uniform vec2 wide;varying vec2 st;varying vec3 at;varying float near;
 void main(){
  st=uv;at=mix(a,b,uv.y);
  vec3 side=normalize(cross(b-a,cameraPosition-at));
  at+=side*position.x*mix(wide.x,wide.y,uv.y);
  vec4 v=viewMatrix*vec4(at,1.);near=smoothstep(1.,4.,-v.z);
  gl_Position=projectionMatrix*v;
 }`,
      fragmentShader: `uniform vec3 tint;uniform float clock;varying vec2 st;varying vec3 at;varying float near;${NOISE}
 void main(){
  float e=smoothstep(0.,.42,st.x)*smoothstep(1.,.58,st.x);
  float rays=.55+.9*noise(vec2(st.x*7.+a0(),clock*.05));
  float dust=.6+.8*fbm(at.xy*.7+vec2(clock*.06,-clock*.03));
  float k=e*rays*dust*smoothstep(0.,.08,st.y)*(1.-smoothstep(.35,1.,st.y))*near;
  gl_FragColor=vec4(tint*k,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`.replace('a0()', (from[0] * 3.7).toFixed(2)),
    }),
  )
  mesh.frustumCulled = false
  mesh.renderOrder = 3
  return mesh
}
// Flames for the camps, with a soft edge and rising tongues.
export function flames(root, x, y, z, wide, tall, count = 3) {
  const mat = flames.material ||= new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: T.AdditiveBlending,
    uniforms: { clock },
    vertexShader: `varying vec2 st;varying float own;
 void main(){st=uv;vec4 c=modelMatrix*vec4(0.,0.,0.,1.);own=c.x*3.+c.z*5.;
  vec3 s=vec3(length(modelMatrix[0].xyz),length(modelMatrix[1].xyz),1.);
  vec3 side=normalize(cross(vec3(0.,1.,0.),cameraPosition-c.xyz));
  gl_Position=projectionMatrix*viewMatrix*vec4(c.xyz+side*position.x*s.x+vec3(0.,(position.y+.5)*s.y,0.),1.);}`,
    fragmentShader: `varying vec2 st;varying float own;uniform float clock;${NOISE}
 void main(){
  float t=clock*1.7+own;
  vec2 p=vec2(st.x-.5,st.y);
  p.x+=(noise(vec2(p.y*3.-t*1.6,own))-.5)*.34*p.y;
  float n=fbm(vec2(p.x*5.+own,p.y*3.2-t*2.1));
  float body=(1.-smoothstep(.0,.34*(1.-p.y*.78),abs(p.x)))*smoothstep(0.,.07,p.y);
  float f=smoothstep(.16+p.y*.52,.62+p.y*.4,n*.75+body*.62)*body*(1.-smoothstep(.72,1.,p.y));
  vec3 c=mix(vec3(1.,.16,.02),vec3(1.,.52,.12),smoothstep(.1,.6,f));
  c=mix(c,vec3(1.,.86,.5),smoothstep(.5,1.,f)*(1.-p.y));
  gl_FragColor=vec4(c*f*3.2,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
 }`,
  })
  for (let i = 0; i < count; i++) {
    const a = i * 2.1
    const o = put(root, new T.Mesh(disk, mat), x + Math.cos(a) * wide * 0.16, y, z + Math.sin(a) * wide * 0.16)
    o.scale.set(wide * (1 - i * 0.18), tall * (1 - i * 0.2), 1)
    o.renderOrder = 4
  }
}
// A camp built from parts of the area's file, with its fire at the group's origin.
export function hearth(root, pieces, { wide = 0.62, tall = 0.85, y = 0.1, tint = 0xff8a3c, power = 9, embers } = {}) {
  const base = group(0, 0, 0.12, 1, root)
  for (const o of pieces) base.add(o)
  flames(base, 0, y, 0, wide, tall)
  const lamp = put(base, new T.PointLight(tint, power, 7, 1.7), 0, 0.75, 0.12)
  updates.push((t) => (lamp.intensity = power * (1 + 0.07 * Math.sin(t * 7.3) + 0.05 * Math.sin(t * 12.7 + 1))))
  if (embers) base.add(embers)
  return base
}
