import {rand,ITEMS,add,count,log} from './core.js'
import {icon} from './icons.js'

const sites=[
 {name:'Cinder tunnels',days:1,risk:42,pay:8,favored:'cloak',loot:['coal','ore','grain'],min:1},
 {name:'Sunken keep',days:2,risk:61,pay:19,favored:'blade',loot:['hide','herb','crystal'],min:2},
 {name:'The deepest vault',days:3,risk:84,pay:40,favored:'mail',loot:['crystal','pack','tonic'],min:3}
]
const protection={blade:16,cloak:12,mail:30,pack:0}
const names=['Bram','Sable','Kira','Venn','Aster','Tor','Mara','Orin','Pip','Willow','Jory','Nyx']
export function init(s){s.raid??={team:[],serial:0,site:0,food:false,medicine:false,wins:0,lost:0,reports:[]}}
const ready=r=>r.team.filter(m=>!m.wound)
function defense(r,id){
 return (protection[id]||0)+(id===sites[r.site].favored?8:0)
}
function risk(r,m){
 return Math.max(5,sites[r.site].risk-defense(r,m.gear)-(r.food?12:0)-(r.medicine?17:0))
}
function blocked(s){
 const r=s.raid,n=ready(r).length
 if(n<sites[r.site].min)return 'Need '+sites[r.site].min+' fit mercenaries'
 if(r.food && count(s,'stew')<n)return 'Need '+n+' stew'
 if(r.medicine && count(s,'tonic')<1)return 'Need a tonic'
}
export function act(s,a,{id,index}){
 const r=s.raid
 if(r.back)return 'Wait for the company to return.'
 const m=r.team[index]
 if(a==='hire' && s.gold>=15 && r.team.length<5){
  s.gold-=15
  r.team.push({name:names[r.serial++%names.length],gear:'',wound:0})
 }else if(a==='equip' && m && (!id || (id in protection && count(s,id)>0))){
  if(m.gear)add(s,m.gear,1)
  if(id)add(s,id,-1)
  m.gear=id
 }else if(a==='site' && sites[index])r.site=Number(index)
 else if(a==='supply' && ['food','medicine'].includes(id))r[id]=!r[id]
 else if(a==='send' && !blocked(s)){
  if(r.food)add(s,'stew',-ready(r).length)
  if(r.medicine)add(s,'tonic',-1)
  for(const member of ready(r))member.away=true
  r.back=s.day+sites[r.site].days
  return 'Company dispatched. Results on day '+r.back+'.'
 }
}
export function tick(s){
 const r=s.raid
 for(const m of r.team)if(m.wound)m.wound--
 if(r.back!==s.day)return
 const site=sites[r.site],details=[],loot={}
 let alive=0,pay=0
 r.team=r.team.filter(m=>{
  if(!m.away)return true
  delete m.away
  if(rand(s)*100<risk(r,m)){
   details.push(m.name+' fell'+(m.gear?' with '+ITEMS[m.gear].name:''))
   r.lost++
   return false
  }
  alive++
  pay+=site.pay
  if(rand(s)<.45){m.wound=2;details.push(m.name+' wounded for 2 days')}
  for(let i=0;i<(m.gear==='pack'?2:1);i++){
   const id=site.loot[Math.floor(rand(s)*site.loot.length)]
   loot[id]=(loot[id]||0)+1
   add(s,id,1)
  }
  return true
 })
 s.gold+=pay
 if(alive && r.site===2)r.wins++
 const report=site.name+' · '+alive+' returned · '+pay+'g'+Object.entries(loot).map(([k,v])=>' · '+v+' × '+ITEMS[k].name).join('')+(details.length?' — '+details.join(', '):'')
 log(s,report)
 r.reports.unshift(report)
 r.reports=r.reports.slice(0,6)
 delete r.back
}
export function render(s){
 const r=s.raid,lock=r.back?'disabled':'',n=ready(r).length
 return `<div class="grid"><section class="panel stack"><h2>Free company · ${r.team.length}/5</h2>
 <div class="muted">Each survivor earns gold and one item. Packs double loot. The dead take their gear with them.</div>
 ${r.team.map((m,i)=>`<div class="panel stack"><div class="row"><b>${m.name}</b> ${m.gear?icon(m.gear)+ITEMS[m.gear].name:'Unequipped'} <span class="bad">${m.wound?'Resting · '+m.wound+'d':risk(r,m)+'% fatality risk'}</span></div>
 ${lock?'':`<div class="row">${m.gear?`<button data-action="equip" data-index="${i}" data-id="">Unequip</button>`:''}${Object.entries(protection).map(([id,p])=>`<button data-action="${count(s,id)?'equip':'market-item'}" data-id="${id}" data-index="${i}">${count(s,id)?'Equip':'Shop'} ${ITEMS[id].name} · ${p?'−'+defense(r,id)+'%':'2×'}</button>`).join('')}</div>`}</div>`).join('')}
 <button data-action="hire" ${lock||s.gold<15||r.team.length>=5?'disabled':''}>Hire mercenary · 15g</button>
 <small>${r.lost} fallen · ${r.wins} vault victories</small></section>
 <section class="panel stack"><h2>Choose a destination</h2>
 ${sites.map((t,i)=>`<button style="text-align:left;padding:16px;${i===r.site?'border-color:var(--gold);background:#393329':''}" data-action="site" data-index="${i}" ${lock}>${t.name} · ${t.days}d · ${t.min}+ crew<br><span class="muted">${t.risk}% base risk · ${t.pay}g each · ${t.loot.map(k=>ITEMS[k].name).join(', ')}<br>+8 protection · ${ITEMS[t.favored].name}</span></button>`).join('')}
 <h3>Provisions</h3>${[['food','stew',n,12],['medicine','tonic',1,17]].map(([key,id,qty,p])=>`<div class="row"><button data-action="supply" data-id="${key}" ${lock}>${r[key]?'✓ Remove':'Add'} ${qty} × ${ITEMS[id].name} · −${p}% risk</button><button data-action="market-item" data-id="${id}">Shop · ${count(s,id)} owned</button></div>`).join('')}
 ${n?`<div class="row"><b class="gold">${(100*ready(r).reduce((p,m)=>p*risk(r,m)/100,1)).toFixed(1)}% wipe risk</b><span class="muted">${ready(r).reduce((sum,m)=>sum+1-risk(r,m)/100,0).toFixed(1)} of ${n} expected back</span></div>`:''}
 <button class="primary" data-action="send" ${lock||blocked(s)?'disabled':''}>${r.back?'Returning on day '+r.back:blocked(s)||'Dispatch '+n+' mercenaries'}</button><small>Risk reductions stack to a minimum 5% chance of death. Wounded crew stay home.</small></section></div>
 <section class="panel stack" style="margin-top:16px"><h2>Expedition reports</h2>${r.reports.map(t=>'<div>'+t+'</div>').join('')||'No expeditions yet.'}</section>`
}
