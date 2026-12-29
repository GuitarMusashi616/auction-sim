import { display } from './world.js'
import {
  Backpack,
  Gavel,
  Hammer,
  Anvil,
  DoorOpen,
  Scale,
  Castle,
  Sword,
  Mountain,
  Layers,
  Wheat,
  Scroll,
  Flower,
  Leaf,
  Gem,
  FlaskRound,
  BookOpen,
  Sun,
  Shield,
  Coins,
  Store,
  ShoppingBag,
  Pickaxe,
  Compass,
  ChevronRight,
  Users,
} from './assets/engine.js'
import { count, log } from './core.js'
import { forecast } from './market.js'
import {
  goods,
  held,
  plans,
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
  coins,
  counters,
  price,
  payout,
  shop,
  purchase,
  list,
  cancelListing,
  advance,
} from './town.js'
import {
  heroes,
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
const $ = (q) => document.querySelector(q)
const pages = [
  'Auction House',
  'Professions Hall',
  'Workshop',
  'Merchant Hall',
  'Guild',
  'Dungeons',
]
const scenes = ['auction', 'trainers', 'home', 'market', 'guild', 'portal']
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
      'Fresh bread, spring water and a few herbs from my garden. I restock at dawn.',
    ],
    [
      'Tarn Stonehide',
      'Supplies & repairs',
      'Bring me your battered steel. I’ll have it fit for battle by sundown.',
    ],
  ],
}
let page = s.fight ? 5 : 0,
  wing = 0,
  panel = '',
  npc = 0,
  j = 0,
  bag = false,
  filter = 'Materials',
  selected = '',
  member = 0,
  results = [],
  timer
const scene = () => (page === 1 && wing ? 'masters' : scenes[page])
const join = (a, fn) => a.map(fn).join('')
const btn = (a, label, v = '', off = false, cls = '') =>
  `<button data-a="${a}" data-v="${v}" class="${cls}" ${off ? 'disabled' : ''}>${label}</button>`
const symbols = [
  Backpack,
  Gavel,
  Hammer,
  Anvil,
  DoorOpen,
  Scale,
  Castle,
  Sword,
  Mountain,
  Layers,
  Flower,
  Scroll,
  Wheat,
  Leaf,
  Gem,
  FlaskRound,
  BookOpen,
  Sun,
  Shield,
  Coins,
  Store,
  ShoppingBag,
  Pickaxe,
  Compass,
  ChevronRight,
  Users,
]
function icon(i) {
  const paths = join(
    symbols[i].node,
    ([tag, attrs]) =>
      '<' +
      tag +
      ' ' +
      Object.entries(attrs)
        .filter(([k]) => k !== 'key')
        .map(([k, v]) => k + '="' + v + '"')
        .join(' ') +
      '/>',
  )
  return '<svg aria-hidden="true" viewBox="0 0 24 24">' + paths + '</svg>'
}
const item = (id) =>
  icon(goods[id].art ?? 8 + Object.keys(goods).indexOf(id)) + goods[id].name
const stats = (id) =>
  goods[id].slot
    ? ' +' +
      goods[id].power +
      ' ' +
      {
        weapon: 'attack',
        armor: 'HP',
        enchant: 'rune damage',
        food: 'party HP',
        health: 'healing',
        mana: 'burst damage',
      }[goods[id].slot]
    : ''
const wallet = () =>
  `<b class="wallet">${join([Math.floor(s.gold / 10000), Math.floor(s.gold / 100) % 100, s.gold % 100], (n, i) => `<span>${n}<em title="${['Gold', 'Silver', 'Copper'][i]}"></em></span>`)}</b>`
const row = (a, b = '') =>
  `<div class="row"><div>${a}</div><div>${b}</div></div>`
const title = (t) => `<h2>${t}</h2>`
const action = (a, t, v = '', off = false) =>
  btn(a, '✦　' + t, v, off, 'choice')
const portrait = (type) =>
  '<canvas class="portrait" data-hero="' +
  type +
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
      `<b>${stations[k]}</b><small>${ranks[rank]} · Lv ${level}</small>`,
      k,
    )
  })}</div>`
}
function world() {
  const crafting = page === 1
  const sub = crafting
    ? `<div class="dock">${btn('wing', 'Craftsmen', 0, false, !wing ? 'active' : '')}${btn('wing', 'Mystics & cloth', 1, false, wing ? 'active' : '')}<span>${Object.keys(s.skills).length} / ${slots(s)} professions</span></div>`
    : ''
  const content = faces[scene()]
    ? people() + sub
    : page === 2
      ? workshop()
      : page === 4
        ? `<div class="dock">${btn('panel', 'Open guild ledger', 'ledger')}${btn('labor', 'Work a day · +8s')}</div>`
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
    const locked =
      !skill &&
      ((j >= 4 && slots(s) < 3) || Object.keys(s.skills).length >= slots(s))
    options = locked
      ? '<p>Unlock more trades with every four crafts or new dungeon cleared. Alchemy and enchanting open at three slots.</p>'
      : rank < 5
        ? action(
            'train',
            'Learn ' +
              ranks[rank] +
              ' ' +
              role +
              (rank
                ? ' · Lv ' + gates[rank] + ' · ' + coins(rank * 200)
                : ' · Free'),
            j,
            s.gold < rank * 200 || (skill?.level ?? 1) < gates[rank],
          )
        : ''
    if (skill)
      options +=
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
    `<p>Level ${skill.level}　✦　${skill.xp} / 100 XP</p>` +
    join(
      Object.values(plans).filter((p) => p.j === j),
      ({ id }) => {
        const { level, rank, color, xp, duration, inputs, ready } = recipe(
            s,
            id,
          ),
          known = s.known.includes(id),
          locked = skill.level < level || skill.rank < rank
        const materials = join(
          Object.entries(inputs),
          ([k, n]) =>
            `<span class="${count(s, k) < n ? 'red' : ''}">${goods[k].name} ${count(s, k)}/${n}</span>　`,
        )
        return row(
          `<b class="${color}">${item(id)}</b> ${stats(id)}<small class="${locked ? 'red' : ''}">${ranks[rank]} · Lv ${level} · ${duration / 1000}s · ${xp} XP</small><small>${materials}</small>`,
          learn
            ? known
              ? 'Known'
              : btn(
                  'study',
                  'Learn · ' + coins(rank * 100),
                  id,
                  locked || s.gold < rank * 100,
                )
            : known
              ? btn('cast', j === 0 ? 'Cook' : 'Craft', id, !ready || s.cast)
              : 'See trainer',
        )
      },
    ) +
    (!learn && j === 1 ? repairs(true) : '')
  )
}
function backpack() {
  return (
    btn('bag', '×', '', '', 'close') +
    title('Backpack') +
    wallet() +
    '<p>100 copper = 1 silver · 100 silver = 1 gold</p>' +
    (join(held(s), (id) =>
      row(
        item(id) + ' × ' + count(s, id) + '<small>' + stats(id) + '</small>',
        ['health', 'mana', 'food'].includes(goods[id].slot)
          ? btn(
              'use',
              'Prepare',
              id,
              goods[id].slot === 'food'
                ? s.food || s.fight
                : s.boost?.[goods[id].slot],
            )
          : '',
      ),
    ) || '<p>No items in your pack.</p>') +
    join(s.broken, (id) => row(item(id), '<span class="red">Damaged</span>')) +
    '<p>Prepared for battle · ' +
    (s.food || 0) +
    ' party HP, ' +
    (s.boost?.health || 0) +
    ' emergency healing, ' +
    (s.boost?.mana || 0) +
    ' burst damage.</p>'
  )
}
function store() {
  return (
    title('Merchant counter') +
    wallet() +
    join(Object.keys(counters[npc]), (id) =>
      row(
        item(id) + ' × ' + s.stock[id] + '<small>' + stats(id) + '</small>',
        btn(
          'buy',
          'Buy · ' + coins(price(id)),
          id,
          !s.stock[id] || s.gold < price(id),
        ),
      ),
    ) +
    (npc ? repairs(false) : '') +
    title('Sell from backpack') +
    (join(held(s), (id) =>
      row(
        item(id) + ' × ' + count(s, id),
        btn('dump', 'Sell · ' + coins(payout(id)), id),
      ),
    ) || 'No goods to sell.')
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
  return `<small>Fair · ${unit} each <span class="trend" title="14 days of wholesale prices">${bars}</span></small>`
}
function exchange() {
  const { now, next, days } = forecast(s)
  const tabs = ['Materials', 'Equipment', 'Consumables', 'My auctions']
  const bar =
    title('Auction House') +
    wallet() +
    '<p>' +
    now.name +
    ' · ' +
    now.text +
    ' Next in ' +
    days +
    'd · ' +
    next.name +
    '</p><div class="tabs">' +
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
    if (!stock.includes(selected)) selected = stock[0]
    return (
      bar +
      (selected
        ? `<p>Choose stock and set prices for the whole lot in copper.</p><div class="tabs">${join(stock, (id) => btn('select', item(id) + ' × ' + count(s, id), id, false, id === selected ? 'active' : ''))}</div>${prices(selected)}${field('qty', 'Quantity', 1)}${field('min', 'Opening bid', goods[selected].base * 75)}${field('buy', 'Buyout', goods[selected].base * 120)}${btn('list', 'List until tomorrow')}`
        : '<p>Your backpack has no tradable items.</p>')
    )
  }
  const mine = filter === tabs[3]
  const lots = s.lots.filter((l) =>
    mine
      ? l.bid
      : tabs.indexOf(filter) ===
        (!goods[l.id].slot
          ? 0
          : ['weapon', 'armor', 'enchant'].includes(goods[l.id].slot)
            ? 1
            : 2),
  )
  return (
    bar +
    '<p>Bid in copper for the entire stack. More rivals increase the chance of losing. Bids settle at dawn.</p>' +
    (mine
      ? join(s.listings, (l) =>
          row(
            item(l.id) +
              ' × ' +
              l.qty +
              ' · ' +
              coins(l.min) +
              ' – ' +
              coins(l.buy),
            btn('cancel', 'Withdraw', l.key),
          ),
        )
      : '') +
    (join(lots, (l) => {
      const { key, id, qty, bid, min, buy, interest } = l
      return row(
        item(id) +
          ' × ' +
          qty +
          ' ' +
          stats(id) +
          `<small>${interest} rivals · ${coins(Math.round(buy / qty))} each · Held ${count(s, id)}</small>${prices(id)}`,
        `<div class="order">${bid ? 'Bid ' + coins(bid) : ''}${field('bid' + key, '', bid ? bid + 1 : min)}${btn('bid', 'Bid', key)}${btn('instant', 'Buyout · ' + coins(buy), key, s.gold + (bid || 0) < buy)}</div>`,
      )
    }) || '<p>No matching lots.</p>')
  )
}
function party(hiring) {
  return (
    title(
      hiring ? 'Recruit mercenaries' : 'Your party · ' + s.team.length + '/3',
    ) +
    wallet() +
    join(hiring ? s.offers : s.team, (m, i) =>
      row(
        portrait(m.type) +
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
    join(['weapon', 'armor', 'enchant'], (slot) =>
      row(
        slot + ' · ' + (m[slot] ? goods[m[slot]].name : 'Empty'),
        m[slot] ? btn('equip', 'Remove', slot) : '',
      ),
    ) +
    title('Backpack') +
    (join(
      held(s).filter((id) =>
        ['weapon', 'armor', 'enchant'].includes(goods[id].slot),
      ),
      (id) => row(item(id) + stats(id), btn('equip', 'Equip', id)),
    ) || '<p>Make gear in your workshop or buy it at auction.</p>') +
    btn('panel', 'Back to party', 'party')
  )
}
function battle() {
  const f = s.fight
  const bar = (hp, max) =>
    `<progress max="${max}" value="${hp}"></progress> ${hp} HP`
  return `<div class="arena"><div class="allies">${join(s.team, (m, i) => `<div class="${m.hp ? '' : 'dead'}">${heroes[m.type]}${bar(m.hp, health(m))}${f.hp && f.target === i ? '<strong>−' + f.hit + '</strong>' : ''}</div>`)}</div>
 <div class="foe">${f.wave === 3 ? 'Boss' : 'Wave ' + (f.wave + 1)} · ${enemies[f.type - 6]}${bar(f.hp, f.max)}<strong>${f.hp ? '−' + (f.damage || 0) : 'Defeated'}</strong></div></div>
 <div class="dock">${f.loot.join('　·　') || 'Battle begins'}　${coins(f.gold)}</div>`
}
function milestones() {
  const goals = [
    ['Practice a craft', s.made > 0],
    ['Train with two masters', Object.keys(s.skills).length >= 2],
    ['Learn a second recipe', s.known.length > Object.keys(s.skills).length],
    ['Clear a dungeon', s.cleared > 0],
    ['Save 5 gold', s.gold >= 50000],
  ]
  return (
    title('Guild charter') +
    join(goals, ([name, done]) => row(name, done ? '✓' : '○')) +
    (goals.every(([, done]) => done) ? '<p>Charter fulfilled</p>' : '')
  )
}
function ledger() {
  const value = held(s).reduce(
    (a, id) => a + goods[id].base * 100 * count(s, id),
    0,
  )
  return (
    title('Guild ledger') +
    wallet() +
    row('Stock value', coins(value)) +
    row('Bid escrow', coins(s.lots.reduce((v, l) => v + (l.bid || 0), 0))) +
    row('Crafts completed', s.made) +
    row('Dungeons cleared', s.cleared + '/' + dungeons.length) +
    join(Object.entries(s.skills), ([k, v]) =>
      row(jobs[k], ranks[v.rank] + ' · Lv ' + v.level),
    ) +
    milestones() +
    title('Recent activity') +
    join(s.log.slice(0, 20), (v) => '<p>' + v + '</p>')
  )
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
  ledger,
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
    '<p>' +
    s.report.loot.join(' · ') +
    '　' +
    coins(s.report.gold) +
    '</p><p>' +
    s.broken.length +
    ' damaged items. Visit Tarn or your forge for repairs.</p>' +
    btn('panel', 'Choose dungeon', 'map'),
  results: () =>
    title('Auction results') + join(results, (t) => '<p>' + t + '</p>'),
  guide: () =>
    title('Welcome to Emberfall') +
    '<p>Drag the world to orbit, scroll to zoom, or double-click empty space to reset. Press 1–6 to travel. Click a character to talk. Choose two free professions in the Professions Hall. Check both wings. Craft four items or clear a dungeon to unlock another slot. Repeat to earn all six.</p><p>Buy materials at auction or visit the merchants. Try grain and wild herb for stew. Use your workshop, then return to a trainer for ranks and recipes. Orange recipes earn the most XP. Gray recipes give none.</p><p>Next day resolves bids and sales and restocks merchants. Work at the Guild for extra silver. Hire three mercenaries and equip them before entering a dungeon.</p><p>Progress saves in this browser. Press B for your pack or Escape to close a window.</p>' +
    btn('reset', 'Start over'),
}
function render(keep = false) {
  const top = $('.window')?.scrollTop || 0
  const drafts = keep
    ? [...document.querySelectorAll('.window input')].map((el) => [
        el.id,
        el.value,
      ])
    : []
  $('header').innerHTML =
    '<div class="brand">' +
    icon([1, 16, 3, 20, 6, 4][page]) +
    '<div><small>Emberfall</small><h1>' +
    (s.fight ? dungeons[s.dungeon] : pages[page]) +
    '</h1></div></div>' +
    wallet() +
    `<span class="day">Day ${s.day}</span>` +
    btn('next', 'Next day ›', 0, s.fight) +
    btn('guide', '?') +
    btn('bag', icon(0) + '<span>Backpack</span>', 0, false, 'bag')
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
  $('aside').hidden = !bag
  if (bag) $('aside').innerHTML = backpack()
  $('#progress').innerHTML = s.cast
    ? `<div>${goods[s.cast.id].name}<progress max="${s.cast.end - s.cast.start}" value="0"></progress></div>`
    : ''
  display(scene(), s, panel, npc)
  save()
}
const number = (id) => Number($('#' + id).value)
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-a]')
  if (!b || b.disabled) return
  const { a, v } = b.dataset,
    n = Number(v),
    old = panel
  let msg
  if (a === 'bag') {
    bag = !bag
    $('aside').hidden = !bag
    if (bag) $('aside').innerHTML = backpack()
    return
  } else if (a === 'use') consume(s, v)
  else if (a === 'guide') panel = 'guide'
  else if (a === 'reset') {
    if (confirm('Erase your guild and start again?')) {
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
  } else if (a === 'select') selected = v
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
  else if (a === 'next' || a === 'labor') {
    if (a === 'labor') {
      s.gold += 800
      log(s, 'Caravan work · +8s')
    }
    results = advance(s)
    if (results.length) panel = 'results'
    else msg = 'Day ' + s.day + ' · New stock arrived'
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
  if (msg) {
    notify(msg)
    log(s, msg)
  }
  render(old === panel && !['filter', 'select', 'next', 'labor'].includes(a))
})
document.addEventListener('keydown', (e) => {
  if (
    !e.ctrlKey &&
    !e.altKey &&
    !e.metaKey &&
    e.target.tagName !== 'INPUT' &&
    /^[1-6]$/.test(e.key)
  )
    document.querySelectorAll('nav button')[Number(e.key) - 1].click()
  if (e.key === 'Escape') {
    if (bag) bag = false
    else panel = ''
    render()
  }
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
  if (!s.fight) panel = 'report'
  render(true)
}, 700)
render()
