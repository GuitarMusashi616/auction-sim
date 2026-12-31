import { ITEMS, RECIPES, add, count, rand, log } from './core.js'
import { initMarket, tickMarket, forecast, book } from './market.js'
import { essences, goods, ids, reagents, retail, starters } from './items.js'
import { dungeons } from './dungeons.js'
import { post } from './party.js'
import { novices } from './mastery.js'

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
  { bread: 8, water: 8, salve: 8, dew: 8, bottle: 24 },
  Object.fromEntries(starters.map((id) => [id, 3])),
]
const stock = Object.assign({}, ...counters)
export const price = (id) => Math.ceil((goods[id].base * retail * 110) / 100)
export const payout = (id) =>
  Math.floor(goods[id].base * retail * (id === 'junk' ? 0.85 : 0.32))
export function shop(s, id, buy, qty = 1) {
  if (!Number.isSafeInteger(qty) || qty < 1) return
  if (buy) {
    if (!Object.hasOwn(stock, id) || !(s.stock[id] >= qty)) return
    if (s.gold < price(id) * qty) return
    s.stock[id] -= qty
    s.gold -= price(id) * qty
  } else {
    if (count(s, id) < qty) return
    s.gold += payout(id) * qty
  }
  add(s, id, buy ? qty : -qty)
  return (
    (buy ? 'Bought ' : 'Sold ') +
    (qty > 1 ? qty + ' × ' : '') +
    goods[id].name
  )
}
// Work that is always available once per market tick, so nobody can go broke.
export const wages = 800
export function labor(s) {
  if (s.worked === s.day) return
  s.worked = s.day
  s.gold += wages
  return 'Caravan wages received.'
}
export const startingGold = 10000
export function start(now = Date.now()) {
  const s = {
    day: 1,
    seed: 42,
    gold: startingGold,
    inv: {},
    skills: {},
    known: [],
    log: [],
    made: 0,
    broken: [],
    belt: [],
    fight: null,
    dungeon: 0,
    parties: dungeons.map(() => []),
    offers: [],
    rerolls: dungeons.map(() => 0),
    mastery: novices(),
    cleared: 0,
    listings: [],
    serial: 0,
    lots: [],
    receipts: [],
    refill: {},
    hearth: 0,
    stock: { ...stock },
    updated: now,
    elapsed: 0,
    speed: 1,
    haste: 1,
    volume: 1,
  }
  initMarket(s)
  for (const id of tradable)
    for (let i = 0; i < capacity(s, id); i++) offerLot(s, id, i)
  for (const d of dungeons.keys()) post(s, d)
  return s
}
// Wholesale prices are silver. Retail listings are lots in copper. Bids cover a
// whole lot, while direct purchases can split one.

// Lots on offer and the thirty-second ticks an empty shelf takes to refill.
// Scarce reagents sell far above their value. Dungeons are the better source.
// NPCs never offer common or uncommon equipment and supplies, and nobody but an
// enchanter has essences. Two hours pass before the next hearthstone.
const shelves = Object.fromEntries(
  ids
    .filter((id) => !['junk', 'bottle', ...essences].includes(id))
    .map((id) => {
      const { slot, rarity } = goods[id]
      if (reagents.includes(id))
        return [id, { lots: 1, ticks: 240, markup: 2.2 }]
      if (id === 'hearthstone')
        return [id, { lots: 1, ticks: 240, markup: 1.5 }]
      if (id === 'crystal') return [id, { lots: 4, ticks: 60 }]
      if (!slot) return [id, { lots: 6, ticks: 20 }]
      if (rarity === 2) return [id, { lots: 2, ticks: 30 }]
      return [id, rarity > 2 && { lots: 1, ticks: 60 }]
    })
    .filter(([, shelf]) => shelf),
)
export const tradable = Object.keys(shelves)
export const capacity = (s, id) =>
  Math.max(1, Math.round(s.volume * shelves[id].lots))
// The wholesale market trades materials and a few products. Each product sets
// the trend for every item of its kind.
const products = Object.fromEntries(
  RECIPES.map(({ id }) => [goods[id].kind, id]),
)
const wholesale = (id) => (ITEMS[id] ? id : products[goods[id].kind])
export const trend = (s, id) => s.market.history[wholesale(id)]
export function worth(s, id) {
  const trade = wholesale(id)
  const swing = trade ? s.market.fair[trade] / ITEMS[trade].base : 1
  return goods[id].base * swing
}
// What an item is worth at auction in copper, and what its ingredients are.
export const auctionValue = (s, id) => Math.round(worth(s, id) * retail)
export const materialCost = (s, inputs) =>
  Object.entries(inputs).reduce((sum, [id, n]) => sum + auctionValue(s, id) * n, 0)
function demand(s, id) {
  const trade = wholesale(id)
  if (!trade) return 0
  return Math.min(
    9,
    book(s, trade, 'buy').reduce((v, o) => v + o.qty, 0) +
      (forecast(s).now.items.includes(trade) ? 4 : 0),
  )
}
function offerLot(s, id, index) {
  const interest = Math.min(9, demand(s, id) + Math.floor(rand(s) * 3))
  const material = !goods[id].slot && ITEMS[id]
  const unit = (material && book(s, id, 'sell')[0]?.price) || worth(s, id)
  const qty =
    material && id !== 'crystal' && index % 2 ? 8 + Math.floor(rand(s) * 5) : 1
  const value = Math.round(
    unit *
      retail *
      qty *
      (qty > 1 ? 0.86 : 1) *
      (shelves[id].markup || 1) *
      (0.9 + rand(s) * 0.2 + interest * 0.015),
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
// Refresh old retail offers once. Active bids keep their original terms.
export function refreshShops(s) {
  s.stock = { ...stock }
  s.lots = s.lots.filter((lot) => lot.bid)
  for (const id of tradable) {
    const reserved = s.lots.filter((lot) => lot.id === id).length
    for (let i = reserved; i < capacity(s, id); i++) offerLot(s, id, i)
  }
}
// Puts a good on offer that an older save has never seen.
export function introduce(s, id) {
  const lots = s.lots.filter((lot) => lot.id === id).length
  for (let i = lots; i < capacity(s, id); i++) offerLot(s, id, i)
}
export function setVolume(s, volume) {
  s.volume = volume
  for (const id of tradable) {
    const lots = s.lots.filter((l) => l.id === id)
    let excess = lots.length - capacity(s, id)
    for (const l of lots.reverse())
      if (!l.bid && excess > 0) {
        s.lots.splice(s.lots.indexOf(l), 1)
        excess--
      }
  }
}
function replenish(s) {
  const offers = Map.groupBy(s.lots, (l) => l.id)
  for (const id of tradable) {
    const lots = offers.get(id) || []
    const cap = capacity(s, id)
    const open = lots.filter((l) => !l.bid)
    // Replace occasional NPC purchases at fresh market prices. Never churn escrow.
    if (
      open.length &&
      lots.length >= cap &&
      rand(s) < 0.1 + demand(s, id) * 0.02
    ) {
      s.lots.splice(s.lots.indexOf(open[0]), 1)
      if (lots.length === cap) offerLot(s, id, s.day)
    }
    if (lots.length >= cap) {
      s.refill[id] = 0
      continue
    }
    const { ticks } = shelves[id]
    s.refill[id] = (s.refill[id] || 0) + cap
    if (s.refill[id] >= ticks) {
      offerLot(s, id, lots.length)
      s.refill[id] = lots.length + 1 === cap ? 0 : s.refill[id] - ticks
    }
  }
  for (const [id, max] of Object.entries(stock))
    s.stock[id] = Math.min(max, s.stock[id] + 1)
}
export function syncMarket(s, now = Date.now()) {
  s.elapsed += Math.max(0, now - s.updated) * s.speed
  s.updated = now
  // Limit work after long absences to one full restock.
  const ticks = Math.min(60, Math.floor(s.elapsed / 30000))
  s.elapsed %= 30000
  const results = []
  for (let i = 0; i < ticks; i++) results.push(...advance(s))
  return { ticks, results }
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
  lot.due ??= s.day + 2
  return 'Bid reserved.'
}
// Units come from the cheapest lots first. Lots holding the player's bid are
// skipped because their deposit covers the whole lot.
export const openLots = (s, id) =>
  s.lots
    .filter((l) => l.id === id && !l.bid)
    .sort((a, b) => a.buy / a.qty - b.buy / b.qty || a.key - b.key)
export function quoteUnits(s, id, qty) {
  if (!Number.isSafeInteger(qty) || qty < 1) return
  const parts = []
  let left = qty,
    total = 0
  for (const lot of openLots(s, id)) {
    const take = Math.min(left, lot.qty)
    const cost = Math.ceil((lot.buy * take) / lot.qty)
    parts.push({ lot, take, cost })
    total += cost
    left -= take
    if (!left) return { parts, total }
  }
}
export function purchaseUnits(s, id, qty, shown) {
  const quote = quoteUnits(s, id, qty)
  if (!quote) return 'Not enough in stock.'
  if (quote.total !== shown) return 'Prices changed. Check the new total.'
  if (s.gold < quote.total) return 'Not enough coins.'
  for (const { lot, take, cost } of quote.parts) {
    const rest = lot.qty - take
    if (!rest) {
      s.lots.splice(s.lots.indexOf(lot), 1)
      continue
    }
    // The remainder keeps the rest of the price, so splitting never changes it.
    lot.buy -= cost
    lot.min = Math.max(
      1,
      Math.min(lot.buy - 1, Math.ceil((lot.min * rest) / lot.qty)),
    )
    lot.qty = rest
  }
  s.gold -= quote.total
  add(s, id, qty)
  return 'Bought ' + qty + ' × ' + goods[id].name
}
// Merchants take anything. Auctioneers have no use for junk.
export const auctionable = (id) => id !== 'junk'
// A lot being written up. Its prices are per unit, so the quantity scales them.
export const draft = (id) => ({
  id,
  qty: 1,
  min: Math.round(goods[id].base * retail * 0.75),
  buy: Math.round(goods[id].base * retail * 1.2),
})
export const lotTotal = (lot, key) =>
  key === 'qty' ? lot.qty : Math.max(1, Math.round(lot[key] * lot.qty))
// Takes what was typed into one field, where prices are for the whole lot.
export function amend(lot, key, n) {
  if (!Number.isSafeInteger(n) || n < 1) return
  lot[key] = key === 'qty' ? n : n / lot.qty
}
export function list(s, id, qty, min, buy) {
  if (
    ![qty, min, buy].every(
      (n) => Number.isSafeInteger(n) && n > 0 && n <= 99999999,
    ) ||
    qty > count(s, id) ||
    min >= buy ||
    !auctionable(id)
  )
    return 'Check quantity and prices. Buyout must exceed the opening bid.'
  add(s, id, -qty)
  s.listings.push({ id, qty, min, buy, due: s.day + 2, key: ++s.serial })
  return 'Lot listed.'
}
export function cancelListing(s, key) {
  const lot = s.listings.find((o) => o.key === key)
  if (!lot) return
  add(s, lot.id, lot.qty)
  s.listings.splice(s.listings.indexOf(lot), 1)
}
export function advance(s) {
  const results = []
  s.day++
  const due = (l) => (l.due ?? s.day) <= s.day
  const closing = s.lots.filter((l) => l.bid && due(l))
  s.lots = s.lots.filter((l) => !l.bid || !due(l))
  for (const lot of closing) {
    const { id, qty, bid, buy, interest } = lot
    const win =
      rand(s) >= Math.min(0.96, interest * 0.11) ||
      bid >= buy * (0.53 + rand(s) * 0.42)
    if (win) add(s, id, qty)
    else s.gold += bid
    s.receipts.unshift({
      id,
      qty,
      amount: bid,
      status: win ? 'Won' : 'Refunded',
    })
    results.push(
      (win ? 'Won ' : 'Outbid · refunded ') +
        coins(bid) +
        ' · ' +
        qty +
        ' × ' +
        goods[id].name,
    )
  }
  for (const { id, qty, min, buy } of s.listings.filter(due)) {
    const interest = demand(s, id)
    const offer = Math.floor(
      worth(s, id) * retail * qty * (0.64 + rand(s) * 0.45 + 0.04 * interest),
    )
    const sold = offer >= min
    if (sold) s.gold += Math.min(buy, offer)
    else add(s, id, qty)
    s.receipts.unshift({
      id,
      qty,
      amount: sold ? Math.min(buy, offer) : 0,
      status: sold ? 'Sold' : 'Returned',
    })
    results.push(
      (sold ? 'Sold for ' + coins(Math.min(buy, offer)) : 'Unsold') +
        ' · ' +
        qty +
        ' × ' +
        goods[id].name,
    )
  }
  s.listings = s.listings.filter((l) => !due(l))
  s.receipts.length = Math.min(6, s.receipts.length)
  tickMarket(s)
  replenish(s)
  for (const result of results) log(s, result)
  return results
}
