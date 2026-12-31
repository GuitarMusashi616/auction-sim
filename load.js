// Model files load when a scene first needs them. Shared ones stay in memory and
// the rest are freed when the player leaves the last place that uses them.
import * as T from './assets/engine.js'
import { handheld } from './device.js'
const plain = new T.GLTFLoader().setMeshoptDecoder(T.MeshoptDecoder)
// The longest side of pictures on phones. A person is some hundred pixels tall there, so
// the full paint would only fill the memory, and iPhones reload pages that take too much.
// All gear shares one sheet. The surfaces of the halls repeat every few steps.
const limits = { gear: 768, halls_surfaces: 384 }
const exact = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }
// One picture after another, because each is at its full size for a moment.
let turn = Promise.resolve()
const reduce = (blob, limit) => (turn = turn.catch(() => {}).then(async () => {
  const whole = await createImageBitmap(blob, exact)
  const k = limit / Math.max(whole.width, whole.height)
  if (k >= 1) return whole
  const width = Math.max(1, Math.round(whole.width * k)),
    height = Math.max(1, Math.round(whole.height * k))
  const less = await createImageBitmap(whole, { ...exact, resizeWidth: width, resizeHeight: height, resizeQuality: 'high' })
  // Browsers that do not know these options return it as it was.
  if (less.width !== width) {
    less.close()
    return whole
  }
  whole.close()
  return less
}))
function loaderFor(name) {
  if (!handheld) return plain
  const limit = limits[name] || 512
  return new T.GLTFLoader().setMeshoptDecoder(T.MeshoptDecoder).register((parser) => {
    // Old versions of Safari get image elements, which stay as they are.
    if (parser.textureLoader.isImageBitmapLoader)
      parser.textureLoader = {
        isImageBitmapLoader: true,
        load: (url, done, _, fail) =>
          fetch(url).then((r) => r.blob()).then((blob) => reduce(blob, limit)).then(done, fail),
      }
    return { name: 'smaller pictures' }
  })
}
const pending = new Map(),
  files = new Map(),
  sizes = new Map()
// Files every scene waits for. A module that draws in several places adds its own
// once, at the top level: share('halls_surfaces')
export const shared = new Set()
export const share = (...names) => names.forEach((name) => shared.add(name))
// Work that has to follow the arrival of a file before anyone uses it.
const chores = new Map()
export const prepare = (name, chore) => chores.set(name, chore)
const address = (name) =>
  new URL('./assets/' + name + '.glb', import.meta.url).href
export const loaded = (name) => files.get(name)
export function load(name) {
  if (!pending.has(name)) {
    const size = [0, 0]
    sizes.set(name, size)
    const track = (e) => (size[0] = e.loaded, size[1] = e.total)
    pending.set(
      name,
      loaderFor(name).loadAsync(address(name), track).then(
        async (gltf) => {
          await chores.get(name)?.(gltf)
          size[0] = size[1] ||= 1
          files.set(name, gltf)
          if (handheld) label(name, gltf.scene)
          return gltf
        },
        (error) => {
          // Try again on the next visit.
          pending.delete(name)
          throw error
        },
      ),
    )
  }
  return pending.get(name)
}
// How much of these files has arrived, from 0 to 1. A file whose size is not known
// yet counts as an average one.
export function progress(names) {
  let have = 0,
    all = 0
  for (const name of names) {
    const [got, total] = sizes.get(name) || [0, 0]
    if (files.has(name)) (have += total), (all += total)
    else (have += Math.min(got, total || 1e6)), (all += total || 1e6)
  }
  return all ? have / all : 1
}
// Once a picture is on the graphics card, phones let go of the copy in main memory. Only
// files that can be loaded again know the pictures that came from them.
const origins = new WeakMap()
const label = (name, scene) =>
  scene.traverse((o) => {
    for (const value of Object.values(o.material || {})) if (value?.isTexture) origins.set(value.source, name)
  })
export function release({ source }) {
  const name = origins.get(source)
  if (!name || held.has(name) || !source.data?.close) return
  source.data.close()
  source.data = null
}
// Paints and surfaces marked as kept serve several places.
function free(object, name, spare) {
  object.traverse((o) => {
    o.geometry?.dispose()
    o.skeleton?.dispose()
    for (const m of [o.material].flat()) {
      if (!m) continue
      // People wear paint from other files, which stay.
      const foreign = ({ source }) => spare && origins.get(source) !== name
      for (const value of Object.values(m)) if (value?.isTexture && !value.userData.kept && !foreign(value)) value.dispose()
      // Without its last material a shader would have to be compiled again.
      if (!m.userData.kept && !spare) m.dispose()
    }
  })
}
// Files whose models somebody holds on to. Only their place on the graphics card is
// freed, and they return to it when they are drawn again.
const held = new Set()
export const hold = (name) => held.add(name)
// People and their gear walk from place to place, and portraits show them anywhere.
const roaming = /^(people\/|gear$)/
// Phones have no room for everybody. They keep the last few files besides those in use.
const guests = 6,
  always = /^(gear|people\/hair)$/,
  visits = new Map()
let visit = 0
function leaving(names) {
  visit++
  for (const name of names) visits.set(name, visit)
  return [...files.keys()]
    .filter((name) => roaming.test(name) && !always.test(name) && !names.includes(name))
    .sort((a, b) => (visits.get(b) || 0) - (visits.get(a) || 0))
    .slice(guests)
}
// Frees every file outside this list, the shared ones and the people. Returns their
// names. Phones free people too, so the list has to name the party.
export function keep(names) {
  const gone = [...files.keys()].filter(
    (name) => !shared.has(name) && !roaming.test(name) && !names.includes(name),
  )
  if (handheld) gone.push(...leaving(names))
  for (const name of gone) {
    free(files.get(name).scene, name, roaming.test(name))
    if (held.has(name)) continue
    files.delete(name)
    pending.delete(name)
  }
  return gone
}
// After the graphics card was lost, what had been released has to be loaded again.
export function reload() {
  if (!handheld) return
  for (const name of [...files.keys()]) {
    if (held.has(name)) continue
    files.delete(name)
    pending.delete(name)
  }
}
// Fetches files into the browser's cache one after another, so that later visits
// start at once. Nothing is decoded or kept in memory.
const fetched = new Set()
export async function warm(names) {
  for (const name of names) {
    if (fetched.has(name) || pending.has(name)) continue
    fetched.add(name)
    try {
      await (await fetch(address(name), { priority: 'low' })).arrayBuffer()
    } catch {
      fetched.delete(name)
    }
  }
}
