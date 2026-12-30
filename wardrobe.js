// How equipped gear looks on a character.
import * as T from './assets/engine.js'
import { auras, enchantWeapon, piece, tip } from './gear.js'
import { goods } from './items.js'
import { glow } from './models.js'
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
// Helmets with a closed face.
const visors = [3]
// Cloaks hang from the shoulders past the hips, whatever the back does, and spread on
// the floor when their wearer sits or lies.
const from = new T.Vector3(),
  to = new T.Vector3(),
  ahead = new T.Vector3(),
  side = new T.Vector3(),
  turn = new T.Quaternion(),
  frame = new T.Matrix4()
function hang(hold, { rig, sockets, bones }) {
  // Its reach below the shoulders in meters.
  hold.updateWorldMatrix(true, true)
  const box = new T.Box3().setFromObject(hold.children[0])
  const reach = Math.max(box.max.x - box.min.x, box.max.y - box.min.y) * 0.86
  let drawn,
    length = 1
  const sway = (t) => {
    sockets.back.updateWorldMatrix(true, false)
    sockets.back.getWorldPosition(from)
    ahead.setFromMatrixColumn(sockets.back.matrixWorld, 2).normalize()
    if (ahead.y < 0.5)
      // The model already falls away from the back.
      to.set(0, 0, -0.02).transformDirection(rig.matrixWorld).multiplyScalar(0.03).setY(-1)
    // Someone on the floor lies on it.
    else bones.pelvis.getWorldPosition(to).sub(from)
    to.normalize()
    // Down to the ground and no further.
    const floor = rig.getWorldPosition(side).y + 0.04
    // Broad people are not as tall, and cloth gathers when they sit.
    const room = (from.y - floor) / reach
    length += (Math.min(1, Math.max(0.5, room * 1.04)) - length) * (drawn ? 0.18 : 1)
    hold.scale.y = length
    const deepest = -room / length
    if (to.y < deepest) {
      const flat = Math.hypot(to.x, to.z) || 1e-3
      const rest = Math.sqrt(Math.max(0, 1 - deepest * deepest))
      to.set((to.x / flat) * rest, deepest, (to.z / flat) * rest)
    }
    to.negate()
    side.crossVectors(to, ahead).normalize()
    ahead.crossVectors(side, to)
    turn.setFromRotationMatrix(frame.makeBasis(side, to, ahead))
    sockets.back.getWorldQuaternion(hold.quaternion).invert()
    turn.premultiply(hold.quaternion)
    // Cloth follows a moment later and stirs a little.
    drawn = drawn ? drawn.slerp(turn, 0.18) : turn.clone()
    hold.quaternion.copy(drawn)
    hold.rotateX(0.018 * Math.sin(t * 1.3))
    hold.rotateZ(0.012 * Math.sin(t * 0.9))
  }
  sway(0)
  updates.push(sway)
}
// Sleeves and vambraces below a bracer are thicker than a bare arm.
const girth = { cloth: 1.42, plate: 1.24, leather: 1.12, mail: 1.12 }
function wear(person, gear) {
  const { sockets } = person
  const { head, back, trinket, wrist, armor, armorRune, wristRune } = gear
  if (head) {
    const hold = piece(head, sockets.head),
      { kind, rank } = goods[head]
    if (kind === 'hood' || kind === 'helm') person.hideHair()
    if (kind === 'cap') {
      hold?.position.set(0, 0.03, 0)
      person.hideHair(0.05)
    }
    if (kind === 'helm' && visors.includes(rank)) person.hideBeard(-0.13)
  }
  if (back) {
    const hold = piece(back, sockets.back)
    if (hold && goods[back].kind === 'cloak') hang(hold, person)
    // Packs lie against the back.
    else hold?.position.set(0, 0, 0.05)
  }
  const charm = trinket && piece(trinket, sockets.belt)
  if (charm) {
    charm.position.set(0, -0.05, 0.03)
    charm.scale.setScalar(0.75)
  }
  for (const socket of [sockets.wrist_r, sockets.wrist_l]) {
    const hold = wrist && piece(wrist, socket)
    if (hold) {
      const wide = girth[goods[armor]?.type] || 1
      hold.scale.set(wide, 1, wide)
    }
    if (wristRune) glow(socket, 0, 0, 0.07, 0.17, 0.17, 0xa4c8ff, 0.35)
  }
  if (armorRune) glow(sockets.chest, 0, 0, 0.05, 0.22, 0.22, 0xffc65c, 0.35)
}
// Attaches everything a hero wears to the sockets listed in VISUALS.md. Returns the
// weapon, whose node named tip marks where spells and shots start.
export function dress(person, gear) {
  wear(person, gear)
  return gear.weapon && wield(person.grasp, gear)
}
