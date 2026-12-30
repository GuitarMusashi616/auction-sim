// Monsters by dungeon. Each file in assets/creatures holds the four a dungeon
// needs, as nodes foe0 to foe5 with clips named foe0|idle and so on. The number
// is the kind from dungeons.js, which sets the strength and the trait.
import * as T from './assets/engine.js'
import { stage, group, shadow } from './models.js'
import { loaded } from './load.js'
import { updates } from './scene.js'
import { animate } from './actor.js'
import { figure } from './figures.js'
import { foes } from './dungeons.js'
export const names = [
  { 0: 'Cinder imp', 1: 'Magma hound', 2: 'Slag guard', 5: 'Lord of Embers' },
  { 1: 'Dire wolf', 2: 'Bark warden', 3: 'Torch kobold', 5: 'The Old Alpha' },
  { 2: 'Drowned miner', 3: 'Lantern wraith', 4: 'Cave lurker', 5: 'The Foreman' },
  { 3: 'Pyre witch', 4: 'Briar spider', 0: 'Thorn imp', 5: 'The Briar King' },
  { 4: 'Plague acolyte', 0: 'Ash ghoul', 1: 'Bone hound', 5: 'The Burned Bishop' },
  { 0: 'Glass stalker', 1: 'Storm drake', 2: 'Obsidian golem', 5: 'The Spire Tyrant' },
]
// How the blast of each boss looks. The rules are the same for all of them.
const blasts = [
  'Fire blast',
  'Shattering howl',
  'Ghost light blast',
  'Burning briars',
  'Burning wrath',
  'Lightning blast',
]
export const trait = (dungeon, foe) =>
  foe === 5 ? blasts[dungeon] : foes[foe].trait
export const file = (dungeon) => 'creatures/' + dungeon
// Stand-ins until a dungeon has its own file.
const old = [
  ['fiend', 'coat', '802514', 'Dagger'],
  ['Wolf'],
  ['troll', 'plate', '383044', 'Sword'],
  ['fiend', 'robe', 'c34a10', 'Staff'],
  ['Spider'],
  ['fiend', 'plate', 'a32313', 'Sword'],
]
// Returns { root, height, play, settle } facing +z with the feet at the origin.
export function creature(dungeon, foe, { x = 0, z = 0, root = stage } = {}) {
  const gltf = loaded(file(dungeon))
  const source = gltf?.scene.getObjectByName('foe' + foe)
  if (!source) {
    const size = foe === 5 ? 1.37 : 1.08
    const { rig } = figure(old[foe], { x, z, size, root, phase: 3 })
    return { root: rig, height: 2 * size, play: () => 0, settle() {} }
  }
  const base = group(x, 0, z, 1, root)
  const body = T.cloneSkinned(source)
  body.position.set(0, 0, 0)
  base.add(body)
  body.traverse((o) => {
    if (!o.isMesh) return
    o.castShadow = o.receiveShadow = true
    // Animated bounds are not tracked, so never cull these.
    o.frustumCulled = false
  })
  const prefix = 'foe' + foe + '|'
  const own = gltf.animations
    .filter((a) => a.name.startsWith(prefix))
    .map((a) => {
      const clip = a.clone()
      clip.name = a.name.slice(prefix.length)
      return clip
    })
  const moves = animate(body, own)
  // Measure the stance. Bones must know their place first.
  base.updateWorldMatrix(true, true)
  const box = new T.Box3().setFromObject(body)
  const { x: width, z: depth } = box.getSize(new T.Vector3())
  shadow(base, 0, 0.013, 0, width * 1.3, depth * 1.3)
  // The dark patch on the floor stays under the hips, even in a fall.
  const patch = base.children.at(-1)
  let hips
  body.traverse((o) => (hips ||= o.isBone && o))
  const at = () => base.worldToLocal(hips.getWorldPosition(new T.Vector3()))
  const from = at()
  updates.push(() => {
    const { x, z } = at()
    patch.position.set(x - from.x, 0.013, z - from.z)
  })
  return { root: base, height: box.max.y, ...moves }
}
