import { picture } from './art.js'
import { display } from './world.js'
import { count, log } from './core.js'
import { forecast } from './market.js'
import {
  goods,
  held,
  rankFees,
  visiblePlans,
  migrateSkills,
  ranks,
  jobs,
  stations,
  gates,
  slots,
  train,
  study,
  cast,
  finish,
  recipe,
  repair,
} from './crafts.js'
import {
  start,
  syncMarket,
  tradable,
  setVolume,
  counters,
  price,
  payout,
  shop,
  purchase,
  openLots,
  quoteUnits,
  purchaseUnits,
  list,
  cancelListing,
} from './town.js'
import {
  heroes,
  equipment,
  enemies,
  dungeons,
  level,
  recruit,
  hire,
  equip,
  dismiss,
  attack,
  health,
  consume,
  enter,
  step,
} from './combat.js'

const key = 'ember-exchange-v2'
let s
try {
  s = JSON.parse(localStorage.getItem(key))
} catch {}
s ??= start()
migrateSkills(s)
for (const m of s.team)
  if (m.armor && goods[m.armor].slot !== 'armor') {
    m[goods[m.armor].slot] = m.armor
    delete m.armor
  }
syncMarket(s)
const $ = (q) => document.querySelector(q)
const pages = [
  'Auction House',
  'Professions Hall',
  'Workshop',
  'Market Square',
  'Dungeons',
]
const scenes = ['auction', 'trainers', 'home', 'market', 'portal']
const faces = {
  auction: [
    [
      'Grizz Goldhand',
      'Auctioneer',
      'A purse full of coin or a pack full of wares? Either way, I can help.',
    ],
    [
      'Vexa Quickquill',
      'Auctioneer',
      'Let the impatient pay full price. A good bid and a little patience go a long way.',
    ],
  ],
  trainers: [
    [
      'Pippa Pepperpot',
      'Cooking',
      'Come closer, dear. The secret to a good stew is knowing when to stop stirring.',
    ],
    [
      'Brom Ironbrow',
      'Blacksmithing',
      'Steel takes patience. Grab a hammer and I’ll teach you to hear the iron sing.',
    ],
    [
      'Rix Sparkplug',
      'Engineering',
      'Still got all ten fingers? Excellent. Let’s make something loud.',
    ],
  ],
  masters: [
    [
      'Lira Silksong',
      'Tailoring',
      'A single thread can turn a blade, if you weave it well.',
    ],
    [
      'Mother Rue',
      'Alchemy',
      'A drop for the sick, two for the brave. Shall we brew?',
    ],
    [
      'Oryn Nightveil',
      'Enchanting',
      'A rune gives steel a voice. Listen closely.',
    ],
  ],
  market: [
    [
      'Ivy Fernleaf',
      'Provisions & remedies',
      'Fresh bread, spring water and a few herbs from my garden.',
    ],
    [
      'Tarn Stonehide',
      'Supplies & repairs',
      'Bring me your battered steel. I’ll have it fit for battle by sundown.',
    ],
  ],
}
let page = s.fight ? 4 : 0,
  wing = 0,
  panel = '',
  npc = 0,
  j = 0,
  bag = false,
  filter = 'Materials',
  selected = '',
  member = 0,
  chosen = '',
  bidding = false,
  timer
const scene = () => (page === 1 && wing ? 'masters' : scenes[page])
const join = (a, fn) => a.map(fn).join('')
const btn = (a, label, v = '', off = false, cls = '') =>
  `<button data-a="${a}" data-v="${v}" class="${cls}" ${off ? 'disabled' : ''}>${label}</button>`
const uses = {
  ore: 'Smelt into weapons, armor and mechanisms.',
  coal: 'Fuel for smithing and engineering.',
  flax: 'Weave into garments at the loom.',
  hide: 'Leather for packs, cloaks and equipment.',
  grain: 'Staple for meals and potions.',
  herb: 'Season meals or brew healing draughts.',
  crystal: 'Rare reagent for masterwork equipment and magic.',
  junk: 'Trade at a merchant for coins.',
}
const describe = (id) => {
  const { slot, power } = goods[id]
  return (
    uses[id] ||
    '+' +
      power +
      ' ' +
      {
        weapon: 'attack',
        armor: 'HP · Chest',
        head: 'HP · Head',
        back: 'HP · Back',
        enchant: 'rune damage',
        food: 'party HP next fight',
        health: 'healing below 55% HP',
        mana: 'damage on next strike',
      }[slot]
  )
}
const coins = (n, all = false) =>
  '<b class="coins">' +
  join([Math.floor(n / 10000), Math.floor(n / 100) % 100, n % 100], (v, i) =>
    v || all || (!n && i === 2)
      ? `<span>${v}<em class="metal${i}" role="img" aria-label="${['Gold', 'Silver', 'Copper'][i]}"></em></span>`
      : '',
  ) +
  '</b>'
const wallet = () => '<div class="wallet">' + coins(s.gold, true) + '</div>'
const grid = (html) => (html ? '<div class="grid">' + html + '</div>' : '')
function tile(
  id,
  n,
  a = '',
  cost = null,
  off = false,
  active = false,
  hint = '',
  value = id,
) {
  const label =
    goods[id].name + ' · ' + describe(id) + (hint ? ' · ' + hint : '')
  return `<button class="tile ${active ? 'active' : ''}" data-item="${id}" aria-label="${label} × ${n}${cost == null ? '' : ' · ' + cost + ' copper'}" data-hint="${hint}" ${a && !off ? 'data-a="' + a + '" data-v="' + value + '"' : 'aria-disabled="true"'}>${picture(id)}<b class="qty">${n}</b>${cost == null ? '' : coins(cost)}</button>`
}
function stacks(items) {
  const totals = {}
  for (let entry of items) {
    if (typeof entry === 'string') {
      const [n, name] = entry.split(' × ')
      entry = goods[entry]
        ? { id: entry, qty: 1 }
        : {
            id: Object.keys(goods).find((k) => goods[k].name === name),
            qty: Number(n),
          }
    }
    if (goods[entry.id]) totals[entry.id] = (totals[entry.id] || 0) + entry.qty
  }
  return grid(join(Object.entries(totals), ([id, n]) => tile(id, n)))
}
const row = (a, b = '') =>
  `<div class="row"><div>${a}</div><div>${b}</div></div>`
const title = (t) => `<h2>${t}</h2>`
const action = (a, t, v = '', off = false) =>
  btn(a, (a === 'repair' ? picture('anvil') : '') + t, v, off, 'choice')
const portrait = (m) =>
  '<canvas class="portrait" data-hero="' +
  JSON.stringify(m).replaceAll('"', '&quot;') +
  '" width="160" height="160"></canvas>'
function notify(t) {
  clearTimeout(timer)
  $('#toast').textContent = t
  timer = setTimeout(() => ($('#toast').textContent = ''), 3400)
}
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(s))
  } catch {
    notify('Storage unavailable. Progress is temporary.')
  }
}
function people() {
  const group = faces[scene()]
  return join(group, ([name, role], i) => {
    return `<button class="person" data-a="talk" data-v="${i}"><b>${name}</b><small>‹ ${role} ›</small></button>`
  })
}
function workshop() {
  const keys = Object.keys(s.skills)
  if (!keys.length)
    return `<div class="dock">Your workshop awaits its first craft. ${btn('page', 'Visit Professions Hall', 1)}</div>`
  return `<div class="benches">${join(keys, (k) => {
    const { rank, level } = s.skills[k]
    return btn(
      'bench',
      `<b>${stations[k]}</b><small>${ranks[rank]} · Skill ${level}</small>`,
      k,
    )
  })}</div>`
}
function world() {
  const crafting = page === 1
  const sub = crafting
    ? `<div class="dock">${btn('wing', 'Forge Hall', 0, false, !wing ? 'active' : '')}${btn('wing', 'Arcane Hall', 1, false, wing ? 'active' : '')}<span>${Object.keys(s.skills).length} / ${slots(s)} professions</span></div>`
    : ''
  const content = faces[scene()]
    ? people() + sub
    : page === 2
      ? workshop()
      : s.fight
        ? battle()
        : `<div class="dock">${btn('panel', dungeons[s.dungeon] + ' · Select dungeon', 'map')}${btn('panel', 'Assemble party · ' + s.team.length + '/3', 'party')}${btn('panel', 'Recruit mercenaries', 'hire')}${btn('enter', 'Enter dungeon', 0, !s.team.length, 'active')}</div>`
  return `<div class="world ${scene()}">${content}</div>`
}
function dialogue() {
  const [name, role, text] = faces[scene()][npc]
  let options
  if (page === 0)
    options =
      action('panel', 'Browse the auction house', 'browse') +
      action('panel', 'List a lot for sale', 'sell')
  if (page === 3)
    options =
      action('panel', 'Show me your wares', 'shop') +
      (npc ? repairs(false) : '')
  if (page === 1) {
    const skill = s.skills[j],
      rank = skill ? skill.rank + 1 : 0
    const locked = !skill && Object.keys(s.skills).length >= slots(s)
    options = locked
      ? '<p>Unlock more trades with every four crafts or new dungeon cleared.</p>'
      : rank < 5
        ? action(
            'train',
            'Learn ' +
              ranks[rank] +
              ' ' +
              role +
              (rank
                ? ' · Skill ' + gates[rank] + ' · ' + coins(rankFees[rank])
                : ' · Free'),
            j,
            s.gold < rankFees[rank] || (skill?.level ?? 1) < gates[rank],
          )
        : ''
    if (skill)
      options =
        '<small>' +
        ranks[skill.rank] +
        ' · Skill ' +
        skill.level +
        '</small>' +
        options +
        action('panel', 'Teach me a recipe', 'lessons') +
        action('page', 'Visit workshop', 2)
  }
  return (
    title(name) +
    '<small>' +
    role +
    '</small><blockquote>“' +
    text +
    '”</blockquote>' +
    options
  )
}
const repairs = (smith) =>
  action(
    'repair',
    `Repair all · ${s.broken.length} damaged · ${smith ? 'Free' : coins(s.broken.length * 250)}`,
    Number(smith),
    !s.broken.length || (!smith && s.gold < s.broken.length * 250),
  )
function cookbook(learn) {
  const skill = s.skills[j]
  return (
    title(jobs[j] + ' · ' + ranks[skill.rank]) +
    `<p>Skill ${skill.level}${gates[skill.rank + 1] ? ' / ' + gates[skill.rank + 1] : ''}</p>` +
    (join(visiblePlans(s, j, learn), ({ id }) => {
      const { level, rank, color, chance, fee, duration, inputs, ready } =
          recipe(s, id),
        known = s.known.includes(id),
        locked = skill.level < level || skill.rank < rank
      const materials = join(Object.entries(inputs), ([k, n]) =>
        tile(k, count(s, k) + '/' + n, '', null, false, count(s, k) < n),
      )
      return row(
        `<div class="formula">${tile(id, 1)} ← ${materials}</div><small class="${locked ? 'red' : color}">${ranks[rank]} · Skill ${level} · ${duration / 1000}s · ${chance}% +1</small>`,
        learn
          ? known
            ? 'Known'
            : btn('study', coins(fee), id, locked || s.gold < fee)
          : btn('cast', j === 0 ? 'Cook' : 'Craft', id, !ready || s.cast),
      )
    }) || '<p>Learn a recipe from your trainer first.</p>') +
    (!learn && j === 1 ? repairs(true) : '')
  )
}
function backpack() {
  return (
    btn('bag', '×', '', '', 'close') +
    title('Backpack') +
    (grid(
      join(held(s), (id) => {
        const slot = goods[id].slot,
          usable = ['food', 'mana', 'health'].includes(slot)
        const off = slot === 'food' ? s.food || s.fight : s.boost?.[slot]
        return tile(
          id,
          count(s, id),
          usable ? 'use' : '',
          null,
          off,
          false,
          usable
            ? off
              ? 'Already prepared or in combat'
              : 'Click to prepare'
            : '',
        )
      }),
    ) || '<p>Empty</p>') +
    (s.broken.length ? title('Damaged') + stacks(s.broken) : '') +
    `<small>Prepared　♥ +${s.food || 0} HP　✚ ${s.boost?.health || 0}　<span class="mana">◆</span> ${s.boost?.mana || 0}</small>`
  )
}
function store() {
  return (
    title('Merchant counter') +
    grid(
      join(Object.keys(counters[npc]), (id) =>
        tile(
          id,
          s.stock[id],
          'buy',
          price(id),
          !s.stock[id] || s.gold < price(id),
          false,
          'Purchase one',
        ),
      ),
    ) +
    (npc ? repairs(false) : '') +
    title('Sell from backpack') +
    (grid(
      join(held(s), (id) =>
        tile(id, count(s, id), 'dump', payout(id), false, false, 'Sell one'),
      ),
    ) || '<p>Empty</p>') +
    btn('labor', 'Caravan work　+ ' + coins(800), '', s.worked === s.day)
  )
}
const field = (id, label, n) =>
  `<label>${label}<input type="number" min="1" id="${id}" value="${n}"></label>`
function prices(id) {
  const history = s.market.history[id]
  const unit = coins(Math.round((s.market.fair[id] || goods[id].base) * 100))
  if (!history) return '<small>Guide price · ' + unit + ' each</small>'
  const peak = Math.max(...history)
  const bars = join(
    history,
    (v) => `<span style="height:${(100 * v) / peak}%"></span>`,
  )
  return `<small>Fair · ${unit} each <span class="trend" title="Recent wholesale prices">${bars}</span></small>`
}
const units = (lots) => lots.reduce((sum, l) => sum + l.qty, 0)
const bids = (lots) =>
  join(lots, ({ key, id, qty, bid, min, buy, interest }) =>
    row(
      tile(id, qty) +
        ' ' +
        interest +
        (interest === 1 ? ' rival' : ' rivals') +
        (bid ? ' · Bid ' + coins(bid) : ''),
      `<div class="order">${field('bid' + key, '', bid ? bid + 1 : min)}${btn('bid', 'Bid', key)}${btn('instant', 'Buyout ' + coins(buy), key, s.gold + (bid || 0) < buy)}</div>`,
    ),
  )
// Keeps the Buy button in step with the quantity field and the current lots.
function tally() {
  const input = $('#amount')
  if (!input) return
  const stock = units(openLots(s, chosen)),
    quote = quoteUnits(s, chosen, Number(input.value)),
    button = $('[data-a="units"]')
  input.max = stock
  button.disabled = !quote || s.gold < quote.total
  button.dataset.v = quote?.total ?? ''
  button.innerHTML = quote
    ? 'Buy · ' + coins(quote.total)
    : Number(input.value) > stock
      ? stock + ' available'
      : 'Buy'
}
function exchange() {
  const { now } = forecast(s)
  const tabs = ['Materials', 'Equipment', 'Consumables', 'My auctions']
  const bar =
    title('Auction House') +
    '<small>' +
    now.name +
    ' · ' +
    now.text +
    '</small><div class="tabs">' +
    join(tabs, (t) =>
      btn(
        'filter',
        t,
        t,
        false,
        t === filter && panel === 'browse' ? 'active' : '',
      ),
    ) +
    btn('panel', 'Sell', 'sell') +
    '</div>'
  if (panel === 'sell') {
    const stock = held(s).filter((id) => id !== 'junk')
    if (!stock.includes(selected)) selected = ''
    return (
      bar +
      (stock.length
        ? grid(
            join(stock, (id) =>
              tile(id, count(s, id), 'select', null, false, id === selected),
            ),
          ) +
          (selected
            ? prices(selected) +
              `<p>Lot prices in copper</p>${field('qty', 'Quantity', 1)}${field('min', 'Opening bid', goods[selected].base * 75)}${field('buy', 'Buyout', goods[selected].base * 120)}${btn('list', 'List lot')}`
            : '')
        : '<p>Your backpack has no tradable items.</p>')
    )
  }
  const mine = filter === tabs[3]
  const category = (id) =>
    !goods[id].slot ? 0 : equipment.includes(goods[id].slot) ? 1 : 2
  const lots = s.lots.filter((l) =>
    mine ? l.bid : tabs.indexOf(filter) === category(l.id),
  )
  const stock = (
    mine
      ? [...new Set(lots.map((l) => l.id))]
      : tradable.filter((id) => tabs.indexOf(filter) === category(id))
  ).sort((a, b) => goods[a].base - goods[b].base || a.localeCompare(b))
  if (!lots.some((l) => l.id === chosen)) chosen = ''
  const listings = mine
    ? join(s.listings, (l) =>
        row(
          tile(l.id, l.qty) + ' ' + coins(l.min) + ' – ' + coins(l.buy),
          btn('cancel', 'Withdraw', l.key),
        ),
      )
    : ''
  return (
    bar +
    listings +
    (stock.length
      ? grid(
          join(stock, (id) => {
            const offers = mine
              ? lots.filter((l) => l.id === id)
              : openLots(s, id)
            if (!lots.some((l) => l.id === id))
              return tile(id, 0, '', null, true, false, 'Sold out')
            return tile(
              id,
              units(offers),
              'choose',
              mine ? null : (quoteUnits(s, id, 1)?.total ?? null),
              false,
              id === chosen,
              mine ? 'View bids' : 'Price each',
            )
          }),
        ) +
        (!chosen
          ? ''
          : title(goods[chosen].name) +
            prices(chosen) +
            (mine
              ? ''
              : `<div class="order buy">${field('amount', 'Quantity', 1)}${btn('units', '')}</div>` +
                btn('bids', 'Bid on whole lots', '', false, 'choice')) +
            (mine || bidding ? bids(lots.filter((l) => l.id === chosen)) : ''))
      : listings
        ? ''
        : '<p>No matching lots.</p>') +
    (mine && s.receipts.length
      ? title('Recent trades') +
        join(s.receipts, ({ id, qty, amount, status }) =>
          row(tile(id, qty) + ' ' + status, amount ? coins(amount) : ''),
        )
      : '')
  )
}
function party(hiring) {
  return (
    title(
      hiring ? 'Recruit mercenaries' : 'Your party · ' + s.team.length + '/3',
    ) +
    join(hiring ? s.offers : s.team, (m, i) =>
      row(
        portrait(m) +
          heroes[m.type] +
          ' · Lv ' +
          m.lv +
          '<small>' +
          health(m) +
          ' HP · ' +
          attack(m) +
          ' attack</small>',
        hiring
          ? btn(
              'hire',
              'Hire · ' + coins(m.cost),
              i,
              s.gold < m.cost || s.team.length === 3,
            )
          : btn('gear', 'Equip', i) + btn('dismiss', 'Dismiss', i),
      ),
    ) +
    (hiring
      ? btn('panel', 'Review party', 'party')
      : btn('panel', 'Recruit mercenaries', 'hire') +
        btn(
          'enter',
          'Enter ' + dungeons[s.dungeon],
          0,
          !s.team.length,
          'active',
        )) +
    '<p>Prepare supplies in your backpack. Fallen recruits leave damaged gear behind.</p>'
  )
}
function gear() {
  const m = s.team[member]
  return (
    title(heroes[m.type] + ' · Lv ' + m.lv) +
    row(portrait(m), health(m) + ' HP · ' + attack(m) + ' attack') +
    grid(
      join(equipment, (slot) => {
        const name = {
          weapon: 'Weapon',
          head: 'Head',
          armor: 'Chest',
          back: 'Back',
          enchant: 'Rune',
        }[slot]
        return (
          '<div class="slot">' +
          (m[slot]
            ? tile(m[slot], 1, 'equip', null, false, false, 'Remove', slot)
            : '<div class="empty">+</div>') +
          name +
          '</div>'
        )
      }),
    ) +
    title('Backpack') +
    (grid(
      join(
        held(s).filter((id) => equipment.includes(goods[id].slot)),
        (id) => tile(id, count(s, id), 'equip', null, false, false, 'Equip'),
      ),
    ) || '<p>No equipment.</p>') +
    btn('panel', 'Back to party', 'party')
  )
}
function battle() {
  const f = s.fight
  const bar = (hp, max) =>
    `<progress max="${max}" value="${hp}"></progress> ${hp} HP`
  return `<div class="arena"><div class="allies">${join(s.team, (m, i) => `<div class="${m.hp ? '' : 'dead'}">${heroes[m.type]}${bar(m.hp, health(m))}${f.hp && f.target === i ? '<strong>−' + f.hit + '</strong>' : ''}</div>`)}</div>
 <div class="foe">${f.wave === 3 ? 'Boss' : 'Wave ' + (f.wave + 1)} · ${enemies[f.type - 6]}${bar(f.hp, f.max)}<strong>${!f.hp ? 'Defeated' : f.damage ? '−' + f.damage : ''}</strong></div></div>
 <div class="dock">${stacks(f.loot)}${f.gold ? coins(f.gold) : 'Battle begins'}</div>`
}
const panels = {
  talk: dialogue,
  lessons: () => cookbook(true),
  bench: () => cookbook(false),
  shop: store,
  browse: exchange,
  sell: exchange,
  hire: () => party(true),
  party: () => party(false),
  gear,

  map: () =>
    title('Choose a dungeon') +
    join(dungeons, (name, i) =>
      action(
        'map',
        name +
          ' · Lv ' +
          level(i) +
          (i > s.cleared ? ' · Locked' : i < s.cleared ? ' · Cleared' : ''),
        i,
        i > s.cleared,
      ),
    ),
  report: () =>
    title(s.report.won ? 'Victory' : 'Party defeated') +
    stacks(s.report.loot) +
    coins(s.report.gold) +
    (s.broken.length ? title('Damaged') + stacks(s.broken) : '') +
    row(btn('panel', 'Party', 'party'), btn('panel', 'Choose dungeon', 'map')),
  guide: () =>
    title('Market settings') +
    join(
      [
        ['speed', 'Transaction speed'],
        ['volume', 'Goods volume'],
      ],
      ([id, name]) =>
        `<label class="slider">${name} <output>${s[id]}×</output><input id="${id}" type="range" min="0.5" max="${id === 'speed' ? 4 : 3}" step="0.5" value="${s[id]}"></label>`,
    ) +
    '<small>At 1×, bids settle in 30–60 seconds. Empty shelves refill over 10–30 minutes. Higher volume adds stock gradually.</small>' +
    title('Emberfall') +
    '<p>1–5 travel · B backpack · Right click or Esc to go back</p><p>Choose two professions. Four crafts or a dungeon clear unlock another. Click food and potions to prepare them. Equip recruits before battle. Repair fallen allies’ gear at Tarn’s counter.</p>' +
    btn('reset', 'Start over'),
}
function render(keep = false) {
  const focused = keep ? document.activeElement?.id : null
  const top = $('.window')?.scrollTop || 0
  const drafts = keep
    ? [...document.querySelectorAll('.window input')].map((el) => [
        el.id,
        el.value,
      ])
    : []
  $('header').innerHTML =
    '<div class="brand">' +
    picture(['bank', 'castle', 'anvil', 'stall', 'portal'][page]) +
    '<div><small>Emberfall</small><h1>' +
    (s.fight ? dungeons[s.dungeon] : pages[page]) +
    '</h1></div></div>' +
    wallet() +
    btn('guide', 'Menu') +
    btn('bag', picture('bag') + '<span>Backpack</span>', 0, false, 'bag')
  $('.bag').setAttribute('aria-label', 'Backpack')
  $('nav').innerHTML = join(pages, (p, i) =>
    btn(
      'page',
      '<kbd>' + (i + 1) + '</kbd>' + p,
      i,
      s.fight,
      page === i ? 'active' : '',
    ),
  )
  $('main').innerHTML = world()
  $('#overlay').innerHTML = panel
    ? `<div class="shade" data-a="close"></div><section class="window ${panel === 'browse' || panel === 'sell' ? 'wide' : ''}">${btn('close', '×', '', '', 'close')}${panels[panel]()}</section>`
    : ''
  if (panel && keep) {
    $('.window').scrollTop = top
    for (const [id, value] of drafts) {
      const input = document.getElementById(id)
      if (
        input &&
        (!id.startsWith('bid') || Number(value) > Number(input.value))
      )
        input.value = value
    }
  }
  tally()
  $('aside').hidden = !bag
  if (bag) $('aside').innerHTML = backpack()
  $('#progress').innerHTML = s.cast
    ? `<div>${goods[s.cast.id].name}<progress max="${s.cast.end - s.cast.start}" value="0"></progress></div>`
    : ''
  if (focused) document.getElementById(focused)?.focus({ preventScroll: true })
  display(scene(), s, panel, npc)
  save()
}
const number = (id) => Number($('#' + id).value)
const trail = []
function back() {
  if (bag) {
    bag = false
    $('aside').hidden = true
    tip.hidden = true
    return
  } else if (panel === 'browse' && chosen) chosen = ''
  else if (panel === 'sell' && selected) selected = ''
  else if (trail.length) {
    const prev = trail.pop()
    ;({ page, panel, filter, chosen, selected, wing, npc, j, member } = prev)
  } else panel = ''
  tip.hidden = true
  render()
}
document.addEventListener('contextmenu', (e) => {
  e.preventDefault()
  back()
})
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-a]')
  if (!b || b.disabled) return
  const { a, v } = b.dataset,
    n = Number(v),
    old = panel
  let msg
  if (['close', 'enter'].includes(a)) {
    trail.length = 0
    chosen = selected = ''
  } else if (
    [
      'talk',
      'panel',
      'guide',
      'bench',
      'wing',
      'gear',
      'filter',
      'map',
      'page',
    ].includes(a)
  ) {
    const repeated =
      (a === 'wing' && wing === n) ||
      (a === 'page' && page === n && !panel) ||
      (a === 'filter' && filter === v && panel === 'browse' && !chosen) ||
      (a === 'guide' && panel === 'guide') ||
      (a === 'panel' && panel === v)
    if (!repeated)
      trail.push({
        page,
        panel,
        filter,
        chosen,
        selected,
        wing,
        npc,
        j,
        member,
      })
    if (a === 'filter' || a === 'panel' || a === 'page') chosen = selected = ''
  }
  if (a === 'bag') {
    bag = !bag
    $('aside').hidden = !bag
    if (bag) $('aside').innerHTML = backpack()
    return
  } else if (a === 'use') consume(s, v)
  else if (a === 'guide') {
    bag = false
    panel = 'guide'
  } else if (a === 'reset') {
    if (confirm('Erase your progress and start again?')) {
      localStorage.removeItem(key)
      location.reload()
    }
    return
  } else if (a === 'close') panel = ''
  else if (a === 'page') {
    notify('')
    page = n
    panel = ''
    bag = false
    wing = 0
  } else if (a === 'wing') wing = n
  else if (a === 'talk') {
    npc = n
    j = n + wing * 3
    panel = 'talk'
  } else if (a === 'panel') panel = v
  else if (a === 'train') msg = train(s, j)
  else if (a === 'study') msg = study(s, v)
  else if (a === 'bench') {
    j = n
    panel = 'bench'
  } else if (a === 'cast') cast(s, v, Date.now())
  else if (a === 'repair') msg = repair(s, n)
  else if (a === 'buy' || a === 'dump') msg = shop(s, v, a === 'buy')
  else if (a === 'filter') {
    filter = v
    panel = 'browse'
  } else if (a === 'choose') {
    chosen = v
    bidding = false
  } else if (a === 'bids') bidding = !bidding
  else if (a === 'units') msg = purchaseUnits(s, chosen, number('amount'), n)
  else if (a === 'select') selected = v
  else if (a === 'list') {
    const before = s.listings.length
    msg = list(s, selected, number('qty'), number('min'), number('buy'))
    if (s.listings.length > before) {
      filter = 'My auctions'
      panel = 'browse'
    }
  } else if (a === 'cancel') cancelListing(s, n)
  else if (a === 'bid' || a === 'instant')
    msg = purchase(s, n, a === 'bid' ? number('bid' + n) : 0, a === 'instant')
  else if (a === 'labor') {
    s.worked = s.day
    s.gold += 800
    msg = 'Caravan wages received.'
  } else if (a === 'map') {
    s.dungeon = n
    recruit(s)
    panel = 'party'
  } else if (a === 'hire') hire(s, n)
  else if (a === 'gear') {
    member = n
    panel = 'gear'
  } else if (a === 'equip') equip(s, member, v)
  else if (a === 'dismiss') dismiss(s, n)
  else if (a === 'enter') {
    enter(s)
    panel = ''
    bag = false
  }
  // Dismissal changes party indices, so older gear views may no longer exist.
  if (a === 'dismiss')
    for (const prev of trail) if (prev.panel === 'gear') prev.panel = 'party'
  if (msg) {
    notify(msg)
    log(s, msg)
  }
  render(old === panel && !['filter', 'select', 'choose'].includes(a))
  if (a === 'choose' || a === 'select')
    $('.window .grid + *')?.scrollIntoView({ block: 'start' })
})
document.addEventListener('keydown', (e) => {
  if (
    !e.ctrlKey &&
    !e.altKey &&
    !e.metaKey &&
    e.target.tagName !== 'INPUT' &&
    /^[1-5]$/.test(e.key)
  )
    document.querySelectorAll('nav button')[Number(e.key) - 1].click()
  if (e.key === 'Escape') back()
  if (
    e.key.toLowerCase() === 'b' &&
    !e.ctrlKey &&
    !e.metaKey &&
    e.target.tagName !== 'INPUT'
  )
    $('.bag').click()
})
setInterval(() => {
  if (!s.cast) return
  const msg = finish(s, Date.now())
  if (msg) {
    notify(msg)
    render(true)
  } else $('#progress progress').value = Date.now() - s.cast.start
}, 70)
setInterval(() => {
  if (!s.fight) return
  step(s)
  if (!s.fight) {
    trail.length = 0
    panel = 'report'
  }
  render(true)
}, 700)
render()

const tip = document.body.appendChild(document.createElement('div'))
tip.className = 'tip'
tip.hidden = true
function inspect(e) {
  const el = e.target.closest('.tile')
  if (!el) {
    tip.hidden = true
    return
  }
  const { item: id, hint } = el.dataset
  tip.innerHTML =
    '<b>' +
    goods[id].name +
    '</b><small>' +
    describe(id) +
    '</small>' +
    (hint ? '<small>' + hint + '</small>' : '')
  tip.hidden = false
  const r = el.getBoundingClientRect()
  tip.style.left =
    Math.max(
      6,
      Math.min(
        innerWidth - tip.offsetWidth - 6,
        r.left + (r.width - tip.offsetWidth) / 2,
      ),
    ) + 'px'
  tip.style.top =
    (r.bottom + tip.offsetHeight + 8 > innerHeight
      ? r.top - tip.offsetHeight - 5
      : r.bottom + 5) + 'px'
}
for (const name of ['pointerover', 'focusin'])
  document.addEventListener(name, inspect)
for (const name of ['pointerout', 'focusout', 'click', 'scroll'])
  document.addEventListener(name, () => (tip.hidden = true), true)

document.addEventListener('input', ({ target }) => {
  if (target.id === 'amount') tally()
  if (target.type !== 'range') return
  const value = Number(target.value)
  if (target.id === 'volume') setVolume(s, value)
  else s.speed = value
  target.previousElementSibling.value = value + '×'
  save()
})
setInterval(() => {
  const { ticks, results } = syncMarket(s)
  if (!ticks) return
  if (results.length) notify(results.join(' · '))
  if (panel === 'guide') {
    $('.wallet').outerHTML = wallet()
    if (bag) $('aside').innerHTML = backpack()
    save()
  } else render(true)
}, 1000)
