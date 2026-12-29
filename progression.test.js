import test from 'node:test'
import assert from 'node:assert/strict'
import {RECIPES} from './core.js'
import {initMarket,tickMarket,bid,quote,trade} from './market.js'
import * as workshop from './workshop.js'
import * as raids from './raids.js'

// A cautious player only crafts against existing bids. Buy inputs from the
// same live listings a human sees and stop if a second unit isn't profitable.
test('a merchant can bootstrap the guild and bring a crew back from the vault',()=>{
 const s={day:1,seed:42,inv:{},gold:180,log:[]}
 initMarket(s)
 workshop.init(s)
 raids.init(s)
 const w=s.workshop
 let launched=false
 while(s.day<=120){
  for(let i=0;i<3;i++){
   const candidates=RECIPES.filter(r=>w.learned.includes(r.id)).map(r=>{
    const cost=Object.entries(r.inputs).reduce((sum,[id,n])=>{
     const q=quote(s,id,'buy',n)
     return q.qty===n?sum+q.total:Infinity
    },0)
    return {id:r.id,cost,margin:bid(s,r.id)-cost}
   }).filter(c=>c.margin>0 && s.gold>=c.cost).sort((a,b)=>b.margin-a.margin)
   if(!candidates.length)break
   const {id,cost}=candidates[0]
   workshop.act(s,'buy-inputs',{id,price:cost})
   workshop.act(s,'craft',{id})
   trade(s,id,'sell',1)
  }
  for(const [job,xp] of Object.entries(w.xp)){
   if(!Object.keys(w.team).length && xp>=2)workshop.act(s,'hire-artisan',{job})
   if(w.learned.length===3 && xp>=5)workshop.act(s,'learn',{id:RECIPES.find(r=>r.job===job && r.level===3).id})
  }
  if(s.gold>=500 && !launched){
   for(const [id,n] of [['mail',3],['tonic',1],['stew',3]]){
    const missing=n-(s.inv[id]||0)
    if(missing>0)trade(s,id,'buy',missing,Math.ceil(({mail:55,tonic:33,stew:17})[id]))
   }
   launched=true
  }
  if(!s.raid.serial && s.inv.mail>=3 && s.inv.tonic && s.inv.stew>=3){
   for(let index=0;index<3;index++){
    raids.act(s,'hire',{})
    raids.act(s,'equip',{index,id:'mail'})
   }
   raids.act(s,'site',{index:2})
   for(const id of ['food','medicine'])raids.act(s,'supply',{id})
   raids.act(s,'send',{})
  }
  if(s.raid.wins && s.gold>=500)break
  s.day++
  tickMarket(s)
  workshop.tick(s)
  raids.tick(s)
 }
 console.log('Guild progress',s.day,s.gold,w.xp,s.raid.reports)
 assert.ok(s.raid.wins && s.gold>=500 && w.learned.length>3 && Object.keys(w.team).length)
})
