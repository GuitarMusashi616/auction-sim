import test from 'node:test'
import assert from 'node:assert/strict'
import { ITEMS, RECIPES } from './core.js'
import { ask, bid, book, quote, trade, cancel, forecast, initMarket, tickMarket } from './market.js'

function open(seed=42) {
  const s={day:1,gold:180,inv:{},log:[],seed}
  initMarket(s)
  return s
}
function advance(s) {
  s.day++
  tickMarket(s)
}

test('instant orders consume real depth, pay resting prices and reject overdrafts',()=>{
  const s=open()
  const depth=quote(s,'ore','buy',999)
  assert.ok(depth.qty>=2)
  const before=structuredClone(s)
  trade(s,'ore','buy',depth.qty+1)
  trade(s,'ore','buy',-1)
  trade(s,'ore','sell',1)
  trade(s,'ore','buy',60,8)
  assert.deepEqual(s,before)
  const earnings=s.market.agents.reduce((n,a)=>n+a.gold,0)
  trade(s,'ore','buy',depth.qty)
  assert.equal(s.inv.ore,depth.qty)
  assert.equal(s.gold,180-depth.total)
  assert.equal(ask(s,'ore'),0)
  assert.equal(s.market.agents.reduce((n,a)=>n+a.gold,0),earnings+depth.total)
})

test('held assets are returned exactly once on cancellation and expiry',()=>{
  const s=open()
  s.inv.ore=8
  trade(s,'ore','buy',2,1)
  trade(s,'ore','sell',6,900)
  const key=book(s,'ore','buy').find(o=>o.owner==='You').key
  assert.equal(s.gold,178)
  assert.equal(s.inv.ore,2)
  cancel(s,String(key))
  cancel(s,key)
  assert.equal(s.gold,180)
  for(let i=0;i<5;i++)advance(s)
  assert.equal(s.inv.ore,8)
  assert.ok(!s.market.orders.some(o=>o.owner==='You'))
})

test('funded ore orders redirect gatherers across paired seeds',()=>{
  let normal=0,incentive=0
  for(let i=1;i<=24;i++) {
    const control=open(i)
    const bounty=structuredClone(control)
    // First clear the same shelf in both towns to isolate the bid signal.
    const stock=quote(control,'ore','buy',999).qty
    if(stock)trade(control,'ore','buy',stock)
    trade(bounty,'ore','buy',18,10)
    advance(control)
    advance(bounty)
    normal+=control.market.gathered.ore
    incentive+=bounty.market.gathered.ore
    assert.ok(bounty.inv.ore>stock)
  }
  console.log('Ore gathered on 24 matched days',{normal,incentive})
  assert.ok(incentive>normal*1.5)
})

test('a simulated year has occasional shortages, opportunities and event-driven demand',()=>{
  const s=open()
  let empty=0,offers=0,profitable=0,hot=0,cold=0
  let priceIndex=0
  for(let i=0;i<365;i++){
    const news=forecast(s).now.items
    for(const [id,item] of Object.entries(ITEMS)){
      if(!ask(s,id))empty++
      offers++
      priceIndex+=s.market.history[id].at(-1)/item.base
      if(bid(s,id))assert.ok(!ask(s,id)||bid(s,id)<ask(s,id))
    }
    for(const a of s.market.agents){
      assert.ok(a.gold>=0 && Object.values(a.inv).every(q=>q>=0))
    }
    for(const r of RECIPES) {
      if(news.includes(r.id))hot+=s.market.volume[r.id]
      else cold+=s.market.volume[r.id]
    }
    if(RECIPES.some(r=>{
      let cost=0
      for(const [key,n] of Object.entries(r.inputs)){
        const q=quote(s,key,'buy',n)
        if(q.qty<n)return false
        cost+=q.total
      }
      return bid(s,r.id)>cost
    })) profitable++
    advance(s)
  }
  console.log('365 days',{empty,offers,profitable,hotPerItem:hot/2,coldPerItem:cold/4,priceIndex:priceIndex/offers})
  assert.ok(empty>0 && empty<offers*.25)
  assert.ok(profitable>225)
  assert.ok(hot/2>cold/4)
  assert.ok(priceIndex/offers>.75 && priceIndex/offers<1.25)
})
