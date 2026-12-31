// The people: heroes and townsfolk as skinned characters from assets/people.
//
// Each person has a file with one armature. Its meshes are named after what they
// are: orc.head, orc.hands, orc.eyes, orc.hair, orc.beard, one body for each outfit
// such as orc.plate, and orc.plate.2 and orc.plate.4 for the pieces that better
// armor adds. Clips lie in assets/people_clips.bin, written by models/people.py. Some
// have versions for a weapon, such as idle.bow. The paint of hair and outfits lies in
// files of its own, because several people wear it.
import * as T from './assets/engine.js'
import { goods } from './items.js'
import { group, once, shadow, stage } from './models.js'
import { loaded, prepare } from './load.js'
import { animate, clips } from './actor.js'
import { clamp, pointer, updates, view } from './scene.js'
import { dress } from './wardrobe.js'
let reel, reading
async function read() {
  const url = new URL('./assets/people_clips.bin', import.meta.url)
  const response = await fetch(url)
  if (!response.ok) throw Error('Missing clips')
  const unzipped = response.body.pipeThrough(new DecompressionStream('gzip'))
  const bytes = new Uint8Array(await new Response(unzipped).arrayBuffer()),
    end = bytes.indexOf(10)
  const text = new TextDecoder().decode(bytes.subarray(0, end))
  const { sets, clips } = JSON.parse(text)
  const data = bytes.subarray(end + 1),
    half = data.length / 2
  const numbers = new Int16Array(half)
  for (let i = 0; i < half; i++) numbers[i] = data[i] | (data[i + half] << 8)
  reel = { sets, clips, numbers }
}
// Everybody waits for the clips, which are read once. A failure is tried again.
const rolling = () => (reading ||= read().catch((error) => {
  reading = null
  throw error
}))
// Townsfolk by the face and outfit of the list in halls.js. Two share both, so the
// dye decides between them.
const folk = {
  'gob coat': 'grizz',
  'vex robe': 'vexa',
  'cook apron': 'pippa',
  'smith apron': 'brom',
  'tinker coat': 'rix',
  'orc apron': 'grusha',
  'elf robe': 'lira',
  'elf robe 3c763e': 'ivy',
  'sage apron': 'rue',
  'troll robe': 'oryn',
  'troll plate': 'tarn',
}
// The paints that the townsfolk wear. Heroes wear the one of their armor.
const worn = {
  grizz: ['folk', 'plain'],
  vexa: ['folk', 'cloth'],
  pippa: ['folk', 'plain', 'cloth'],
  brom: ['folk', 'plain'],
  rix: ['folk', 'plain'],
  grusha: ['folk', 'plain'],
  lira: ['folk', 'cloth'],
  ivy: ['folk', 'plain', 'cloth'],
  rue: ['folk', 'cloth'],
  oryn: ['folk', 'cloth'],
  tarn: ['plate'],
}
const heroes = ['orc', 'troll', 'elf', 'smith', 'sage', 'gnome']
for (const who of [...heroes, ...Object.keys(worn)]) prepare('people/' + who, rolling)
// The color of the undyed cloth or metal in the textures, and how pure a dye gets.
const cloth = {
  mail: ['8e9092', 0.4],
  plate: ['a4a6a6', 0.42],
  leather: ['6b4a30', 0.72],
  cloth: ['9a8f80', 0.7],
}
const gloved = ['mail', 'plate', 'leather']
function whoIs([face, outfit, dye, , gear]) {
  if (gear) return face
  return folk[`${face} ${outfit} ${dye}`] || folk[`${face} ${outfit}`] || 'orc'
}
const wearOf = (gear) => goods[gear?.armor]?.type || 'plain'
// The files that drawing a person takes, by the same definition that figure gets.
export function files(def) {
  const [, , , tool, gear] = def,
    who = whoIs(def)
  const paints = gear ? [wearOf(gear)] : worn[who]
  const props = !gear && tool ? ['tools'] : []
  return [who, 'hair', ...paints, ...props].map((name) => 'people/' + name)
}
export const everyone = [...heroes, ...Object.keys(worn), 'hair', 'plain', ...Object.keys(cloth), 'folk', 'tools'].map(
  (name) => 'people/' + name,
)
// Gives a material the pictures that lie in the file of its paint.
function fill(material) {
  const [, name] = material.name.match(/^(?:Outfit_)?(hair|folk|plain|mail|plate|leather|cloth)$/i) || []
  if (!name) return
  wrap(material, loaded('people/' + name.toLowerCase()).scene.getObjectByName('paint').material)
}
// Files may have been freed and loaded again since a material took its pictures.
function wrap(material, { map, normalMap, roughnessMap, metalnessMap }) {
  if (material.map !== map) Object.assign(material, { map, normalMap, roughnessMap, metalnessMap })
  return material
}
// Paints color only where the red channel of the roughness map allows dye.
function dyed(material, key, tint) {
  return wrap(once(key, () => {
    const mat = material.clone()
    mat.vertexColors = !tint
    mat.onBeforeCompile = (shader) => {
      if (tint) shader.uniforms.dye = { value: tint }
      shader.fragmentShader =
        (tint ? 'uniform vec3 dye;\n' : '') +
        shader.fragmentShader.replace(
          '#include <color_fragment>',
          `diffuseColor.rgb*=mix(vec3(1.),${tint ? 'dye' : 'vColor.rgb'},texture2D(roughnessMap,vRoughnessMapUv).r);`,
        )
    }
    mat.customProgramCacheKey = () => 'dyed' + !!tint
    return mat
  }), material)
}
function tintOf(outfit, dye) {
  const [plain, pure] = cloth[outfit]
  const color = new T.Color('#' + dye),
    base = new T.Color('#' + plain)
  const gray = color.r * 0.3 + color.g * 0.59 + color.b * 0.11
  color.lerp(new T.Color(gray, gray, gray), 1 - pure)
  return color.set(color.r / base.r, color.g / base.g, color.b / base.b)
}
// The dyes of the townsfolk are stored as the root of a quarter.
function spread(geometry) {
  const { color } = geometry.attributes
  if (!color || geometry.userData.spread) return
  const out = new Float32Array(color.count * 3)
  for (let i = 0; i < color.count; i++)
    for (let k = 0; k < 3; k++)
      out[i * 3 + k] = 4 * color.getComponent(i, k) ** 2
  geometry.setAttribute('color', new T.BufferAttribute(out, 3))
  geometry.userData.spread = true
}
// Unpacks a clip: turns of some bones and the places of the hips.
function unroll([long, frames, at, hips, set]) {
  const { numbers } = reel
  const times = Float32Array.from({ length: frames }, (_, i) =>
    frames > 1 ? (long * i) / (frames - 1) : 0,
  )
  // Numbers hold the change of the change from frame to frame, in 16 bits.
  const column = (unit) => {
    const out = new Float32Array(frames)
    for (let i = 0, step = 0, value = 0; i < frames; i++) {
      step += numbers[at++]
      value = ((value + step) << 16) >> 16
      out[i] = value / unit
    }
    return out
  }
  const tracks = reel.sets[set].map((name) => {
    const [x, y, z] = [column(32767), column(32767), column(32767)]
    const values = new Float32Array(frames * 4)
    for (let i = 0; i < frames; i++) {
      const w = 1 - x[i] ** 2 - y[i] ** 2 - z[i] ** 2
      values.set([x[i], y[i], z[i], Math.sqrt(Math.max(0, w))], i * 4)
    }
    return new T.QuaternionKeyframeTrack(name + '.quaternion', times, values)
  })
  if (hips) {
    const [x, y, z] = [column(8192), column(8192), column(8192)]
    const values = new Float32Array(frames * 3)
    for (let i = 0; i < frames; i++) values.set([x[i], y[i], z[i]], i * 3)
    tracks.push(new T.VectorKeyframeTrack('pelvis.position', times, values))
  }
  return tracks
}
// The clips of one person for what the hands hold: '' for most weapons, 'bow',
// 'gun' or 'free' for empty hands.
const sets = new Map()
function clipsFor(who, holds) {
  const key = who + ' ' + holds
  if (sets.has(key)) return sets.get(key)
  const found = {}
  for (const [full, clip] of Object.entries(reel.clips[who])) {
    const [name, kind = ''] = full.split('.')
    if (kind === holds || (!kind && !found[name])) found[name] = clip
  }
  const list = Object.keys(found)
    .filter((name) => clips[name])
    .map((name) => new T.AnimationClip(name, found[name][0], unroll(found[name])))
  // Fingers rest on their own, closed around a grip or loose.
  const hand = (name) =>
    Object.fromEntries(
      unroll(found[name]).map((t) => [
        t.name.split('.')[0],
        new T.Quaternion().fromArray(t.values),
      ]),
    )
  const set = { list, grip: hand('grip'), loose: hand('loose') }
  sets.set(key, set)
  return set
}
const same = (a, b) =>
  a === b ||
  (a.bones.length === b.bones.length &&
    a.bones.every((bone, i) => bone === b.bones[i] && a.boneInverses[i].equals(b.boneInverses[i])))
const turn = new T.Quaternion()
export function figure(
  def,
  { x = 0, y = 0, z = 0, size = 1, phase = 0, root = stage, swinging } = {},
) {
  const [face, outfit, dye, tool, gear] = def
  const rig = group(x, y, z, size, root)
  const who = whoIs(def)
  const source = loaded('people/' + who).scene.getObjectByName(who)
  const armor = goods[gear?.armor]
  const wear = wearOf(gear)
  // Common armor is plain, the others go from Novice to Master.
  const rank = armor?.rarity ? armor.rank + 1 : 0
  const body = T.cloneSkinned(source)
  body.position.set(0, 0, 0)
  rig.add(body)
  const parts = {},
    bones = {},
    sockets = {}
  const drop = []
  // All meshes of a person hang on the same bones, so they share one set of them.
  let skeleton
  body.traverse((o) => {
    if (o.isBone) {
      // The loader numbers bones that every person has. Clips need plain names.
      o.name = o.userData.name || o.name
      bones[o.name] = o
    }
    if (!o.isMesh) return
    if (o.isSkinnedMesh) {
      skeleton ||= o.skeleton
      if (same(o.skeleton, skeleton)) o.skeleton = skeleton
    }
    const label = (o.userData.name || o.name).slice(who.length + 1)
    const [part, extra] = label.split('.')
    const isBody = part === 'plain' || part in cloth
    if (isBody && gear && (part !== wear || +extra > rank)) return drop.push(o)
    if (part === 'hands' && gear && gloved.includes(wear)) return drop.push(o)
    parts[label] = o
    fill(o.material)
    o.castShadow = o.receiveShadow = true
    // Bounds do not follow the clips, and picking uses a simple shape instead.
    o.frustumCulled = false
    o.raycast = () => {}
    if (part === 'hair' || part === 'beard') {
      o.material = wrap(once('strands', () => {
        const mat = o.material.clone()
        Object.assign(mat, {
          transparent: false,
          depthWrite: true,
          alphaTest: 0.42,
          side: T.DoubleSide,
          vertexColors: true,
          roughness: 0.72,
          envMapIntensity: 0.6,
        })
        mat.normalScale.setScalar(0.6)
        return mat
      }), o.material)
    } else if (part === 'wear') {
      spread(o.geometry)
      o.material = dyed(o.material, 'folk' + extra, null)
    } else if (isBody && part !== 'plain')
      o.material = dyed(o.material, part + dye, tintOf(part, dye))
    if (part === 'eyes') o.castShadow = false
  })
  for (const o of drop) o.removeFromParent()
  const places = Object.entries(JSON.parse(source.userData.sockets))
  for (const [name, [bone, ...at]] of places) {
    const socket = (sockets[name] = new T.Object3D())
    socket.position.fromArray(at)
    socket.quaternion.fromArray(at, 3)
    socket.scale.fromArray(at, 7)
    bones[bone].add(socket)
  }
  const tall = source.userData.tall || 1.85
  const wide = clamp(bones.upperarm_l.getWorldPosition(new T.Vector3()).distanceTo(bones.upperarm_r.getWorldPosition(new T.Vector3())) / size, 0.3, 0.8)
  shadow(rig, 0, 0.013, 0, wide * 2.9, wide * 2.2)
  const target = new T.Mesh(once('target', () => new T.CapsuleGeometry(0.5, 1, 3, 8)))
  target.visible = false
  target.scale.set(wide * 1.6, tall / 2, wide * 1.2)
  target.position.y = tall / 2
  rig.add(target)
  const type = goods[tool]?.type
  const holds = !tool ? 'free' : ['bow', 'gun'].includes(type) ? type : ''
  const set = clipsFor(who, holds)
  const motion = animate(body, set.list, 'idle', phase)
  // Drops the part of a mesh that lies above some height in the head socket.
  function trim(part, height) {
    const { bones: list, boneInverses } = part.skeleton
    const place = sockets.head
    place.updateMatrix()
    const local = place.matrix
      .clone()
      .invert()
      .multiply(boneInverses[list.findIndex((b) => b === bones.Head)])
      .multiply(part.bindMatrix)
    const { elements: e } = local
    const cut = new T.Vector4(e[1], e[5], e[9], e[13] - height)
    const mat = part.material.clone()
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.cut = { value: cut }
      shader.vertexShader =
        'uniform vec4 cut;varying float above;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\nabove=dot(vec4(position,1.),cut);',
        )
      shader.fragmentShader =
        'varying float above;\n' +
        shader.fragmentShader.replace(
          '#include <map_fragment>',
          'if(above>0.)discard;\n#include <map_fragment>',
        )
    }
    mat.customProgramCacheKey = () => 'trimmed'
    part.material = mat
  }
  const person = {
    rig,
    who,
    height: tall * size,
    sockets,
    parts,
    bones,
    ...motion,
    // Hoods and helmets cover the hair. A number keeps what lies below that height
    // in the space of the head socket, as a cap does.
    hideHair(above = true) {
      if (above === true) parts.hair.visible = false
      else trim(parts.hair, above)
    },
    // The same for beard and brows, which stay unless a visor covers them.
    hideBeard: (above) => trim(parts.beard, above),
  }
  // Both hands close for a two-handed cleave and around a rifle.
  let playing = 'idle'
  const both = () => playing === 'leap' || (holds === 'gun' && playing === 'shoot')
  const fingers = Object.keys(set.grip).map((name) => [
    bones[name],
    name.endsWith('_l'),
    set.grip[name],
    set.loose[name],
  ])
  const curl = (amount) => {
    for (const [bone, left, grip, loose] of fingers) {
      const closed = left ? holds === 'bow' || both() : tool && holds !== 'bow'
      const drawing = !left && holds === 'bow' && playing === 'shoot'
      bone.quaternion.slerp(closed || drawing ? grip : loose, amount)
    }
  }
  curl(1)
  let settling = 0
  person.play = (name, options) => {
    if (name !== playing) settling = 0.4
    playing = name
    return motion.play(name, options)
  }
  person.settle = (name) => {
    playing = name
    settling = 0.4
    motion.settle(name)
  }
  motion.mixer.addEventListener('finished', () => (settling = 0.4))
  // Directions of the figure as the bones see them.
  const first = body.getObjectByProperty('isSkinnedMesh', true).skeleton
  const facing = (bone, v) => {
    const { boneInverses } = first
    const i = first.bones.findIndex((b) => b.name === bone.name)
    return v.clone().transformDirection(boneInverses[i])
  }
  const up = new T.Vector3(0, 1, 0),
    across = new T.Vector3(1, 0, 0)
  const joint = (bone) => ({
    bone,
    up: facing(bone, up),
    across: facing(bone, across),
    base: bone.quaternion.clone(),
    last: new T.Quaternion(),
  })
  const head = joint(bones.Head),
    neck = joint(bones.neck_01)
  const eyes = [joint(bones.eye_l), joint(bones.eye_r)],
    lids = [joint(bones.lid_l), joint(bones.lid_r)]
  function nod(j, yaw, pitch) {
    // The mixer writes a bone only when its value changed.
    if (!j.bone.quaternion.equals(j.last)) j.base.copy(j.bone.quaternion)
    j.bone.quaternion.copy(j.base)
    j.bone.quaternion.multiply(turn.setFromAxisAngle(j.up, yaw))
    j.bone.quaternion.multiply(turn.setFromAxisAngle(j.across, pitch))
    j.last.copy(j.bone.quaternion)
  }
  let last,
    care = 1,
    struck = false
  function live(t) {
    const dt = last == null ? 0 : clamp(t - last, 0, 0.1)
    last = t
    if (settling > 0) {
      settling -= dt
      curl(1 - Math.exp(-dt * 16))
    }
    const calm = ['idle', 'talk', 'rest'].includes(motion.current())
    care += ((calm ? 1 : 0) - care) * Math.min(1, dt * 6)
    const engaged = view.hover === rig || view.focus === rig ? 1 : 0
    const moving = t * 1.86 + phase
    const yaw = care * (0.05 * Math.sin(0.71 * moving) + pointer.x * 0.26 + engaged * 0.1)
    const pitch = care * (0.02 * Math.cos(moving * 0.89) - pointer.y * 0.09 + engaged * 0.05)
    nod(neck, yaw * 0.4, pitch * 0.4)
    nod(head, yaw * 0.6, pitch * 0.6)
    // Eyes lead the head and jump between points now and then.
    const glance = Math.sin(Math.floor(t * 0.7 + phase) * 12.99) * 0.07
    for (const eye of eyes) nod(eye, care * (pointer.x * 0.16 + glance), -care * pointer.y * 0.07)
    const down = motion.current() === 'fall'
    const blink = down
      ? 0
      : clamp(Math.abs(((t + phase * 1.7) % 4.1) - 2) * 16, 0, 1)
    for (const lid of lids) nod(lid, 0, 0.72 * (1 - blink))
    if (!swinging) return
    // The first battle scene drives attacks by hand.
    const now = swinging(t) > 0.02
    if (now && !struck)
      person.play({ bow: 'shoot', gun: 'shoot', staff: 'cast', wand: 'cast', dagger: 'stab' }[type] || 'swing')
    struck = now
  }
  live(phase)
  last = null
  updates.push(live)
  // Bows are held in the left hand and drawn with the right one.
  person.grasp = holds === 'bow' ? sockets.hand_l : sockets.hand_r
  const arms = gear && dress(person, gear)
  // Whoever sits holds a staff higher, so that its foot stays above the ground.
  if (arms && type === 'staff')
    updates.push(() => {
      const high = motion.current() === 'rest' ? 0.5 : 0
      arms.position.y += (high - arms.position.y) * 0.1
    })
  if (!gear && tool) {
    const { scene } = loaded('people/tools')
    const model = scene.getObjectByName('tool' + tool) || scene.getObjectByName('tool.' + tool)
    if (model) {
      const prop = model.clone()
      prop.castShadow = prop.receiveShadow = true
      prop.raycast = () => {}
      sockets.hand_r.add(prop)
    }
  }
  return person
}
