import test from 'node:test'
import assert from 'node:assert/strict'
import {ITEMS} from './core.js'
import {init,act,tick} from './raids.js'

function company(seed,site,gear='',supplied=false){
 const s={seed,day:1,gold:180,log:[],inv:{stew:3,tonic:1}}
 init(s)
 if(gear)s.inv[gear]=3
 for(let index=0;index<3;index++){
  act(s,'hire',{})
  if(gear)act(s,'equip',{index,id:gear})
 }
 act(s,'site',{index:site})
 if(supplied){
  act(s,'supply',{id:'food'})
  act(s,'supply',{id:'medicine'})
 }
 act(s,'send',{})
 return s
}
function resolve(s){
 while(s.raid.back){s.day++;tick(s)}
}
test('expedition consumes supplies once, survives a reload and locks equipment',()=>{
 const s=JSON.parse(JSON.stringify(company(42,2,'blade',true)))
 init(s)
 assert.equal(s.raid.back,4)
 assert.equal(s.inv.stew+s.inv.tonic,0)
 const before=structuredClone(s)
 act(s,'send',{})
 act(s,'equip',{index:1,id:''})
 assert.deepEqual(s,before)
 resolve(s)
 assert.equal(s.raid.team.length+s.raid.lost,3)
 assert.equal(s.inv.blade,0)
 assert.equal(s.gold,135+40*s.raid.team.length)
 assert.equal(s.raid.wins,Number(s.raid.team.length>0))
 for(let i=0;i<2;i++){s.day++;tick(s)}
 assert.ok(s.raid.team.every(m=>!m.wound))
})
test('armor and provisions improve survival without removing vault casualties',()=>{
 for(const site of [0,1,2]){
  const results=[]
  for(const [gear,supplied] of [['',false],['blade',false],['mail',false],['mail',true]]){
   let lost=0,net=0
   for(let i=1;i<=1000;i++){
    const s=company(i*7919,site,gear,supplied)
    resolve(s)
    lost+=s.raid.lost
    net+=s.gold-135-s.raid.lost*(15+(ITEMS[gear]?.base||0))-(supplied?66:0)
    for(const [id,n] of Object.entries(s.inv))if(id!=='stew'&&id!=='tonic')net+=n*ITEMS[id].base
    if(supplied)net+=s.inv.tonic*ITEMS.tonic.base
    else net+=(s.inv.tonic-1)*ITEMS.tonic.base
   }
   results.push({deaths:lost,net:Math.round(net/1000)})
  }
  console.log('Site',site,results)
  if(site===2)assert.ok(results[0].net<0 && results[3].net>results[2].net)
  assert.ok(results[0].deaths>results[1].deaths && results[1].deaths>results[2].deaths)
  if(site===2)assert.ok(results[3].deaths>0 && results[3].deaths<results[2].deaths)
 }
})
