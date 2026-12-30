import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { gunzipSync } from 'node:zlib'

// The scene modules paint small textures while they load.
const canvas = {
  createImageData: (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }),
  createRadialGradient: () => ({ addColorStop() {} }),
  putImageData() {},
  fillRect() {},
}
globalThis.document ??= {
  createElement: () => ({ getContext: () => canvas }),
}
const { clips } = await import('./actor.js')
const read = (name) => readFile(new URL('./assets/' + name, import.meta.url))
const heroes = ['orc', 'troll', 'elf', 'smith', 'sage', 'gnome']
const folk = [
  'grizz',
  'vexa',
  'pippa',
  'brom',
  'rix',
  'grusha',
  'lira',
  'rue',
  'oryn',
  'ivy',
  'tarn',
]

test('people clips last as long as fights expect and loops close', async () => {
  const bytes = gunzipSync(await read('people_clips.bin'))
  const end = bytes.indexOf(10)
  const { clips: found, sets } = JSON.parse(bytes.subarray(0, end))
  const body = Object.keys(clips).filter(
    (name) => !['attack', 'special'].includes(name),
  )
  for (const who of [...heroes, ...folk]) {
    const names = heroes.includes(who) ? body : ['idle', 'talk']
    for (const name of [...names, 'grip', 'loose'])
      assert.ok(found[who][name], who + ' ' + name)
    for (const [full, [long, frames, , , set]] of Object.entries(found[who])) {
      const clip = clips[full.split('.')[0]]
      if (!clip) continue
      assert.equal(long, clip.time, who + ' ' + full)
      assert.ok(frames > 2 && sets[set].includes('pelvis'), who + ' ' + full)
    }
  }
})

test('every person has a face, clothes for each armor and all sockets', async () => {
  const file = await read('people.glb')
  const { nodes, meshes, accessors } = JSON.parse(
    file.subarray(20, 20 + file.readUInt32LE(12)),
  )
  const node = Object.fromEntries(nodes.map((n) => [n.name, n]))
  const wears = {
    orc: ['mail', 'plate'],
    smith: ['mail', 'plate'],
    troll: ['cloth'],
    sage: ['cloth'],
    elf: ['leather'],
    gnome: ['leather'],
  }
  const triangles = (name) =>
    meshes[node[name].mesh].primitives.reduce(
      (sum, { indices }) => sum + accessors[indices].count / 3,
      0,
    )
  for (const who of [...heroes, ...folk]) {
    const { tall, sockets } = node[who].extras
    assert.ok(tall > 1 && tall < 2.2, who)
    assert.deepEqual(
      Object.keys(JSON.parse(sockets)).sort(),
      ['back', 'belt', 'chest', 'hand_l', 'hand_r', 'head', 'wrist_l', 'wrist_r'],
      who,
    )
    for (const part of ['head', 'hands', 'eyes', 'hair', 'beard'])
      assert.ok(node[who + '.' + part], who + ' ' + part)
    for (const outfit of wears[who] ? ['plain', ...wears[who]] : []) {
      assert.ok(node[`${who}.${outfit}`], who + ' ' + outfit)
      if (outfit !== 'plain')
        for (const rank of [2, 4])
          assert.ok(node[`${who}.${outfit}.${rank}`], who + outfit + rank)
    }
    if (!wears[who]) continue
    const [best] = wears[who].slice(-1)
    // Gloves replace the hands, except below robes.
    const skin = ['head', 'arms', 'eyes', 'hair', 'beard']
    if (best === 'cloth') skin.push('hands')
    const worn = nodes.filter(
      ({ name = '' }) =>
        name.startsWith(who + '.') &&
        (skin.includes(name.split('.')[1]) ||
          name.startsWith(`${who}.${best}`)),
    )
    const total = worn.reduce((sum, { name }) => sum + triangles(name), 0)
    assert.ok(total < 20000, `${who} has ${total} triangles`)
  }
})
