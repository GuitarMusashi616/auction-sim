// Fewer draw calls on phones. Once a scene is built, the pieces of a hall that share a
// material become one model, and small cards such as halos and flames are drawn together.
// The folded originals stay in the scene, unseen, because clicks look for them and because
// moving ones still say where their card belongs.
import * as T from './assets/engine.js'
import { stencils } from './renderer.js'
import { own } from './scene.js'
// Attributes of the same kind lie next to each other in memory, so they can be copied.
const raw = (a) =>
  a.isInterleavedBufferAttribute
    ? { array: a.data.array, step: a.data.stride, from: a.offset }
    : { array: a.array, step: a.itemSize, from: 0 }
const layout = ({ attributes }) =>
  Object.keys(attributes)
    .sort()
    .map((name) => {
      const a = attributes[name]
      return [name, a.itemSize, raw(a).array.constructor.name, a.normalized].join()
    })
    .join(' ')
const point = new T.Vector3(),
  turned = new T.Matrix3()
// One set of buffers for all pieces, with their triangles sorted by material. Every
// material draws its own stretch of the index.
function join(pieces) {
  let corners = 0,
    count = 0
  for (const { geometry } of pieces) {
    corners += geometry.attributes.position.count
    count += geometry.index ? geometry.index.count : geometry.attributes.position.count
  }
  const index = new Uint32Array(count),
    attributes = {}
  for (const [name, a] of Object.entries(pieces[0].geometry.attributes)) {
    const kind = name === 'position' ? Float32Array : name === 'normal' ? Int8Array : raw(a).array.constructor
    // Buffers want each corner to begin at a multiple of four bytes.
    const size = name === 'normal' ? 4 : a.itemSize
    attributes[name] = new T.BufferAttribute(new kind(corners * size), size, name === 'normal' || (name !== 'position' && a.normalized))
  }
  let corner = 0,
    at = 0
  for (const piece of pieces) {
    const { geometry, matrixWorld } = piece
    const n = geometry.attributes.position.count
    turned.getNormalMatrix(matrixWorld)
    for (const [name, to] of Object.entries(attributes)) {
      const a = geometry.attributes[name]
      if (name === 'position' || name === 'normal')
        for (let i = 0; i < n; i++) {
          point.fromBufferAttribute(a, i)
          if (name === 'position') point.applyMatrix4(matrixWorld).toArray(to.array, (corner + i) * 3)
          else {
            point.applyMatrix3(turned).normalize().multiplyScalar(127).round()
            point.toArray(to.array, (corner + i) * 4)
          }
        }
      else {
        const { array, step, from } = raw(a)
        for (let i = 0; i < n; i++)
          for (let k = 0; k < to.itemSize; k++) to.array[(corner + i) * to.itemSize + k] = array[from + i * step + k]
      }
    }
    // Mirrored pieces turn their triangles around.
    const flip = matrixWorld.determinant() < 0,
      many = geometry.index ? geometry.index.count : n
    piece.start = at
    for (let i = 0; i < many; i++) {
      const j = flip ? i - (i % 3) + 2 - (i % 3) : i
      index[at++] = corner + (geometry.index ? geometry.index.array[j] : j)
    }
    piece.count = many
    corner += n
  }
  return { attributes, index: new T.BufferAttribute(index, 1) }
}
function stretch({ attributes, index }, from, count, names = Object.keys(attributes)) {
  const g = own(new T.BufferGeometry())
  for (const name of names) g.setAttribute(name, attributes[name])
  g.setIndex(index)
  g.setDrawRange(from, count)
  return g
}
// Takes the last folding apart. Turning a phone moves people and their furniture.
let undo = []
function unfold() {
  for (const step of undo) step()
  undo = []
}
function put(stage, mesh) {
  stage.add(mesh)
  undo.push(() => {
    stage.remove(mesh)
    mesh.geometry.dispose()
    if (mesh.isInstancedMesh) mesh.dispose()
  })
  return mesh
}
// Clicks still find a folded model, because rays do not ask whether it is visible.
function hide(o) {
  o.userData.folded = true
  o.visible = false
  undo.push(() => {
    o.userData.folded = false
    o.visible = true
  })
}
const cut = (m) => m.alphaTest > 0 || m.alphaToCoverage
function halls(stage) {
  const kinds = new Map()
  const walk = (o) => {
    if (o.userData.moves) return
    // Only paints of halls are kept. See coat in models.js.
    if (o.isMesh && o.visible && !o.isSkinnedMesh && !o.isInstancedMesh && o.material.userData.kept && !o.material.transparent) {
      const key = layout(o.geometry)
      if (!kinds.has(key)) kinds.set(key, [])
      kinds.get(key).push(o)
    }
    for (const child of o.children) walk(child)
  }
  walk(stage)
  for (const list of kinds.values()) {
    if (list.length < 2) continue
    // Casters come first, so that a single stretch holds all of them.
    const casts = (o) => o.castShadow && !cut(o.material)
    const key = (o) => (casts(o) ? 0 : 1e9) + o.material.id * 2 + (o.castShadow ? 0 : 1)
    const pieces = list
      .map((o) => ({ o, key: key(o), geometry: o.geometry, matrixWorld: o.matrixWorld }))
      .sort((a, b) => a.key - b.key)
    const joined = join(pieces)
    const add = (mesh) => {
      mesh.matrixAutoUpdate = false
      mesh.userData.joined = true
      return put(stage, mesh)
    }
    for (let i = 0, k; i < pieces.length; i = k) {
      for (k = i; k < pieces.length && pieces[k].key === pieces[i].key; ) k++
      const last = pieces[k - 1],
        { o } = pieces[i]
      const mesh = add(new T.Mesh(stretch(joined, pieces[i].start, last.start + last.count - pieces[i].start), o.material))
      mesh.receiveShadow = true
      mesh.castShadow = o.castShadow && !casts(o)
      mesh.frustumCulled = false
      mesh.raycast = () => {}
    }
    const solid = pieces.filter(({ o }) => casts(o))
    if (solid.length) {
      const last = solid.at(-1)
      // Shadows only need the shape. One call draws it for all materials.
      const mesh = add(new T.Mesh(stretch(joined, 0, last.start + last.count, ['position']), solid[0].o.material))
      mesh.castShadow = true
      mesh.frustumCulled = false
      mesh.visible = false
      mesh.raycast = () => {}
      mesh.userData.folded = true
      stencils.add(mesh)
    }
    for (const o of list) hide(o)
  }
}
// The look of a sprite, for many of them at once.
let haloed
const halos = (map) =>
  (haloed ||= new T.ShaderMaterial({
    uniforms: T.UniformsUtils.merge([T.UniformsLib.fog, { map: { value: null } }]),
    fog: true,
    transparent: true,
    depthWrite: false,
    blending: T.AdditiveBlending,
    vertexShader: `attribute vec4 tint;varying vec4 shade;varying vec2 st;
#include <fog_pars_vertex>
void main(){
 st=uv;shade=tint;
 vec4 mvPosition=viewMatrix*instanceMatrix*vec4(0.,0.,0.,1.);
 mvPosition.xy+=position.xy*vec2(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz));
 gl_Position=projectionMatrix*mvPosition;
 #include <fog_vertex>
}`,
    fragmentShader: `uniform sampler2D map;varying vec4 shade;varying vec2 st;
#include <fog_pars_fragment>
void main(){
 gl_FragColor=texture2D(map,st)*shade;
 #include <fog_fragment>
}`,
  })).uniforms.map.value === map
    ? haloed
    : ((haloed.uniforms.map.value = map), haloed)
const nowhere = new T.Matrix4().makeScale(0, 0, 0)
const shown = (o) => {
  for (let p = o.parent; p; p = p.parent) if (!p.visible) return false
  return true
}
function cards(stage) {
  const kinds = new Map()
  stage.traverseVisible((o) => {
    const m = o.material
    if (!m || o.isInstancedMesh || !(m.userData.halo || m.userData.flock)) return
    const key = m.userData.halo ? 'halo' : m
    if (!kinds.has(key)) kinds.set(key, [])
    kinds.get(key).push(o)
  })
  const flocks = []
  for (const [key, list] of kinds) {
    if (list.length < 2) continue
    const halo = key === 'halo'
    const geometry = own(halo ? new T.PlaneGeometry(1, 1) : list[0].geometry.clone())
    const mesh = new T.InstancedMesh(geometry, halo ? halos(list[0].material.map) : key, list.length)
    if (halo) {
      const tints = new Float32Array(list.length * 4)
      list.forEach(({ material: { color, opacity } }, i) => tints.set([color.r, color.g, color.b, opacity], i * 4))
      geometry.setAttribute('tint', new T.InstancedBufferAttribute(tints, 4))
      // Their light goes on top of flames and whatever else is see-through.
      mesh.renderOrder = 0.5
    } else mesh.renderOrder = list[0].renderOrder
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    mesh.frustumCulled = false
    mesh.raycast = () => {}
    mesh.userData.airy = true
    put(stage, mesh)
    for (const o of list) hide(o)
    flocks.push([mesh, list])
  }
  if (!flocks.length) return
  // Runs once everything has its place for the frame, and before it is sent off.
  stage.onBeforeRender = () => {
    for (const [mesh, list] of flocks) {
      list.forEach((o, i) => mesh.setMatrixAt(i, shown(o) ? o.matrixWorld : nowhere))
      mesh.instanceMatrix.needsUpdate = true
    }
  }
}
const ball = new T.Sphere()
// Shadows of buckles and beards are finer than a point of the shadow map.
function trim(stage) {
  stage.traverse((o) => {
    if (!o.isMesh || !o.castShadow || o.isInstancedMesh || o.userData.folded) return
    if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere()
    if (ball.copy(o.geometry.boundingSphere).applyMatrix4(o.matrixWorld).radius < 0.11) o.castShadow = false
  })
}
// Every pixel of every surface works out every lamp. Four are enough on a small screen, and
// an equal number lets more places share their shaders. The strongest stay, and so does the
// one of the spells, which is still dark.
function lamps(stage) {
  const all = stage.children.filter((o) => o.isPointLight)
  const reach = (o) => (o.intensity ? o.intensity * o.distance : Infinity)
  for (const o of all.sort((a, b) => reach(b) - reach(a)).slice(4)) stage.remove(o)
}
export function fold(stage) {
  unfold()
  stencils.clear()
  stage.onBeforeRender = () => {}
  lamps(stage)
  stage.updateMatrixWorld(true)
  halls(stage)
  cards(stage)
  trim(stage)
}
