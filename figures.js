// Characters assembled from the first generation of parts.
import { goods, weapons } from './items.js'
import { group, mesh, shadow, stage } from './models.js'
import { clamp, pointer, updates, view } from './scene.js'
import { accessories, level, weapon } from './wardrobe.js'
// Swinging returns how far an attack has come, from 0 to 1 and back to 0.
export function figure(
  def,
  { x = 0, y = 0, z = 0, size = 1, phase = 0, root = stage, swinging } = {},
) {
  return stand(def, x, y, z, size, phase, root, swinging)
}
function stand(def, x, y, z, size, phase, root, swinging) {
  const [face, outfit, dye, tool, gear, finish] = def
  // Gnomes stand shorter than the rest of the party.
  const rig = group(x, y, z, face === 'gnome' ? size * 0.78 : size, root)
  shadow(rig, 0, 0.013, 0, 1.8, 1.1)
  if (!outfit) {
    const beast = mesh(face, 0, 0, 0, 1, rig)
    updates.push((t) => (beast.scale.y = 1 + Math.sin(t * 3) * 0.032))
    return { rig, beast }
  }
  const torso = group(0, 0, 0, 1, rig)
  if (['elf', 'sage', 'vex', 'cook'].includes(face)) {
    torso.scale.x = 0.81
    torso.scale.z = 0.91
  }
  if (['smith', 'orc'].includes(face)) torso.scale.x = 1.18
  mesh(outfit, 0, 0, 0, 1, torso, dye, finish)
  const neck = group(0, 1.469, 0.012, 1, torso)
  const skull = group(
    0,
    0,
    0,
    face === 'gnome'
      ? 1.32
      : ['gob', 'vex', 'tinker'].includes(face)
        ? 1.18
        : 1,
    neck,
  )
  mesh(face, 0, 0, 0, 1, skull)
  const eyes = mesh(face + 'Eyes', 0, 0, 0, 1, skull)
  const arms = [-1, 1].map((k) => {
    const arm = group(k * 0.325, 1.347, 0, 1, torso)
    arm.scale.x = k
    mesh(outfit + 'Arm', 0, 0, 0, 1, arm, dye, finish)
    if (k === -1 && tool) {
      const prop = gear
        ? weapon(arm, gear)
        : mesh(tool, 0.02, -0.517, 0.416, 1, arm)
      prop.rotation.z = -0.282
      prop.rotation.x = 0.49
      if (level(tool)) {
        prop.rotation.x = 0.39
        prop.rotation.z = goods[tool].type === 'bow' ? -0.12 : -0.282
      } else if (swinging)
        updates.push((t) => {
          const angle = swinging(t)
          prop.rotation.x =
            tool === 'Staff' || weapons[goods[tool]?.type]?.ranged
              ? 0.51 + 0.93 * angle
              : 0.71 + 2.31 * angle
        })
    }
    return arm
  })
  if (gear) accessories(gear, torso, skull, arms)
  updates.push((t) => {
    const moving = t * 1.86 + phase,
      breathe = Math.sin(moving)
    const engaged = view.hover === rig || view.focus === rig
    torso.scale.y = 1 + 0.006 * breathe
    neck.rotation.y =
      0.093 * Math.sin(0.71 * moving) +
      pointer.x * 0.109 +
      (engaged ? 0.103 : 0)
    neck.rotation.x = 0.035 * Math.cos(moving * 0.89) + (engaged ? 0.078 : 0)
    neck.rotation.z = 0.03 * Math.sin(moving * 0.6)
    const blink = clamp(Math.abs(((t + phase) % 4.1) - 2) * 16, 0.035, 1)
    eyes.scale.y = blink
    eyes.position.y = 0.235 * (1 - blink)
    const swing = swinging ? swinging(t) : 0
    arms[0].rotation.x =
      (tool ? -0.39 : -0.06) +
      0.079 * Math.sin(moving) +
      Math.min(0, Math.sin(moving * 0.53)) ** 4 * -0.35 -
      swing * 0.91
    arms[1].rotation.x = -0.12 + 0.055 * Math.cos(moving) + 0.12 * swing
    if (level(tool)) {
      arms[0].rotation.x = -0.39 - 0.055 * swing
      arms[0].position.z = -0.09 * swing
    }
    arms[0].rotation.z = -0.117 - swing * 0.3
    arms[1].rotation.z = 0.118
  })
  return { rig, torso, neck, skull, arms }
}
