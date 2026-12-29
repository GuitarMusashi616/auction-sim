import {log} from './core.js'
import {initMarket,tickMarket,forecast} from './market.js'
import * as exchange from './market-ui.js'
import * as workshop from './workshop.js'
import * as raids from './raids.js'
import * as guild from './guild.js'
const pages={'Auction House':exchange, Workshop:workshop, Expeditions:raids, Guild:guild}
const key='ember-exchange-v1'
let page='Auction House',timer,s
const $=selector=>document.querySelector(selector)
function start(){
 try{s=JSON.parse(localStorage.getItem(key))}catch{}
 if(!s){
  s={day:1,gold:180,seed:42,inv:{},log:[]}
  initMarket(s)
  log(s,'Guild founded with 180g.')
 }
 for(const feature of Object.values(pages))feature.init?.(s)
 render()
}
function notify(text){
 clearTimeout(timer)
 $('#toast').textContent=text
 timer=setTimeout(()=>$('#toast').textContent='',4200)
}
function canWork(){
 return s.gold<15 && !s.workshop.spent && !s.market.orders.some(o=>o.owner==='You' && o.side==='buy')
}
function render(){
 const {now,next,days}=forecast(s)
 $('nav').innerHTML=Object.keys(pages).map(name=>`<button data-action="tab" data-name="${name}" class="${page===name?'active':''}">${name}</button>`).join('')
 $('#clock').innerHTML=`<b class="gold">◉ ${s.gold}g</b> Day ${s.day} <button data-action="next" class="primary">Next day →</button><button data-action="help" aria-label="Game guide">?</button>`
 $('#hero').innerHTML=`<div><small>EMBERFALL &nbsp; / &nbsp; MERCHANT GUILD</small><h1>${page}</h1></div>
 <div id="forecast"><b class="gold">${now.name}</b> &nbsp; ${now.text}<br><span class="muted">In ${days} day${days===1?'':'s'} · ${next.name} — ${next.text}</span></div>`
 const hint=canWork() ? '<div class="panel row reminder">Short on gold? Spend today unloading caravans. <button data-action="labor">Work a day · +8g</button></div>'
  : page==='Auction House' && s.day===1 && !s.workshop.spent ? '<div class="row reminder"><span class="gold">First trade</span> Check the sword bid, then buy its ingredients in the workshop. <button data-action="tab" data-name="Workshop">View recipes →</button></div>' : ''
 $('#view').innerHTML=hint+pages[page].render(s)
 try{localStorage.setItem(key,JSON.stringify(s))}catch{notify('Storage unavailable. Progress is temporary.')}
}
document.addEventListener('click',event=>{
 const button=event.target.closest('button[data-action]')
 if(!button||button.disabled)return
 const d=button.dataset,a=d.action
 let message
 if(a==='help'){
  $('dialog').innerHTML=`<div class="row"><h2>Merchant’s handbook</h2><form method="dialog"><button>Close</button></form></div>
  <p>Try buying two iron ore and one coal. Craft an iron sword in the Workshop, then click the sword to find a buyer. Check bids before spending.</p>
  <p>Buy from the lowest ask, sell to the highest bid. The chart tracks daily trade prices, using estimates on quiet days.</p>
  <p>Limit orders hold your goods or gold for five days. A bigger bid can draw prospectors away from other materials. Watch the next event for clues about what to stockpile.</p>
  <p>Artisans keep their skills. Mercenaries can die and lose their gear. Choose equipment to suit the destination. Complete all five milestones under Guild to earn your charter.</p>
  <p>Below 15g with no pending buy orders, you can trade a fresh workday for 8g.</p>
  <p>Next day settles trades and refreshes the town. Progress saves in this browser.</p>
  <button data-action="reset">Start over</button>`
  $('dialog').showModal()
  return
 }
 if(a==='reset'){
  if(confirm('Erase this guild and start again?')){localStorage.removeItem(key);location.reload()}
  return
 }
 if(a==='tab'){page=d.name;window.scrollTo(0,0)}
 else if(a==='market-item'){
  exchange.selectItem(d.id,d.side)
  page='Auction House'
  window.scrollTo(0,0)
  if(matchMedia('(max-width:880px)').matches)requestAnimationFrame(()=>$('.ex-ticket').scrollIntoView())
 }else if(a==='next'||a==='labor'){
  if(a==='labor'){
   if(!canWork())return
   s.gold+=8
   log(s,'Caravan shift paid 8g.')
  }
  s.day++
  const last=s.log[0]
  tickMarket(s)
  for(const feature of Object.values(pages))feature.tick?.(s)
  message=a==='labor'?'Caravan shift paid 8g.':s.log[0]!==last?s.log[0]:'Day '+s.day+' · New listings arrived.'
 }else{
  message=pages[page].act(s,a,d)
  if(message && ['market-trade','craft','learn','hire-artisan','send'].includes(a))log(s,message)
 }
 render()
 if(message)notify(message)
})
start()
