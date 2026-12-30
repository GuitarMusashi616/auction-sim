// Model files load when a scene first needs them and stay in memory.
import * as T from './assets/engine.js'
const loader = new T.GLTFLoader().setMeshoptDecoder(T.MeshoptDecoder)
const pending = new Map(),
  files = new Map()
export const loaded = (name) => files.get(name)
export function load(name) {
  if (!pending.has(name)) {
    const url = new URL('./assets/' + name + '.glb', import.meta.url).href
    pending.set(
      name,
      loader.loadAsync(url).then(
        (gltf) => (files.set(name, gltf), gltf),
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
