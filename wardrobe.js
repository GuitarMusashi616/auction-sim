import * as T from './assets/engine.js'
import { goods } from './items.js'
import { brass, glow, group, mesh, part } from './models.js'
// How equipped gear looks on a character.
// Heroes in the order of the class table.
const faces = ['orc', 'troll', 'elf', 'smith', 'sage', 'gnome']
// Clothing for each armor type: mesh, finish, and dyes from plain to Master.
const outfits = {
  plate: ['plate', 'plate', '8d8478 a3b2c0 c9974f 5fb9d6 8a80dc d9523a'],
  mail: ['coat', 'mail', '8d8478 9fb0c0 c0904c 58b4cf 8478d6 cf4a35'],
  leather: ['coat', '', '6d5a44 95592f 6b3c22 47703b 40385e 8f2a2a'],
  cloth: ['robe', '', '8f8069 cdb988 4f8a4e 3f59b4 2f93ab 7a2fae'],
}
const glows = { fire: 0xff7a2c, frost: 0x7fdcff, poison: 0x9be34a }
const shade = (dyes, id) =>
  dyes.split(' ')[goods[id].rarity ? goods[id].rank + 1 : 0]
const tone = (type, id) => parseInt(shade(outfits[type][2], id), 16)
export const enchanted = ({ weaponRune: id }) =>
  id && glows[Object.keys(goods[id].stats)[0]]
export function outfitFor({ type, gear }) {
  const { armor, weapon } = gear
  const [outfit, finish, dyes] = outfits[goods[armor]?.type] || ['coat', '']
  const dye = armor ? shade(dyes, armor) : '947654'
  return [faces[type], outfit, dye, weapon, gear, finish]
}
function headgear(id, skull) {
  const { kind, type, rank } = goods[id]
  const color = type ? tone(type, id) : 0xe5ad40
  if (kind === 'goggles')
    for (const k of [-1, 1])
      for (const [c, z, r, d] of [
        [color, 0.174, 0.091, 0.062],
        [
          [0x9fd8c8, 0x59c18b, 0x28ccff, 0xc070ff, 0xffd45c][rank],
          0.21,
          0.067,
          0.015,
        ],
      ])
        part(skull, 'tube', c, k * 0.094, 0.231, z, r, d, r).rotation.x =
          Math.PI / 2
  if (kind === 'hood') {
    part(skull, 'ball', color, 0, 0.27, -0.085, 0.265, 0.292, 0.216)
    part(skull, 'cone', color, 0, 0.5, -0.19, 0.12, 0.27, 0.12).rotation.x = -1
    part(skull, 'arc', brass, 0, 0.27, 0.052, 0.243, 0.265, 0.3).rotation.z =
      0.32
  }
  if (kind === 'helm' || kind === 'cap') {
    const helm = kind === 'helm'
    const trim = helm ? brass : 0x4a2c1c
    part(skull, 'ball', color, 0, 0.385, 0.012, 0.226, 0.155, 0.216)
    part(skull, 'tube', trim, 0, 0.334, 0.012, 0.232, 0.045, 0.222)
    for (const k of [-1, 1])
      part(skull, 'box', color, k * 0.212, 0.22, 0.01, 0.035, 0.23, 0.15)
    if (helm) {
      part(skull, 'box', trim, 0, 0.27, 0.222, 0.036, 0.17, 0.03)
      part(skull, 'box', trim, 0, 0.49, 0, 0.045, 0.13, 0.34)
    } else part(skull, 'box', trim, 0, 0.336, 0.225, 0.3, 0.028, 0.12)
  }
}
// Everything worn over the outfit. Arms are the right and then the left one.
export function accessories(gear, torso, skull, arms) {
  const { armor, wrist, head, back, trinket, armorRune, wristRune } = gear
  if (head) headgear(head, skull)
  if (back) {
    const pack = goods[back].kind === 'pack',
      color = pack ? tone('leather', back) : tone('cloth', back)
    for (const k of [-1, 1]) {
      part(torso, 'rock', color, k * 0.31, 1.36, 0, 0.19, 0.112, 0.24)
      part(torso, 'rock', 0xffbd53, k * 0.258, 1.34, 0.2, 0.06, 0.06, 0.04)
    }
    if (pack) {
      part(torso, 'box', color, 0, 1.09, -0.31, 0.66, 0.7, 0.28)
      part(
        torso,
        'tube',
        0xcda065,
        0,
        1.48,
        -0.29,
        0.116,
        0.84,
        0.116,
      ).rotation.z = Math.PI / 2
    } else
      for (let i = -3; i <= 3; i++) {
        const fold = part(
          torso,
          'box',
          color,
          i * 0.132,
          0.84,
          -0.342,
          0.146,
          1.23,
          0.068,
        )
        fold.rotation.x = 0.285
        fold.rotation.z = i * 0.052
      }
  }
  if (goods[armor]?.type === 'leather') {
    // Studded shoulder guards and a crossed harness.
    for (const k of [-1, 1]) {
      part(torso, 'ball', 0x3c2417, k * 0.35, 1.415, 0, 0.19, 0.1, 0.2)
      for (const z of [-0.09, 0, 0.09])
        part(torso, 'rock', 0xd9b36a, k * 0.4, 1.49, z, 0.022, 0.022, 0.022)
      part(
        torso,
        'box',
        0x3c2417,
        0,
        1.17,
        0.226,
        0.055,
        0.54,
        0.03,
      ).rotation.z = k * 0.72
    }
    part(torso, 'rock', brass, 0, 1.17, 0.25, 0.055, 0.055, 0.03)
  }
  if (armorRune) {
    part(torso, 'rock', 0xffe08a, 0, 1.27, 0.262, 0.05, 0.066, 0.03)
    glow(torso, 0, 1.27, 0.31, 0.42, 0.42, 0xffc65c, 0.5)
  }
  if (trinket) {
    const charm = goods[trinket].kind === 'ward' ? 'rock' : 'tube'
    part(torso, 'box', brass, 0.2, 0.96, 0.235, 0.02, 0.12, 0.02)
    part(
      torso,
      charm,
      tone('plate', trinket),
      0.2,
      0.86,
      0.245,
      0.062,
      0.03,
      0.062,
    ).rotation.x = Math.PI / 2
    part(torso, 'rock', 0x7fe8ff, 0.2, 0.86, 0.268, 0.026, 0.026, 0.02)
  }
  for (const arm of arms) {
    // Forearm guards follow the bent lower arm.
    const lower = group(0.07, -0.404, 0.215, 1, arm)
    lower.quaternion.setFromUnitVectors(
      new T.Vector3(0, 1, 0),
      new T.Vector3(-0.042, -0.12, 0.157).normalize(),
    )
    if (wrist) {
      const { type } = goods[wrist]
      part(lower, 'tube', tone(type, wrist), 0, 0, 0, 0.133, 0.165, 0.133)
      for (const y of [-0.082, 0.082])
        part(
          lower,
          'tube',
          type === 'leather' ? 0x3c2417 : brass,
          0,
          y,
          0,
          0.142,
          0.026,
          0.142,
        )
    }
    if (wristRune) glow(lower, 0, 0, 0.1, 0.36, 0.36, 0xa4c8ff, 0.5)
  }
}
// Each weapon type is held at the origin and points along its own axis.
const wield = {
  sword: (prop, rank) => mesh('Sword', 0, 0, 0, 0.78 + rank * 0.06, prop),
  dagger: (prop, rank) => mesh('Dagger', 0, 0, 0, 0.86 + rank * 0.05, prop),
  mace(prop, rank, color) {
    part(prop, 'tube', 0x6b3a1e, 0, 0.18, 0, 0.032, 0.78, 0.032)
    part(prop, 'ball', color, 0, 0.6, 0, 0.125, 0.135, 0.125)
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3
      const fin = part(
        prop,
        'box',
        color,
        0.13 * Math.cos(a),
        0.6,
        0.13 * Math.sin(a),
        0.07,
        0.17,
        0.028,
      )
      fin.rotation.y = -a
    }
    part(prop, 'cone', brass, 0, 0.77, 0, 0.045, 0.11, 0.045)
  },
  axe(prop, rank, color) {
    part(prop, 'tube', 0x87421c, 0, 0.22, 0, 0.034, 1.02, 0.034)
    // Double-headed from Expert.
    for (const k of rank > 2 ? [-1, 1] : [1]) {
      part(prop, 'cone', color, k * 0.15, 0.56, 0, 0.2, 0.3, 0.035).rotation.z =
        (k * Math.PI) / 2
      part(prop, 'ball', 0xe6eef2, k * 0.295, 0.56, 0, 0.045, 0.225, 0.026)
    }
    part(prop, 'box', brass, 0, 0.56, 0, 0.1, 0.26, 0.1)
    part(prop, 'cone', brass, 0, 0.78, 0, 0.04, 0.12, 0.04)
  },
  bow: (prop, rank) =>
    (mesh('Bow', 0, 0, 0, 0.78 + rank * 0.03, prop).rotation.y = 0.9),
  gun(prop, rank, color, kind) {
    const rifle = kind === 'rifle',
      r = rifle ? 0.06 + rank * 0.012 : 0.055,
      len = rifle ? 0.86 : 0.42
    part(prop, 'box', 0x995323, 0, 0.02, 0, 0.09, 0.3, 0.105)
    if (rifle) part(prop, 'box', 0x995323, 0, 0.1, -0.2, 0.08, 0.13, 0.36)
    for (const [c, at, thick, long] of [
      [0x56616d, 0.28, 1, len],
      [color, 0.06, 1.35, 0.15],
      [color, 0.75, 1.3, 0.081],
    ])
      part(
        prop,
        'tube',
        c,
        0,
        0.144,
        len * at,
        r * thick,
        long,
        r * thick,
      ).rotation.x = Math.PI / 2
  },
  staff: (prop, rank) => mesh('Staff', 0, 0, 0, 0.84 + rank * 0.03, prop),
  wand(prop, rank, color) {
    part(prop, 'tube', 0x6b3a1e, 0, 0.18, 0, 0.03, 0.66, 0.03)
    part(prop, 'tube', brass, 0, 0.02, 0, 0.044, 0.06, 0.044)
    part(prop, 'tube', brass, 0, 0.47, 0, 0.05, 0.04, 0.05)
    part(prop, 'rock', color, 0, 0.59, 0, 0.08, 0.13, 0.08)
    glow(prop, 0, 0.59, 0, 0.6, 0.6, 0xb98aff, 0.6)
  },
}
export function weapon(arm, gear) {
  const { type, rank, kind } = goods[gear.weapon]
  const prop = group(0.02, -0.517, 0.416, 1, arm)
  wield[type](prop, rank, tone('plate', gear.weapon), kind)
  const aura = enchanted(gear)
  if (aura) glow(prop, 0, 0.4, 0.08, 0.5, 0.95, aura, 0.5)
  return prop
}
// Barrels and bows stay level, everything else leans forward.
export const level = (tool) => ['bow', 'gun'].includes(goods[tool]?.type)
