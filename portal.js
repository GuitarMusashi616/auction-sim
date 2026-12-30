// The hall with the portal, where a party gathers before a run.
import * as T from './assets/engine.js'
import { team } from './party.js'
import { nightfall } from './halls.js'
import { once, put, stage } from './models.js'
import { light, place, updates } from './scene.js'
import { figure } from './figures.js'
import { outfitFor } from './wardrobe.js'
export function portalHall(s) {
  gate()
  const crew = team(s)
  crew.forEach((m, i) => {
    const x = (i - (crew.length - 1) * 0.5) * 1.32
    const { rig } = figure(outfitFor(m), { x, z: 0.61, size: 0.904, phase: i })
    rig.rotation.y = -x * 0.24
  })
}
export function gate() {
  place('Gate')
  nightfall()
  const portal = once(
    'portal',
    () =>
      new T.ShaderMaterial({
        uniforms: { time: { value: 0 } },
        vertexShader:
          'varying vec2 v; void main(){v=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader: `varying vec2 v; uniform float time;
 void main(){
 float r=length(v),a=atan(v.y,v.x)+time*.45+4.*r;
 float f=sin(a*5.+sin(r*13.+time)*1.6)+sin(a*7.+time+sin(a*4.));
 vec3 c=mix(vec3(.012,.016,.091),vec3(.04,.84,1.),pow(r,3.));
 c+=vec3(.03,.29,.43)*(.6+.31*f)*(.4+r);
 gl_FragColor=vec4(c,1.);
 #include <colorspace_fragment>
 }`,
      }),
  )
  put(
    stage,
    new T.Mesh(
      once('circle', () => new T.CircleGeometry(1, 64)),
      portal,
    ),
    0,
    2.195,
    -2.828,
    1.51,
  )
  updates.push((t) => (portal.uniforms.time.value = t))
  light(0, 2, -2.064, 0x42d8ff, 9, 6)
}
