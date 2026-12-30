import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { foeFor } from './dungeons.js'

// The fight schedules its hits by these lengths, which actor.js lists as well.
const lengths = { idle: 3, attack: 0.9, special: 1.2, hurt: 0.45, dodge: 0.5, fall: 1 }

for (let dungeon = 0; dungeon < 6; dungeon++) {
  const url = new URL(`./assets/creatures/${dungeon}.glb`, import.meta.url)
  // A dungeon without a file shows the old stand-ins.
  if (!existsSync(url)) continue
  test(`dungeon ${dungeon} has every monster with every clip`, () => {
    const data = readFileSync(url)
    const size = data.readUInt32LE(12)
    const doc = JSON.parse(data.subarray(20, 20 + size))
    for (const wave of [0, 1, 2, 3]) {
      const foe = 'foe' + foeFor(dungeon, wave)
      assert(doc.nodes.some((n) => n.name === foe), foe)
      for (const [name, length] of Object.entries(lengths)) {
        const clip = doc.animations.find((a) => a.name === `${foe}|${name}`)
        assert(clip, `${foe} ${name}`)
        const ends = clip.samplers.map((s) => doc.accessors[s.input].max[0])
        assert(Math.abs(Math.max(...ends) - length) < 0.001, `${foe} ${name}`)
      }
    }
  })
}
