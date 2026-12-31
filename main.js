import { emblem, picture } from './art.js'
import { display } from './world.js'
import { choices, graphics, setGraphics } from './renderer.js'
import { count, log } from './core.js'
import { forecast } from './market.js'
import {
  classes,
  equipment,
  goods,
  ids,
  proficient,
  rarities,
  slotNames,
  statNames,
} from './items.js'
import {
  held,
  rankFees,
  visiblePlans,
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
  plans,
  repair,
  repairCost,
  discount,
  disenchant,
  salvage,
  salvageable,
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
  labor,
  wages,
  purchase,
  openLots,
  quoteUnits,
  purchaseUnits,
  auctionable,
  draft,
  lotTotal,
  amend,
  list,
  cancelListing,
  trend,
  auctionValue,
  materialCost,
} from './town.js'
import { duties, dungeons, foeFor, foes, level, tiers } from './dungeons.js'
import {
  choose,
  team,
  hire,
  reroll,
  rerollCost,
  rerollsLeft,
  obstacle,
  equip,
  unequip,
  potionSlots,
  dismiss,
  duty,
  stats,
} from './party.js'
import {
  beltSize,
  cheers,
  drink,
  eat,
  edible,
  pack,
  unpack,
  personal,
  cooldown,
  thirsty,
} from './supplies.js'
import { follow, pickUp, potion, refusal } from './giving.js'
import { enter, march, step, manaCost, pull, retreat, hearthLeft } from './combat.js'
import { advance, clock, live, over, perform, wait } from './playback.js'
import { areas } from './arenas.js'
import { pane, view } from './scene.js'
import { file, names, trait } from './creatures.js'
import { load } from './load.js'
import { patch, replace } from './patch.js'
import { handheld } from './device.js'
import './keyboard.js'
import { migrate } from './saves.js'
import { learn, ready, reset, sooner, spend, unready } from './mastery.js'
import { school, teachers, wings } from './school.js'
import { resourceOf, spells } from './spells.js'
import { full } from './casting.js'
import { setVolume as setSound, volume } from './audio.js'
import { busy, byFinger, fingered, touch } from './touch.js'

const key = 'ember-exchange-v3'
let s
try {
  s = JSON.parse(localStorage.getItem(key))
} catch {}
s = s ? migrate(s) : start()
syncMarket(s)
const $ = (q) => document.querySelector(q)
const pages = [
  'Auction House',
  'Professions Hall',
  'Class Hall',
  'Workshop',
  'Market Square',
  'Dungeons',
]
// The same for the narrow bar of a phone.
const brief = ['Auction', 'Trades', 'Classes', 'Workshop', 'Market', 'Dungeons']
const sign = (i) =>
  i === at.classes ? emblem('academy') : picture(['bank', 'castle', '', 'anvil', 'stall', 'portal'][i])
// Where each page is in the list above.
const at = { auction: 0, trainers: 1, classes: 2, home: 3, market: 4, portal: 5 }
const scenes = Object.keys(at)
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
    [
      'Grusha Hidebinder',
      'Leatherworking',
      'Good leather bends. Bad leather gets you killed.',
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
      'Fresh bread, spring water and empty bottles for your potions.',
    ],
    [
      'Tarn Stonehide',
      'Supplies & repairs',
      'Bring me your battered steel. I’ll have it fit for battle by sundown.',
    ],
  ],
  ...Object.fromEntries(
    wings.map(([room, , list]) => [
      room,
      list.map((type) => [teachers[type][0], classes[type].name]),
    ]),
  ),
}
let page = s.fight || s.report ? at.portal : at.auction,
  wing = 0,
  panel = s.report ? 'report' : '',
  npc = 0,
  j = 0,
  bag = false,
  filter = 'Materials',
  selected = '',
  member = 0,
  // The class on show at a trainer and in the spell book, and what is taught.
  pupil = 0,
  subject = 'spells',
  chosen = '',
  bidding = false,
  // The button waiting for a second click.
  asking = '',
  // The lot in the sell panel, with prices per unit.
  lot = {},
  // The shared potion waiting for someone to drink it, see giving.js.
  giving = null,
  where = '',
  // When a fight last turned into a camp or back.
  moved = -Infinity,
  timer
const scene = () =>
  page === at.classes
    ? wings[wing][0]
    : page === at.trainers && wing
      ? 'masters'
      : scenes[page]
// The rules finish a round before the screen shows it. This is the state on
// screen: during a round being played back, on the way through the portal, and
// while the party that made it home stands behind the report.
let guests = null
function seen() {
  const { show, trip } = live
  if (trip) return trip.s || s
  if (!show) return (panel === 'report' && guests) || s
  const parties = s.parties.with(s.dungeon, show.party)
  return { ...s, fight: show.fight, parties }
}
const join = (a, fn) => a.map(fn).join('')
const btn = (a, label, v = '', off = false, cls = '') =>
  `<button data-a="${a}" data-v="${v}" class="${cls}" ${off ? 'disabled' : ''}>${label}</button>`
const uses = {
  bottle: 'Alchemy · Sold by Ivy in Market Square',
  ore: 'Smithing and engineering',
  coal: 'Fuel for the forge',
  flax: 'Woven into cloth',
  hide: 'Tanned into leather',
  grain: 'Meals and potions',
  herb: 'Meals, potions and enchants',
  crystal: 'Journeyman gear and above',
  pearl: 'Journeyman masterworks',
  scale: 'Expert masterworks',
  heart: 'Master masterworks',
  junk: 'Sell to a merchant',
  ash: 'Novice enchants · Left by disenchanting',
  filings: 'Apprentice enchants · Left by disenchanting',
  thread: 'Journeyman enchants · Left by disenchanting',
  glass: 'Expert enchants · Left by disenchanting',
  light: 'Master enchants and hearthstones · Left by disenchanting',
  hearthstone:
    'Brings a party home from camp with everything it carries · Works every 30 minutes',
}
const supplies = { food: 'health for all', health: 'health', mana: 'mana' }
const cap = (t) => t[0].toUpperCase() + t.slice(1)
const amount = (stat, n) =>
  n + (['crit', 'dodge'].includes(stat) ? '% ' : ' ') + stat
const describe = (id) => {
  const { slot, power, stats, rarity } = goods[id]
  if (uses[id]) return uses[id]
  if (power)
    return (
      'Restores up to ' +
      power +
      ' ' +
      supplies[slot] +
      (slot === 'food' && rarity
        ? ' · +' + cheers[rarity] + '% attack next fight'
        : '')
    )
  return join(
    Object.entries(stats),
    ([k, n]) => '+' + amount(k, n) + ' ',
  ).trim()
}
const kindOf = (id) => {
  const { rarity, slot, type, masterwork } = goods[id]
  const place = slotNames[slot] || (slot || id === 'hearthstone' ? 'Supply' : 'Material')
  return (
    cap(rarities[rarity]) +
    (masterwork ? ' masterwork' : '') +
    ' · ' +
    (slot === 'weapon' ? cap(type) : place + (type ? ' · ' + cap(type) : ''))
  )
}
const users = (id) => {
  const list = classes.filter((_, hero) => proficient(hero, id))
  return list.length === classes.length
    ? 'Fits everyone'
    : list.map((c) => c.name).join(', ')
}
const named = (id) =>
  `<span class="name r${goods[id].rarity}">${goods[id].name}</span>`
// Colors item names inside plain messages. Longer names win over their parts.
const lexicon = ids.toSorted(
  (a, b) => goods[b].name.length - goods[a].name.length,
)
const tint = (text) => {
  const id = lexicon.find((id) => text.includes(goods[id].name))
  return id ? text.replace(goods[id].name, named(id)) : text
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
  // Do names the action even while it is off, for the sheet in touch.js.
  const label =
    goods[id].name + ' · ' + describe(id) + (hint ? ' · ' + hint : '')
  return `<button class="tile r${goods[id].rarity} ${active ? 'active' : ''}" data-item="${id}" aria-label="${label}${n === '' ? '' : ' × ' + n}${cost == null ? '' : ' · ' + cost + ' copper'}" data-hint="${hint}" ${a ? `data-do="${a}" data-v="${value}"` : ''} ${a && !off ? `data-a="${a}"` : 'aria-disabled="true"'}>${picture(id)}${n === '' ? '' : `<b class="qty">${n}</b>`}${cost == null ? '' : coins(cost)}</button>`
}
function stacks(items) {
  const totals = {}
  for (const entry of items) {
    const { id = entry, qty = 1 } = entry
    totals[id] = (totals[id] || 0) + qty
  }
  return grid(join(Object.entries(totals), ([id, n]) => tile(id, n)))
}
const row = (a, b = '') =>
  `<div class="row"><div>${a}</div><div>${b}</div></div>`
const title = (t) => `<h2>${t}</h2>`
const action = (a, t, v = '', off = false) => btn(a, t, v, off, 'choice')
const portrait = ({ type, gear }) =>
  '<canvas class="portrait" data-hero="' +
  JSON.stringify({ type, gear }).replaceAll('"', '&quot;') +
  '" width="160" height="160"></canvas>'
function notify(t, ms = 3400) {
  clearTimeout(timer)
  $('#toast').innerHTML = tint(t)
  timer = setTimeout(() => ($('#toast').textContent = ''), ms)
}
// Writing takes a while on a phone, so it waits for a quiet moment. Every action is
// over by then, so nothing is ever saved half. Hidden pages may be closed at any time
// and do not wait.
let unsaved = false,
  erased = false
const later = window.requestIdleCallback
  ? (f) => requestIdleCallback(f, { timeout: 1000 })
  : (f) => setTimeout(f, 200)
function save() {
  if (!unsaved) later(write)
  unsaved = true
  if (document.hidden) write()
}
function write() {
  if (!unsaved || erased) return
  unsaved = false
  try {
    localStorage.setItem(key, JSON.stringify(s))
  } catch {
    notify('Storage unavailable. Progress is temporary.')
  }
}
addEventListener('pagehide', write)
document.addEventListener('visibilitychange', () => document.hidden && write())
function people() {
  const group = faces[scene()]
  return join(group, ([name, role], i) => {
    return `<button class="person" data-a="talk" data-v="${i}"><b>${name}</b><small>‹ ${role} ›</small></button>`
  })
}
// Nameplates of the recruits in the portal hall. Nobody has one on a walk.
const crew = () =>
  seen() === s
    ? join(team(s), (m, i) =>
        btn('gear', `<b>${classes[m.type].name}</b><small>‹ Lv ${m.lv} ›</small>`, i, false, 'person recruit'),
      )
    : ''
function workshop() {
  const keys = Object.keys(s.skills)
  if (!keys.length)
    return `<div class="dock">Your workshop awaits its first craft. ${btn('page', 'Visit Professions Hall', at.trainers)}</div>`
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
  const crafting = page === at.trainers
  const sub = crafting
    ? `<div class="dock">${btn('wing', 'Forge Hall', 0, false, !wing ? 'active' : '')}${btn('wing', 'Arcane Hall', 1, false, wing ? 'active' : '')}<span>${Object.keys(s.skills).length} / ${slots(s)} professions</span></div>`
    : page === at.classes
      ? `<div class="dock">${join(wings, ([, name], i) => btn('wing', name, i, false, wing === i ? 'active' : ''))}</div>`
      : ''
  const content = faces[scene()]
    ? people() + sub
    : page === at.home
      ? workshop()
      : seen().fight
        ? '<div class="arena"></div><div class="dock run"></div><div class="floats" aria-hidden="true"></div>'
        : `${crew()}<div class="dock">${btn('panel', dungeons[s.dungeon].name, 'map')}${btn('panel', 'Recruit', 'hire')}${btn('panel', 'Party ' + team(s).length + '/3', 'party')}${btn('panel', 'Supplies ' + s.belt.length + '/' + beltSize, 'pack')}${entry()}</div>`
  return `<div class="world ${scene()}">${content}</div>`
}
// The gear warning always sits beside the Enter button.
const entry = () =>
  btn('enter', 'Enter', 0, !team(s).length, 'active') +
  '<small class="risk">Keep loot and coins. Defeat costs gear and supplies.</small>'
const { trainer, book, loadout, gains, about } = school({ btn, coins, join, title })
function dialogue() {
  if (page === at.classes) return trainer(s, pupil, subject, asking)
  const [name, role, text] = faces[scene()][npc]
  let options
  if (page === at.auction)
    options =
      action('panel', 'Browse the auction house', 'browse') +
      action('panel', 'List a lot for sale', 'sell')
  if (page === at.market)
    options =
      action('panel', 'Show me your wares', 'shop') + (npc ? repairs() : '')
  if (page === at.trainers) {
    const skill = s.skills[j],
      rank = skill ? skill.rank + 1 : 0
    const locked = !skill && Object.keys(s.skills).length >= slots(s)
    options = locked
      ? '<p>Four crafts or a new dungeon unlock another trade.</p>'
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
        action('page', 'Visit workshop', at.home)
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
const repairs = () =>
  action(
    'panel',
    picture('anvil') + 'Repairs · ' + s.broken.length,
    'repair',
    !s.broken.length,
  )
const damaged = (a) => {
  const list = Object.entries(Object.groupBy(s.broken, (id) => id))
  return `<div class="damaged">${grid(
    join(list, ([id, { length }]) => {
      const cost = repairCost(s, [id])
      return a
        ? tile(id, length, a, cost, s.gold < cost, false, 'Repair one')
        : tile(id, length)
    }),
  )}</div>`
}
const workbench = () =>
  title('Repairs') +
  (discount(s) ? `<small>Blacksmith −${discount(s)}%</small>` : '') +
  (s.broken.length
    ? damaged('repair') +
      btn(
        'repair',
        'Repair all · ' + coins(repairCost(s)),
        '',
        s.gold < repairCost(s),
      )
    : '<p>Nothing to repair.</p>')
function cookbook(learn) {
  const skill = s.skills[j],
    verb = j === 0 ? 'Cook' : 'Craft'
  return (
    title(jobs[j] + ' · ' + ranks[skill.rank]) +
    `<p>Skill ${skill.level}${gates[skill.rank + 1] ? ' / ' + gates[skill.rank + 1] : ''}</p>` +
    (!learn && j === 5
      ? action('panel', 'Disenchant gear', 'disenchant')
      : '') +
    (join(visiblePlans(s, j, learn), ({ id }) => {
      const { level, rank, color, chance, fee, duration, inputs, ready, most } =
          recipe(s, id),
        known = s.known.includes(id),
        locked = !known && (skill.level < level || skill.rank < rank)
      const materials = join(Object.entries(inputs), ([k, n]) =>
        tile(k, count(s, k) + '/' + n, '', null, false, count(s, k) < n),
      )
      return row(
        `${named(id)}<div class="formula">${tile(id, 1)} ← ${materials}</div><small class="${locked ? 'red' : color}">${ranks[rank]} · Skill ${level} · ${duration / 1000}s · ${chance}% +1</small>`,
        learn
          ? known
            ? 'Known'
            : btn('study', coins(fee), id, locked || s.gold < fee)
          : btn('cast', verb, id, !ready || s.cast) +
              btn('castall', verb + ' all · ' + most, id, !ready || s.cast),
      )
    }) || '<p>Learn a recipe from your trainer first.</p>') +
    (!learn && j === 1 ? repairs() : '')
  )
}
// Rare and better gear asks for a second click.
function altar() {
  const list = held(s)
    .filter(salvageable)
    .map((id) => ({ id, ...salvage(s, id) }))
    .sort((a, b) => b.able - a.able || goods[a.id].base - goods[b.id].base)
  return (
    title('Disenchant') +
    `<p>Skill ${s.skills[5].level} · Destroys the item and keeps its essence.</p>` +
    (join(list, (p) => {
      const { id, essence, least, most, better, odds } = p
      const sure = asking === 'disenchant' + id
      return row(
        `${named(id)}<div class="formula">${tile(id, count(s, id))} → ${tile(essence, least === most ? least : least + '–' + most)}${odds ? tile(better, odds + '%') : ''}</div><small class="${p.able ? p.color : 'red'}">${ranks[p.rank]} · Skill ${p.level} · ${p.duration / 1000}s${p.able ? ` · ${p.chance}% +1` : ' · Too difficult'}</small>`,
        btn(
          'disenchant',
          sure ? 'Destroy it?' : 'Disenchant',
          id,
          !p.able || s.cast,
          sure ? 'active' : '',
        ),
      )
    }) || '<p>No gear in your backpack. Damaged gear needs repair first.</p>')
  )
}
function backpack() {
  return (
    btn('bag', '×', '', '', 'close') +
    title('Backpack') +
    (grid(join(held(s), (id) => tile(id, count(s, id)))) || '<p>Empty</p>') +
    (s.broken.length ? title('Damaged') + damaged() : '')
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
    (npc ? repairs() : '') +
    title('Sell from backpack') +
    (grid(
      join(held(s), (id) => {
        const n = count(s, id)
        return `<div class="slot">${tile(id, n, 'dump', payout(id), false, false, 'Sell one')}${n > 1 ? stack(id, n) : ''}</div>`
      }),
    ) || '<p>Empty</p>') +
    btn('labor', 'Caravan work　+ ' + coins(wages), '', s.worked === s.day)
  )
}
// The first click only asks, because a whole stack is easy to sell by mistake.
const stack = (id, n) =>
  asking === 'stack' + id
    ? btn('stack', `Sell ${n}? ${coins(payout(id) * n)}`, id, false, 'active')
    : btn('stack', 'Sell all', id)
const field = (id, label, n) =>
  `<label>${label}<input type="number" inputmode="numeric" min="1" id="${id}" value="${n}"></label>`
function prices(id) {
  const history = trend(s, id)
  const unit = coins(auctionValue(s, id))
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
  draw(
    button,
    quote
      ? 'Buy · ' + coins(quote.total)
      : Number(input.value) > stock
        ? stock + ' available'
        : 'Buy',
  )
}
// Brings the other fields of the sell panel in step with the one typed in.
function scale(typed) {
  if (!$('#each')) return
  if (typed) amend(lot, typed.id, Number(typed.value))
  for (const id of ['qty', 'min', 'buy'])
    if (typed && id !== typed.id) $('#' + id).value = lotTotal(lot, id)
  const each = (id) => coins(Math.round(lot[id]))
  draw($('#each'), `Each · Bid ${each('min')} · Buyout ${each('buy')}`)
}
const shelves = {
  Weapons: ['weapon'],
  Armor: ['armor', 'wrist', 'head'],
  Accessories: ['back', 'trinket', 'weaponRune', 'armorRune', 'wristRune'],
  Supplies: ['food', 'health', 'mana', 'hearthstone'],
}
function exchange() {
  const { now } = forecast(s)
  const own = 'My auctions'
  const tabs = ['Materials', ...Object.keys(shelves), own]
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
    btn('panel', 'Sell', 'sell', false, panel === 'sell' ? 'here' : '') +
    '</div>'
  if (panel === 'sell') {
    const stock = held(s).filter(auctionable)
    if (!stock.includes(selected)) selected = ''
    if (selected && lot.id !== selected) lot = draft(selected)
    return (
      bar +
      (stock.length
        ? grid(
            join(stock, (id) =>
              tile(id, count(s, id), 'select', null, false, id === selected),
            ),
          ) +
          (selected
            ? title(named(selected)) +
              prices(selected) +
              `<p>Prices for the whole lot in copper</p><div class="order buy">${field('qty', 'Quantity', lot.qty)}${btn('all', 'All ' + count(s, selected))}${field('min', 'Opening bid', lotTotal(lot, 'min'))}${field('buy', 'Buyout', lotTotal(lot, 'buy'))}</div><small id="each"></small>${btn('list', 'List lot')}`
            : '')
        : '<p>Your backpack has no tradable items.</p>')
    )
  }
  const mine = filter === own
  const sold = (id) => {
    const shelf = goods[id].slot ?? id
    const place = Object.keys(shelves).find((t) => shelves[t].includes(shelf))
    return filter === (place ?? 'Materials')
  }
  const lots = s.lots.filter((l) => (mine ? l.bid : sold(l.id)))
  const stock = (
    mine
      ? [...new Set(lots.map((l) => l.id))]
      : tradable.filter(sold)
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
          : title(named(chosen)) +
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
// Attack and health always show. Other stats only once a member has some.
const profile = (m) => {
  const total = stats(m)
  return statNames
    .filter((k) => total[k] || k === 'attack')
    .map((k) => amount(k, total[k]))
    .join(' · ')
}
const training = ({ armor, weapons }) => cap([...armor, ...weapons].join(', '))
const roleOf = (m) => duties[duty(m)].name
const rankOf = (m) => tiers[m.tier] + ' · Lv ' + m.lv
const card = (m, text, buttons) =>
  `<div class="card">${portrait(m)}<div><b>${classes[m.type].name}</b><small>${roleOf(m)} · ${rankOf(m)}</small><small>${text}</small></div><div>${buttons}</div></div>`
const party = () =>
  title('Party · ' + dungeons[s.dungeon].name) +
  (join(team(s), (m, i) =>
    card(m, profile(m), btn('gear', 'Equip', i) + btn('dismiss', 'Dismiss', i)),
  ) || '<p>Nobody hired yet.</p>') +
  `<div class="tabs">${btn('panel', 'Recruit', 'hire')}${btn('panel', 'Supplies ' + s.belt.length + '/' + beltSize, 'pack')}${entry()}</div>`
function recruits() {
  const left = rerollsLeft(s),
    full = team(s).length === 3
  return (
    title('Recruit · ' + dungeons[s.dungeon].name) +
    '<small>Hired for one run. No refunds.</small>' +
    join(s.offers[s.dungeon], (m, i) => {
      const { role } = classes[m.type]
      return card(
        m,
        role +
          (stats(m).mana ? ' · ' + manaCost(m) + ' mana per cast' : '') +
          '<br>' +
          training(classes[m.type]),
        btn('hire', 'Hire ' + coins(m.cost), i, full || s.gold < m.cost),
      )
    }) +
    `<div class="tabs">${btn('reroll', left ? 'Reroll ' + coins(rerollCost(s)) + ' · ' + left + ' left' : 'No rerolls until you win', '', !left || s.gold < rerollCost(s))}${btn('panel', 'Party ' + team(s).length + '/3', 'party')}</div>`
  )
}
// Packing before a run. Clicking moves one unit between backpack and belt.
const larder = () =>
  title('Supplies · ' + s.belt.length + '/' + beltSize) +
  '<small>Shared belt · Eat at camp. Reserve potions under Party → Equip.</small><div class="grid belt">' +
  join(Array.from({ length: beltSize }), (_, i) =>
    s.belt[i]
      ? tile(s.belt[i], '', 'unpack', null, false, false, 'Unpack', i)
      : '<div class="empty"></div>',
  ) +
  '</div>' +
  title('Backpack') +
  (grid(
    join(held(s).filter(edible), (id) =>
      tile(
        id,
        count(s, id),
        'pack',
        null,
        s.belt.length === beltSize,
        false,
        'Pack',
      ),
    ),
  ) || '<p>No meals or potions.</p>') +
  btn('panel', 'Party ' + team(s).length + '/3', 'party')
function gear() {
  const m = team(s)[member]
  const slot = (id) => {
    const worn = m.gear[id] ?? m.potions?.[id]
    return (
      '<div class="slot">' +
      (worn
        ? tile(worn, 1, 'unequip', null, false, false, 'Remove', id)
        : '<div class="empty">+</div>') +
      (slotNames[id] ?? cap(id) + ' potion').replace(/.* e/, 'E') +
      '</div>'
    )
  }
  // Items this member cannot use stay visible, with the missing need below.
  const places = [...equipment, ...potionSlots(m)]
  const kit = held(s).filter((id) => places.includes(goods[id].slot))
  const usable = join(
    kit.filter((id) => !obstacle(m, id)),
    (id) => tile(id, count(s, id), 'equip', null, false, false, 'Equip'),
  )
  const others = join(
    kit.filter((id) => obstacle(m, id)),
    (id) =>
      `<div class="slot blocked">${tile(id, count(s, id), '', null, true, false, 'Can’t use · ' + obstacle(m, id))}${obstacle(m, id)}</div>`,
  )
  const mates = team(s).length < 2 ? '' :
    `<div class="crew">${join(team(s), (m, i) => btn('gear', portrait(m) + classes[m.type].name, i, false, i === member ? 'active' : ''))}</div>`
  return (
    mates +
    title(classes[m.type].name + ' · ' + rankOf(m)) +
    row(
      portrait(m) +
        profile(m) +
        '<small>' +
        roleOf(m) +
        ' · Uses ' +
        training(classes[m.type]).toLowerCase() +
        '</small>',
    ) +
    '<div class="grid worn">' +
    join(places, slot) +
    '</div>' +
    loadout(s, member) +
    title('Backpack') +
    '<small>Personal potions are used before shared supplies.</small>' +
    (grid(usable) || '<p>Nothing to equip.</p>') +
    (others ? '<small>Can’t use</small>' + grid(others) : '') +
    btn('panel', 'Back to party', 'party')
  )
}
// Bars and marks are filled in by gauges, so that they move instead of jumping.
const meter = (kind = '') =>
  `<div class="meter ${kind}"><s></s><i></i><span></span></div>`
// How far this enemy strays from the average of its kind.
const mood = (vigor) => (vigor > 1.2 ? 'Fierce' : vigor < 0.8 ? 'Frail' : '')
const the = (name) =>
  'the ' + (/^(The|Lord) /.test(name) ? name.replace('The ', '') : name.toLowerCase())
function battle() {
  const { fight: f, dungeon, parties } = seen(),
    foe = foes[f.foe]
  const ally = (m, i) => {
    const doses = join(Object.entries(m.potions ?? {}), ([slot, id]) =>
      tile(
        id,
        '',
        'personal',
        null,
        !s.fight || !thirsty(team(s)[i], slot),
        false,
        s.fight && cooldown(team(s)[i])
          ? 'Ready in ' + cooldown(team(s)[i]) + ' rounds'
          : 'Use on this recruit',
        i + '-' + slot,
      ),
    )
    const slot = giving && goods[giving.id].slot
    const no = giving && refusal(team(s)[i], slot, m)
    // Covers the whole card, so personal potions cannot be hit by mistake.
    const give = !giving
      ? ''
      : no
        ? `<span class="why">${no}</span>`
        : `<button class="give ${slot}" data-a="give" data-v="${i}" aria-label="Give ${goods[giving.id].name} to ${classes[m.type].name}"></button>`
    return `<div class="ally${no ? ' refuses' : ''}">${portrait(m)}<div><b>${classes[m.type].name}</b><div class="threat" title="Threat"><small>${roleOf(m)}</small><span><i></i></span></div>${meter()}${stats(m).mana ? meter('mana') : m.force != null ? meter(resourceOf(m)) : ''}${doses && `<div class="doses"${giving ? ' inert' : ''}>${doses}</div>`}</div><p class="marks"></p>${give}</div>`
  }
  const steps = join([1, 2, 3, '☠'], (n, i) => {
    const state = i < f.wave || (f.camp && i === f.wave) ? 'done' : ''
    return `<i class="${i === f.wave && !f.camp ? 'now' : state}">${n}</i>`
  })
  // After a defeat the supplies are gone, but they stay in sight until the end.
  const packed = s.fight ? s.belt : s.report?.belt || []
  const belt = join(packed, (id, i) => {
    const meal = goods[id].slot === 'food'
    const off = meal && (!f.camp || f.fed)
    const held = giving?.i === i
    const hint = held
      ? `${byFinger() ? 'Tap' : 'Click'} again to cancel`
      : !off
        ? meal ? 'Use' : 'Choose who drinks'
        : f.camp ? 'Already fed' : 'Camp only'
    return tile(id, '', 'use', null, off, held, hint, i)
  })
  const next = f.camp && foeFor(dungeon, f.wave + 1)
  const feel = mood(f.vigor)
  return [
    `<div class="allies">${join(parties[dungeon], ally)}</div>
 <div class="foe${f.wave === 3 ? ' boss' : ''}">${
   f.camp
     ? `<div><b>Camp</b><div class="steps">${steps}</div></div><small>Next: ${names[dungeon][next]} · ${trait(dungeon, next)}</small>`
     : `<div><b>${names[dungeon][f.foe]}</b><div class="steps">${steps}</div></div>${meter('enemy')}<div><small>${trait(dungeon, f.foe)}${feel ? ` · <em class="${feel.toLowerCase()}">${feel}</em>` : ''}</small><p class="marks"></p></div>`
 }</div>`,
    `${giving ? `<p class="ask">Choose who drinks ${named(giving.id)}${stepBack('Cancel')}</p>` : ''}<div class="grid">${belt || '<small>No supplies</small>'}</div>
 <div class="orders">${f.camp ? btn('march', f.wave === 2 ? 'Face the boss' : 'Next wave', '', false, 'active') + (f.cheer ? `<small class="green">+${f.cheer}% attack</small>` : '') + escape() : btn('manual', 'Auto potions' + (!s.manual && s.fight?.auto ? ' · ' + s.fight.auto : ''), '', false, s.manual ? '' : 'active') + btn('haste', s.haste + '×')}</div>
 <div class="spoils">${stacks(f.loot)}${f.gold ? coins(f.gold) : ''}</div>`,
  ]
}
function escape() {
  const n = count(s, 'hearthstone'),
    left = Math.ceil(hearthLeft(s, Date.now()) / 60000)
  const sure = asking === 'retreat'
  const label = left
    ? 'ready in ' + left + ' min'
    : (n || 'no') + ' hearthstone' + (n > 1 ? 's' : '')
  return (
    btn(
      'retreat',
      sure ? 'Use a hearthstone?' : 'Retreat · ' + label,
      '',
      !n || !!left,
      sure ? 'active' : '',
    ) +
    '<small>Ends the run. Keeps loot, supplies and gear, which needs repair.</small>'
  )
}
const marks = ({ shield, poison }) =>
  (shield > 0 ? `<em class="shield">${shield}</em>` : '') +
  (poison > 0 ? `<em class="venom">${poison}</em>` : '')
// Spells that still work on someone, with the rounds they have left.
const lasting = (list = []) =>
  join(
    list.filter((e, i) => list.findIndex((o) => o.spell === e.spell) === i),
    ({ spell, rounds }) =>
      `<em class="last" data-mark="${spell}" title="${spells[spell].name}">${emblem(spell)}${rounds}</em>`,
  )
function fill(el, n, max) {
  const width = `scaleX(${Math.max(0, Math.min(1, n / max))})`
  // The pale bar behind follows more slowly and shows what was just lost.
  for (const bar of el.querySelectorAll('i, s'))
    if (bar.style.transform !== width) bar.style.transform = width
  el.classList.toggle('low', n / max < 0.3)
  draw(el.querySelector('span'), n + ' / ' + max)
}
// Whose turn it is right now.
const turnOf = ({ beats, clock: { t } }) =>
  beats.find((b) => t >= b.start && t < b.start + b.time)
// Brings the health panels up to what the screen has shown so far.
function gauges() {
  const { fight: f, dungeon, parties } = seen(),
    { show } = live
  if (!f) return
  const turn = show && turnOf(show)
  document.querySelectorAll('.ally').forEach((el, i) => {
    const m = parties[dungeon][i],
      max = stats(m)
    // Potions given by hand already count in the rules, but not in the playback.
    const extra = (kind) =>
      live.gifts.reduce(
        (n, g) => n + (show && g.show === show && g.i === i && g.kind === kind && g.n),
        0,
      )
    const [life, mana] = el.querySelectorAll('.meter')
    fill(life, m.hp && Math.min(max.health, m.hp + extra('health')), max.health)
    if (mana && m.force != null) fill(mana, m.force, full)
    else if (mana) fill(mana, Math.min(max.mana, m.mana + extra('mana')), max.mana)
    const target = !f.camp && f.hp > 0 && m.hp > 0 && f.focus === i
    const rest = m.hp && s.fight ? cooldown(team(s)[i]) : 0
    draw(
      el.querySelector('.marks'),
      (target ? '<em class="aim">Target</em>' : '') +
        (m.hp ? marks(m) + lasting(m.boons) : '') +
        (rest ? `<em class="rest" title="Rounds until the next potion">${rest}</em>` : ''),
    )
    el.querySelector('.threat i').style.transform =
      `scaleX(${f.camp || !m.hp ? 0 : pull(parties[dungeon], f.focus, i)})`
    el.classList.toggle('target', target)
    el.classList.toggle('dead', !m.hp)
    el.classList.toggle('acting', turn?.by === i)
  })
  const foe = $('.foe')
  if (f.camp || !foe) return
  fill(foe.querySelector('.enemy'), f.hp, f.max)
  draw(foe.querySelector('.marks'), f.hp ? marks(f) + lasting(f.banes) : '')
  foe.classList.toggle('dead', !f.hp)
  foe.classList.toggle('acting', !!turn?.foe)
}
function report() {
  const { won, fled, dungeon, wave, loot, gold, gear, belt, fallen } = s.report
  const part = (name, items) =>
    items.length ? `<h3>${name}</h3>` + stacks(items) : ''
  return won || fled
    ? title((won ? 'Victory · ' : 'Retreated · ') + dungeons[dungeon].name) +
        (fallen.length
          ? `<p>Fallen: ${join(fallen, (type, i) => (i ? ', ' : '') + classes[type].name)}</p>`
          : '') +
        part('Loot', loot) +
        coins(gold) +
        gains(s.report) +
        part('Damaged gear', gear) +
        (gear.length
          ? '<small>Tarn or your forge can repair it.</small>'
          : '') +
        part('Supplies returned', belt) +
        again
    : title('Party lost · ' + dungeons[dungeon].name) +
        `<p>Fell to ${the(names[dungeon][foeFor(dungeon, wave)])}, ${wave === 3 ? 'the boss' : 'wave ' + (wave + 1) + ' of 4'}.</p>` +
        part('Gear destroyed', gear) +
        part('Supplies lost', belt) +
        part('Loot kept', loot) +
        (gold ? coins(gold) : '') +
        gains(s.report) +
        again
}
const again = `<div class="tabs">${btn('panel', 'Recruit', 'hire')}${btn('panel', 'Choose dungeon', 'map')}</div>`
const panels = {
  talk: dialogue,
  lessons: () => cookbook(true),
  bench: () => cookbook(false),
  shop: store,
  browse: exchange,
  sell: exchange,
  hire: recruits,
  party,
  gear,
  pack: larder,
  repair: workbench,
  disenchant: altar,
  book: () => book(s, pupil),
  report,
  map: () =>
    title('Choose a dungeon') +
    join(dungeons, ({ name, rank, slots, haul }, i) => {
      const crew = s.parties[i].length
      const prize = Object.keys(haul).findLast((id) => haul[id] >= 1)
      return action(
        'map',
        `${picture(prize)}<span><b>${name}</b><small>${i > s.cleared ? 'Locked · ' : ''}Lv ${level(i, 0)}–${level(i, 2)} · ${ranks[rank]} gear, ${slots} slots${crew ? ` · Party ${crew}/3` : ''}</small></span>`,
        i,
        i > s.cleared,
      )
    }),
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
    title('Graphics') +
    '<div class="tabs">' +
    join(choices, (id) =>
      btn(
        'graphics',
        { auto: 'Automatic', low: 'Low', medium: 'Medium', high: 'High' }[id],
        id,
        false,
        graphics.choice === id ? 'active' : '',
      ),
    ) +
    '</div>' +
    (graphics.choice === 'auto'
      ? `<small>${byFinger() ? 'Adapts to this device' : 'Lowers itself on slow computers'}. Now ${graphics.level}.</small>`
      : '') +
    title('Sound') +
    join(
      [
        ['music', 'Music'],
        ['effects', 'Effects'],
      ],
      ([id, name]) =>
        `<label class="slider">${name} <output>${Math.round(volume[id] * 100)}%</output><input id="${id}" data-sound type="range" min="0" max="1" step="0.05" value="${volume[id]}"></label>`,
    ) +
    btn('mute', volume.mute ? 'Unmute' : 'Mute') +
    title('Emberfall') +
    (byFinger()
      ? '<p>Tap an item for its details and what you can do with it. Hold it where a tap already acts, at the auction and in fights.</p><p>One finger turns the view, two fingers zoom, a double tap resets it. Your phone’s back button closes what is open.</p>'
      : '<p>1–6 travel · B backpack · S spell book · Right click or Esc to go back</p>') +
    '<p>Four crafts or a dungeon clear unlock another trade.</p><p>Hire three, equip them, pack supplies. Eat at camp. Each kill earns loot and coins, even on defeat. Win to recover damaged gear and unused supplies. A hearthstone does the same from any camp.</p><p>Enchanters disenchant gear at the runic altar for the essences in every enchant.</p><p>Bring a tank, a healer and damage. Enemies attack whoever has the most threat. The bar on each card shows how close a member is to becoming the target.</p><p>Classes gain levels as their recruits fight. Trainers in the Class Hall teach spells and talents for them. Recruits use their spells on their own, the first slot first.</p>' +
    btn('reset', 'Start over'),
}
// For small parts and for those that change as a whole. The others use patch.
const drawn = new WeakMap()
function draw(el, html) {
  if (drawn.get(el) === html) return
  el.innerHTML = html
  drawn.set(el, html)
}
const speaker = (off) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5v5h3.5L12 19V5L7.5 9.5z"/><path d="${off ? 'M16 9.5l5 5M21 9.5l-5 5' : 'M15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11'}"/></svg>`
function heading() {
  patch(
    $('header'),
    '<div class="brand">' +
      sign(page) +
      '<div><small>Emberfall</small><h1>' +
      (seen().fight ? dungeons[s.dungeon].name : pages[page]) +
      '</h1></div></div>' +
      wallet() +
      btn('mute', speaker(volume.mute), 1, false, 'mute') +
      btn('book', emblem('spellbook') + '<span>Spells</span>', pupil, false, 'bag book') +
      btn('bag', picture('bag') + '<span>Backpack</span>', 0, false, 'bag') +
      btn('guide', 'Menu'),
  )
  $('.bag:not(.book)').setAttribute('aria-label', 'Backpack')
  $('.book').setAttribute('aria-label', 'Spell book')
  $('.mute').setAttribute('aria-label', volume.mute ? 'Unmute' : 'Mute')
}
// Tells the scene when a panel hides all of it, which happens on phones only. The
// question waits for the next frame, when the page is laid out anyway.
let asked
function cover() {
  if (!handheld) return
  if (!panel && !bag) view.covered = false
  if (asked) return
  asked = requestAnimationFrame(() => {
    asked = 0
    view.covered = [$('.window'), bag && $('aside')].some((el) => {
      if (!el) return false
      const { left, top, right, bottom } = el.getBoundingClientRect()
      // Upright, only the dark strip of the header stays above a panel.
      return left < 1 && top < 60 && right > pane.w - 1 && bottom > pane.h - 1
    })
  })
}
addEventListener('resize', cover)
// The panel that is drawn.
let open = ''
function render(keep = false) {
  if (panel !== 'report' && !live.show && !live.trip) s.report = guests = null
  if (panel === 'gear' && !team(s)[member]) panel = 'party'
  // A new place on screen, such as the camp after a fight, starts afresh.
  const { wave, camp } = seen().fight || {}
  const elsewhere = where !== wave + '-' + camp
  if (elsewhere) giving = null
  where = wave + '-' + camp
  giving = follow(s, giving)
  const { id, dataset, classList } = document.activeElement || {}
  // Tiles would reopen their tooltip on focus.
  const focused =
    keep &&
    !document.activeElement?.closest('.sheet') &&
    (id
      ? '#' + id
      : dataset?.a &&
        (!classList.contains('tile') || classList.contains('spell')) &&
        // Recruits have a button in the hall and others in the panel.
        `${document.activeElement.closest('.window') ? '.window ' : ''}[data-a="${dataset.a}"][data-v="${dataset.v}"]`)
  // Lots above the field in use may be gone afterwards. It stays where the eye is, and
  // out from under the keyboard.
  const field = keep && document.activeElement?.closest('.window input[type=number]'),
    height = field && field.getBoundingClientRect().top
  const top = $('.window')?.scrollTop || 0,
    slid = $('.wide .tabs')?.scrollLeft
  const drafts = keep
    ? [...document.querySelectorAll('.window input')].map((el) => [
        el.id,
        el.value,
      ])
    : []
  heading()
  draw(
    $('nav'),
    join(pages, (p, i) =>
      btn(
        'page',
        `<kbd>${i + 1}</kbd>${sign(i)}<span>${p}</span><b>${brief[i]}</b>`,
        i,
        !!(s.fight || live.show || live.trip),
        page === i ? 'active' : '',
      ),
    ),
  )
  draw($('main'), world())
  document.body.classList.toggle('travelling', !!live.trip)
  document.body.classList.toggle('fighting', !!seen().fight)
  document.body.classList.toggle('giving', !!giving)
  if (seen().fight) {
    const [arena, dock] = battle()
    patch($('.arena'), arena)
    patch($('.run'), dock)
    gauges()
  }
  const html = panel
    ? `<div class="shade ${panel}" data-a="close"></div><section class="window ${panel === 'browse' || panel === 'sell' ? 'wide' : ''}">${btn('close', '×', '', '', 'close')}${previous() ? stepBack('‹') : ''}${wallet()}${panels[panel]()}</section>`
    : ''
  const same = panel === open
  if (same) patch($('#overlay'), html)
  else replace($('#overlay'), html)
  open = panel
  // On phones the tabs of the auction house are one row that scrolls sideways.
  const tabs = $('.wide .tabs')
  if (tabs && !(same && keep)) {
    const on = tabs.querySelector('.active, .here')
    tabs.scrollLeft = keep ? slid : on.offsetLeft - (tabs.clientWidth - on.offsetWidth) / 2
  }
  // What is new begins at the top, with nothing typed and nothing in focus.
  if (panel && same && !keep) {
    if (top) $('.window').scrollTop = 0
    for (const input of document.querySelectorAll('.window input'))
      input.value = input.defaultValue
    if (document.activeElement.closest('.window')) document.activeElement.blur()
  }
  if (panel && keep) {
    if ($('.window').scrollTop !== top) $('.window').scrollTop = top
    for (const [id, typed] of drafts) {
      const input = document.getElementById(id)
      if (!input) continue
      const { defaultValue } = input
      const value =
        id.startsWith('bid') && Number(typed) <= Number(defaultValue)
          ? defaultValue
          : typed
      if (input.value !== value) input.value = value
    }
    if (field?.isConnected) $('.window').scrollTop += field.getBoundingClientRect().top - height
  }
  tally()
  scale()
  $('aside').hidden = !bag
  if (bag) patch($('aside'), backpack())
  draw(
    $('#progress'),
    s.cast
      ? `<div>${s.cast.salvage ? 'Disenchanting ' : ''}${named(s.cast.id)}${s.cast.qty > 1 ? ' × ' + s.cast.qty : ''}<progress max="${s.cast.end - s.cast.start}" value="0"></progress></div>`
      : '',
  )
  const { activeElement: still } = document
  if (focused && !still.matches(focused))
    ($(focused) || (giving && $('.give')))?.focus({ preventScroll: true })
  // A tile bought from with the mouse does not stay in focus, or the space bar would
  // buy another.
  if (still.matches('.tile:not(.spell, :focus-visible)')) still.blur()
  display(scene(), seen(), panel, panel === 'gear' ? member : npc)
  sheet.refresh()
  cover()
  // Building the scene takes a while, and only then does the screen change.
  if (elsewhere) moved = performance.now()
  save()
  // The mouse did not enter a tile that stayed, but its tooltip may be out of date.
  const over =
    same &&
    document.documentElement.dataset.input === 'mouse' &&
    $('.window .tile:hover, aside .tile:hover')
  if (over) inspect({ target: over })
}
const number = (id) => Number($('#' + id).value)
const trail = []
// How often back finds something to undo, for the back button of a phone.
function steps() {
  let n = (bag ? 1 : 0) + (giving && !panel ? 1 : 0),
    now = { panel, chosen, selected }
  for (let i = trail.length; now.panel; n++) {
    if (now.panel === 'browse' && now.chosen) now = { ...now, chosen: '' }
    else if (now.panel === 'sell' && now.selected) now = { ...now, selected: '' }
    else now = trail[--i] || {}
  }
  return n
}
// Whether going back leads to another panel instead of closing this one.
const previous = () =>
  !!trail.at(-1)?.panel ||
  !!(panel === 'browse' && chosen) ||
  !!(panel === 'sell' && selected)
// Fingers have neither Escape nor a right button. Hidden from the mouse in phone.css.
const stepBack = (label) =>
  `<button data-a="back" class="back" aria-label="Back">${label}</button>`
function back() {
  if (sheet.close()) return
  asking = ''
  if (bag) {
    bag = false
    $('aside').hidden = true
    tip.hidden = true
    sheet.refresh()
    cover()
    return
  } else if (giving && !panel) return letGo()
  else if (panel === 'browse' && chosen) chosen = ''
  else if (panel === 'sell' && selected) selected = ''
  else if (trail.length) {
    const prev = trail.pop()
    ;({ page, panel, filter, chosen, selected, wing, npc, j, member, pupil } = prev)
  } else panel = ''
  tip.hidden = true
  render()
}
// Puts the potion back. The keyboard returns to where it came from.
function letGo() {
  const { i } = giving,
    typed = document.activeElement.matches('.give')
  giving = null
  tip.hidden = true
  render(true)
  if (typed) onBelt(i)
}
const onBelt = (i) =>
  ($(`.run [data-a="use"][data-v="${i}"]`) || $('.run [data-a="use"]'))?.focus()
// Phones ask for this menu on a long press as well, and only a mouse means to go back.
document.addEventListener('contextmenu', (e) => {
  const mouse = (e.pointerType || document.documentElement.dataset.input) === 'mouse'
  // A long press on a field selects and pastes.
  if (!mouse && e.target.matches?.('input[type="number"]')) return
  e.preventDefault()
  if (mouse) back()
})
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-a]')
  if (!b || b.disabled) return
  const { a, v } = b.dataset,
    n = Number(v),
    old = panel,
    // A double click does not count as a second thought.
    sure = asking === a + v && e.detail < 2
  // Models are clicked by code as well, but only the keyboard has the focus.
  const typed = !e.detail && document.activeElement === b
  let msg
  if (a === 'back') return back()
  // The dock of a camp is higher than that of a fight, so a tap meant for a potion would
  // eat a meal or send the party on.
  if (byFinger() && ['use', 'personal', 'march', 'retreat'].includes(a) && e.timeStamp - moved < 500) return
  asking = ''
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
      'book',
      'trainer',
    ].includes(a)
  ) {
    const repeated =
      (a === 'wing' && wing === n) ||
      (a === 'page' && page === n && !panel) ||
      (a === 'filter' && filter === v && panel === 'browse' && !chosen) ||
      (a === 'guide' && panel === 'guide') ||
      (a === 'gear' && panel === 'gear') ||
      (a === 'book' && panel === 'book') ||
      (a === 'panel' && panel === v)
    if (!repeated)
      trail.push({
        page,
        panel: panel === 'report' ? '' : panel,
        filter,
        chosen,
        selected,
        wing,
        npc,
        j,
        member,
        pupil,
      })
    if (a === 'filter' || a === 'panel' || a === 'page') chosen = selected = ''
  }
  if (a === 'bag') {
    bag = !bag
    $('aside').hidden = !bag
    if (bag) patch($('aside'), backpack())
    sheet.refresh()
    cover()
    return
  } else if (a === 'use') {
    if (potion(s.belt[n])) giving = pickUp(s, giving, n)
    else hand(() => eat(s, n))
  } else if (a === 'give') {
    const pick = follow(s, giving)
    if (pick) hand(() => drink(s, pick.i, team(s)[n]))
    giving = null
  } else if (a === 'personal') {
    const [i, slot] = v.split('-')
    hand(() => personal(s, Number(i), slot))
  } else if (a === 'graphics') setGraphics(v)
  else if (a === 'mute') setSound('mute', !volume.mute)
  else if (a === 'guide') {
    bag = false
    panel = 'guide'
  } else if (a === 'reset') {
    if (confirm('Erase your progress and start again?')) {
      localStorage.removeItem(key)
      erased = true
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
    if (page === at.trainers) j = jobs.indexOf(faces[scene()][n][1])
    if (page === at.classes) pupil = wings[wing][2][n]
    panel = 'talk'
  } else if (a === 'panel') panel = v
  else if (a === 'book') {
    pupil = n
    panel = 'book'
  } else if (a === 'trainer') {
    pupil = n
    page = at.classes
    wing = wings.findIndex(([, , list]) => list.includes(n))
    npc = wings[wing][2].indexOf(n)
    panel = 'talk'
  } else if (a === 'subject') subject = v
  else if (a === 'learn') msg = learn(s, v)
  else if (a === 'talent') msg = spend(s, v)
  else if (a === 'untrain') {
    if (sure) msg = reset(s, n)
    else asking = a + v
  } else if (a === 'ready')
    (team(s)[member].spells?.includes(v) ? unready : ready)(s, member, v)
  else if (a === 'unready') unready(s, member, v)
  else if (a === 'sooner') sooner(s, member, v)
  else if (a === 'train') msg = train(s, j)
  else if (a === 'study') msg = study(s, v)
  else if (a === 'bench') {
    j = n
    panel = 'bench'
  } else if (a === 'cast') cast(s, v, Date.now())
  else if (a === 'castall') cast(s, v, Date.now(), recipe(s, v).most)
  else if (a === 'disenchant') {
    if (goods[v].rarity < 2 || sure) disenchant(s, v, Date.now())
    else asking = a + v
  } else if (a === 'retreat') {
    if (sure) flee()
    else asking = a
  } else if (a === 'repair') msg = repair(s, v)
  else if (a === 'buy' || a === 'dump') msg = shop(s, v, a === 'buy')
  else if (a === 'stack') {
    if (sure) msg = shop(s, v, false, count(s, v))
    else asking = a + v
  } else if (a === 'filter') {
    filter = v
    panel = 'browse'
  } else if (a === 'choose') {
    chosen = v
    bidding = false
  } else if (a === 'bids') bidding = !bidding
  else if (a === 'units') msg = purchaseUnits(s, chosen, number('amount'), n)
  else if (a === 'select') selected = v
  else if (a === 'all') {
    $('#qty').value = count(s, selected)
    scale($('#qty'))
  } else if (a === 'list') {
    const before = s.listings.length
    msg = list(s, selected, number('qty'), number('min'), number('buy'))
    if (s.listings.length > before) {
      lot = {}
      filter = 'My auctions'
      panel = 'browse'
    }
  } else if (a === 'cancel') cancelListing(s, n)
  else if (a === 'bid' || a === 'instant')
    msg = purchase(s, n, a === 'bid' ? number('bid' + n) : 0, a === 'instant')
  else if (a === 'labor') msg = labor(s)
  else if (a === 'map') {
    choose(s, n)
    panel = 'party'
  } else if (a === 'hire') hire(s, n)
  else if (a === 'reroll') reroll(s)
  else if (a === 'pack') pack(s, v)
  else if (a === 'unpack') unpack(s, n)
  else if (a === 'march') {
    march(s)
    pause(1000)
  }
  else if (a === 'manual') s.manual = !s.manual
  else if (a === 'haste') {
    s.haste = (s.haste % 3) + 1
    live.show?.clock.pace(s.haste)
  }
  else if (a === 'gear') {
    member = n
    panel = 'gear'
  } else if (a === 'equip') equip(s, member, v)
  else if (a === 'unequip') unequip(s, member, v)
  else if (a === 'dismiss') dismiss(s, n)
  else if (a === 'enter') {
    enter(s)
    panel = ''
    bag = false
    if (s.fight) depart()
  }
  if (msg) {
    notify(msg)
    log(s, msg)
  }
  render(old === panel && !['filter', 'select', 'choose'].includes(a))
  if (typed && giving && a === 'use') $('.give')?.focus()
  if (typed && s.fight && (a === 'give' || (a === 'use' && !giving))) onBelt(a === 'use' ? n : 0)
  if (a === 'choose' || a === 'select')
    $('.window .grid + *')?.scrollIntoView({ block: 'start' })
})
document.addEventListener('keydown', (e) => {
  // The keypad of a phone has no other way to close.
  if (e.key === 'Enter' && byFinger() && e.target.type === 'number') e.target.blur()
  if (
    !e.ctrlKey &&
    !e.altKey &&
    !e.metaKey &&
    e.target.tagName !== 'INPUT' &&
    /^[1-6]$/.test(e.key)
  )
    document.querySelectorAll('nav button')[Number(e.key) - 1].click()
  if (e.key === 'Escape') back()
  if (
    e.key.toLowerCase() === 'b' &&
    !e.ctrlKey &&
    !e.metaKey &&
    e.target.tagName !== 'INPUT'
  )
    $('.bag:not(.book)').click()
  if (e.key.toLowerCase() === 's' && !e.ctrlKey && !e.metaKey && !e.altKey && e.target.tagName !== 'INPUT')
    panel === 'book' ? back() : $('.book').click()
})
setInterval(() => {
  if (!s.cast || pressing) return
  const msg = !busy() && finish(s, Date.now())
  if (msg) {
    notify(msg)
    render(true)
  } else $('#progress progress').value = Date.now() - s.cast.start
}, 70)
// Supplies used by hand take effect at once, in the middle of a round as well.
function hand(give) {
  const pools = { health: 'hp', mana: 'mana' }
  const levels = () => team(s).map(({ hp, mana }) => ({ hp, mana }))
  const before = levels()
  give()
  const at = performance.now() / 1000
  live.gifts = live.gifts.filter(
    (g) => at - g.at < 1.5 || (g.show && g.show === live.show),
  )
  levels().forEach((m, i) => {
    for (const [kind, pool] of Object.entries(pools))
      if (m[pool] > before[i][pool])
        live.gifts.push({
          i,
          kind,
          n: m[pool] - before[i][pool],
          show: live.show,
          at,
        })
  })
}
// Whatever happens by itself waits while a button is held, because a redraw could
// swallow the click. After a touch the click comes a moment later.
let pressing = false,
  releasing
document.addEventListener('pointerdown', (e) => {
  clearTimeout(releasing)
  pressing = !!e.target.closest('button')
})
for (const name of ['pointerup', 'pointercancel'])
  document.addEventListener(name, (e) => {
    clearTimeout(releasing)
    releasing = setTimeout(
      () => (pressing = false),
      e.pointerType === 'touch' ? 60 : 0,
    )
  })
let quiet = 0
const pause = (ms) => (quiet = performance.now() + ms)
// Models load for a while after opening the page. Without 3D the fight goes on.
const loading = () =>
  performance.now() < 20000 && !document.body.matches('.ready, .fallback')
let acting
// One look at the clock. Rounds run on timers instead of frames, because hidden
// tabs draw no frames.
function pulse() {
  const { show, trip } = live
  if (trip) return walk(trip)
  if (show) {
    const told = advance(show),
      turn = turnOf(show)
    if (told.length || turn !== acting) gauges()
    acting = turn
    if (!over(show) || pressing || busy()) return
    advance(show, show.time)
    live.show = null
    if (!s.fight) return conclude()
  }
  if (!s.fight || s.fight.camp || pressing || busy() || loading()) return
  if (!show && performance.now() < quiet) return
  round()
}
function round() {
  const { fight } = s,
    party = team(s)
  const before = structuredClone({ fight, party })
  step(s)
  if (fight.turn > before.fight.turn) {
    live.show = perform(before, { fight, party })
    live.show.clock.pace(s.haste)
  } else if (s.fight) pause(0)
  else return homeward(fight, party)
  render(true)
}
const homeward = (fight, party) =>
  depart({ ...s, fight, parties: s.parties.with(s.dungeon, party) })
function flee() {
  const { fight } = s,
    party = team(s)
  retreat(s, Date.now())
  if (!s.fight) homeward(fight, party)
}
function conclude() {
  trail.length = 0
  panel = 'report'
  render(true)
}
// Seconds for both halves of a walk through the portal.
const legs = { enter: [2.6, 2.3], home: [1.3, 2.1] }
// Sends the party into the dungeon, or home from the one in party's state.
function depart(from) {
  trail.length = 0
  const kind = from ? 'home' : 'enter'
  if (!document.body.classList.contains('ready')) return from && conclude()
  live.trip = {
    kind,
    leg: 0,
    time: legs[kind][0],
    clock: clock(),
    s: from || { ...s, fight: null },
    loaded: !!from,
  }
  if (from) return render(true)
  const { trip } = live
  Promise.allSettled(
    [...areas[s.dungeon].needs, file(s.dungeon)].map(load),
  ).then(() => (trip.loaded = true))
}
function walk(trip) {
  const { clock: c, kind, leg, time, loaded, skipped } = trip
  // The veil stays closed until the place is there, but not forever.
  if (c.t < time || (!loaded && !skipped && c.t < time + 15)) return
  const home = kind === 'home'
  if (leg === 0) {
    const s2 = home ? { ...trip.s, fight: null } : null
    if (!skipped) {
      Object.assign(trip, { leg: 1, time: legs[kind][1], clock: clock(), s: s2 })
      return render(true)
    }
    trip.s = s2
  }
  live.trip = null
  if (home) {
    guests = trip.s
    return conclude()
  }
  pause(250)
  render(true)
}
function skip(e) {
  const { trip } = live
  if (!trip || e.repeat || ['Shift', 'Control', 'Alt', 'Meta'].includes(e.key))
    return
  trip.skipped = true
  trip.clock.skip(trip.time)
}
for (const name of ['pointerdown', 'keydown'])
  document.addEventListener(name, skip, true)
function loop() {
  pulse()
  const { show } = live
  setTimeout(loop, show ? Math.min(100, Math.max(8, 1000 * wait(show))) : 60)
}
const tip = document.body.appendChild(document.createElement('div'))
tip.className = 'tip'
tip.hidden = true
const sheet = touch({ state: () => s, explain, coins, notify, steps, back })
pause(900)
loop()
render()

// Lists stats and users. The gear screen adds the change from the worn item.
function compare(id) {
  const { slot, stats } = goods[id]
  const m = panel === 'gear' && team(s)[member]
  const worn = m && !obstacle(m, id) && m.gear[slot]
  const old = worn && worn !== id ? goods[worn].stats : null
  const change = (k) => {
    const n = (stats[k] || 0) - (old[k] || 0)
    return n
      ? ` <b class="${n > 0 ? 'green' : 'red'}">${n > 0 ? '+' : '−'}${Math.abs(n)}</b>`
      : ''
  }
  return (
    '<div>' +
    join(
      statNames.filter((k) => stats[k] || old?.[k]),
      (k) => `<div>${amount(k, stats[k] || 0)}${old ? change(k) : ''}</div>`,
    ) +
    '</div><small>' +
    users(id) +
    '</small>' +
    (worn ? '<small>Equipped ' + named(worn) + '</small>' : '')
  )
}
// What an item brings in, and what making it uses up.
const appraise = (id) =>
  '<div class="value">' +
  join(
    [
      ['Merchant pays', payout(id)],
      auctionable(id) && ['Auction value', auctionValue(s, id)],
      plans[id] && ['Materials', materialCost(s, plans[id].inputs)],
    ].filter(Boolean),
    ([label, n]) => `<span>${label}</span>${coins(n)}`,
  ) +
  '</div>'
// What there is to know about the item or spell of a tile.
function explain(el, hint = el.dataset.hint) {
  const { item: id, spell } = el.dataset
  return spell
    ? about({ ...el.dataset, hint }, s, panel === 'gear' && team(s)[member])
    : named(id) +
        '<small>' +
        kindOf(id) +
        '</small>' +
        (goods[id].stats ? compare(id) : '<small>' + describe(id) + '</small>') +
        // Damaged gear cannot be sold before it is repaired.
        (el.closest('.damaged') ? '' : appraise(id)) +
        (hint ? '<small>' + hint + '</small>' : '')
}
function inspect(e) {
  const el = !fingered(e) && e.target.closest('.tile')
  if (!el) {
    tip.hidden = true
    return
  }
  tip.innerHTML = explain(el)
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
      ? Math.max(6, r.top - tip.offsetHeight - 5)
      : r.bottom + 5) + 'px'
}
for (const name of ['pointerover', 'focusin'])
  document.addEventListener(name, inspect)
for (const name of ['pointerout', 'focusout', 'click', 'scroll'])
  document.addEventListener(name, () => (tip.hidden = true), true)
// The redraw after a click hides the tooltip, and spells and talents bring it back.
document.addEventListener('click', (e) => {
  const id = e.target.closest('.spell')?.dataset.spell
  const el = id && $(`.window [data-spell="${id}"]`)
  if (el) inspect({ target: el, pointerType: e.pointerType })
})

document.addEventListener('input', ({ target }) => {
  if (target.id === 'amount') tally()
  if (['qty', 'min', 'buy'].includes(target.id)) scale(target)
  if (target.type !== 'range') return
  const value = Number(target.value)
  if ('sound' in target.dataset) {
    setSound(target.id, value)
    target.previousElementSibling.value = Math.round(value * 100) + '%'
    return
  }
  if (target.id === 'volume') setVolume(s, value)
  else s.speed = value
  target.previousElementSibling.value = value + '×'
  save()
})
setInterval(() => {
  if (pressing || busy()) return
  const { ticks, results } = syncMarket(s)
  if (!ticks) return
  if (results.length) notify(results.join(' · '))
  if (panel === 'guide') {
    heading()
    if (bag) patch($('aside'), backpack())
    sheet.refresh()
    save()
  } else render(true)
}, 1000)
