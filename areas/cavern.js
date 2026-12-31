// Shared by the underground areas: baked rock, lava, water, light and particles.
// Everything here is made once and reused when a scene is rebuilt.
import * as T from '../assets/engine.js'
import { disk, once, stage } from '../models.js'
import { hold, loaded } from '../load.js'
import { light, updates } from '../scene.js'
export const color = (hex, k = 1) => new T.Color(hex).multiplyScalar(k)
// One clock drives every shader.
export const clock = { value: 0 }
// Seamless noise. Red is soft cloud, green fine cloud, blue the distance to the
// nearest crack between cells, alpha a random value for each cell.
export const noise = once('cavern noise', () => {
  const n = 256,
    data = new Uint8Array(n * n * 4)
  const hash = (x, y, s) => {
    let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(s, 974634777)
    h = Math.imul(h ^ (h >>> 13), 1274126177)
    return ((h ^ (h >>> 16)) >>> 0) / 4294967295
  }
  const ease = (t) => t * t * (3 - 2 * t)
  const cloud = (u, v, cells, seed) => {
    let sum = 0,
      total = 0
    for (let o = 0, a = 1; o < 4; o++, a *= 0.5, cells *= 2) {
      const x = Math.floor(u * cells),
        y = Math.floor(v * cells)
      const fx = ease(u * cells - x),
        fy = ease(v * cells - y)
      const at = (i, j) => hash((x + i) % cells, (y + j) % cells, seed + o)
      sum += a * ((at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy)
      total += a
    }
    return sum / total
  }
  const cells = 9
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const u = i / n,
        v = j / n,
        x = Math.floor(u * cells),
        y = Math.floor(v * cells)
      let one = 9,
        two = 9,
        id = 0
      for (let a = -1; a <= 1; a++)
        for (let b = -1; b <= 1; b++) {
          const cx = (x + a + cells) % cells,
            cy = (y + b + cells) % cells
          const d = Math.hypot(x + a + hash(cx, cy, 40) - u * cells, y + b + hash(cx, cy, 41) - v * cells)
          if (d < one) {
            two = one
            one = d
            id = hash(cx, cy, 42)
          } else if (d < two) two = d
        }
      data.set([cloud(u, v, 4, 1) * 255, cloud(u, v, 16, 9) * 255, Math.min(1, two - one) * 255, id * 255], (j * n + i) * 4)
    }
  const map = new T.DataTexture(data, n, n)
  map.wrapS = map.wrapT = T.RepeatWrapping
  map.magFilter = T.LinearFilter
  map.minFilter = T.LinearMipmapLinearFilter
  map.generateMipmaps = true
  map.needsUpdate = true
  return map
})
// Air thickens with distance. It is colored by height and by a glow in one direction.
export function haze({ low, high, from, to, density, glow = 0, toward = [0, 0, -1], spread = 4 }) {
  return {
    airLow: { value: new T.Color(low) },
    airHigh: { value: new T.Color(high) },
    airSpan: { value: new T.Vector3(from, to, density) },
    airGlow: { value: new T.Color(glow) },
    airToward: { value: new T.Vector4(...new T.Vector3(...toward).normalize(), spread) },
  }
}
export const hazeCode = `
uniform vec3 airLow,airHigh,airSpan,airGlow;uniform vec4 airToward;
vec3 airAt(vec3 p){
 vec3 ray=normalize(p-cameraPosition);
 return mix(airLow,airHigh,smoothstep(airSpan.x,airSpan.y,p.y))+airGlow*pow(max(dot(ray,airToward.xyz),0.),airToward.w);
}
float airFade(vec3 p){float d=distance(p,cameraPosition)*airSpan.z;return exp(-d*d);}
vec3 hazed(vec3 c,vec3 p){return mix(airAt(p),c,airFade(p));}
`
// Whatever blocks the main light also dims the light painted into the surface, so
// people stand firmly on the ground.
const lights = T.ShaderChunk.lights_fragment_begin.replace(
  /directLight\.color \*= (\([^;]*?getShadow\( ?directionalShadowMap[^;]*);/,
  'shade=$1;directLight.color*=shade;',
)
const place = `varying vec3 spot;varying vec3 face;varying vec4 lit;attribute vec4 baked;\n`
const placeAfter = `#include <project_vertex>
 spot=(modelMatrix*vec4(transformed,1.)).xyz;face=normalize(mat3(modelMatrix)*objectNormal);lit=baked;`
// The light painted into the vertices, bent by the relief of the surface.
const bakedCode = `
 vec3 bounce=lit.rgb*lit.rgb*4.;
 vec3 lean=normalize(source.xyz-spot);
 float turn=1.+source.w*(dot(relief,lean)-dot(face,lean));
 float reach=1.-smoothstep(near.x,near.y,length((spot-vec3(0.,0.,.5))*vec3(.8,.7,1.)));
 bounce*=mix(1.,.5+.5*shade,reach);
 reflectedLight.directDiffuse*=reach;reflectedLight.directSpecular*=reach;
 reflectedLight.indirectDiffuse=reflectedLight.indirectDiffuse*near.z+bounce*max(turn,.12)*tone*diffuseColor.rgb;
 float open=clamp(dot(bounce,vec3(.5)),0.,1.);
 vec3 eye=normalize(cameraPosition-spot);
 float shine=pow(max(dot(reflect(-eye,relief),lean),0.),mix(40.,5.,roughnessFactor))*(1.-roughnessFactor);
 reflectedLight.indirectSpecular=reflectedLight.indirectSpecular*open*near.w+bounce*tone*shine*gloss;
`
function hook(material, key, uniforms, { head = '', surface = '', bump = '', last = '' }) {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms)
    shader.vertexShader = place + shader.vertexShader.replace('#include <project_vertex>', placeAfter)
    shader.fragmentShader =
      `varying vec3 spot;varying vec3 face;varying vec4 lit;
uniform vec4 source,near;uniform vec3 tone;uniform float gloss,time;\n` +
      hazeCode +
      head +
      shader.fragmentShader
        .replace('#include <map_fragment>', '#include <map_fragment>\nvec3 relief=normalize(face);float coarse=1.;' + surface)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (surface ? 'roughnessFactor=coarse;' : ''))
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + bump)
        .replace('#include <lights_fragment_begin>', 'float shade=1.;\n' + lights)
        .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n' + bakedCode)
        .replace('#include <opaque_fragment>', last + '\n#include <opaque_fragment>\ngl_FragColor.rgb=hazed(gl_FragColor.rgb,spot);')
        .replace('#include <fog_fragment>', '')
  }
  material.customProgramCacheKey = () => 'cavern ' + key
  return material
}
const mirrored = `normal=normalize((viewMatrix*vec4(relief,0.)).xyz);`
// Rock, earth and other large surfaces. Rough textures wrap them from three sides and
// a second one lies on top where the painted mask asks for it.
export function ground(key, { base, over, air, scale = 0.4, overScale = scale, relief = 1, source, bend = 0.5, tone = 0xffffff, gain = 1, reach = [6, 10], fill = 0.2, reflect = 0.5, gloss = 0.4, wet = 0, upright = 1, overTint = 0xffffff, overSlope = [0.35, 0.75], last = '', extra = {} }) {
  return hook(
    new T.MeshStandardMaterial({ roughness: 1, metalness: 0 }),
    key,
    {
      ...air,
      ...extra,
      rockMap: { value: base.map },
      rockBump: { value: base.normalMap },
      overMap: { value: over.map },
      overBump: { value: over.normalMap },
      noiseMap: { value: noise },
      time: clock,
      size: { value: new T.Vector4(scale, overScale, relief, wet) },
      source: { value: new T.Vector4(...source, bend) },
      near: { value: new T.Vector4(...reach, fill, reflect) },
      tone: { value: color(tone, gain) },
      gloss: { value: gloss },
      upright: { value: upright },
      overTint: { value: new T.Color(overTint) },
      overSlope: { value: new T.Vector2(...overSlope) },
    },
    {
      head: `uniform sampler2D rockMap,rockBump,overMap,overBump,noiseMap;uniform vec4 size;uniform float upright;uniform vec3 overTint;uniform vec2 overSlope;
vec3 slope(vec3 t){t.xy=(t.xy*2.-1.)*size.z;return vec3(t.xy,sqrt(max(.05,1.-dot(t.xy,t.xy))));}\n`,
      surface: `
 vec3 way=pow(abs(relief),vec3(5.));way/=way.x+way.y+way.z;
 vec3 q=spot*size.x*vec3(1.,upright,1.);
 vec3 cx=texture2D(rockMap,q.zy).rgb,cy=texture2D(rockMap,q.xz).rgb,cz=texture2D(rockMap,q.xy).rgb;
 vec3 nx=texture2D(rockBump,q.zy).rgb,ny=texture2D(rockBump,q.xz).rgb,nz=texture2D(rockBump,q.xy).rgb;
 vec3 paint=cx*way.x+cy*way.y+cz*way.z;
 coarse=nx.b*way.x+ny.b*way.y+nz.b*way.z;
 float cover=smoothstep(.0,.35,lit.a*1.35-.35+(dot(paint,vec3(.5))-.12)*-1.2)*smoothstep(overSlope.x,overSlope.y,relief.y);
 vec3 top=texture2D(overMap,spot.xz*size.y).rgb*overTint,topBump=texture2D(overBump,spot.xz*size.y).rgb;
 paint=mix(paint,top,cover);coarse=mix(coarse,topBump.b,cover);
 ny=mix(ny,topBump,cover);
 vec3 tx=slope(nx),ty=slope(ny),tz=slope(nz);vec3 g=relief;
 relief=normalize(way.x*vec3(tx.z*g.x,tx.y+g.y,tx.x+g.z)+way.y*vec3(ty.x+g.x,ty.z*g.y,ty.y*-1.+g.z)+way.z*vec3(tz.x+g.x,tz.y+g.y,tz.z*g.z));
 float stain=texture2D(noiseMap,spot.xz*.045+spot.y*.03).r;
 paint*=.72+.56*stain;
 float damp=size.w*smoothstep(.3,.6,stain);
 coarse=mix(coarse,.16,damp);paint*=1.-.35*damp;
 diffuseColor.rgb=paint;`,
      bump: mirrored,
      last,
    },
  )
}
// Meshes with their own texture coordinates, such as roots, planks and props.
export function skin(key, source, { air, light: from, bend = 0.4, tone = 0xffffff, gain = 1, reach = [6, 10], fill = 0.2, reflect = 0.6, gloss = 0.3, painted = false, shine = 1, moss = null, last = '', extra = {} }) {
  const material = new T.MeshStandardMaterial({ map: source.map || null, metalness: 0 })
  if (painted) {
    material.metalness = source.metalness
    material.roughness = source.roughness
    material.metalnessMap = source.metalnessMap
    material.roughnessMap = source.roughnessMap
    material.emissiveMap = source.emissiveMap
    material.emissive.copy(source.emissive)
    material.emissiveIntensity = shine
  }
  material.normalMap = source.normalMap || null
  const over = moss && { overMap: { value: moss.map }, noiseMap: { value: noise } }
  return hook(
    material,
    key,
    {
      ...air,
      ...extra,
      ...over,
      time: clock,
      source: { value: new T.Vector4(...from, bend) },
      near: { value: new T.Vector4(...reach, fill, reflect) },
      tone: { value: color(tone, gain) },
      gloss: { value: gloss },
    },
    // Props are baked with standard maps. Grass has none.
    painted || !source.map
      ? { head: extra.noiseMap ? 'uniform sampler2D noiseMap;\n' : '', bump: 'relief=normalize((vec4(normal,0.)*viewMatrix).xyz);', last }
      : {
          head: (moss ? 'uniform sampler2D overMap;\n' : '') + (moss || extra.noiseMap ? 'uniform sampler2D noiseMap;\n' : ''),
          surface: `
 coarse=texture2D(normalMap,vNormalMapUv).b;
 ${moss ? `float cover=smoothstep(.25,.6,lit.a*relief.y*1.3+.5*texture2D(noiseMap,spot.xz*.35).g-.25);
 vec3 top=texture2D(overMap,spot.xz*.5).rgb;diffuseColor.rgb=mix(diffuseColor.rgb,top,cover);coarse=mix(coarse,.95,cover);` : ''}`,
          // Blue holds roughness here, so the normal is rebuilt from red and green.
          bump: `{vec2 st=(texture2D(normalMap,vNormalMapUv).xy*2.-1.)*1.2;
 normal=normalize(tbn*vec3(st,sqrt(max(.05,1.-dot(st,st)))));}
 relief=normalize((vec4(normal,0.)*viewMatrix).xyz);`,
          last,
        },
  )
}
// A shader drawn over the scene: glows, shafts and mist. Drawn straight to the
// screen, added light would count twice as much as in HDR, so it stays linear there.
export function veil(key, vertex, fragment, uniforms, options = {}) {
  return once(
    key,
    () =>
      new T.ShaderMaterial({
        uniforms: { time: clock, noiseMap: { value: noise }, ...uniforms },
        vertexShader: vertex,
        fragmentShader: `uniform float time;uniform sampler2D noiseMap;\n${fragment}`.replace(
          /}\s*$/,
          options.blending === T.NormalBlending
            ? '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'
            : '\n#include <tonemapping_fragment>\n#ifndef TONE_MAPPING\n#include <colorspace_fragment>\n#endif\n}',
        ),
        transparent: true,
        depthWrite: false,
        side: T.DoubleSide,
        blending: T.AdditiveBlending,
        ...options,
      }),
  )
}
export const flat = `varying vec2 st;varying vec3 spot;void main(){st=uv;vec4 p=modelMatrix*vec4(position,1.);spot=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`
// Files give shared geometry. The baked light moves to its own attribute, so that
// three.js does not multiply it into the color.
export function pieces(file) {
  hold(file)
  const out = {}
  loaded(file).scene.updateMatrixWorld(true)
  loaded(file).scene.traverse((o) => {
    if (!o.isMesh) return
    const { color: baked } = o.geometry.attributes
    if (baked) {
      o.geometry.setAttribute('baked', baked)
      o.geometry.deleteAttribute('color')
    }
    for (const map of [o.material.map, o.material.normalMap]) if (map) map.anisotropy = 8
    out[o.name] = o
  })
  return out
}
export function show(root, piece, material, { cast = false, receive = true } = {}) {
  const o = new T.Mesh(piece.geometry, material)
  piece.matrixWorld.decompose(o.position, o.quaternion, o.scale)
  o.name = piece.name
  o.castShadow = cast
  o.receiveShadow = receive
  root.add(o)
  return o
}
// Particles move in the shader. Path is GLSL that sets p from the random values r
// and s, and may change size and fade.
export function motes(key, count, { box, path, tint, size, soft = 1, blending = T.AdditiveBlending, seed = 1 }) {
  return once(key, () => {
    let n = seed * 7919
    const rand = () => ((n = (n * 16807) % 2147483647) - 1) / 2147483646
    const geo = new T.BufferGeometry()
    const at = new Float32Array(count * 3),
      r = new Float32Array(count * 4)
    for (let i = 0; i < count; i++) {
      for (let k = 0; k < 3; k++) at[i * 3 + k] = box[k] + rand() * (box[k + 3] - box[k])
      for (let k = 0; k < 4; k++) r[i * 4 + k] = rand()
    }
    geo.setAttribute('position', new T.BufferAttribute(at, 3))
    geo.setAttribute('r', new T.BufferAttribute(r, 4))
    const material = veil(
      key + ' look',
      `attribute vec4 r;uniform float time,size;varying float fade;varying vec4 rr;
void main(){vec3 p=position;fade=1.;float grow=1.;${path}
 rr=r;vec4 v=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;
 gl_PointSize=min(90.,size*grow*projectionMatrix[1][1]*600./-v.z);fade*=smoothstep(.6,1.8,-v.z);}`,
      `varying float fade;varying vec4 rr;uniform vec3 tint;
void main(){float d=length(gl_PointCoord-.5)*2.;float a=pow(max(0.,1.-d),${soft.toFixed(2)});if(a*fade<.004)discard;gl_FragColor=vec4(tint*(.55+.9*rr.z),a*fade);}`,
      { tint: { value: tint }, size: { value: size } },
      { blending },
    )
    const o = new T.Points(geo, material)
    o.frustumCulled = false
    return o
  })
}
// Sets the scene's own air and lamps in place of the light and sparks of the halls.
export function atmosphere({ background, fog, density, sky, soil, fill, key, from, power, extent = 6 }) {
  for (const o of [...stage.children]) if (o.isLight || o.isSprite) stage.remove(o)
  stage.background = new T.Color(background)
  stage.fog = new T.FogExp2(fog, density)
  stage.add(new T.HemisphereLight(sky, soil, fill))
  const sun = new T.DirectionalLight(key, power)
  sun.position.set(...from)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, { left: -extent, right: extent, top: extent, bottom: -extent, near: 0.5, far: 24 })
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.normalBias = 0.02
  sun.shadow.bias = -0.0004
  sun.shadow.radius = 3
  stage.add(sun)
  updates.push((t) => (clock.value = t))
  return sun
}
// A campfire: two crossing sheets of flame that face the camera, embers and light.
const flame = () =>
  veil(
    'cavern flame',
    `varying vec2 st;varying float id;void main(){st=uv;id=modelMatrix[3].x*3.7+modelMatrix[3].z;
 vec4 v=viewMatrix*modelMatrix*vec4(0.,0.,0.,1.);
 vec3 up=normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz);
 float w=length(modelMatrix[0].xyz),h=length(modelMatrix[1].xyz);
 gl_Position=projectionMatrix*vec4(v.xyz+vec3(position.x*w,0.,0.)+up*(position.y+.5)*h,1.);}`,
    `varying vec2 st;varying float id;
void main(){
 float y=st.y;vec2 p=vec2((st.x-.5)*2.,y);
 float a=texture2D(noiseMap,vec2(p.x*.16+id,y*.22-time*.5)).r,b=texture2D(noiseMap,vec2(p.x*.33-id,y*.4-time*.86)).g;
 float n=a*.65+b*.35;
 p.x+=(n-.5)*1.3*y;
 float body=1.-smoothstep(.0,1.,abs(p.x)/mix(.62,.16,pow(y,.8)));
 float f=body*(1.35-y*1.25)-(1.-n)*(.35+y*1.15)+.18;
 f*=smoothstep(0.,.07,y);
 float hot=smoothstep(.08,.75,f);
 vec3 c=mix(vec3(1.1,.1,.005),vec3(2.3,.62,.06),smoothstep(0.,.5,hot));
 c=mix(c,vec3(2.9,1.7,.5),smoothstep(.6,1.,hot));
 gl_FragColor=vec4(c*smoothstep(0.02,.2,f),1.);
}`,
    {},
  )
export function campfire(root, x, y, z, size = 1) {
  const base = new T.Group()
  base.position.set(x, y, z)
  base.scale.setScalar(size)
  for (const [dx, dz, w, h] of [
    [0, 0, 0.72, 1.1],
    [-0.13, 0.06, 0.46, 0.72],
    [0.14, 0.07, 0.48, 0.82],
  ]) {
    const o = new T.Mesh(disk, flame())
    o.position.set(dx, 0.05, dz)
    o.scale.set(w, h, 1)
    base.add(o)
  }
  root.add(base)
  root.add(
    motes('camp sparks', 26, {
      box: [-0.15, 0.3, -0.05, 0.15, 0.4, 0.25],
      path: `float u=fract(time*(.22+.2*r.x)+r.y);p.y+=u*2.1;p.x+=sin(u*7.+r.z*40.)*.14*u+(r.x-.5)*.5*u;p.z+=cos(u*6.+r.w*40.)*.12*u;fade=sin(u*3.14);grow=1.-.6*u;`,
      tint: color(0xff8a30, 3),
      size: 0.028,
      soft: 1.3,
      seed: 5,
    }),
  )
  light(x, y + 0.75 * size, z + 0.12, 0xff8a3a, 9 * size, 6.5, true)
}
