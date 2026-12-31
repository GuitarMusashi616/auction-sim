// Models from assets/gear.glb. The middle of a node is the socket it attaches to.
import * as T from './assets/engine.js'
import { handheld } from './device.js'
import { goods } from './items.js'
import { loaded } from './load.js'
import { glow, group, once } from './models.js'
import { updates } from './scene.js'
export const auras = { fire: 0xff7a2c, frost: 0x7fdcff, poison: 0x9be34a }
// Worn and sturdy gear is dull and stained. The amount is 1 for worn.
function age(source, amount) {
  return once('gear' + source.name + amount, () => {
    const mat = source.clone()
    // The file stores light at half strength to leave room above 1 for bloom.
    mat.emissiveIntensity = 2.6 * (1 - 0.45 * amount)
    if (!amount) return mat
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.age = { value: amount }
      shader.fragmentShader =
        `uniform float age;float stain;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.55);}
float blot(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
` +
        shader.fragmentShader
          .replace(
            '#include <map_fragment>',
            `#include <map_fragment>
 stain=.6*blot(vMapUv*95.)+.4*blot(vMapUv*260.);
 float grey=dot(diffuseColor.rgb,vec3(.3,.6,.1));
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(grey)*vec3(.92,.82,.7),.5*age)*(1.-.22*age);`,
          )
          .replace(
            '#include <metalnessmap_fragment>',
            `#include <metalnessmap_fragment>
 stain=smoothstep(.72-.22*age,.86-.16*age,stain);
 diffuseColor.rgb=mix(diffuseColor.rgb,metalnessFactor>.4?vec3(.17,.065,.025):diffuseColor.rgb*.45,stain*.85);
 metalnessFactor*=1.-.8*stain;roughnessFactor=min(1.,roughnessFactor+.12*age+.35*stain);`,
          )
    }
    mat.customProgramCacheKey = () => 'aged'
    return mat
  })
}
// Attaches the model of an item, or returns nothing while the file is missing.
export function piece(id, root) {
  const { kind, rank, rarity } = goods[id]
  const source = loaded('gear')?.scene.getObjectByName(kind + '_' + rank)
  if (!source) return
  const hold = group(0, 0, 0, 1, root)
  const model = source.clone()
  hold.add(model)
  model.traverse((o) => {
    if (!o.isMesh) return
    o.material = age(o.material, [1, 0.45][rarity] || 0)
    o.castShadow = o.receiveShadow = true
  })
  hold.name = id
  return hold
}
const sizes = new Map()
function bounds(id, model) {
  if (!sizes.has(id)) sizes.set(id, new T.Box3().setFromObject(model))
  return sizes.get(id)
}
const clock = { value: 0 }
// A thin skin of fire, frost or venom that follows the shape of the weapon and
// fades toward the grip.
function skin(model, type, low, high) {
  model.updateMatrix()
  return new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: T.AdditiveBlending,
    uniforms: {
      clock,
      tint: { value: new T.Color(auras[type]) },
      local: { value: model.matrix.clone() },
      span: { value: new T.Vector2(low, high) },
      style: { value: Object.keys(auras).indexOf(type) },
    },
    vertexShader: `uniform mat4 local;uniform vec2 span;uniform float style;
varying vec3 at;varying float reach;varying float rim;
void main(){
 at=(local*vec4(position,1.)).xyz;
 reach=smoothstep(span.x,mix(span.x,span.y,.45),at.y);
 vec4 world=modelMatrix*vec4(position,1.);
 vec3 n=normalize(mat3(modelMatrix)*normal);
 world.xyz+=n*(style<.5?.014:.007);
 if(style<.5)world.y+=.016;
 rim=1.-abs(dot(n,normalize(cameraPosition-world.xyz)));
 gl_Position=projectionMatrix*viewMatrix*world;
}`,
    fragmentShader: `uniform float clock;uniform vec3 tint;uniform float style;
varying vec3 at;varying float reach;varying float rim;
float hash(vec3 p){${handheld ? 'p=mod(p,97.);' : ''}return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.55);}
float noise(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
  mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}
void main(){
 float a;vec3 c=tint;
 if(style<.5){
  float n=.65*noise(at*vec3(26.,15.,26.)-vec3(0.,clock*2.6,0.))+.35*noise(at*vec3(60.,34.,60.)-vec3(0.,clock*4.4,0.));
  a=smoothstep(.42,.72,n)*1.25;c=mix(vec3(1.3,.2,.02),vec3(1.9,.8,.14),smoothstep(.6,.85,n));
 }else if(style<1.5){
  float n=noise(at*vec3(48.,30.,48.));
  a=.3*pow(rim,1.6)+.7*smoothstep(.62,.8,n)*(.55+.45*sin(clock*1.3+n*30.));c=mix(tint,vec3(.9,1.1,1.3),n);
 }else{
  float n=noise(at*vec3(34.,13.,34.)+vec3(0.,clock*.55,0.));
  a=smoothstep(.54,.76,n)*.55;c=mix(vec3(.18,.5,.04),tint*1.15,smoothstep(.6,.8,n));
 }
 gl_FragColor=vec4(c,min(1.,a*reach*.8));
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`,
  })
}
const skins = new Map()
export function enchantWeapon(hold, id, type) {
  const { max, min } = bounds(id, hold.children[0])
  const model = hold.children[0]
  const gun = goods[id].type === 'gun'
  // Guns burn along the whole body, everything else above the hand.
  const [low, high] = gun ? [min.y, max.y] : [0.1, max.y]
  model.traverse((o) => {
    if (!o.isMesh || o.userData.aura) return
    const key = id + type
    if (!skins.has(key)) skins.set(key, skin(o, type, low, high))
    const shell = new T.Mesh(o.geometry, skins.get(key))
    shell.position.copy(o.position)
    shell.quaternion.copy(o.quaternion)
    shell.scale.copy(o.scale)
    shell.userData.aura = true
    hold.add(shell)
  })
  // A few sparks rise from fire, frost and venom drift down.
  const motes = Array.from({ length: 4 }, () =>
    glow(hold, 0, 0, 0, 0.05, 0.05, auras[type], 0.7),
  )
  const up = new T.Vector3()
  const turn = new T.Quaternion()
  updates.push((t) => {
    clock.value = t
    hold.getWorldQuaternion(turn).invert()
    up.set(0, type === 'fire' ? 0.2 : -0.16, 0).applyQuaternion(turn)
    motes.forEach((mote, i) => {
      const u = (t * (0.5 + i * 0.07) + i * 0.29) % 1
      const along = (i * 0.37 + Math.floor(t * (0.5 + i * 0.07) + i * 0.29) * 0.61) % 1
      if (gun) mote.position.set(0, 0.1, max.z * (0.3 + 0.7 * along))
      else mote.position.set(0, max.y * (0.35 + 0.65 * along), 0)
      mote.position.addScaledVector(up, u)
      mote.scale.setScalar(0.055 * Math.sin(Math.PI * u))
    })
  })
}
// Where spells and shots leave the weapon.
export function tip(hold, id) {
  const { max } = bounds(id, hold.children[0])
  const { type, kind } = goods[id]
  const node = group(0, 0, 0, 1, hold)
  node.name = 'tip'
  if (type === 'gun') node.position.set(0, kind === 'rifle' ? 0.115 : 0.09, max.z)
  else if (type === 'bow') node.position.set(0, 0, max.z)
  else node.position.set(0, max.y, 0)
  return node
}
