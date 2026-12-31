// Model files load when a scene first needs them. Shared ones stay in memory and
// the rest are freed when the player leaves the last place that uses them.
import * as T from './assets/engine.js'
const loader = new T.GLTFLoader().setMeshoptDecoder(T.MeshoptDecoder)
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
      loader.loadAsync(address(name), track).then(
        async (gltf) => {
          await chores.get(name)?.(gltf)
          size[0] = size[1] ||= 1
          files.set(name, gltf)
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
// Paints and surfaces marked as kept serve several places.
function free(object) {
  object.traverse((o) => {
    o.geometry?.dispose()
    o.skeleton?.dispose()
    for (const m of [o.material].flat()) {
      if (!m) continue
      for (const value of Object.values(m)) if (value?.isTexture && !value.userData.kept) value.dispose()
      if (!m.userData.kept) m.dispose()
    }
  })
}
// Files whose models somebody holds on to. Only their place on the graphics card is
// freed, and they return to it when they are drawn again.
const held = new Set()
export const hold = (name) => held.add(name)
// People and their gear walk from place to place, and portraits show them anywhere.
const roaming = /^(people\/|gear$)/
// Frees every file outside this list, the shared ones and the people. Returns their
// names.
export function keep(names) {
  const gone = [...files.keys()].filter(
    (name) => !shared.has(name) && !roaming.test(name) && !names.includes(name),
  )
  for (const name of gone) {
    free(files.get(name).scene)
    if (held.has(name)) continue
    files.delete(name)
    pending.delete(name)
  }
  return gone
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
