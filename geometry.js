import { Float32BufferAttribute } from './assets/engine.js'
export function unpack(gltf, library) {
  // Meshopt quantizes positions in each part's own bounds. Restore the
  // Blender pivot before attaching that part to a character or furnishing.
  gltf.scene.updateMatrixWorld(true)
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return
    // Accessories with identical topology share glTF buffers. Never transform them in place.
    const geo = o.geometry.clone(),
      pos = geo.getAttribute('position')
    const values = new Float32Array(pos.count * 3)
    for (let i = 0; i < pos.count; i++) {
      values[i * 3] = pos.getX(i)
      values[i * 3 + 1] = pos.getY(i)
      values[i * 3 + 2] = pos.getZ(i)
    }
    geo.setAttribute('position', new Float32BufferAttribute(values, 3))
    geo.getAttribute('position').applyMatrix4(o.matrixWorld)
    geo.computeBoundingBox()
    geo.computeBoundingSphere()
    library[o.name] = geo
  })
}
// Turns the bearded goblin head into a gnome: natural skin, white hair, small
// ears, a round nose and no tusks. Vertex paint identifies each feature.
export function gnomeHead(goblin) {
  const geo = goblin.clone(),
    paint = geo.getAttribute('color'),
    pos = geo.getAttribute('position')
  const colors = new Float32Array(paint.count * 3),
    tusks = new Set()
  for (let i = 0; i < paint.count; i++) {
    const [r, g, b] = [paint.getX(i), paint.getY(i), paint.getZ(i)]
    const [x, y, z] = [pos.getX(i), pos.getY(i), pos.getZ(i)]
    let color = [r, g, b]
    if (g > r * 1.25 && g > b * 2.2) {
      const shade = (g / 0.37) ** 0.8
      color = [0.79 * shade, 0.38 * shade, 0.22 * shade]
    } else if (r < 0.09 && r > g * 2.2) {
      const shade = r / 0.055
      color = [0.84 * shade, 0.81 * shade, 0.74 * shade]
    } else if (y < 0.2 && r > 0.12 && g > r * 0.6 && b > r * 0.25) tusks.add(i)
    colors.set(color, i * 3)
    const ear = Math.abs(x) - 0.19
    if (ear > 0) pos.setX(i, Math.sign(x) * (0.19 + ear * 0.35))
    if (z > 0.17 && Math.abs(x) < 0.06 && y > 0.12 && y < 0.26) {
      const bulge = 0.6 * Math.min(1, (z - 0.17) / 0.06)
      pos.setXY(i, x * (1 + bulge), 0.18 + (y - 0.18) * (1 + bulge * 0.6))
    }
  }
  geo.setAttribute('color', new Float32BufferAttribute(colors, 3))
  const faces = []
  const { array } = geo.index
  for (let i = 0; i < array.length; i += 3) {
    const face = array.slice(i, i + 3)
    if (!face.some((v) => tusks.has(v))) faces.push(...face)
  }
  geo.setIndex(faces)
  return geo
}
