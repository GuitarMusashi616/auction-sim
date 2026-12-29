import { ITEMS, RECIPES, add, count, log } from './core.js'
import { quote, bid, trade } from './market.js'
import { icon } from './icons.js'

const artisans = { Smithing: 'Bryn', Tailoring: 'Linn', Cooking: 'Moss' }
const jobs = Object.keys(artisans)
const training = [0, 2, 5, 12]
const ranks = [0, 5, 15]
const hireCost = 32
const level = (xp, thresholds = training) => thresholds.filter(n => xp >= n).length
const capacity = w => 3 + jobs.filter(job => level(w.xp[job]) === training.length).length
const ready = (s, recipe) => Object.entries(recipe.inputs).every(([id, n]) => count(s, id) >= n)

export function init(s) {
  s.workshop ??= {
    spent: 0,
    xp: Object.fromEntries(jobs.map(job => [job, 0])),
    learned: RECIPES.filter(r => r.level === 1).map(r => r.id),
    team: {}
  }
}

function produce(s, recipe) {
  for (const [id, n] of Object.entries(recipe.inputs)) add(s, id, -n)
  add(s, recipe.id, 1)
}

export function tick(s) {
  const w = s.workshop
  w.spent = 0
  for (const job of jobs) {
    const worker = w.team[job]
    if (!worker?.task) continue
    const recipe = RECIPES.find(r => r.id === worker.task && r.job === job)
    if (!recipe || !w.learned.includes(recipe.id)) continue
    const rank = level(worker.xp, ranks)
    let made = 0
    while (made < rank && s.gold >= 1 && ready(s, recipe)) {
      produce(s, recipe)
      s.gold--
      worker.xp++
      made++
    }
    if (made) {
      log(s, `${artisans[job]} made ${made} × ${ITEMS[recipe.id].name} for ${made}g.`)
      if (level(worker.xp, ranks) > rank) log(s, `${artisans[job]} can now craft ${rank + 1} items per day.`)
    }
  }
}

function shoppingList(s, recipe) {
  const items = []
  let cost = 0
  for (const [id, n] of Object.entries(recipe.inputs)) {
    const qty = n - count(s, id)
    if (qty <= 0) continue
    const price = quote(s, id, 'buy', qty)
    if (price.qty < qty) return null
    items.push({id, qty})
    cost += price.total
  }
  return {items, cost}
}

export function act(s, action, { id, job, price }) {
  const w = s.workshop
  if (action === 'hire-artisan') {
    if (!jobs.includes(job) || w.team[job]) return 'No vacancy.'
    if (level(w.xp[job]) < 2) return `Reach ${job} level 2 first.`
    if (s.gold < hireCost) return 'Not enough gold.'
    s.gold -= hireCost
    w.team[job] = { xp: 0, task: null }
    return `${artisans[job]} joined the workshop. Choose a recipe to start production.`
  }
  if (action === 'pause-artisan') {
    if (!jobs.includes(job) || !w.team[job]) return 'No artisan hired.'
    w.team[job].task = null
    return `${artisans[job]} will wait for a new assignment.`
  }
  const r = RECIPES.find(recipe => recipe.id === id)
  if (!r) return 'Unknown recipe.'
  const current = level(w.xp[r.job])
  if (action === 'learn') {
    if (w.learned.includes(id)) return 'Already learned.'
    if (current < r.level) return `Requires ${r.job} level ${r.level}.`
    if (s.gold < r.cost) return 'Not enough gold.'
    s.gold -= r.cost
    w.learned.push(id)
    return `Learned to make ${ITEMS[id].name}.`
  }
  if (!w.learned.includes(id)) return 'Learn this recipe first.'
  if (action === 'buy-inputs') {
    const list = shoppingList(s, r)
    if (!list) return 'Some materials are unavailable. Place a buy order.'
    if (!list.items.length) return 'You already have all the materials.'
    if (list.cost > s.gold) return 'Not enough gold.'
    if (price !== undefined && Number(price) !== list.cost) return 'Price changed. Review the new total.'
    // Inputs use distinct order books. Validate the whole basket before
    // settling synchronously so the first fill cannot strand a later one.
    for (const {id, qty} of list.items) trade(s, id, 'buy', qty)
    const message = `Bought materials for ${ITEMS[id].name} for ${list.cost}g.`
    log(s, message)
    return message
  }
  if (action === 'assign-artisan') {
    if (!w.team[r.job]) return 'Hire an artisan first.'
    w.team[r.job].task = id
    return `${artisans[r.job]} will make ${ITEMS[id].name} each day while supplies last.`
  }
  if (action === 'craft') {
    if (w.spent >= capacity(w)) return 'Advance a day to refresh your craft slots.'
    if (!ready(s, r)) return 'Buy missing materials at the auction house.'
    produce(s, r)
    w.spent++
    w.xp[r.job]++
    const next = level(w.xp[r.job])
    return `Made ${ITEMS[id].name}.${next > current ? ' ' + r.job + ' reached level ' + next + '!' : ''}`
  }
  return 'Unknown workshop action.'
}

function recipeCard(s, r) {
  const w = s.workshop
  const { id, inputs, job } = r
  const known = w.learned.includes(id)
  const qualified = level(w.xp[job]) >= r.level
  const parts = Object.entries(inputs)
  const prices = parts.map(([key, n]) => quote(s, key, 'buy', n))
  const available = prices.every((price, i) => price.qty === parts[i][1])
  const cost = prices.reduce((sum, price) => sum + price.total, 0)
  const sale = bid(s, id)
  const margin = sale - cost
  const list = shoppingList(s, r)
  const full = w.spent >= capacity(w)
  let button
  if (!known) {
    button = `<button data-action="learn" data-id="${id}" ${!qualified || s.gold < r.cost ? 'disabled' : ''}>${qualified ? 'Learn from trainer' : 'Trainer · Level ' + r.level} · ${r.cost}g</button>`
  } else if (!list) {
    button = '<button disabled>Insufficient listings</button>'
  } else if (list.items.length) {
    button = `<button data-action="buy-inputs" data-id="${id}" data-price="${list.cost}" ${list.cost > s.gold ? 'disabled' : ''}>Buy missing inputs · ${list.cost}g</button>`
  } else {
    button = `<button class="primary" data-action="craft" data-id="${id}" ${full ? 'disabled' : ''}>${full ? 'Out of slots' : 'Craft one'}</button>`
  }
  return `<div class="ws-recipe">
    <button class="ws-product" data-action="market-item" data-id="${id}" data-side="sell" title="Sell at the auction house">
      ${icon(id)}<strong>${ITEMS[id].name}</strong><span class="muted">${count(s, id)} held ↗</span>
    </button>
    <div class="ws-inputs">${parts.map(([key, n]) => `<button data-action="market-item" data-id="${key}" data-side="buy" title="Shop for ${ITEMS[key].name}">${icon(key)} ${ITEMS[key].name} <b class="${count(s, key) >= n ? 'good' : 'bad'}">${count(s, key)}/${n}</b></button>`).join('')}</div>
    <div class="ws-line muted"><span>Inputs ${available ? cost + 'g' : '—'} · Bid ${sale ? sale + 'g' : '—'}</span>
      ${sale && available ? `<b class="${margin < 0 ? 'bad' : 'good'}">${margin > 0 ? '+' : ''}${margin}g</b>` : '<span>No quote</span>'}</div>
    ${button}
  </div>`
}

function staff(s, job, recipes) {
  const w = s.workshop
  const worker = w.team[job]
  if (!worker) {
    const locked = level(w.xp[job]) < 2
    return `<div class="ws-staff"><div class="ws-line"><strong>${artisans[job]}</strong><span class="muted">Apprentice · 1/day</span></div>
      <button data-action="hire-artisan" data-job="${job}" ${locked || s.gold < hireCost ? 'disabled' : ''}>${locked ? 'Hire at level 2' : 'Hire artisan'} · ${hireCost}g</button></div>`
  }
  const rank = level(worker.xp, ranks)
  const task = recipes.find(r => r.id === worker.task)
  const status = !task ? 'Idle' : !ready(s, task) ? 'Needs materials' : !s.gold ? 'Needs gold' : 'Working'
  return `<div class="ws-staff"><div class="ws-line"><strong>${artisans[job]} · Rank ${rank}</strong><span class="${status === 'Working' ? 'good' : 'muted'}">${status}</span></div>
    <div class="ws-line muted"><span>Up to ${rank}/day</span><span>${ranks[rank] ? ranks[rank] - worker.xp + ' crafts to rank up' : 'Master artisan'}</span></div>
    <div class="ws-inputs">${recipes.filter(r => w.learned.includes(r.id)).map(r =>
      `<button data-action="assign-artisan" data-id="${r.id}" aria-pressed="${worker.task === r.id}">${ITEMS[r.id].name}</button>`).join('')}
    ${task ? `<button data-action="pause-artisan" data-job="${job}">Pause</button>` : ''}</div>
  </div>`
}

function discipline(s, job) {
  const xp = s.workshop.xp[job]
  const lv = level(xp)
  const recipes = RECIPES.filter(r => r.job === job)
  const goal = ['Hire an artisan', 'Unlock training', 'Gain a daily craft slot'][lv - 1]
  return `<section class="panel ws-trade">
    <div class="ws-head">
      <div class="ws-line"><h2>${job}</h2><b class="gold">Level ${lv}</b></div>
      <progress max="${training[lv] || xp}" value="${xp}" aria-label="${job} progress"></progress>
      <div class="ws-line muted"><span>${goal || 'Master · +1 daily slot'}</span><span>${xp}${goal ? '/' + training[lv] : ''} crafts</span></div>
    </div>
    ${recipes.map(r => recipeCard(s, r)).join('')}${staff(s, job, recipes)}
  </section>`
}

export function render(s) {
  const slots = capacity(s.workshop)
  return `<div class="ws">
    <div class="ws-banner panel"><strong class="gold">${slots - s.workshop.spent} / ${slots} crafts left today</strong>
      <span>Click a material to buy it or a finished item to sell. Counts show held / required.</span></div>
    <div class="ws-grid">${jobs.map(job => discipline(s, job)).join('')}</div>
    <div class="ws-notes muted"><p>Margins use the best bid minus the cost to replace all inputs, including those you own. A dash means there are too few orders.</p>
    <p>Only your own crafts raise profession levels. Artisans use your stock each day for 1g per item and gain ranks through practice.</p></div>
  </div>`
}
