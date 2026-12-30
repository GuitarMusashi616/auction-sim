// How equipped gear looks on a character.
import * as T from './assets/engine.js'
import { auras, enchantWeapon, piece, tip } from './gear.js'
import { goods } from './items.js'
import { glow, group } from './models.js'
import { updates } from './scene.js'
// Heroes in the order of the class table.
const faces = ['orc', 'troll', 'elf', 'smith', 'sage', 'gnome']
// Clothing for each armor type: mesh, finish, and dyes from plain to Master.
const outfits = {
  plate: ['plate', 'plate', '8d8478 a3b2c0 c9974f 5fb9d6 8a80dc d9523a'],
  mail: ['coat', 'mail', '8d8478 9fb0c0 c0904c 58b4cf 8478d6 cf4a35'],
  leather: ['coat', '', '6d5a44 95592f 6b3c22 47703b 40385e 8f2a2a'],
  cloth: ['robe', '', '8f8069 cdb988 4f8a4e 3f59b4 2f93ab 7a2fae'],
}
const shade = (dyes, id) =>
  dyes.split(' ')[goods[id].rarity ? goods[id].rank + 1 : 0]
const element = (id) => Object.keys(goods[id].stats)[0]
export const enchanted = ({ weaponRune: id }) => id && auras[element(id)]
export function outfitFor({ type, gear }) {
  const { armor, weapon } = gear
  const [outfit, finish, dyes] = outfits[goods[armor]?.type] || ['coat', '']
  const dye = armor ? shade(dyes, armor) : '947654'
  return [faces[type], outfit, dye, weapon, gear, finish]
}
function wield(socket, { weapon, weaponRune }) {
  const hold = piece(weapon, socket)
  if (!hold) return
  if (weaponRune) enchantWeapon(hold, weapon, element(weaponRune))
  tip(hold, weapon)
  return hold
}
function wear(sockets, gear) {
  const { head, back, trinket, wrist, armorRune, wristRune } = gear
  if (head) piece(head, sockets.head)
  if (back) {
    const hold = piece(back, sockets.back)
    // Cloth stirs a little.
    if (hold && goods[back].kind === 'cloak')
      updates.push((t) => {
        hold.rotation.x = 0.02 + 0.018 * Math.sin(t * 1.3)
        hold.rotation.z = 0.01 * Math.sin(t * 0.9)
      })
  }
  const charm = trinket && piece(trinket, sockets.belt)
  if (charm) {
    charm.position.set(0, -0.05, 0.03)
    charm.scale.setScalar(0.75)
  }
  for (const socket of [sockets.wrist_r, sockets.wrist_l]) {
    if (wrist) piece(wrist, socket)
    if (wristRune) glow(socket, 0, 0, 0.07, 0.17, 0.17, 0xa4c8ff, 0.35)
  }
  if (armorRune) glow(sockets.chest, 0, 0, 0.05, 0.22, 0.22, 0xffc65c, 0.35)
}
// Attaches everything a hero wears to the sockets listed in VISUALS.md. Returns the
// weapon, whose node named tip marks where spells and shots start.
export function dress(person, gear) {
  const sockets = person.sockets || improvise(person)
  if (gear.head && goods[gear.head].kind !== 'goggles') person.hideHair?.(true)
  wear(sockets, gear)
  return gear.weapon && wield(sockets.hand_r, gear)
}
// Sockets for the first generation of characters, whose heads are twice as large.
function improvise({ torso, skull, arms }) {
  const forearm = (arm) => {
    const lower = group(0.07, -0.404, 0.215, 1.95, arm)
    lower.quaternion.setFromUnitVectors(
      new T.Vector3(0, 1, 0),
      new T.Vector3(0.042, 0.12, -0.157).normalize(),
    )
    return lower
  }
  return {
    head: group(0, 0.265, 0.015, 1.86, skull),
    back: group(0, 1.29, -0.12, 1.38, torso),
    belt: group(0.23, 0.9, 0.2, 1.1, torso),
    chest: group(0, 1.27, 0.24, 1.6, torso),
    wrist_r: forearm(arms[0]),
    wrist_l: forearm(arms[1]),
  }
}
export const accessories = (gear, torso, skull, arms) =>
  wear(improvise({ torso, skull, arms }), gear)
export function weapon(arm, gear) {
  const socket = group(0.02, -0.517, 0.416, 1, arm)
  wield(socket, gear)
  return socket
}
// Barrels and bows stay level, everything else leans forward.
export const level = (tool) => ['bow', 'gun'].includes(goods[tool]?.type)
