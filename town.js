import { add, count, rand, log } from './core.js'
import { initMarket, tickMarket, forecast, book } from './market.js'
import { goods, ids } from './crafts.js'
import { recruit } from './combat.js'

export function coins(n) {
  return [
    Math.floor(n / 10000) + 'g',
    (Math.floor(n / 100) % 100) + 's',
    (n % 100) + 'c',
  ]
    .filter((v, i) => parseInt(v) || (!n && i === 2))
    .join(' ')
}
export const counters = [
  { bread: 4, water: 4, salve: 2, dew: 2, grain: 2, herb: 1 },
  { coal: 2, flax: 2, ore: 1, hide: 1 },
]
export const price = (id) => goods[id].base * 110
export const payout = (id) => goods[id].base * (id === 'junk' ? 85 : 32)
export function shop(s, id, buy) {
  if (buy) {
    if (!s.stock[id] || s.gold < price(id)) return
    s.stock[id]--
    s.gold -= price(id)
  } else {
    if (!count(s, id)) return
    s.gold += payout(id)
  }
  add(s, id, buy ? 1 : -1)
  return (buy ? 'Bought ' : 'Sold ') + goods[id].name
}
export function start() {
  const s = {
    day: 1,
    seed: 42,
    gold: 18000,
    inv: {},
    skills: {},
    known: [],
    log: [],
    made: 0,
    broken: [],
    team: [],
    dungeon: 0,
    cleared: 0,
    listings: [],
    serial: 0,
  }
  initMarket(s)
  refresh(s)
  recruit(s)
  return s
}
// Wholesale prices are silver. Retail listings are indivisible lots in copper.
function refresh(s) {
  s.stock = Object.assign({}, ...counters)
  s.lots = []
  const hot = forecast(s).now.items
  for (const id of ids) {
    if (id === 'junk' || ['bread', 'water', 'salve', 'dew'].includes(id))
      continue
    const asks = book(s, id, 'sell')
    const demand = book(s, id, 'buy').reduce((v, o) => v + o.qty, 0)
    const interest = Math.min(
      9,
      Math.floor(rand(s) * 3) + demand + (hot.includes(id) ? 4 : 0),
    )
    const fair = s.market.fair[id] || goods[id].base
    const stacks = goods[id].slot ? [1] : [1, 2 + Math.floor(rand(s) * 4)]
    if (!asks.length && s.day > 1 && rand(s) < 0.35) stacks.shift()
    for (const qty of stacks) {
      const unit = asks[0]?.price || fair
      const value = Math.round(
        unit * 100 * qty * (qty > 1 ? 0.86 : 1) * (0.9 + rand(s) * 0.2),
      )
      s.lots.push({
        id,
        qty,
        key: ++s.serial,
        interest,
        min: Math.ceil(value * 0.67),
        buy: Math.ceil(value * 1.24),
      })
    }
  }
}
export function purchase(s, key, amount, buyout = false) {
  const lot = s.lots.find((o) => o.key === key)
  if (!lot) return
  const { id, qty, buy, min, bid = 0 } = lot
  if (buyout) amount = buy
  if (
    !Number.isSafeInteger(amount) ||
    amount < min ||
    amount <= bid ||
    (!buyout && amount >= buy)
  )
    return 'Enter a higher bid below buyout.'
  if (s.gold + bid < amount) return 'Not enough coins.'
  s.gold += bid - amount
  if (buyout) {
    add(s, id, qty)
    s.lots.splice(s.lots.indexOf(lot), 1)
    return 'Bought ' + qty + ' × ' + goods[id].name
  }
  lot.bid = amount
  return 'Bid reserved until tomorrow.'
}
export function list(s, id, qty, min, buy) {
  if (
    ![qty, min, buy].every(
      (n) => Number.isSafeInteger(n) && n > 0 && n <= 99999999,
    ) ||
    qty > count(s, id) ||
    min >= buy ||
    id === 'junk'
  )
    return 'Check quantity and prices. Buyout must exceed the opening bid.'
  add(s, id, -qty)
  s.listings.push({ id, qty, min, buy, key: ++s.serial })
  return 'Lot listed until tomorrow.'
}
export function cancelListing(s, key) {
  const lot = s.listings.find((o) => o.key === key)
  if (!lot) return
  add(s, lot.id, lot.qty)
  s.listings.splice(s.listings.indexOf(lot), 1)
}
export function advance(s) {
  const results = []
  for (const lot of s.lots) {
    if (!lot.bid) continue
    const { id, qty, bid, buy, interest } = lot
    const win =
      rand(s) >= Math.min(0.96, interest * 0.11) ||
      bid >= buy * (0.53 + rand(s) * 0.42)
    if (win) add(s, id, qty)
    else s.gold += bid
    results.push(
      (win ? 'Won ' : 'Outbid · refunded ') +
        coins(bid) +
        ' · ' +
        qty +
        ' × ' +
        goods[id].name,
    )
  }
  for (const { id, qty, min, buy } of s.listings) {
    const interest = s.lots.find((l) => l.id === id)?.interest || 0
    const offer = Math.floor(
      (s.market.fair[id] || goods[id].base) *
        100 *
        qty *
        (0.64 + rand(s) * 0.45 + 0.04 * interest),
    )
    const sold = offer >= min
    if (sold) s.gold += Math.min(buy, offer)
    else add(s, id, qty)
    results.push(
      (sold ? 'Sold for ' + coins(Math.min(buy, offer)) : 'Unsold') +
        ' · ' +
        qty +
        ' × ' +
        goods[id].name,
    )
  }
  s.listings = []
  s.day++
  tickMarket(s)
  refresh(s)
  recruit(s)
  for (const result of results) log(s, result)
  return results
}
