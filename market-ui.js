import { ITEMS, count } from './core.js'
import { icon } from './icons.js'
import { ask, bid, book, quote, trade, cancel, forecast } from './market.js'

let current, selected = 'ore', side = 'buy', mode = 'instant'
let query = '', filter = 'All items', units = 1, limit = 0
const entries = Object.entries(ITEMS)
const coin = '<svg class="ex-coin" viewBox="0 0 16 16" aria-label="gold"><circle cx="8" cy="8" r="7" fill="#be8139" stroke="#ffe2a3"/><circle cx="8" cy="8" r="5" fill="#efb957" stroke="#8b5722"/><path d="M8 4l2.5 4L8 12 5.5 8Z" fill="#986328"/></svg>'
const money = n => n ? n.toLocaleString() + ' ' + coin : '—'
const escape = value => value.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;')
const number = value => Math.min(9999, Math.max(1, Math.floor(Number(value) || 1)))

export function selectItem(id, direction = 'buy') {
  if (!Object.hasOwn(ITEMS, id)) return
  selected = id
  side = direction
  units = 1
  mode = 'instant'
  query = ''
  filter = 'All items'
}

function chart(values, large = false) {
  if (values.length < 2) return '<span class="muted">No history</span>'
  const min = Math.min(...values), max = Math.max(...values)
  const delta = values.at(-1) - values[0]
  const color = delta === 0 ? 'gold' : delta > 0 ? 'good' : 'bad'
  const width = large ? 330 : 72, height = large ? 74 : 24
  const y = x => max === min ? height/2 : 4 + (height-8)*(max-x)/(max-min)
  const line = values.map((v,i) => `${width*i/(values.length-1)},${y(v)}`).join(' ')
  return `<svg class="ex-chart ${color}" role="img" aria-label="Price history: ${values.join(', ')} gold" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none">
    ${large ? `<defs><linearGradient id="ex-fill" x1="0" y1="0" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".26"/><stop offset="1" stop-color="currentColor" stop-opacity=".01"/></linearGradient></defs>
    <path d="M0 4H330M0 37H330M0 70H330" stroke="var(--line)" stroke-dasharray="3 4"/>
    <polygon points="0,74 ${line} 330,74" fill="url(#ex-fill)"/>` : ''}
    <polyline points="${line}" stroke="currentColor" stroke-width="${large ? 2 : 1.6}" vector-effect="non-scaling-stroke" fill="none" stroke-linejoin="round"/>
    <circle cx="${width}" cy="${y(values.at(-1))}" r="${large ? 3 : 2}" fill="currentColor"/>
  </svg>`
}

function listings(s) {
  const hot = forecast(s).now.items
  return entries.filter(([id, item]) =>
    (filter === 'All items' || item.type === filter || (filter === 'In stock' && count(s,id))) &&
    item.name.toLowerCase().includes(query.toLowerCase().trim())
  ).map(([id, item]) => {
    const held = count(s,id)
    const stock = book(s,id,'sell').reduce((sum,o) => sum + o.qty, 0)
    return `<tr class="${id === selected ? 'ex-active' : ''}">
      <td><button class="ex-item" data-action="market-select" data-id="${id}" aria-pressed="${id === selected}">
        ${icon(id)}<span>${item.name}</span>
        ${held ? `<small title="In your inventory">×${held}</small>` : ''}
        ${hot.includes(id) ? '<span class="ex-hot" title="In demand today" aria-label="In demand today">↑</span>' : ''}
      </button></td>
      <td>${money(bid(s,id))}</td><td>${money(ask(s,id))}</td>
      <td class="muted">${stock}</td><td>${chart(s.market.history[id])}</td>
    </tr>`
  }).join('') || '<tr><td colspan="5" class="ex-no-match">No matching items</td></tr>'
}

function catalogue(s) {
  return `<section class="panel ex-list">
    <div class="ex-tools">
      <label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg>
      <input id="ex-query" type="search" aria-label="Search items" placeholder="Search items…" value="${escape(query)}"></label>
      <select id="ex-filter" aria-label="Filter items">${['All items','Material','Smithing','Tailoring','Cooking','In stock'].map(f=>`<option value="${f}" ${f===filter?'selected':''}>${f==='Material'?'Materials':f==='In stock'?'In my bag':f}</option>`).join('')}</select>
    </div>
    <table aria-label="Auction listings"><thead><tr>
      <th>Item</th><th title="Highest buyer offer">Bid</th><th title="Lowest seller price">Ask</th><th title="Units listed for sale">Stock</th><th>Trend</th>
    </tr></thead><tbody id="ex-rows">${listings(s)}</tbody></table>
    <div class="ex-key muted"><span><b class="good">↑</b> In demand</span><span>× Qty in your bag</span><span>Prices in gold ${coin}</span></div>
  </section>`
}

function receipt(s) {
  const instant = mode === 'instant'
  const q = quote(s,selected,side,units)
  const qty = instant ? q.qty : units
  const total = instant ? q.total : units*limit
  const buying = side === 'buy'
  const problem = !qty ? (buying ? 'No sellers · Place a buy order' : 'No buyers · Place a sell order') :
    buying && total > s.gold ? 'Not enough gold' :
    !buying && qty > count(s,selected) ? 'Not enough in your bag' : ''
  return `<div class="ex-flex muted"><span>${instant ? 'Total' : buying ? 'Gold reserved' : 'Potential sale'}</span><strong class="gold">${money(total)}</strong></div>
  <button class="primary ex-submit" data-action="market-trade" ${problem?'disabled':''}>${problem || (instant ? `${buying?'Buy':'Sell'} ${qty} × ${ITEMS[selected].name}` : `Place ${side} order for ${qty}`)}</button>
  <div class="ex-note muted">${instant ? (qty < units && qty ? `Only ${qty} available at current listings.` : 'Fills at the best available prices, then the next best.') :
    (buying ? 'Gold is held for 5 days. Higher bids attract gatherers.' : 'Items are held for 5 days. Cancel to return unsold stock.')}</div>`
}

function depth(s, direction) {
  const orders = book(s,selected,direction)
  const levels = new Map()
  for (const {price,qty} of orders) levels.set(price, (levels.get(price) || 0) + qty)
  const max = Math.max(...levels.values())
  return `<div class="ex-levels ${direction}"><div class="ex-flex muted"><span>${direction==='buy'?'Bids':'Asks'}</span>Qty</div>
    ${[...levels].slice(0,3).map(([price,qty]) => `<div class="ex-flex" style="--depth:${100*qty/max}%"><b>${money(price)}</b>${qty}</div>`).join('') || '<span class="muted">No orders</span>'}</div>`
}

function marketActivity(s) {
  const { agents, gathered } = s.market
  const material = ITEMS[selected].type === 'Material'
  const buyers = book(s,selected,'buy')
  const sellers = book(s,selected,'sell')
  const supply = material ? gathered[selected] :
    agents.filter(a => a.role === 'Artisan' && a.product === selected).length
  const demand = material ? buyers.reduce((n,o) => n + o.qty, 0) :
    agents.filter(a => a.role === 'Adventurer' && a.need === selected && !count(a,selected)).length
  const tip = material ? 'Higher and larger buy orders draw gatherers to this resource on their next trip.' :
    forecast(s).now.items.includes(selected) ? 'Today’s event raises the chance that adventurers seek this item and pay more for it.' :
    'Adventurers may seek an item before they can afford to bid. Unsold stock pushes artisans to cut prices.'
  const leaders = [buyers[0] && `Top bid · ${buyers[0].owner}`, sellers[0] && `Best ask · ${sellers[0].owner}`].filter(Boolean)
  return `<div class="ex-activity">
    <h3>Supply &amp; demand</h3>
    <div class="ex-flex">
      <span><b>${supply}</b> ${material ? 'gathered today' : 'rival artisans'}</span>
      <span><b>${demand}</b> ${material ? 'units on funded bids' : 'companies seeking'}</span>
    </div>
    <div class="ex-note muted">${tip}</div>
    ${leaders.length ? `<div class="ex-flex gold">${leaders.map(line=>`<span>${line}</span>`).join('')}</div>` : ''}
  </div>`
}

function ticket(s) {
  const item = ITEMS[selected]
  const history = s.market.history[selected]
  const delta = history.at(-1) - history[0]
  const change = history[0] ? Math.round(100 * delta / history[0]) : 0
  return `<section class="panel ex-ticket">
    <div class="ex-heading">${icon(selected)}<div><h2>${item.name}</h2><span class="muted">${item.type} · ${count(s,selected)} in bag</span></div>
      <strong class="ex-last">${money(history.at(-1))}<small class="${change>0?'good':change<0?'bad':'muted'}">${change>0?'+':''}${change}%</small></strong>
    </div>
    <div class="ex-flex muted"><span>${history.length}-day price history</span><span>${s.market.volume[selected] || 0} traded today</span></div>
    ${chart(history,true)}
    <div class="ex-tabs">${['buy','sell'].map(d=>`<button data-action="market-side" data-side="${d}" aria-pressed="${side===d}">${d==='buy'?'Buy':'Sell'}</button>`).join('')}</div>
    <div class="ex-form">
      <label>Order type<select id="ex-mode"><option value="instant">Instant</option><option value="limit" ${mode==='limit'?'selected':''}>Limit order</option></select></label>
      <label>Quantity<span class="ex-step"><button data-action="market-step" data-n="-1" aria-label="Decrease quantity">−</button><input aria-label="Quantity" type="number" id="ex-units" value="${units}" min="1" max="9999"><button data-action="market-step" data-n="1" aria-label="Increase quantity">+</button></span></label>
    </div>
    <label id="ex-price" ${mode==='instant'?'hidden':''}>Limit price per item (gold)<input id="ex-limit" type="number" value="${limit || item.base}" min="1" max="9999"></label>
    <div id="ex-receipt" aria-live="polite">${receipt(s)}</div>
    <div class="ex-depth"><h3>Order book</h3><div>${depth(s,'buy')}${depth(s,'sell')}</div></div>
    ${marketActivity(s)}
  </section>`
}

function openOrders(s) {
  const mine = s.market.orders.filter(o => o.owner === 'You')
  if (!mine.length) return ''
  return `<section class="panel ex-orders"><h3>My open orders</h3>${mine.map(o =>
    `<div class="ex-flex"><span>${o.side==='buy'?'Buy':'Sell'} ${o.qty} × ${ITEMS[o.id].name} at ${money(o.price)} · <span class="muted">${o.expires-s.day}d left</span></span>
    <button data-action="market-cancel" data-key="${o.key}">Cancel</button></div>`).join('')}</section>`
}

export function render(s) {
  current = s
  return `<div class="ex-market">${catalogue(s)}<div class="ex-right">${ticket(s)}${openOrders(s)}</div></div>`
}

export function act(s, action, data) {
  switch (action) {
    case 'market-select':
      selected = data.id
      units = 1
      mode = 'instant'
      if (globalThis.matchMedia?.('(max-width: 880px)').matches)
        requestAnimationFrame(() => document.querySelector('.ex-ticket')?.scrollIntoView({block:'start'}))
      break
    case 'market-side':
      side = data.side
      if (mode === 'limit') limit = suggestedPrice(s)
      break
    case 'market-step': units = number(units + Number(data.n)); break
    case 'market-trade':
      return trade(s, selected, side, mode === 'instant' ? quote(s,selected,side,units).qty : units, mode === 'instant' ? 0 : limit)
    case 'market-cancel': return cancel(s,data.key)
  }
  return ''
}

function suggestedPrice(s) {
  return (side === 'buy' ? bid(s,selected) : ask(s,selected)) || ITEMS[selected].base
}

globalThis.document?.addEventListener('input', ({target}) => {
  const {id,value} = target
  if (!id.startsWith('ex-')) return
  if (id === 'ex-query' || id === 'ex-filter') {
    if (id === 'ex-query') query = value
    else filter = value
    document.getElementById('ex-rows').innerHTML = listings(current)
    return
  }
  if (id === 'ex-mode') {
    mode = value
    limit = suggestedPrice(current)
    document.getElementById('ex-price').hidden = mode === 'instant'
    document.getElementById('ex-limit').value = limit
  }
  if (id === 'ex-limit') limit = number(value)
  if (id === 'ex-units') units = number(value)
  document.getElementById('ex-receipt').innerHTML = receipt(current)
})
globalThis.document?.addEventListener('change', ({target}) => {
  if (target.id === 'ex-limit' || target.id === 'ex-units') target.value = number(target.value)
})
