import * as T from './assets/engine.js'
// Shared scene primitives. Imported meshes are immutable and shared.
export const stage = new T.Scene()
export const library = {}
const materials = new Map()
export function put(parent, obj, x = 0, y = 0, z = 0, size = 1) {
  obj.position.set(x, y, z)
  obj.scale.setScalar(size)
  parent.add(obj)
  return obj
}
export function group(x, y, z, scale = 1, root = stage) {
  return put(root, new T.Group(), x, y, z, scale)
}
export function once(key, create) {
  if (!materials.has(key)) materials.set(key, create())
  return materials.get(key)
}
// Coarse and fine grain are sampled in object space so they follow animated parts.
function grain() {
  const c = document.createElement('canvas')
  c.width = c.height = 256
  const ctx = c.getContext('2d'),
    im = ctx.createImageData(256, 256)
  for (let i = 0; i < im.data.length; i += 4) {
    const n = Math.random() * 255
    im.data.set([n, n, n, 255], i)
  }
  ctx.putImageData(im, 0, 0)
  const map = new T.CanvasTexture(c)
  map.wrapS = map.wrapT = T.RepeatWrapping
  return map
}
const noise = grain()
// Finish is '' for cloth, 'plate' to dye bare metal and 'mail' for woven rings.
function surface(dye, wood, finish = '') {
  return once(dye + wood + finish, () => {
    const mat = new T.MeshStandardMaterial({
      vertexColors: true,
      side: T.DoubleSide,
      roughness: wood ? 0.84 : finish ? 0.42 : 0.63,
      metalness: finish ? 0.25 : 0,
    })
    const plain = dye === '947654'
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.grain = { value: noise }
      shader.uniforms.tint = { value: new T.Color('#' + (dye || 'ffffff')) }
      shader.vertexShader =
        'varying vec3 localPoint;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\nlocalPoint=position;',
        )
      shader.fragmentShader =
        'varying vec3 localPoint;uniform sampler2D grain;uniform vec3 tint;\n' +
        shader.fragmentShader.replace(
          '#include <color_fragment>',
          `#include <color_fragment>
 vec3 c=diffuseColor.rgb;
 ${dye ? 'if(c.b>c.r*3.3 && c.b>c.g*2.5) c=tint*c.b*2.0;' : ''}
 ${finish === 'plate' ? 'if(c.b>c.r*1.15 && c.b<c.r*3.)c=tint*c.b*1.9;' : ''}
 ${finish === 'mail' ? 'if(c.b>c.r*1.1)c*=.62+.55*abs(sin(localPoint.x*82.+1.57*floor(localPoint.y*26.))*sin(localPoint.y*82.));' : ''}
 ${plain ? 'if(c.r>.23 || c.g>c.r*1.2)c=vec3(.22,.14,.081);' : ''}
 vec2 st=vec2(localPoint.x+.53*localPoint.z,localPoint.y+.78*localPoint.z);
 float grit=texture2D(grain,st*1.48).r-.5;
 float broad=texture2D(grain,st*.046).r-.5;
 float vein=texture2D(grain,st*.122).r-.5;
 float fiber=texture2D(grain,st*vec2(.029,.88)+broad*.009+vein*.0025).r-.5;
 float ring=sin(60.*st.y+6.*broad+1.4*vein);
 bool timber=c.r>c.b*1.82;
 if(${wood ? 'true' : 'false'}){
    c*=timber?vec3(.82,.84,.86)*(1.+ring*.092+fiber*.28+vein*.16):vec3(.74,.75,.8)*(1.+vein*.32);
 }
 if(c.r>c.g*1.75 && c.g>c.b*3.3)c*=vec3(.96,.96,1.);

 diffuseColor.rgb=c*(1.+grit*.26+broad*.26+fiber*${wood ? '0.24' : '0.13'});
 `,
        )
    }
    mat.customProgramCacheKey = () =>
      String(wood) + Boolean(dye) + plain + finish
    return mat
  })
}
export function mesh(
  name,
  x = 0,
  y = 0,
  z = 0,
  size = 1,
  root = stage,
  dye = '',
  finish = '',
) {
  const g = library[name]
  if (!g && pieces.has(name)) return piece(name, x, y, z, size, root)
  if (!g) throw Error('Missing model ' + name)
  const wood = [
    'GreatHall',
    'Library',
    'Cask',
    'Table',
    'Counter',
    'Standard',
    'Gate',
  ].includes(name)
  const mat =
    name === 'Glass'
      ? once(
          'glass',
          () =>
            new T.MeshBasicMaterial({ color: 0x6694bb, side: T.DoubleSide }),
        )
      : surface(dye, wood, finish)
  const obj = put(root, new T.Mesh(g, mat), x, y, z, size)
  obj.name = name
  obj.receiveShadow = true
  obj.castShadow = !['GreatHall', 'Glass', 'Gate'].includes(name)
  return obj
}
function radial() {
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const ctx = c.getContext('2d'),
    grad = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  for (const [t, a] of [
    [0, 1],
    [0.13, 0.74],
    [0.37, 0.26],
    [0.68, 0.07],
    [1, 0],
  ])
    grad.addColorStop(t, 'rgba(255,255,255,' + a + ')')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 128, 128)
  return new T.CanvasTexture(c)
}
const halo = radial()
export const disk = new T.PlaneGeometry(1, 1)
export function glow(root, x, y, z, w, h, color, opacity = 0.68) {
  const m = once(
    'halo' + color + ':' + opacity,
    () =>
      new T.SpriteMaterial({
        map: halo,
        color,
        transparent: true,
        opacity,
        depthWrite: false,
        blending: T.AdditiveBlending,
      }),
  )
  const s = put(root, new T.Sprite(m), x, y, z)
  s.scale.set(w, h, 1)
  return s
}
export function shadow(root, x, y, z, w, h) {
  const m = once(
    'shade',
    () =>
      new T.MeshBasicMaterial({
        map: halo,
        color: 0x120909,
        transparent: true,
        opacity: 0.87,
        depthWrite: false,
      }),
  )
  const s = put(root, new T.Mesh(disk, m), x, y, z)
  s.rotation.x = -Math.PI / 2
  s.scale.set(w, h, 1)
}
// Shared low-poly scenery and equipment parts.
export function part(root, shape, color, x, y, z, w, h, d) {
  const geo = once(shape, () =>
    ({
      box: () => new T.BoxGeometry(),
      rock: () => new T.IcosahedronGeometry(1, 0),
      ball: () => new T.IcosahedronGeometry(1, 2),
      cone: () => new T.CylinderGeometry(0, 1, 1, 9),
      tube: () => new T.CylinderGeometry(1, 1, 1, 12),
      arc: () => new T.TorusGeometry(1, 0.048, 5, 32, 2.5),
    })[shape](),
  )
  const mat = once(
    'paint' + color,
    () =>
      new T.MeshStandardMaterial({ color, flatShading: true, roughness: 0.76 }),
  )
  const o = put(root, new T.Mesh(geo, mat), x, y, z)
  o.scale.set(w, h, d)
  o.castShadow = o.receiveShadow = true
  return o
}
// Hall models carry a name for the surface, a color and the light that was baked into
// their vertices. The painted surfaces themselves are shared by every hall.
const coats = {}
export function addSurfaces(gltf) {
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return
    const { map, normalMap, roughnessMap } = o.material
    coats[o.name] = { map, normalMap, roughnessMap }
    for (const texture of [map, normalMap, roughnessMap]) {
      if (!texture) continue
      texture.wrapS = texture.wrapT = T.RepeatWrapping
      texture.anisotropy = 8
      texture.userData.kept = true
      // Halls store sixteen tiles in the range from 0 to 1.
      if (o.name !== 'leaves') texture.repeat.setScalar(16)
    }
  })
}
// Vertex color is the square root of a quarter of the light that arrives. Metal shows
// it through its reflections instead, so that polished parts darken in corners. The
// fourth channel is light of whichever color the place gives to accent.
export const accent = { value: new T.Color(0) }
// Windows have no light of their own, so they draw what is behind the glass: leaded
// diamonds for 1 and a stained pane for 2.
const panes = {
  1: `vec2 at=vGlass*16.;
 vec2 q=vec2(at.x+at.y*.75,at.x-at.y*.75)*4.;
 vec2 cell=floor(q),f=abs(fract(q)-.5);
 float n=fract(sin(dot(cell,vec2(12.98,78.23)))*4375.5);
 float lead=smoothstep(.5,.44,max(f.x,f.y));
 float bulge=1.-.5*dot(f,f)*2.;
 totalEmissiveRadiance*=lead*bulge*mix(.62,1.12,n)*mix(vec3(1.,.97,.9),vec3(.84,.97,1.08),fract(n*7.3));`,
  2: `float lead=smoothstep(.035,.09,vGlass.y*16.);
 float n=fract(vGlass.x*16.);
 float wave=.9+.12*sin(vGlass.y*90.+n*40.)*sin(n*90.+vGlass.y*37.);
 totalEmissiveRadiance*=lead*wave*mix(.55,1.35,n)*(.78+.5*vGlass.y*16.);`,
}
// Leaves keep the normals of the whole crown on both sides, and let light through.
// Snow lies on the flatter slopes of high ground.
const leaves = {
  '#include <normal_fragment_begin>': 'vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;',
}
const snowfall = {
  '#include <color_fragment>': `float high=vHigh.x+3.5*(diffuseColor.r-.3);
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.82,.88,.98),smoothstep(4.5,9.,high)*smoothstep(.28,.6,vHigh.y));`,
}
function relight(m, { pane, leafy, snow }) {
  m.onBeforeCompile = (shader) => {
    if (pane) {
      shader.vertexShader =
        'varying vec2 vGlass;\n' +
        shader.vertexShader.replace('#include <uv_vertex>', '#include <uv_vertex>\nvGlass=uv;')
      shader.fragmentShader =
        'varying vec2 vGlass;\n' +
        shader.fragmentShader.replace('#include <emissivemap_fragment>', panes[pane])
    }
    if (snow)
      shader.vertexShader =
        'varying vec2 vHigh;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\nvHigh=vec2((modelMatrix*vec4(position,1.)).y,normal.y);',
        )
    if (snow) shader.fragmentShader = 'varying vec2 vHigh;\n' + shader.fragmentShader
    for (const [from, to] of Object.entries({ ...(leafy && leaves), ...(snow && snowfall) }))
      shader.fragmentShader = shader.fragmentShader.replace(from, to)
    shader.uniforms.accent = accent
    shader.fragmentShader = ('uniform vec3 accent;\n' + shader.fragmentShader)
      .replace('#include <color_fragment>', '')
      .replace(
        '#include <lights_fragment_maps>',
        `#include <lights_fragment_maps>
 vec3 baked=(vColor.rgb*vColor.rgb+accent*vColor.a*vColor.a)*4.;
 float level=dot(baked,vec3(.3,.5,.2));
 irradiance=baked*PI;
 iblIrradiance=vec3(0.);
 radiance=mix(radiance*min(1.6,level*2.2+.04),baked*1.5,.35);
 `,
      )
  }
  m.customProgramCacheKey = () => ['baked', pane, leafy, snow].join()
}
const paints = new Map()
function coat(source) {
  const { surface: name, finish } = source.userData
  const about = JSON.parse(finish)
  const { color, rough, metal, side, glow: power, shine, clear, cut } = about
  const { pane, tinted, leafy, snow } = about
  if (!paints.has(finish + name)) {
    const m = new T.MeshStandardMaterial({
      ...coats[name],
      color: new T.Color('#' + color),
      roughness: rough,
      metalness: metal,
      vertexColors: true,
      side: side ? T.DoubleSide : T.FrontSide,
      shadowSide: T.DoubleSide,
    })
    // The painted maps average a third of full brightness.
    if (coats[name]?.map) m.color.multiplyScalar(2.7)
    if (coats[name]?.roughnessMap) m.roughness = Math.min(1, rough * 1.35)
    if (power) {
      m.emissive.set('#' + (shine || color))
      m.emissiveIntensity = power
    }
    if (cut) {
      m.alphaTest = 0.45
      m.alphaToCoverage = true
    }
    if (clear) {
      m.transparent = true
      m.opacity = clear
      m.depthWrite = false
    }
    m.userData.kept = true
    m.userData.tinted = tinted
    relight(m, about)
    paints.set(finish + name, m)
  }
  return paints.get(finish + name)
}
// Colors the stained glass, from the main panes to the small bright ones.
export function stain(colors) {
  for (const m of paints.values())
    if (m.userData.tinted != null) m.emissive.set(colors[m.userData.tinted])
}
const pieces = new Map()
// Takes the models of a loaded hall file into use. Returns the names it added.
export function adopt(gltf) {
  const names = []
  for (const root of [...gltf.scene.children]) {
    root.traverse((o) => {
      if (!o.isMesh) return
      const old = o.material
      if (!old.userData.finish) return
      o.material = coat(old)
      for (const value of Object.values(old)) if (value?.isTexture) value.dispose()
      const { transparent, emissiveIntensity, emissive } = o.material
      const lit = emissive.getHex() && emissiveIntensity > 1
      o.castShadow = !transparent && !lit && !root.userData.roof
      o.receiveShadow = true
    })
    pieces.set(root.name, root)
    names.push(root.name)
  }
  return names
}
export const forget = (names) => names.forEach((name) => pieces.delete(name))
// Adds a model from a hall file, with its roof if it has one. Copies share geometry
// and materials.
export function piece(name, x = 0, y = 0, z = 0, size = 1, root = stage) {
  const source = pieces.get(name)
  if (!source) throw Error('Missing model ' + name)
  const obj = group(x, y, z, size, root)
  obj.markers = []
  for (const part of [source, pieces.get(name + 'Top')]) {
    if (!part) continue
    obj.add(part.clone())
    obj.markers.push(...JSON.parse(part.userData.markers || '[]'))
  }
  return obj
}
export const brass = 0xc88a3d,
  stone = 0x9c99a3,
  oak = 0x65301d
