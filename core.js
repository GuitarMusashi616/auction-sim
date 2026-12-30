export function rand(s){
  s.seed = (Math.imul(1664525,s.seed)+1013904223)>>>0
  return s.seed/4294967296
}
export const count=(s,id)=>s.inv[id]||0
export function add(s,id,qty){s.inv[id]=count(s,id)+qty}
export function log(s,text){s.log.unshift('Day '+s.day+' · '+text);s.log.length=Math.min(80,s.log.length)}
export const ITEMS={}
for(const [id,name,base,type='Material'] of [
 ['ore','Iron ore',6],['coal','Coal',3],['flax','Flax',4],['hide','Rawhide',7],['grain','Grain',3],['herb','Wild herb',5],['crystal','Aether crystal',24],
 ['sword_0','Iron sword',22,'Smithing'],['mail_2','Crystal mail',46,'Smithing'],['cloak_0','Trail cloak',19,'Tailoring'],['pack_1','Field pack',36,'Tailoring'],['stew_0','Hearty stew',13,'Cooking'],['tonic_1','Healing tonic',27,'Cooking']
])ITEMS[id]={name,base,type}
export const RECIPES=Object.entries({
 sword_0:{ore:2,coal:1},cloak_0:{flax:2,hide:1},stew_0:{grain:1,herb:1},
 mail_2:{ore:2,crystal:1,coal:1},pack_1:{hide:2,flax:3},tonic_1:{herb:3,grain:1}
}).map(([id,inputs],i)=>({id,inputs,job:ITEMS[id].type,level:i<3?1:3,cost:i<3?0:35}))
