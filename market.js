import { ITEMS, RECIPES, add, count, rand, log } from './core.js'

const ids = Object.keys(ITEMS)
const materials = ids.filter(id => ITEMS[id].type === 'Material')
const events = [
  { name:'Border muster', text:'Swords and stew sell high.', items:['sword_0','stew_0'] },
  { name:'Frost crossing', text:'Cloaks and packs sell high.', items:['cloak_0','pack_1'] },
  { name:'Crypt breach', text:'Mail and tonics sell high.', items:['mail_2','tonic_1'] },
  { name:'Harvest fair', text:'Stew and packs sell high.', items:['stew_0','pack_1'] },
  { name:'Night patrol', text:'Cloaks and swords sell high.', items:['cloak_0','sword_0'] },
]
export function forecast(s) {
  const i = Math.floor((s.day-1)/4)
  return {now:events.at(i%events.length), next:events.at((i+1)%events.length), days:4-((s.day-1)%4+4)%4}
}

export function book(s,id,side) {
  return s.market.orders.filter(o=>o.id===id && o.side===side)
    .sort((a,b)=>(side==='sell'?a.price-b.price:b.price-a.price) || a.key-b.key)
}
const best = (s,id,side) => book(s,id,side).find(o=>o.owner!=='You')?.price || 0
// Units on one side of the book. Unlike book, this neither copies nor sorts.
function depth(s,id,side) {
  let sum=0
  for(const o of s.market.orders) if(o.id===id && o.side===side) sum+=o.qty
  return sum
}
export const ask = (s,id) => best(s,id,'sell')
export const bid = (s,id) => best(s,id,'buy')
const opposite = side => side==='sell'?'buy':'sell'
export function quote(s,id,side,qty) {
  let total=0, filled=0
  for (const o of book(s,id,opposite(side))) {
    if (o.owner==='You') continue
    const take=Math.min(qty-filled,o.qty)
    filled+=take
    total+=take*o.price
    if (filled===qty) break
  }
  return {qty:filled,total}
}

function account(s,owner) {
  return owner==='You'?s:s.market.agents.find(a=>a.name===owner)
}
function refund(s,o) {
  const a=account(s,o.owner)
  if(o.side==='buy') a.gold+=o.qty*o.price
  else add(a,o.id,o.qty)
}
export function cancel(s,key) {
  const orders=s.market.orders
  const i=orders.findIndex(o=>o.key===Number(key) && o.owner==='You')
  if(i<0) return 'This order has already closed.'
  refund(s,orders.splice(i,1)[0])
  return 'Order cancelled. Remaining escrow returned.'
}

// Balances contain only unreserved assets. A resting order already has its
// full collateral, so execution credits each side exactly once.
function submit(s,a,id,side,qty,price) {
  const m=s.market, owner=a===s?'You':a.name, buying=side==='buy'
  const requested=qty
  let total=0
  for (const o of book(s,id,opposite(side))) {
    if (price && (buying?o.price>price:o.price<price)) break
    if (o.owner===owner) continue
    const take=Math.min(qty,o.qty), cost=take*o.price
    const other=account(s,o.owner)
    if (buying) {
      a.gold-=cost
      add(a,id,take)
      other.gold+=cost
    } else {
      a.gold+=cost
      add(a,id,-take)
      add(other,id,take)
    }
    if(o.owner==='You') log(s,`Order filled · ${buying?'Sold':'Bought'} ${take} × ${ITEMS[id].name} for ${cost}g.`)
    qty-=take
    o.qty-=take
    total+=cost
    m.volume[id]+=take
    m.turnover[id]+=cost
    if(!o.qty) m.orders.splice(m.orders.indexOf(o),1)
    if(!qty) break
  }
  if(qty && price) {
    if(buying) a.gold-=qty*price
    else add(a,id,-qty)
    m.orders.push({owner,id,qty,price,side,key:++m.serial,expires:s.day+(a===s?5:1)})
  }
  return {filled:requested-qty,total,left:qty}
}
export function trade(s,id,side,qty,price=0) {
  if(!ids.includes(id)||!['buy','sell'].includes(side)||
    !Number.isSafeInteger(qty)||qty<1||qty>9999||!Number.isSafeInteger(price)||price<0||price>99999)
    return 'Use whole units and a valid price.'
  if(!price && quote(s,id,side,qty).qty<qty) return 'Insufficient market depth. Reduce quantity or post an order.'
  if(side==='buy' && s.gold<(price?price*qty:quote(s,id,side,qty).total)) return 'Not enough gold.'
  if(side==='sell' && count(s,id)<qty) return 'Not enough stock.'
  if(price && book(s,id,opposite(side)).some(o=>o.owner==='You'&&(side==='buy'?o.price<=price:o.price>=price)))
    return 'Cancel your opposing order first.'
  const {filled,total,left}=submit(s,s,id,side,qty,price)
  return [filled && `${side==='buy'?'Bought':'Sold'} ${filled} × ${ITEMS[id].name} for ${total}g.`,
    left && `Posted ${side} order for ${left} × ${ITEMS[id].name} at ${price}g each.`].filter(Boolean).join(' ')
}

const mapItems=fn=>Object.fromEntries(ids.map(id=>[id,fn(id)]))
const gold=n=>Math.max(1,Math.round(n))
const pick=(s,list)=>list[Math.floor(rand(s)*list.length)]

export function initMarket(s) {
  const agents=[]
  s.market={agents,serial:0,orders:[],history:mapItems(()=>[]),fair:mapItems(id=>ITEMS[id].base),
    volume:mapItems(()=>0),turnover:mapItems(()=>0),gathered:mapItems(()=>0)}
  const create=(role,name,gold,inv={})=>{
    const a={role,name,gold,inv}
    agents.push(a)
    return a
  }
  for(let i=0;i<19;i++){
    const home=materials[i%materials.length]
    create('Gatherer','Prospector '+(i+1),0,{[home]:2}).home=home
  }
  for(let i=0;i<12;i++){
    const {id,inputs}=RECIPES[i%RECIPES.length]
    create('Artisan','Atelier '+(i+1),165,{...inputs,[id]:1}).product=id
  }
  for(let i=0;i<36;i++) create('Adventurer','Company '+(i+1),55).need=null
  // Warm up with real transactions before opening the player's first session.
  const day=s.day
  for(s.day=day-13;s.day<=day;s.day++) tickMarket(s)
  s.day=day
}

function expedition(s,a,hot){
  // Outside earnings pay for supplies. Unused money goes towards lodging.
  a.gold=Math.min(120,a.gold+7+Math.floor(rand(s)*8))
  if(!a.need && rand(s)<.42){
    a.need=rand(s)<.38?pick(s,hot):pick(s,RECIPES).id
    a.patience=3
    a.budget=.86+rand(s)*.32
  }
  if(!a.need) return
  const id=a.need
  if(count(a,id)){
    add(a,id,-1)
    a.need=null
    return
  }
  if(!a.patience--){
    a.need=null
    return
  }
  const limit=gold(ITEMS[id].base*(a.budget+(hot.includes(id)?.11:0)+.06*(2-a.patience)))
  if(a.gold>=limit) submit(s,a,id,'buy',1,limit)
}

function artisans(s,a) {
  const {fair}=s.market
  const id=a.product
  const inputs=Object.entries(RECIPES.find(r=>r.id===id).inputs)
  const cost=inputs.reduce((sum,[key,n])=>sum+fair[key]*n,0)
  // Pause production on a glut, and slowly discount unsold stock.
  if(count(a,id)<3 && inputs.every(([key,n])=>count(a,key)>=n)) {
    for(const [key,n] of inputs) add(a,key,-n)
    add(a,id,1)
  }
  const stock=count(a,id)
  if(stock){
    const target=Math.max(cost*1.08,fair[id])*(1.12-.055*stock+.09*rand(s))
    submit(s,a,id,'sell',stock,gold(target))
  }
  if(stock>=3) return
  for(const [key,n] of inputs) {
    const desired=n*(stock<2?2:1)-count(a,key)
    const limit=gold(Math.min(fair[key]*(.94+rand(s)*.21),fair[key]*fair[id]/cost))
    const qty=Math.min(desired,Math.floor(a.gold/limit))
    if(qty>0) submit(s,a,key,'buy',qty,limit)
  }
}

function gather(s,a) {
  const {fair,gathered}=s.market
  // Re-evaluate after every trip so the first crews can exhaust a bounty.
  let target,bestScore=.82
  for(const id of materials){
    let wanted=0,offer=0
    for(const o of s.market.orders) if(o.id===id && o.side==='buy') {
      wanted+=o.qty
      offer=Math.max(offer,o.price)
    }
    const supply=depth(s,id,'sell')+count(a,id)
    const base=ITEMS[id].base
    const expected=Math.max(fair[id]*.88,offer)
    const score=expected/base*(1+Math.min(.65,wanted*base/45))/
      (1+supply*base/32)*(id===a.home?1.38:1)*(.6+rand(s)*.8)
    if(score>bestScore){target=id;bestScore=score}
  }
  if(!target) return
  const yieldQty=Math.floor(10/ITEMS[target].base+rand(s))
  add(a,target,yieldQty)
  gathered[target]+=yieldQty
  listStock(s,a)
}
function listStock(s,a){
  const {fair}=s.market
  for(const id of materials){
    const qty=count(a,id)
    if(!qty) continue
    const limit=gold(fair[id]*(.88+.24*rand(s)))
    submit(s,a,id,'sell',qty,limit)
  }
}

export function tickMarket(s){
  const m=s.market
  for(const o of m.orders){
    if(o.expires>s.day) continue
    refund(s,o)
    if(o.owner==='You') log(s,`Expired · ${o.qty} × ${ITEMS[o.id].name} ${o.side} order refunded.`)
  }
  m.orders=m.orders.filter(o=>o.expires>s.day)
  m.volume=mapItems(()=>0)
  m.turnover=mapItems(()=>0)
  m.gathered=mapItems(()=>0)
  const hot=forecast(s).now.items
  for(const a of m.agents) if(a.role==='Gatherer') listStock(s,a)
  for(const a of m.agents) if(a.role==='Adventurer') expedition(s,a,hot)
  for(const a of m.agents) if(a.role==='Artisan') artisans(s,a)
  for(const a of m.agents) if(a.role==='Gatherer') gather(s,a)
  for(const id of ids){
    const base=ITEMS[id].base
    const buys=depth(s,id,'buy'), sells=depth(s,id,'sell')
    const traded=m.volume[id]?m.turnover[id]/m.volume[id]:m.fair[id]
    const pressure=(buys-sells)/(buys+sells+3)
    // Past fills and unmet demand guide tomorrow's reservation prices.
    // Bound agent expectations, never the price of an actual transaction.
    const target=.5*m.fair[id]+.26*traded+.24*base+.115*pressure*base
    m.fair[id]=Math.max(.54*base,Math.min(1.65*base,target))
    const history=m.history[id]
    history.push(gold(traded))
    if(history.length>14) history.shift()
  }
}
