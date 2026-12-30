import test from 'node:test'
import assert from 'node:assert/strict'
import { readdir, readFile } from 'node:fs/promises'
import { GLTFLoader, MeshoptDecoder } from './assets/engine.js'
import { gnomeHead, unpack } from './geometry.js'
import { goods, hosts, wearable } from './items.js'

test('compressed Blender meshes keep their authored pivots and paint', async () => {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const meshes = {}
  for (const file of ['actors', 'props']) {
    const data = await readFile(
      new URL('./assets/' + file + '.glb', import.meta.url),
    )
    unpack(
      await loader.parseAsync(
        data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength),
        '',
      ),
      meshes,
    )
  }
  for (const [name, mesh] of Object.entries(meshes)) {
    assert.ok(mesh.attributes.color, name)
    assert.ok(
      mesh.boundingSphere.radius > 0 &&
        Number.isFinite(mesh.boundingSphere.radius),
      name,
    )
  }
  for (const head of [
    'gob',
    'vex',
    'tinker',
    'smith',
    'cook',
    'elf',
    'sage',
    'troll',
    'orc',
    'fiend',
  ]) {
    const eyes = meshes[head + 'Eyes'].boundingBox
    assert.ok(
      eyes.min.x < -0.12 &&
        eyes.max.x > 0.12 &&
        eyes.min.y > 0.15 &&
        eyes.max.y < 0.34,
      head,
    )
  }
  // The gnome keeps no green skin or tusks, and the goblin stays as it was.
  const skins = ({ attributes: { color } }) =>
    Array.from({ length: color.count }, (_, i) => i).filter(
      (i) => color.getY(i) > color.getX(i) * 1.25,
    ).length
  const gnome = gnomeHead(meshes.gob)
  assert.equal(skins(gnome), 0)
  assert.ok(skins(meshes.gob) > 1000)
  assert.ok(gnome.index.count < meshes.gob.index.count)
  for (const outfit of ['apron', 'coat', 'robe', 'plate']) {
    const bounds = meshes[outfit + 'Arm'].boundingBox
    assert.ok(
      bounds.min.y < -0.58 && bounds.max.y > 0.09 && bounds.max.z > 0.43,
      outfit,
    )
  }
  for (const name of [
    'Sword',
    'Dagger',
    'Bow',
    'Staff',
    'Cask',
    'Spider',
    'Wolf',
  ])
    assert.ok(meshes[name], name)
})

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
