// The picture pipeline: HDR scene, occlusion, bloom, tone mapping and grade.
import * as T from './assets/engine.js'
import { handheld } from './device.js'
import { release } from './load.js'
import { governor, guess } from './pace.js'
// Pixels is the most the scene renders at. Samples is multisampling, which SMAA
// replaces on the lower levels. Occlusion and bloom are fractions of the scene size.
const desktop = {
  low: { ratio: 1, pixels: 1e6, samples: 0, smooth: false, shadow: 1024, occlusion: 0, bloom: 0.25 },
  medium: { ratio: 1.25, pixels: 2.2e6, samples: 0, smooth: true, shadow: 2048, occlusion: 0.5, bloom: 0.5 },
  high: { ratio: 2, pixels: 4.2e6, samples: 4, smooth: false, shadow: 4096, occlusion: 1, bloom: 0.5 },
}
// Phones draw in tiles that stay inside the chip. Reading and writing the memory outside
// is what costs time and heat there, and with it every pass over the whole screen.
// - Multisampling happens within the tile, so it is the cheapest way to smooth edges.
//   SMAA would be three more passes. Two samples are enough for the pixels of low.
// - Occlusion would draw every model a second time and read 28 texels a pixel. The baked
//   light of the places and the dark patches under people have to do.
// - Bloom begins at a quarter of the size on all levels and stops after a few steps.
// - Pixels are small on phones, so 2 for each point of the layout look sharp and 1.5
//   still look good. Part of that is drawn when a phone cannot keep up, see below.
// - Shadow maps take 8 bytes a texel: 8, 18 and 32 MB.
const small = {
  low: { ratio: 1.5, pixels: 0.75e6, samples: 2, smooth: false, shadow: 1024, occlusion: 0, bloom: 0.25, steps: 4 },
  medium: { ratio: 2, pixels: 1.2e6, samples: 4, smooth: false, shadow: 1536, occlusion: 0, bloom: 0.25, steps: 5 },
  high: { ratio: 2.5, pixels: 2.2e6, samples: 4, smooth: false, shadow: 2048, occlusion: 0, bloom: 0.25, steps: 5 },
}
const levels = handheld ? small : desktop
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
// The small maps of the low level get a third of the samples, and so do all phones, with
// a fixed count that their compilers can unroll.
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
${handheld ? '' : '      bool brief = shadowMapSize.x < 1500.0;\n'}      float reach = 0.011 * shadowRadius, nearest = 0.0, found = 0.0;
      for ( int i = 0; i < ${handheld ? 4 : 8}; i ++ ) {
        ${handheld ? '' : 'if ( brief && i > 3 ) break;'}
        float a = float( i ) * 2.3999632 + spin;
        vec2 off = sqrt( ( float( i ) + 0.5 ) / 8.0 ) * reach * vec2( cos( a ), sin( a ) );
        float depth = unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + off ) );
        if ( depth < shadowCoord.z + min( 0.0, dot( off, slope ) ) - 0.001 ) { nearest += depth; found += 1.0; }
      }
      if ( found > 0.0 ) {
        float wide = clamp( ( shadowCoord.z - nearest / found ) * 0.12 * shadowRadius, 1.6 / shadowMapSize.x, reach );
        float count = ${handheld ? '6.0' : 'brief ? 6.0 : 18.0'};
        shadow = 0.0;
        for ( int i = 0; i < ${handheld ? 6 : 18}; i ++ ) {
          ${handheld ? '' : 'if ( brief && i > 5 ) break;'}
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
// Phones draw the scene into a corner of its target. The size of that corner changes at
// no cost, while new targets would hold up the game. Used is the share of each side, and
// edge keeps filters from reading beyond it.
const used = new T.Vector2(1, 1),
  edge = new T.Vector2(1, 1)
const CORNER = handheld
  ? 'uniform vec2 used,edge;vec2 corner(vec2 p){return min(p*used,edge);}\n'
  : '#define corner(p) (p)\n'
const shrink = shader(
  { map: null, texel, first: false, knee: 1, used, edge },
  CORNER + `uniform sampler2D map;uniform vec2 texel;uniform bool first;
 vec3 tap(float x,float y){
  vec3 c=min(texture2D(map,corner(at+texel*vec2(x,y))).rgb,vec3(24.));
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
    used,
    edge,
  },
  CORNER + `uniform sampler2D map,shade,bloom;uniform float shaded,exposure,glow,saturation,contrast,vignette,aspect;
 #define saturate(a) clamp(a,0.,1.)
 #include <tonemapping_pars_fragment>
 void main(){
  vec3 c=texture2D(map,corner(at)).rgb;
${handheld ? '' : `  float ao=mix(1.,texture2D(shade,at).r,shaded);
  // Bright surfaces such as flames take no occlusion.
  c*=mix(ao,1.,smoothstep(.8,2.4,max(c.r,max(c.g,c.b))));
`}  c+=texture2D(bloom,at).rgb*glow;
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
// Half floats, or on phones 11 bits a channel in half the bytes. Nothing here needs the
// alpha channel, and the noise of the last pass hides the coarser steps.
let format = { type: T.HalfFloatType }
const target = (w, h, options) =>
  new T.WebGLRenderTarget(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)), {
    ...format,
    ...options,
  })
function compact() {
  const gl = renderer.getContext()
  gl.getExtension('EXT_color_buffer_float')
  const buffer = gl.createRenderbuffer(),
    frame = gl.createFramebuffer()
  gl.bindRenderbuffer(gl.RENDERBUFFER, buffer)
  gl.renderbufferStorageMultisample(gl.RENDERBUFFER, 4, gl.R11F_G11F_B10F, 4, 4)
  gl.bindFramebuffer(gl.FRAMEBUFFER, frame)
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, buffer)
  const fine = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE
  gl.bindFramebuffer(gl.FRAMEBUFFER, null)
  gl.bindRenderbuffer(gl.RENDERBUFFER, null)
  gl.deleteFramebuffer(frame)
  gl.deleteRenderbuffer(buffer)
  gl.getError()
  if (fine) format = { type: T.UnsignedInt101111Type, format: T.RGBFormat }
}
// Tells the chip that nobody will read the depth or the single samples of a target, so
// that they never leave the tile.
function discard(t) {
  const gl = renderer.getContext(),
    { __webglMultisampledFramebuffer: many, __webglFramebuffer: one } = renderer.properties.get(t)
  if (!many && !one) return
  renderer.state.bindFramebuffer(gl.FRAMEBUFFER, many || one)
  gl.invalidateFramebuffer(gl.FRAMEBUFFER, many ? [gl.DEPTH_ATTACHMENT, gl.COLOR_ATTACHMENT0] : [gl.DEPTH_ATTACHMENT])
}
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
const ratioOf = (level) =>
  Math.min(
    level.ratio,
    devicePixelRatio,
    Math.sqrt(level.pixels / (innerWidth * innerHeight)),
  )
// The size of the window that the targets were made for.
let made = { w: 0, h: 0 },
  waiting
// Phones report many sizes while they turn, and a new height whenever the bars of the
// browser slide or the keyboard opens. The page stretches the old picture meanwhile, and
// the camera already has the new shape, so nothing looks squeezed. A little stretching
// may stay for good.
export function resize() {
  if (!handheld || !scene) return allocate()
  clearTimeout(waiting)
  const typing = document.activeElement?.matches('input,textarea')
  const near = Math.abs(innerHeight / made.h - 1) < 0.2
  if (innerWidth === made.w && (near || typing)) return
  waiting = setTimeout(() => {
    allocate()
    rest()
  }, 180)
}
function allocate() {
  const level = levels[graphics.level]
  const ratio = ratioOf(level)
  made = { w: innerWidth, h: innerHeight }
  renderer.setPixelRatio(handheld ? ratio : ratio * scale)
  renderer.setSize(innerWidth, innerHeight, false)
  for (const t of [scene, finished, ...halves]) t?.dispose()
  const w = width(),
    h = height()
  scene = target(w, h, { samples: level.samples, resolveDepthBuffer: !handheld })
  overdue = true
  finished = level.smooth
    ? target(w, h, { type: T.UnsignedByteType, depthBuffer: false })
    : null
  halves = []
  for (let s = level.bloom; halves.length < (level.steps ?? 6) && h * s > 8; s /= 2)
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
  allocate()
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
  if (handheld) return plan()
  apply(choice === 'auto' ? starting() : choice)
}
// Browsers without a graphics card draw on the processor. They start at the bottom.
function chip() {
  const gl = renderer.getContext()
  const info = gl.getExtension('WEBGL_debug_renderer_info')
  return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : ''
}
const starting = () => (/swiftshader|llvmpipe|software|basic render/i.test(chip()) ? 'low' : 'high')
// Phones follow a list of steps instead. Most of them only draw a smaller part of the
// target, which costs nothing to change. A level the player chose keeps its resolution,
// and only the pace may drop to an even 30.
const found = key + '-found'
let steps,
  pilot,
  noted
function plan() {
  const auto = graphics.choice === 'auto'
  const all = auto
    ? Object.entries({ high: [1, 0.87], medium: [1, 0.9, 0.8], low: [1, 0.9, 0.8, 0.7, 0.6] }).flatMap(
        ([level, parts]) => parts.map((part) => ({ level, part })),
      )
    : [{ level: graphics.choice, part: 1 }]
  for (const step of all) step.load = (innerWidth * innerHeight * (ratioOf(levels[step.level]) * step.part) ** 2) / 1e6
  // On screens with few pixels a level may draw no more than the one below it.
  steps = all.filter((step, i) => all.slice(i + 1).every((next) => next.load < step.load))
  const last = steps.length - 1
  let at = Math.round(guess({ name: chip(), cores: navigator.hardwareConcurrency, memory: navigator.deviceMemory }) * last),
    calm = false
  // What held on the last visit is a better guess.
  try {
    const old = auto && JSON.parse(localStorage.getItem(found))
    const same = old ? steps.findIndex((step) => step.level === old.level && step.part === old.part) : -1
    if (same >= 0) (at = same), (calm = !!old.calm)
  } catch {}
  const floor = steps.findIndex((step) => step.level === 'low' && step.part <= 0.8)
  pilot = governor({ loads: steps.map((step) => step.load), at, calm, floor: floor < 0 ? last : floor })
  follow()
}
function follow() {
  const { level, part } = steps[pilot.state.at]
  scale = part
  if (level !== graphics.level || !scene) apply(level)
}
function drive(ms, idle) {
  if (graphics.choice === 'auto' && pilot.held() > 10000) {
    const { level, part } = steps[pilot.state.at]
    const now = JSON.stringify({ level, part, calm: pilot.state.calm })
    if (now !== noted)
      try {
        localStorage.setItem(found, (noted = now))
      } catch {}
  }
  if (idle) pilot.rest(ms)
  const drawing = pilot.tick(ms)
  follow()
  return drawing || idle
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
  pilot?.rest(performance.now(), ms)
  spent = strikes = times.length = 0
}
// Call at the start of every frame, with idle for frames that draw nothing. Says whether
// to draw this one, because phones leave some out to keep an even pace.
export function pace(ms, elapsed, idle) {
  if (handheld) return drive(ms, idle)
  tune(ms, elapsed)
  return true
}
function tune(ms, elapsed) {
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
  wrapShadows()
  if (handheld) {
    compact()
    plan()
    return renderer
  }
  graphics.level = graphics.choice === 'auto' ? starting() : graphics.choice
  resize()
  return renderer
}
// Models that are only there to cast shadows, for many others at once. See fold.js.
export const stencils = new Set()
// Adds to the renderer's own shadow pass, which comes after it has listed what to draw.
function wrapShadows() {
  const { shadowMap } = renderer,
    cast = shadowMap.render
  shadowMap.render = function (lights, ...rest) {
    const due = shadowMap.needsUpdate
    if (due) for (const o of stencils) o.visible = true
    cast.call(this, lights, ...rest)
    if (!due) return
    for (const o of stencils) o.visible = false
    if (!handheld) return
    const back = renderer.getRenderTarget()
    for (const { shadow } of lights) if (shadow.map) discard(shadow.map)
    renderer.setRenderTarget(back)
  }
}
// Phones take the graphics card away from pages in the background. The renderer sets
// itself up again when it comes back, and f has to build the scene anew.
export const lost = () => renderer.getContext().isContextLost()
export function onReturn(f) {
  const { domElement } = renderer
  domElement.addEventListener('webglcontextrestored', () => {
    environments.clear()
    occlusion?.dispose()
    occlusion = null
    casters.clear()
    wrapShadows()
    allocate()
    f()
  })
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
  // Folded models are never drawn themselves.
  const compile = (choose) => {
    const picks = [...worn.keys()].map((o) => [o, (!o.userData.folded && choose(o)) || null])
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
  const textures = new Set([...worn.values()].flatMap(images)),
    sent = [...textures]
  // Every step of anisotropy is another read on a slanted floor.
  if (handheld) for (const texture of sent) texture.anisotropy = Math.min(texture.anisotropy, 2)
  overdue = true
  let warm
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
      if (from > end || lost()) return done()
      if (textures.size || !compiled()) return setTimeout(look, 4)
      if (!handheld) return done()
      if (!warm) {
        warm = preview(stage, camera)
        for (const texture of sent) release(texture)
      }
      if (warm()) done()
      else setTimeout(look, 4)
    }
    look()
  })
}
// Buffers go to the graphics card when something is first drawn. This draws a few models
// at a time into a single pixel, so that the first frame of a scene has nothing left to do.
function preview(stage, camera) {
  const eye = camera.clone(),
    lamps = []
  eye.layers.set(7)
  stage.traverse((o) => o.isLight && lamps.push(o))
  // The number of lights is part of every shader.
  for (const o of lamps) o.layers.enable(7)
  const left = []
  stage.traverseVisible((o) => o.geometry && o.material && left.push(o))
  return () => {
    const some = left.splice(0, 8)
    for (const o of some) o.layers.enable(7)
    const { needsUpdate } = renderer.shadowMap
    renderer.shadowMap.needsUpdate = false
    scene.viewport.set(0, 0, 1, 1)
    renderer.setRenderTarget(scene)
    renderer.render(stage, eye)
    renderer.setRenderTarget(null)
    renderer.shadowMap.needsUpdate = needsUpdate
    for (const o of some) o.layers.disable(7)
    return !left.length
  }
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
// How much light so many steps of bloom add up to.
const light = (n) => (1 - 0.92 ** n) / 0.08
// Draws the stage again within a frame. Nothing has moved, so matrices and bones stay as
// they are. The renderer uploads bones once for each frame number.
function again(stage, render) {
  stage.matrixWorldAutoUpdate = false
  renderer.info.render.frame--
  render()
  stage.matrixWorldAutoUpdate = true
}
// Where people only breathe, phones renew shadows in every other frame.
let overdue = true,
  turn = 0
export function draw(stage, camera, look = {}, lively = true) {
  const level = levels[graphics.level]
  look = { ...neutral, ...look }
  renderer.shadowMap.needsUpdate = !handheld || lively || overdue || turn++ % 2 === 0
  overdue = false
  if (handheld) {
    const w = Math.max(1, Math.round(scene.width * scale)),
      h = Math.max(1, Math.round(scene.height * scale))
    scene.viewport.set(0, 0, w, h)
    used.set(w / scene.width, h / scene.height)
    edge.set((w - 0.5) / scene.width, (h - 0.5) / scene.height)
    // Portraits use the canvas in between, and may think of it in the size of the window.
    renderer.setViewport(0, 0, made.w, made.h)
  }
  const { frame } = renderer.info.render
  for (const o of mirrors) if (o.parent === stage) o.reflect(renderer, stage, camera)
  renderer.setRenderTarget(scene)
  const main = () => renderer.render(stage, camera)
  if (renderer.info.render.frame === frame) main()
  else again(stage, main)
  if (handheld) discard(scene)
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
    if (handheld && !i) texel.divide(used)
    else if (handheld) {
      used.set(1, 1)
      edge.set(1, 1)
    }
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
  if (handheld) {
    used.set(scene.viewport.z / scene.width, scene.viewport.w / scene.height)
    edge.set((scene.viewport.z - 0.5) / scene.width, (scene.viewport.w - 0.5) / scene.height)
    // Clearing first saves the chip from reading the last picture back into its tiles.
    renderer.autoClear = true
  }
  u.bloom.value = halves[0].texture
  u.shade.value = occlusion?.gtaoMap ?? null
  u.shaded.value = level.occlusion ? 0.85 : 0
  u.exposure.value = 1.42 * look.exposure
  // Every step adds its light, so fewer of them have to shine brighter.
  u.glow.value = 0.16 * look.bloom * (level.steps ? light(6) / light(halves.length) : 1)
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
  // A quarter of the memory is enough for lamps this soft.
  const { texture } = maker.fromScene(room, 0.02, 0.1, 30, { size: handheld ? 128 : 256 })
  maker.dispose()
  dome.geometry.dispose()
  dome.material.dispose()
  environments.set(id, texture)
  return texture
}
