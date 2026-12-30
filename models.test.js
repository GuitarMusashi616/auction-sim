import test from 'node:test'
import assert from 'node:assert/strict'
import { readdir, readFile } from 'node:fs/promises'
import { goods, hosts, wearable } from './items.js'

test('hall models carry baked light, coordinates and a finish the game knows', async () => {
  const names = new Set()
  const files = (await readdir(new URL('./assets/', import.meta.url))).filter(
    (f) => /^halls_(?!surfaces)/.test(f),
  )
  assert.ok(files.length >= 6)
  for (const file of files) {
    const data = await readFile(new URL('./assets/' + file, import.meta.url))
    const json = JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)))
    for (const node of json.nodes) if (node.mesh != null) names.add(node.name)
    for (const { finish, surface } of json.materials.map((m) => m.extras)) {
      assert.match(JSON.parse(finish).color, /^[0-9a-f]{6}$/)
      assert.ok(surface)
    }
    for (const { primitives } of json.meshes)
      for (const { attributes } of primitives)
        assert.ok('COLOR_0' in attributes && 'TEXCOORD_0' in attributes, file)
  }
  for (const name of ['Auction', 'Guild', 'Workshop', 'Chair', 'Market', 'Gate', 'Kettle', 'Anvil', 'Gears', 'Loom', 'Retort', 'Altar', 'Rack', 'Crystal'])
    assert.ok(names.has(name), name)
})
test('everything worn outside the armor has a model', async () => {
  const data = await readFile(new URL('./assets/gear.glb', import.meta.url))
  const { nodes } = JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)))
  const names = new Set(nodes.map((n) => n.name))
  for (const [id, { slot, kind, rank }] of Object.entries(goods))
    if (wearable(id) && slot !== 'armor' && !hosts[slot])
      assert.ok(names.has(kind + '_' + rank), id)
})
