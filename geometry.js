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
