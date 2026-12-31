// The picture pipeline: HDR scene, occlusion, bloom, tone mapping and grade.
import * as T from './assets/engine.js'
// Pixels is the most the scene renders at. Samples is multisampling, which SMAA
// replaces on the lower levels. Occlusion and bloom are fractions of the scene size.
const levels = {
  low: { ratio: 1, pixels: 1e6, samples: 0, smooth: false, shadow: 1024, occlusion: 0, bloom: 0.25 },
  medium: { ratio: 1.25, pixels: 2.2e6, samples: 0, smooth: true, shadow: 2048, occlusion: 0.5, bloom: 0.5 },
  high: { ratio: 2, pixels: 4.2e6, samples: 4, smooth: false, shadow: 4096, occlusion: 1, bloom: 0.5 },
}
const order = ['high', 'medium', 'low']
const key = 'ember-exchange-graphics'
export const choices = ['auto', 'low', 'medium', 'high']
// The player's choice, and the level in use. They differ only on automatic.
export const graphics = { choice: 'auto', level: 'high' }
try {
  const saved = localStorage.getItem(key)
  if (choices.includes(saved)) graphics.choice = saved
} catch {}
// How a scene is developed. Scenes may change the values through view.look.
export const neutral = {
  exposure: 1,
  bloom: 1,
  saturation: 1,
  contrast: 1,
  vignette: 1,
}
const quad = new T.Mesh(new T.PlaneGeometry(2, 2))
quad.frustumCulled = false
const flat = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1)
const screen = `varying vec2 at;void main(){at=uv;gl_Position=vec4(position.xy,0.,1.);}`
const shader = (uniforms, fragmentShader) =>
  new T.ShaderMaterial({
    uniforms: Object.fromEntries(
      Object.entries(uniforms).map(([k, value]) => [k, { value }]),
    ),
    vertexShader: screen,
    fragmentShader: 'varying vec2 at;\n' + fragmentShader,
    depthTest: false,
    depthWrite: false,
    toneMapped: false,
  })
// Shadows spread with the distance to whatever casts them. A few samples find the
// casters, then a spiral of samples, turned at every pixel, blurs the edge. Samples
// follow the slope of the surface, or tilted cloth and roofs would shade themselves.
// The small maps of the low level get a third of the samples.
function softenShadows() {
  const chunk = T.ShaderChunk.shadowmap_pars_fragment
  const from = chunk.indexOf('#elif defined( SHADOWMAP_TYPE_PCF_SOFT )')
  const to = chunk.indexOf('#elif defined( SHADOWMAP_TYPE_VSM )')
  const test = 'bool inFrustum = shadowCoord.x'
  if (from < 0 || to < 0 || !chunk.includes(test)) return
  T.ShaderChunk.shadowmap_pars_fragment =
    chunk.slice(0, from).replace(
      test,
      `vec3 across = dFdx( shadowCoord.xyz ), down = dFdy( shadowCoord.xyz );
      float area = across.x * down.y - across.y * down.x;
      vec2 slope = abs( area ) < 1e-12 ? vec2( 0.0 ) : vec2( down.y * across.z - across.y * down.z, across.x * down.z - down.x * across.z ) / area;
      slope = clamp( slope, -1.6, 1.6 );
      ` + test,
    ) +
    `#elif defined( SHADOWMAP_TYPE_PCF_SOFT )
      float spin = 6.2831853 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
      bool brief = shadowMapSize.x < 1500.0;
      float reach = 0.011 * shadowRadius, nearest = 0.0, found = 0.0;
      for ( int i = 0; i < 8; i ++ ) {
        if ( brief && i > 3 ) break;
        float a = float( i ) * 2.3999632 + spin;
        vec2 off = sqrt( ( float( i ) + 0.5 ) / 8.0 ) * reach * vec2( cos( a ), sin( a ) );
        float depth = unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + off ) );
        if ( depth < shadowCoord.z + min( 0.0, dot( off, slope ) ) - 0.001 ) { nearest += depth; found += 1.0; }
      }
      if ( found > 0.0 ) {
        float wide = clamp( ( shadowCoord.z - nearest / found ) * 0.12 * shadowRadius, 1.6 / shadowMapSize.x, reach );
        float count = brief ? 6.0 : 18.0;
        shadow = 0.0;
        for ( int i = 0; i < 18; i ++ ) {
          if ( brief && i > 5 ) break;
          float a = float( i ) * 2.3999632 + spin;
          vec2 off = sqrt( ( float( i ) + 0.5 ) / count ) * wide * vec2( cos( a ), sin( a ) );
          shadow += texture2DCompare( shadowMap, shadowCoord.xy + off, shadowCoord.z + min( 0.0, dot( off, slope ) ) );
        }
        shadow /= count;
      }
    ` +
    chunk.slice(to)
}
softenShadows()
export let renderer
let scene,
  occlusion,
  smooth,
  finished,
  halves = [],
  environments = new Map()
const width = () => Math.max(1, renderer.domElement.width)
const height = () => Math.max(1, renderer.domElement.height)
const texel = new T.Vector2()
const shrink = shader(
  { map: null, texel, first: false, knee: 1 },
  `uniform sampler2D map;uniform vec2 texel;uniform bool first;
 vec3 tap(float x,float y){
  vec3 c=min(texture2D(map,at+texel*vec2(x,y)).rgb,vec3(24.));
  // Only light above 1 blooms. Weighing by brightness stops lone pixels flickering.
  if(first){float l=max(c.r,max(c.g,c.b));c*=max(0.,l-1.)/max(l,.001);c/=1.+.12*l;}
  return c;
 }
 void main(){
  vec3 c=tap(0.,0.)*.125;
  c+=(tap(-2.,-2.)+tap(2.,-2.)+tap(-2.,2.)+tap(2.,2.))*.03125;
  c+=(tap(-2.,0.)+tap(2.,0.)+tap(0.,-2.)+tap(0.,2.))*.0625;
  c+=(tap(-1.,-1.)+tap(1.,-1.)+tap(-1.,1.)+tap(1.,1.))*.125;
  gl_FragColor=vec4(c,1.);
 }`,
)
const spread = shader(
  { map: null, texel, gain: 1 },
  `uniform sampler2D map;uniform vec2 texel;uniform float gain;
 void main(){
  vec3 c=texture2D(map,at).rgb*4.;
  c+=2.*(texture2D(map,at+texel*vec2(1.,0.)).rgb+texture2D(map,at-texel*vec2(1.,0.)).rgb+texture2D(map,at+texel*vec2(0.,1.)).rgb+texture2D(map,at-texel*vec2(0.,1.)).rgb);
  c+=texture2D(map,at+texel).rgb+texture2D(map,at-texel).rgb+texture2D(map,at+texel*vec2(1.,-1.)).rgb+texture2D(map,at+texel*vec2(-1.,1.)).rgb;
  gl_FragColor=vec4(c*gain/16.,1.);
 }`,
)
spread.blending = T.AdditiveBlending
spread.transparent = true
// AgX keeps fire and magic from clipping to flat color. The grade then restores the
// richness of paint: warm lights, slightly cool shadows, soft dark corners.
const finish = shader(
  {
    map: null,
    shade: null,
    bloom: null,
    shaded: 0,
    exposure: 1,
    glow: 1,
    saturation: 1,
    contrast: 1,
    vignette: 1,
    aspect: 1,
    toneMappingExposure: 1,
  },
  `uniform sampler2D map,shade,bloom;uniform float shaded,exposure,glow,saturation,contrast,vignette,aspect;
 #define saturate(a) clamp(a,0.,1.)
 #include <tonemapping_pars_fragment>
 void main(){
  vec3 c=texture2D(map,at).rgb;
  float ao=mix(1.,texture2D(shade,at).r,shaded);
  // Bright surfaces such as flames take no occlusion.
  c*=mix(ao,1.,smoothstep(.8,2.4,max(c.r,max(c.g,c.b))));
  c+=texture2D(bloom,at).rgb*glow;
  vec2 d=(at-.5)*vec2(mix(1.,aspect,.45),1.);
  c*=exposure*mix(1.,1.-smoothstep(.32,1.02,length(d)),.62*vignette);
  c=AgXToneMapping(c);
  float l=dot(c,vec3(.2126,.7152,.0722));
  c=max(vec3(0.),mix(vec3(l),c,1.34*saturation));
  c=pow(c,vec3(1.36*contrast))*1.22;
  c*=mix(vec3(.94,.985,1.07),vec3(1.035,1.,.955),smoothstep(.02,.5,l));
  c=mix(c*12.92,1.055*pow(max(c,vec3(.0031308)),vec3(1./2.4))-.055,step(.0031308,c));
  // A trace of noise keeps dark gradients free of bands.
  c+=(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.;
  gl_FragColor=vec4(c,1.);
 }`,
)
function pass(material, target) {
  quad.material = material
  renderer.setRenderTarget(target)
  renderer.render(quad, flat)
}
const target = (w, h, options) =>
  new T.WebGLRenderTarget(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)), {
    type: T.HalfFloatType,
    ...options,
  })
// Everything that is see-through or cut out stays out of the occlusion pass.
class Occlusion extends T.GTAOPass {
  _overrideVisibility() {
    this.scene.traverse((o) => {
      const m = o.material
      if (!o.visible || !m) return
      if (o.isMesh && !m.transparent && !m.alphaTest && !o.userData.airy) return
      o.visible = false
      this._visibilityCache.push(o)
    })
  }
  _restoreVisibility() {
    for (const o of this._visibilityCache) o.visible = true
    this._visibilityCache.length = 0
  }
}
let scale = 1
export function resize() {
  const level = levels[graphics.level]
  const ratio = Math.min(
    level.ratio,
    devicePixelRatio,
    Math.sqrt(level.pixels / (innerWidth * innerHeight)),
  )
  renderer.setPixelRatio(ratio * scale)
  renderer.setSize(innerWidth, innerHeight, false)
  for (const t of [scene, finished, ...halves]) t?.dispose()
  const w = width(),
    h = height()
  scene = target(w, h, { samples: level.samples })
  finished = level.smooth
    ? target(w, h, { type: T.UnsignedByteType, depthBuffer: false })
    : null
  halves = []
  for (let s = level.bloom; halves.length < 6 && h * s > 8; s /= 2)
    halves.push(target(w * s, h * s, { depthBuffer: false }))
  occlusion?.setSize(
    Math.max(1, Math.round(w * (level.occlusion || 0.1))),
    Math.max(1, Math.round(h * (level.occlusion || 0.1))),
  )
  if (level.smooth) {
    smooth ||= new T.SMAAPass(w, h)
    smooth.renderToScreen = true
    smooth.setSize(w, h)
  }
}
const watchers = []
// Calls back with the size of shadow maps now and after every change of level.
export const onLevel = (f) => watchers.push(f)
export const shadowSize = () => levels[graphics.level].shadow
function apply(level) {
  graphics.level = level
  resize()
  for (const f of watchers) f()
}
export function setGraphics(choice) {
  graphics.choice = choice
  try {
    localStorage.setItem(key, choice)
  } catch {}
  if (!renderer) return
  scale = 1
  rest()
  apply(choice === 'auto' ? starting() : choice)
}
// Browsers without a graphics card draw on the processor. They start at the bottom.
function starting() {
  const gl = renderer.getContext()
  const info = gl.getExtension('WEBGL_debug_renderer_info')
  const name = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : ''
  return /swiftshader|llvmpipe|software|basic render/i.test(name) ? 'low' : 'high'
}
let settle = 0,
  spent = 0,
  strikes = 0,
  times = []
// On automatic, slow frames lower the level first and the resolution after that. It
// never goes up again by itself, so the picture cannot flicker between levels. Changing
// scenes and hidden tabs do not count.
export const rest = (ms = 1200) => {
  settle = performance.now() + ms
  spent = strikes = times.length = 0
}
export function pace(ms, elapsed) {
  if (graphics.choice !== 'auto' || document.hidden || ms < settle) return
  spent += elapsed
  times.push(elapsed)
  if (spent < 800 || times.length < 5) return
  // The middle one of about a second of frames, so that a single hitch changes nothing.
  const usual = times.sort((a, b) => a - b)[times.length >> 1]
  spent = times.length = 0
  const limit = graphics.level === 'high' ? 24 : graphics.level === 'medium' ? 30 : 50
  const crawling = usual > limit * 2.5
  strikes = usual > limit ? strikes + 1 : 0
  if (strikes < 2 && !crawling) return
  rest()
  const next = crawling ? 'low' : order[order.indexOf(graphics.level) + 1]
  if (next && next !== graphics.level) apply(next)
  else if (scale > 0.61) {
    scale *= 0.77
    resize()
  }
}
export function createRenderer(canvas) {
  renderer = new T.WebGLRenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
  })
  // Asking for errors makes the page wait for every shader, so only tools/shoot.mjs does.
  renderer.debug.checkShaderErrors = location.hostname === '127.0.0.1'
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  // Draw asks for new shadows once a frame. The scene is drawn more often than that.
  renderer.shadowMap.autoUpdate = false
  // The chain below does its own tone mapping. This one serves portraits.
  renderer.toneMapping = T.AgXToneMapping
  renderer.toneMappingExposure = 1.45
  graphics.level = graphics.choice === 'auto' ? starting() : graphics.choice
  resize()
  return renderer
}
// The material a mesh casts its shadow with. Meshes with bones get one of their own,
// because a material that serves both kinds looks for its shader again at each turn.
const sides = [T.BackSide, T.FrontSide, T.DoubleSide]
const casters = new Map(),
  cuts = new WeakMap()
function caster(o) {
  const { material, isSkinnedMesh, customDepthMaterial } = o
  const side = material.shadowSide ?? sides[material.side],
    cut = material.alphaToCoverage ? 0.5 : material.alphaTest
  // Cut-out materials each have a picture, so they cannot share.
  const [store, key] = cut ? [cuts, material] : [casters, side + ' ' + !!isSkinnedMesh]
  if (!customDepthMaterial && !store.has(key))
    store.set(key, new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }))
  const shade = customDepthMaterial || store.get(key)
  if (isSkinnedMesh) o.customDepthMaterial = shade
  return Object.assign(shade, { side, map: cut ? material.map : null, alphaTest: cut })
}
const solid = (o) => {
  const m = o.material
  return o.isMesh && !m.transparent && !m.alphaTest && !o.userData.airy
}
// Compiles everything that drawing a new scene takes, without holding up the page. A
// shader that is used before it is ready stops everything until it is.
export function prime(stage, camera) {
  const worn = new Map()
  stage.traverse((o) => o.material && worn.set(o, o.material))
  // Compiles the scene as one of the passes draws it. Meshes without a material are
  // passed over.
  const compile = (choose) => {
    const picks = [...worn.keys()].map((o) => [o, choose(o) || null])
    for (const [o, material] of picks) o.material = material
    renderer.compile(stage, camera)
    for (const [o, material] of worn) o.material = material
  }
  const { fog } = stage
  const passes = [shrink, spread]
  // Shaders differ between a target and the screen.
  renderer.setRenderTarget(scene)
  // What takes neither light nor fog keeps its shader from the last scene.
  compile(({ material: m }) =>
    (m.isMeshStandardMaterial || m.lights || m.fog || !renderer.properties.get(m).currentProgram) && m)
  if (levels[graphics.level].occlusion) {
    const { normalMaterial, gtaoMaterial, pdMaterial } = shading(stage, camera)
    compile((o) => solid(o) && normalMaterial)
    passes.push(gtaoMaterial, pdMaterial)
  }
  stage.fog = null
  compile((o) => o.isMesh && o.castShadow && caster(o))
  stage.fog = fog
  for (const material of passes) {
    quad.material = material
    renderer.compile(quad, flat)
  }
  renderer.setRenderTarget(finished)
  quad.material = finish
  renderer.compile(quad, flat)
  renderer.setRenderTarget(null)
  const textures = new Set([...worn.values()].flatMap(images))
  // A lost graphics card never finishes, so there is an end to waiting.
  const end = performance.now() + 15000
  return new Promise((done) => {
    // Textures go over in small portions in the meantime.
    const look = () => {
      const from = performance.now()
      for (const texture of textures) {
        if (performance.now() - from > 6) break
        renderer.initTexture(texture)
        textures.delete(texture)
      }
      if ((!textures.size && compiled()) || from > end) done()
      else setTimeout(look, 4)
    }
    look()
  })
}
export const compiled = () => renderer.info.programs.every((p) => p.isReady())
const images = (material) =>
  [...Object.values(material), ...Object.values(material.uniforms ?? {}).map((u) => u.value)].filter(
    (t) => t?.isTexture && !t.isRenderTargetTexture && t.image,
  )
function shading(stage, camera) {
  if (occlusion) return occlusion
  const { occlusion: size } = levels[graphics.level]
  occlusion = new Occlusion(stage, camera, 4, 4)
  occlusion.output = T.GTAOPass.OUTPUT.Off
  // Cloth has no back, so without this the wall behind it would show through.
  occlusion.normalMaterial.side = T.DoubleSide
  occlusion.updateGtaoMaterial({
    radius: 0.42,
    distanceExponent: 1.4,
    thickness: 0.8,
    scale: 1.25,
    samples: 16,
  })
  occlusion.updatePdMaterial({ radius: 6, samples: 12, rings: 2 })
  occlusion.setSize(
    Math.max(1, Math.round(width() * size)),
    Math.max(1, Math.round(height() * size)),
  )
  return occlusion
}
// Surfaces that need a picture of the scene before it is drawn. Drawn from within, they
// would make every material look for its shader twice.
export const mirrors = []
// Keeps meshes with bones together, for the reason given above.
const grouped = (a, b) =>
  (a.object.isSkinnedMesh ? 1 : 0) - (b.object.isSkinnedMesh ? 1 : 0) || a.z - b.z || a.id - b.id
// Draws the stage again within a frame. Nothing has moved, so matrices and bones stay as
// they are. The renderer uploads bones once for each frame number.
function again(stage, render) {
  stage.matrixWorldAutoUpdate = false
  renderer.info.render.frame--
  render()
  stage.matrixWorldAutoUpdate = true
}
export function draw(stage, camera, look = {}) {
  const level = levels[graphics.level]
  look = { ...neutral, ...look }
  renderer.shadowMap.needsUpdate = true
  const { frame } = renderer.info.render
  for (const o of mirrors) if (o.parent === stage) o.reflect(renderer, stage, camera)
  renderer.setRenderTarget(scene)
  const main = () => renderer.render(stage, camera)
  if (renderer.info.render.frame === frame) main()
  else again(stage, main)
  if (level.occlusion) {
    shading(stage, camera)
    occlusion.scene = stage
    occlusion.camera = camera
    renderer.setOpaqueSort(grouped)
    again(stage, () => occlusion.render(renderer, null, scene))
    renderer.setOpaqueSort(null)
  }
  halves.forEach((half, i) => {
    const from = i ? halves[i - 1] : scene
    shrink.uniforms.map.value = from.texture
    shrink.uniforms.first.value = !i
    // The first step may cover four pixels, so it samples wider.
    texel.set(1 / from.width, 1 / from.height).multiplyScalar(i ? 1 : 0.5 / level.bloom)
    pass(shrink, half)
  })
  renderer.autoClear = false
  for (let i = halves.length - 1; i > 0; i--) {
    spread.uniforms.map.value = halves[i].texture
    spread.uniforms.gain.value = 0.92
    texel.set(1 / halves[i].width, 1 / halves[i].height)
    pass(spread, halves[i - 1])
  }
  const u = finish.uniforms
  u.map.value = scene.texture
  u.bloom.value = halves[0].texture
  u.shade.value = occlusion?.gtaoMap ?? null
  u.shaded.value = level.occlusion ? 0.85 : 0
  u.exposure.value = 1.42 * look.exposure
  u.glow.value = 0.16 * look.bloom
  u.saturation.value = look.saturation
  u.contrast.value = look.contrast
  u.vignette.value = look.vignette
  u.aspect.value = width() / height()
  pass(finish, finished)
  if (finished) smooth.render(renderer, null, finished)
  renderer.autoClear = true
  renderer.setRenderTarget(null)
}
// What metal and glass reflect: a soft room or sky with a few lamps in it. Lamps
// are [x, y, z, color, power, size], in directions from the middle of the scene.
const surroundings = {
  hall: {
    top: 0x2a1c14, side: 0x4a2f1f, floor: 0x2e1710,
    lamps: [[-0.8, 0.5, 0.7, 0xffc07a, 9, 0.16], [0.9, 0.4, 0.6, 0xffb066, 7, 0.14], [0, 0.9, 0.5, 0xffe2b8, 5, 0.3], [0.1, 0.35, -1, 0x7fa6dd, 2.4, 0.3]],
  },
  forge: {
    top: 0x23263a, side: 0x3c3a4c, floor: 0x241a1c,
    lamps: [[0, 0.3, -1, 0x7fb6ff, 6, 0.3], [-1, 0.4, 0.4, 0xffa256, 8, 0.16], [1, 0.4, 0.4, 0xffa256, 8, 0.16], [0, 0.9, 0.6, 0xffdcae, 4, 0.3]],
  },
  arcane: {
    top: 0x2a2140, side: 0x3d3350, floor: 0x231724,
    lamps: [[0, 0.3, -1, 0xb58cff, 6, 0.3], [-1, 0.4, 0.4, 0xffb070, 7, 0.16], [1, 0.4, 0.4, 0xffb070, 7, 0.16], [0, 0.9, 0.6, 0xe9d8ff, 4, 0.3]],
  },
  day: {
    top: 0x5f9be0, side: 0xcfe2ec, floor: 0x6e7a45,
    lamps: [[-0.7, 0.8, 0.5, 0xfff0cf, 26, 0.1], [0.8, 0.5, -0.6, 0xffffff, 1.6, 0.5]],
  },
  night: {
    top: 0x141c38, side: 0x2a3152, floor: 0x1c1a22,
    lamps: [[0, 0.1, -1, 0x58c8ff, 4, 0.3], [-0.8, 0.7, 0.5, 0xcfd9ff, 5, 0.16], [0.9, 0.1, 0.5, 0xff9a50, 3, 0.16]],
  },
}
// Returns the texture for stage.environment. Takes a name from the list above or a
// description of the same form.
export function surround(kind) {
  const about = typeof kind === 'string' ? surroundings[kind] : kind
  const id = typeof kind === 'string' ? kind : JSON.stringify(kind)
  if (environments.has(id)) return environments.get(id)
  const color = (c) => new T.Color(c)
  const dome = new T.Mesh(
    new T.SphereGeometry(10, 48, 32),
    new T.ShaderMaterial({
      side: T.BackSide,
      uniforms: {
        top: { value: color(about.top) },
        side: { value: color(about.side) },
        ground: { value: color(about.floor) },
        lamp: { value: about.lamps.map(([x, y, z, , , size]) => {
          const v = new T.Vector3(x, y, z).normalize()
          return new T.Vector4(v.x, v.y, v.z, size)
        }) },
        shine: { value: about.lamps.map(([, , , c, power]) => color(c).multiplyScalar(power)) },
      },
      vertexShader: `varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `varying vec3 p;uniform vec3 top,side,ground;uniform vec4 lamp[${about.lamps.length}];uniform vec3 shine[${about.lamps.length}];
 void main(){
  vec3 d=normalize(p);
  vec3 c=d.y>0.?mix(side,top,pow(d.y,.6)):mix(side*.7,ground,pow(-d.y,.4));
  for(int i=0;i<${about.lamps.length};i++)c+=shine[i]*smoothstep(lamp[i].w,lamp[i].w*.45,distance(d,lamp[i].xyz));
  gl_FragColor=vec4(c,1.);
 }`,
    }),
  )
  const room = new T.Scene().add(dome)
  const maker = new T.PMREMGenerator(renderer)
  const { texture } = maker.fromScene(room, 0.02, 0.1, 30)
  maker.dispose()
  dome.geometry.dispose()
  dome.material.dispose()
  environments.set(id, texture)
  return texture
}
