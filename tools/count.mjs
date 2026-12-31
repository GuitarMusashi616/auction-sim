// Counts what one frame costs, for machines without a graphics card.
//   node tools/shoot.mjs script.mjs, where the script does
//   import { counter } from './tools/count.mjs'
//   const count = await counter(tools)   before open
//   await count()                         after it
// Returns draw calls and triangles of a frame, apart for shadows, the pixels that each
// pass covers, the bytes on the graphics card by kind, programs and uploads.
const shim = `(()=>{
const P=globalThis.__count={frame:null,links:0,uploads:0,allocs:0,textures:new Map(),buffers:new Map(),lost:0}
const proto=WebGL2RenderingContext.prototype
const old={}
const wrap=(name,f)=>{const o=old[name]=proto[name];proto[name]=function(...a){f.call(this,this,...a);return o.apply(this,a)}}
// Bytes a pixel of every format that three.js asks for here.
const bytes={0x8058:4,0x8C43:4,0x881A:8,0x8814:16,0x8C3A:4,0x8229:1,0x822B:2,0x822D:2,0x822F:4,0x81A6:4,0x81A5:2,0x88F0:4,0x8CAC:4,0x8D62:2}
const bound={}
let unit=0
wrap('activeTexture',(g,u)=>{unit=u})
wrap('bindTexture',(g,t,x)=>{bound[unit+':'+t]=x})
wrap('texStorage2D',(g,t,levels,f,w,h)=>{let n=0;for(let i=0;i<levels;i++)n+=Math.max(1,w>>i)*Math.max(1,h>>i);const x=bound[unit+':'+t];P.allocs++;P.textures.set(x,{w,h,levels,f,bytes:n*(bytes[f]??4)*(t===0x8513?6:1),kind:'picture'})})
// Targets come without a picture.
wrap('texImage2D',(g,t,level,f,w,h,b,fmt,type,data)=>{if(data!==null||level)return;P.allocs++;const x=bound[unit+':'+t];P.textures.set(x,{w,h,levels:1,f,bytes:w*h*(bytes[f]??4),kind:'target'})})
wrap('deleteTexture',(g,x)=>P.textures.delete(x))
wrap('framebufferTexture2D',(g,a,b,c,x)=>{const t=P.textures.get(x);if(t)t.kind='target'})
let rb
wrap('bindRenderbuffer',(g,t,x)=>{rb=x})
const store=(s,f,w,h)=>{P.allocs++;P.buffers.set(rb,{w,h,samples:s,f,bytes:w*h*(bytes[f]??4)*Math.max(1,s)})}
wrap('renderbufferStorage',(g,t,f,w,h)=>store(0,f,w,h))
wrap('renderbufferStorageMultisample',(g,t,s,f,w,h)=>store(s,f,w,h))
wrap('deleteRenderbuffer',(g,x)=>P.buffers.delete(x))
wrap('linkProgram',()=>P.links++)
wrap('texSubImage2D',()=>P.uploads++)
let fb=null,view=[0,0,0,0]
wrap('bindFramebuffer',(g,t,f)=>{if(t!==0x8CA8)fb=f})
wrap('viewport',(g,x,y,w,h)=>{view=[x,y,w,h]})
wrap('blitFramebuffer',(g,a,b,c,d)=>{if(P.frame)P.frame.blits+=c*d})
let ids=new Map()
const draw=(n)=>{const F=P.frame;if(!F)return
 let id=ids.get(fb);if(id==null)ids.set(fb,id=ids.size)
 const last=F.passes.at(-1)
 const p=last&&last.id===id&&last.w===view[2]&&last.h===view[3]?last:(F.passes.push({id,screen:!fb,w:view[2],h:view[3],draws:0,tris:0}),F.passes.at(-1))
 p.draws++;p.tris+=n}
const tri=(m,n)=>m===4?n/3:m===5||m===6?n-2:0
wrap('drawElements',(g,m,n)=>draw(tri(m,n)))
wrap('drawArrays',(g,m,s,n)=>draw(tri(m,n)))
wrap('drawElementsInstanced',(g,m,n,t,o,i)=>draw(tri(m,n)*i))
wrap('drawArraysInstanced',(g,m,s,n,i)=>draw(tri(m,n)*i))
const get=HTMLCanvasElement.prototype.getContext
HTMLCanvasElement.prototype.getContext=function(k,...a){const c=get.call(this,k,...a);if(k==='webgl2'&&c)P.gl=c;return c}
// The next frame that draws anything.
P.next=()=>new Promise((done)=>{let tries=0;const look=()=>{const f=P.frame;if(f&&f.passes.length){P.frame=null;return done(f)}
 if(tries++>400)return done(null);P.frame={passes:[],blits:0};requestAnimationFrame(look)};requestAnimationFrame(look)})
})()`
export async function counter({ send, ev }) {
  await send('Page.addScriptToEvaluateOnNewDocument', { source: shim })
  return async (frames = 1) => {
    const list = []
    for (let i = 0; i < frames; i++) list.push(await ev('__count.next()'))
    const f = list.at(-1) || { passes: [], blits: 0 }
    const memory = await ev(`(()=>{const m={};for(const t of __count.textures.values())m[t.kind]=(m[t.kind]||0)+t.bytes;for(const t of __count.buffers.values())m.target=(m.target||0)+t.bytes;for(const k in m)m[k]=+(m[k]/1048576).toFixed(1);return m})()`)
    // Square passes that draw many meshes are shadow maps.
    const shadow = (p) => !p.screen && p.w === p.h && p.w >= 512
    const sum = (ps, k) => Math.round(ps.reduce((n, p) => n + p[k], 0))
    const { passes } = f
    return {
      draws: sum(passes, 'draws'),
      tris: sum(passes, 'tris'),
      shadowDraws: sum(passes.filter(shadow), 'draws'),
      shadowTris: sum(passes.filter(shadow), 'tris'),
      passes: passes.map((p) => `${p.w}x${p.h}:${p.draws}`).join(' '),
      megapixels: +(passes.filter((p) => !shadow(p)).reduce((n, p) => n + p.w * p.h, 0) / 1e6).toFixed(2),
      memory,
      ...(await ev(`({links:__count.links,uploads:__count.uploads,allocs:__count.allocs})`)),
      frames: list.map((x) => x && x.passes.reduce((n, p) => n + p.draws, 0)),
    }
  }
}
