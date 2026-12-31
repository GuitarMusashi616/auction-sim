// Cuts the packed people into a file for each person and one for each set of paint that
// several of them wear, so that a place loads only who stands there. Nothing is packed
// again, so shapes and pictures stay exactly as they were.
//   node people_split.mjs people.glb folder tools
// Tools is a folder with @gltf-transform/core, extensions and functions, and
// meshoptimizer in its node_modules.
import { mkdirSync, statSync } from 'node:fs'
import { createRequire } from 'node:module'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const [source, out, tools] = process.argv.slice(2).map((p) => resolve(p))
const find = createRequire(join(tools, 'x.js'))
const get = (name) => import(pathToFileURL(find.resolve(name)))
const { Logger, NodeIO } = await get('@gltf-transform/core')
const { ALL_EXTENSIONS, EXTMeshoptCompression } = await get('@gltf-transform/extensions')
const { cloneDocument, prune } = await get('@gltf-transform/functions')
const { MeshoptDecoder, MeshoptEncoder } = await get('meshoptimizer')
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready])
const quiet = new Logger(Logger.Verbosity.WARN)
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder })
const people = await io.read(source)
// Filters would round the numbers a second time.
people
  .createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE })
const paints = /^(Hair|Outfit_(?!tools))/
const slots = ['BaseColorTexture', 'NormalTexture', 'MetallicRoughnessTexture']
mkdirSync(out, { recursive: true })
async function write(name, change) {
  const doc = cloneDocument(people).setLogger(quiet)
  change(doc.getRoot().listScenes()[0], doc)
  await doc.transform(prune({ keepLeaves: true, keepAttributes: true, keepExtras: true }))
  const file = join(out, name + '.glb')
  await io.write(file, doc)
  console.log(name, statSync(file).size)
}
const names = people.getRoot().listScenes()[0].listChildren().map((n) => n.getName())
const only = (scene, wanted) => {
  const gone = []
  for (const node of scene.listChildren())
    if (!wanted(node.getName())) node.traverse((n) => gone.push(n))
  for (const node of gone) node.dispose()
}
const isTool = (name) => name.startsWith('tool')
for (const who of [...names.filter((n) => !isTool(n)), 'tools'])
  await write(who, (scene, doc) => {
    only(scene, who === 'tools' ? isTool : (name) => name === who)
    for (const m of doc.getRoot().listMaterials())
      if (paints.test(m.getName())) for (const slot of slots) m['set' + slot](null)
  })
// A paint hangs on a single triangle.
for (const material of people.getRoot().listMaterials().filter((m) => paints.test(m.getName())))
  await write(material.getName().replace('Outfit_', '').toLowerCase(), (scene, doc) => {
    only(scene, () => false)
    const buffer = doc.getRoot().listBuffers()[0]
    const list = (type, numbers) => doc.createAccessor().setType(type).setArray(numbers).setBuffer(buffer)
    const triangle = doc
      .createPrimitive()
      .setAttribute('POSITION', list('VEC3', new Float32Array(9)))
      .setAttribute('TEXCOORD_0', list('VEC2', new Float32Array(6)))
      .setMaterial(doc.getRoot().listMaterials().find((m) => m.getName() === material.getName()))
    scene.addChild(doc.createNode('paint').setMesh(doc.createMesh('paint').addPrimitive(triangle)))
  })
