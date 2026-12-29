import { ITEMS, count } from './core.js'
import { icon } from './icons.js'

const line = (label, value) => `<div class="row" style="justify-content:space-between">${label}<span class="gold">${value}g</span></div>`

function treasury(s, stock) {
  // Use the same estimate for held, equipped and listed goods. Posting a
  // high asking price should never inflate the value of the player's stock.
  const value = id => Math.round(s.market.fair[id])
  const held = stock.reduce((sum, id) => sum + count(s, id) * value(id), 0)
  const equipped = s.raid.team.reduce((sum, m) => sum + (m.gear ? value(m.gear) : 0), 0)
  let reserved = 0, listed = 0
  for (const order of s.market.orders) {
    if (order.owner !== 'You') continue
    if (order.side === 'buy') reserved += order.qty * order.price
    else listed += order.qty * value(order.id)
  }
  return `<section class="panel stack">
    <h2>Guild treasury</h2>
    <div class="stack" style="gap:7px">
      ${line('Available gold', s.gold)}
      ${line('Buy order escrow', reserved)}
      ${line('Stock on hand', held)}
      ${line('Listed goods', listed)}
      ${line('Equipped gear', equipped)}
    </div>
    ${line('<strong>Estimated wealth</strong>', s.gold + reserved + held + listed + equipped)}
    <small>Goods and gear use estimated market prices. Actual sale prices depend on open bids.</small>
  </section>`
}

function goals(s) {
  const goals = [
    ['Craft your first item', Object.values(s.workshop.xp).some(xp => xp > 0)],
    ['Hire a workshop artisan', Object.keys(s.workshop.team).length > 0],
    ['Learn a trainer recipe', s.workshop.learned.length > 3],
    ['Return from the deepest vault', s.raid.wins > 0],
    ['Hold 500g in available gold', s.gold >= 500]
  ]
  const done = goals.filter(([, achieved]) => achieved).length
  return `<section class="panel stack">
    <h2>Guild milestones <small>${done}/${goals.length}</small></h2>
    ${goals.map(([label, achieved]) => `<div class="row"><span class="${achieved ? 'good' : 'muted'}" aria-label="${achieved ? 'Complete' : 'Pending'}">${achieved ? '✓' : '○'}</span>${label}</div>`).join('')}
    ${done === goals.length ? '<strong class="gold">Guild charter fulfilled</strong>' : ''}
  </section>`
}

function inventory(s, stock) {
  return `<section class="panel stack">
    <h2>Stock on hand</h2>
    ${stock.map(id => `<div class="row">
      ${icon(id)}<span>${ITEMS[id].name} × ${count(s,id)}</span>
      <div class="row" style="margin-left:auto;gap:6px">
        <button data-action="market-item" data-id="${id}" data-side="buy" aria-label="Buy ${ITEMS[id].name}">Buy</button>
        <button data-action="market-item" data-id="${id}" data-side="sell" aria-label="Sell ${ITEMS[id].name}">Sell</button>
      </div>
    </div>`).join('') || `<p class="empty">Your shelves are empty. Buy grain and wild herb to cook your first stew.</p>
      <div class="row">${['grain','herb'].map(id => `<button data-action="market-item" data-id="${id}" data-side="buy">${icon(id)} ${ITEMS[id].name}</button>`).join('')}</div>`}
    <small>Listed items and equipped gear are held separately.</small>
  </section>`
}

export function render(s) {
  const stock = Object.keys(ITEMS).filter(id => count(s, id) > 0)
  return `<div class="grid">
    <div class="stack">${treasury(s, stock)}${goals(s)}</div>
    ${inventory(s, stock)}
    <section class="panel stack"><h2>Recent activity</h2>
      ${s.log.slice(0, 12).map(entry => `<div style="font-size:14px">${entry.replaceAll('&','&amp;').replaceAll('<','&lt;')}</div>`).join('') || '<div class="empty">Your first trades and expeditions will appear here.</div>'}
    </section>
  </div>`
}
