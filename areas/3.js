// Thornkeep: a castle courtyard at dusk that briars have split open.
import * as T from '../assets/engine.js'
import { handheld } from '../device.js'
import { put, stage } from '../models.js'
import { view } from '../scene.js'
import { begin, clock, hearth, motes, painted, plant, reflections, scatter, setting, shaft, sky } from './place.js'
export const needs = ['areas/3']
const sun = [-7.5, 3.9, 2.2]
// The evening glow stands behind the keep, a little left of the middle.
const glow = [-0.17, 0.1, -1]
const heaven = `
 float h=max(d.y,0.);
 float near=max(0.,dot(d,toward));
 vec3 high=vec3(.16,.24,.52),mid=vec3(.95,.5,.44),low=vec3(2.1,1.05,.42);
 c=mix(low,mid,smoothstep(.02,.24,h));c=mix(c,high,smoothstep(.12,.6,h));
 c+=vec3(2.8,1.5,.5)*pow(near,40.)*.9+vec3(.8,.34,.12)*pow(near,4.)*.55;
 // Long clouds, lit from below.
 vec2 p=d.xz/(h+.16);
 float n=fbm(p*vec2(.55,1.5)+vec2(clock*.006,0.));
 float m=fbm(p*vec2(1.3,3.4)+n*2.+vec2(clock*.009,3.));
 float cloud=smoothstep(.42,.74,n*.62+m*.42)*smoothstep(.02,.13,h);
 vec3 lit=mix(vec3(2.1,.82,.36),vec3(.62,.42,.54),smoothstep(.1,.5,h));
 c=mix(c,mix(lit,vec3(.24,.2,.34),smoothstep(.42,.8,m)),cloud*.85);
 // Wooded hills beyond the walls, one behind the other.
 float a=atan(d.x,-d.z);
 for(int i=0;i<3;i++){
  float k=float(i);
  float ridge=.062-.016*k+.05*(fbm(vec2(a*(2.2+k)+4.+k*9.,1.))-.5)+.012*noise(vec2(a*(70.+30.*k),k));
  vec3 hill=mix(vec3(.8,.42,.3),vec3(.24,.16,.17),k*.42)+gleam*pow(near,3.)*(1.1-.35*k);
  c=mix(c,hill,smoothstep(.003,-.003,d.y-ridge));
 }`
// A torn banner of the old lords of the keep.
function cloth() {
  const c = document.createElement('canvas')
  c.width = 256
  c.height = 512
  const g = c.getContext('2d')
  const random = (i) => Math.abs((Math.sin(i * 127.1) * 43758.5) % 1)
  g.fillStyle = '#7c2622'
  g.fillRect(0, 0, 256, 512)
  // Folds and faded weave.
  for (let i = 0; i < 90; i++) {
    g.fillStyle = i % 2 ? 'rgba(40,8,14,.10)' : 'rgba(214,120,84,.07)'
    g.fillRect(random(i) * 256, 0, 4 + random(i + 9) * 26, 512)
  }
  g.strokeStyle = '#c19a55'
  g.lineWidth = 9
  g.strokeRect(20, 22, 216, 520)
  g.lineWidth = 3
  g.strokeRect(33, 35, 190, 500)
  // A keep with a thorn branch across it.
  g.fillStyle = '#d8c59a'
  g.beginPath()
  g.moveTo(84, 290)
  for (const [x, y] of [[92, 180], [84, 180], [84, 150], [102, 150], [102, 164], [118, 164], [118, 150], [138, 150], [138, 164], [154, 164], [154, 150], [172, 150], [172, 180], [164, 180], [172, 290], [142, 290], [142, 252], [128, 236], [114, 252], [114, 290]])
    g.lineTo(x, y)
  g.fill()
  g.strokeStyle = '#3c1417'
  g.lineWidth = 8
  g.beginPath()
  g.moveTo(62, 270)
  g.bezierCurveTo(110, 180, 130, 290, 196, 172)
  g.stroke()
  // Rain stains, then rips from the bottom up.
  for (let i = 0; i < 140; i++) {
    g.fillStyle = `rgba(${i % 3 ? '30,14,12' : '190,150,110'},${0.03 + random(i) * 0.07})`
    g.beginPath()
    g.ellipse(random(i + 3) * 256, random(i + 5) * 512, 6 + random(i + 7) * 34, 16 + random(i + 8) * 60, 0, 0, 7)
    g.fill()
  }
  g.globalCompositeOperation = 'destination-out'
  g.beginPath()
  g.moveTo(0, 512)
  for (let i = 0; i <= 32; i++)
    g.lineTo(i * 8, 512 - 24 - 90 * random(i + 40) * random(i + 90) - 60 * Math.abs(Math.sin(i * 0.41)))
  g.lineTo(256, 512)
  g.fill()
  for (const [x, y, w, h] of [[60, 330, 7, 90], [190, 80, 6, 60], [150, 380, 9, 120]]) {
    g.beginPath()
    g.ellipse(x, y, w, h / 2, 0.08, 0, 7)
    g.fill()
  }
  const map = new T.CanvasTexture(c)
  map.colorSpace = T.SRGBColorSpace
  map.anisotropy = 4
  return map
}
function banner() {
  const geometry = new T.PlaneGeometry(0.82, 1.75, 10, 24)
  geometry.translate(0, -0.875, 0)
  const mat = new T.MeshStandardMaterial({ map: cloth(), alphaTest: 0.5, side: T.DoubleSide, roughness: 0.95 })
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.clock = clock
    shader.vertexShader =
      'uniform float clock;\n' +
      shader.vertexShader
        .replace(
          '#include <beginnormal_vertex>',
          `float down=-position.y;float phase=position.x*4.+down*2.6-clock*1.5;
 vec3 objectNormal=normalize(vec3(-.32*cos(phase)*down-.5*cos(position.x*21.)*.35,.12*sin(phase),1.));`,
        )
        .replace(
          '#include <begin_vertex>',
          'vec3 transformed=position+vec3(0.,0.,.07*sin(phase)*down+.05*down+.012*sin(position.x*21.));',
        )
  }
  const mesh = new T.Mesh(geometry, mat)
  mesh.castShadow = mesh.receiveShadow = true
  return mesh
}
// Rooks circle the keep. Two triangles a wing are enough at that distance.
function rooks() {
  const geometry = new T.BufferGeometry()
  const shape = [0, 0, 0.16, 0, 0, -0.12, 0.42, 0, 0.02, 0.42, 0, 0.02, 0, 0, -0.12, 0.3, 0, -0.1]
  const at = [], bird = []
  for (let i = 0; i < 9; i++)
    for (const k of [-1, 1])
      for (let j = 0; j < 18; j += 3) {
        at.push(shape[j] * k, shape[j + 1], shape[j + 2])
        bird.push(i)
      }
  geometry.setAttribute('position', new T.Float32BufferAttribute(at, 3))
  geometry.setAttribute('bird', new T.Float32BufferAttribute(bird, 1))
  const mesh = new T.Mesh(
    geometry,
    new T.ShaderMaterial({
      side: T.DoubleSide,
      uniforms: { clock },
      vertexShader: `attribute float bird;uniform float clock;
 void main(){
  float a=clock*(.16+.02*mod(bird,3.))+bird*.83;
  float r=4.5+mod(bird*2.7,4.);
  vec3 c=vec3(-3.+cos(a)*r*1.7,11.5+sin(a*2.3+bird)*1.1+mod(bird*1.7,3.),-23.+sin(a)*r);
  vec3 f=normalize(vec3(-sin(a)*1.7,0.,cos(a)));
  vec3 s=vec3(f.z,0.,-f.x);
  float beat=sin(clock*7.+bird*2.)*smoothstep(-.3,.5,sin(clock*.7+bird));
  vec3 p=c+s*position.x+f*position.z+vec3(0.,abs(position.x)*(.12+.75*beat),0.);
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
 }`,
      fragmentShader: `void main(){gl_FragColor=vec4(.11,.075,.085,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`,
    }),
  )
  mesh.frustumCulled = false
  return mesh
}
const made = () =>
  setting('areas/3', (p) => {
    const { map: moss } = p.soil.material
    const stone = (about) => painted(p.floor.material, { over: moss, overTint: 0xaecb7c, ...about })
    const rock = stone({ vary: [0.7, 1.2], worn: 0.75, overTop: 0.35, overAll: -0.02 })
    const paint = {
      floor: stone({ vary: [0.6, 1.05], worn: 0.6, overTop: 0.0, overSize: 0.45, tint: 0xf0ece6 }),
      soil: painted(p.soil.material, { vary: [0.9, 0.9], tint: 0xc3c78c, relief: 1.2 }),
      walls: rock,
      rubble: rock,
      keep: rock,
      core: stone({ tint: 0x6b6258, vary: [1, 1] }),
      briar: painted(p.briar.material, { vary: [0.75, 1.15], worn: 0.7, wornTint: 0xe8b08c, over: moss, overTint: 0x9aa65c, overTop: 0.42, overAll: -0.1, overSize: 0.7 }),
      thorns: painted(p.briar.material, { tint: 0xf2c9a4, worn: 1, relief: 0.4, vary: [1, 1.25], rough: 0.6 }),
      iron: painted(p.briar.material, { tint: 0x6d6a70, rough: 0.6, metal: 0.55, relief: 0.6 }),
    }
    paint.camp = rock
    paint.campiron = paint.iron
    paint.campcloth = stone({ tint: 0xc9a27c, relief: 0.35, overAll: -1, worn: 0.35, vary: [0.55, 1.2], rough: 0.95 })
    paint.campwood = painted(p.briar.material, { vary: [0.8, 1.1], over: p.floor.material.map, overTint: 0x2b2522, overTop: 0 })
    const still = new T.Group()
    const camp = []
    for (const [name, mat] of Object.entries(paint)) {
      const mesh = p[name]
      mesh.material = mat
      mesh.receiveShadow = true
      // Thorns are thinner than a point of the small shadow maps of phones.
      mesh.castShadow = !['floor', 'soil', 'keep', handheld && 'thorns'].includes(name)
      if (name.startsWith('camp')) camp.push(mesh)
      else still.add(mesh)
    }
    const green = plant(0x20371f, 0x74934a, { sway: 0.035, sky: 0xd6d0e6, sun })
    const blade = plant(0x304420, 0xa3ab56, { sway: 0.09, sky: 0xe0d6e0, through: 0.5, sun })
    const bloom = plant(0x6d1420, 0xd2564e, { sway: 0.02, sky: 0xf0d6dc, sun })
    const fallen = plant(0x7a2026, 0xc8694c, { sway: 0, sky: 0xf0d6dc, sun })
    const leaves = scatter(p.at_leaves, p.sprig, green)
    leaves.castShadow = true
    still.add(
      leaves,
      scatter(p.at_grass, p.tuft, blade, 1.05),
      scatter(p.at_blooms, p.rose, bloom),
      scatter(p.at_petals, p.rose, fallen, 0.34),
      sky(heaven),
      rooks(),
      motes({ count: 90, box: [-7, 0.1, -6, 14, 4.5, 11], wind: [0.16, 0.05, 0.06], size: 0.026, tint: [0xffd9a0, 1.5], glow: true }),
      motes({ count: 26, box: [-8, 0, -6, 16, 4.6, 10], wind: [0.5, -0.28, 0.12], size: 0.075, tint: [0x9c4a30, 0.8], flutter: 0.45, soft: 0.25 }),
      shaft([-9.5, 7.5, -3.6], [1.5, -0.4, -5.6], 1.9, 0xffb871, 0.1, 1.7),
      shaft([-9, 7, -1.6], [0.5, -0.4, -3.4], 1.2, 0xffb871, 0.08, 1.8),
    )
    put(still, banner(), 1.72, 3.02, -6.78)
    camp.push(sparks())
    return { still, camp, mirror: reflections({ top: 0x5a668c, side: 0xc08a68, floor: 0x3a3522, lamps: [[-0.8, 0.45, 0.25, 0xffc080, 14, 0.4], [-0.5, 0.15, -1, 0xff9a50, 4, 0.7]] }) }
  })
const sparks = () => motes({ count: 26, box: [-0.5, 0.35, -0.35, 1, 2.1, 1], wind: [0.06, 0.62, 0], size: 0.022, tint: [0xff9a3c, 3], glow: true, flutter: 0.12 })
export function build() {
  const { still, mirror } = made()
  begin({
    mirror,
    fog: 0xa87c6c,
    density: 0.025,
    sun,
    shine: 0xffd09c,
    power: 5.4,
    sky: 0xaab4e6,
    ground: 0x6b5a3a,
    fill: 1.5,
    back: [0xff9c6a, 1.5, [3, 4, -7]],
    gleam: 0x7a3a14,
    toward: glow,
    box: 10,
  })
  view.look = { exposure: 1.12, vignette: 0.75, saturation: 1.04 }
  stage.add(still)
}
export function camp(root) {
  return hearth(root, made().camp)
}
