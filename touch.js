// What fingers get in place of hover, right clicks and Escape: a sheet that explains an
// item and holds its button, the hold that opens it, and the phone's way back.
import { goods } from './items.js'
import { refusal } from './giving.js'
import { hurdle, pointFee } from './mastery.js'
import { team } from './party.js'
import { effectsOf, spells, tell } from './spells.js'
import { talents } from './talents.js'

const { dataset: mode } = document.documentElement
export const byFinger = () => mode.input === 'touch'
// Whether a finger caused this event. Focus and some browsers' clicks do not say what
// they came from, so the last thing used decides.
let keys = false
export const fingered = (e) =>
  e.pointerType ? e.pointerType !== 'mouse' : byFinger() && !keys
addEventListener('keydown', () => (keys = true), true)
addEventListener('pointerdown', () => (keys = false), true)

// Whether a finger rests on something that a redraw would pull out from under it. The
// end of a touch only reaches the element it began on, which may be gone by then.
let resting = false
export const busy = () => resting
addEventListener(
  'touchstart',
  ({ target }) => {
    if (!target.closest?.('button, input, .window, aside, .sheet')) return
    resting = true
    for (const name of ['touchend', 'touchcancel'])
      target.addEventListener(name, () => (resting = false), { once: true })
  },
  { capture: true, passive: true },
)

// Brings an element up to date without replacing the field someone is typing in, which
// would close the keyboard and move the cursor.
export function mend(el, html) {
  const fresh = el.cloneNode(false)
  fresh.innerHTML = html
  blend(el, fresh)
}
function blend(old, fresh) {
  // Rows of lots that are gone leave first, so that the others keep their place.
  for (const child of [...old.children]) {
    const field = child.matches('input') ? child : child.querySelector('input[id]')
    if (field?.id && !fresh.querySelector('#' + field.id)) child.remove()
  }
  const list = [...fresh.childNodes]
  list.forEach((next, i) => {
    const now = old.childNodes[i]
    if (!now) return old.append(next)
    if (now.nodeName !== next.nodeName || now.id !== next.id) return now.replaceWith(next)
    if (!next.attributes) return now.nodeValue === next.nodeValue || (now.nodeValue = next.nodeValue)
    for (const { name } of [...now.attributes]) if (!next.hasAttribute(name)) now.removeAttribute(name)
    for (const { name, value } of next.attributes)
      if (now.getAttribute(name) !== value) now.setAttribute(name, value)
    if (now.matches('input') && now !== document.activeElement) now.value = now.defaultValue
    blend(now, next)
  })
  while (old.childNodes.length > list.length) old.lastChild.remove()
}

const verbs = {
  buy: 'Buy one',
  dump: 'Sell one',
  repair: 'Repair one',
  equip: 'Equip',
  unequip: 'Remove',
  pack: 'Pack',
  unpack: 'Unpack',
  unready: 'Remove',
  talent: 'Add a point',
  personal: 'Drink',
  select: 'Sell this',
}
const priced = ['buy', 'dump', 'repair']
// These act at once when tapped. From the sheet they lead on to something behind it.
const direct = ['choose', 'select', 'use', 'personal']
const places = '.window, aside, .arena, .run'

// Explain returns the html of the tooltip. Steps counts what back would still close.
export function touch({ state, explain, coins, notify, steps, back }) {
  const shade = document.body.appendChild(document.createElement('div'))
  shade.className = 'sheet-shade'
  const sheet = document.body.appendChild(document.createElement('section'))
  sheet.className = 'sheet'
  sheet.tabIndex = -1
  sheet.setAttribute('role', 'dialog')
  sheet.setAttribute('aria-label', 'Details')
  shade.hidden = sheet.hidden = true

  // What the sheet shows, told by its data. Panels are rebuilt all the time, so an
  // element would not last.
  let shown = null
  function aim(target) {
    const tile = target.closest('.tile')
    if (tile) {
      const { item, spell, do: act, v } = tile.dataset
      const place = tile.closest(places)
      if (!place) return
      const area = places.split(', ').find((q) => place.matches(q))
      return { area, item, spell, act, v, broken: !!tile.closest('.damaged') }
    }
    if (target.closest('button, input, label, .sheet')) return
    const ally = target.closest('.ally')
    if (ally) return { ally: [...document.querySelectorAll('.ally')].indexOf(ally) }
    if (target.closest('.foe')?.querySelector('.enemy')) return { foe: true }
    const note =
      target.closest('[title]') || target.closest('small')?.querySelector('[title]')
    if (note?.innerHTML) return { note: note.title, text: note.textContent }
  }
  function find(key) {
    if (key.ally != null) return document.querySelectorAll('.ally')[key.ally]
    if (key.foe) return document.querySelector('.foe:has(.enemy)')
    if (key.note)
      return [...document.querySelectorAll('.window [title]')].find(
        (el) => el.title === key.note && el.textContent === key.text,
      )
    const alike = [
      ...document.querySelectorAll(`${key.area}:not([hidden]) .tile`),
    ].filter(
      ({ dataset: d, parentElement }) =>
        d.item === key.item &&
        d.spell === key.spell &&
        d.do === key.act &&
        !!parentElement.closest('.damaged') === key.broken,
    )
    return (
      alike.find((el) => el.dataset.v === key.v) ||
      // Supplies move up on the belt when one is taken.
      (['use', 'unpack'].includes(key.act) ? alike.at(-1) : null)
    )
  }

  const button = (a, v, label, { off, cls = '', item = '' } = {}) =>
    `<button data-a="${a}" data-v="${v}" data-item="${item}" class="${cls}" ${off ? 'disabled' : ''}>${label}</button>`
  function verb({ do: act, item, hint }, active) {
    if (act === 'choose') return hint === 'View bids' ? hint : 'Choose'
    if (act === 'ready') return hint === 'Remove' ? hint : 'Take along'
    if (act !== 'use') return verbs[act]
    return goods[item].slot === 'food' ? 'Eat' : active ? 'Put it back' : 'Choose who drinks'
  }
  // Why the button does nothing right now.
  function reason({ do: act, spell, v, hint }, n) {
    const s = state()
    if (act === 'buy' && n === '0') return 'Sold out'
    if (act === 'pack') return 'The belt is full'
    if (act === 'talent') return hurdle(s, spell) ? '' : 'Not enough coins'
    if (priced.includes(act)) return 'Not enough coins'
    if (act !== 'personal') return hint
    const [i, slot] = v.split('-')
    const no = s.fight && team(s)[i] && refusal(team(s)[i], slot)
    return /round/.test(no) ? 'Ready in ' + no : no || 'Not now'
  }
  function details(el) {
    const { dataset: d, classList } = el
    const off = !d.a
    const tone = [...classList].find((c) => /^[rk]\d$/.test(c))
    const n = el.querySelector('.qty')
    const price = priced.includes(d.do)
      ? el.querySelector('.coins')?.outerHTML
      : d.do === 'talent' && !hurdle(state(), d.spell)
        ? coins(pointFee(state(), talents[d.spell].type))
        : ''
    const own = d.do
      ? button(d.do, d.v, verb(d, classList.contains('active')) + (price ? ' · ' + price : ''), {
          off,
          cls: 'main',
          item: d.item,
        })
      : ''
    // Buttons that stand with the tile, such as Sell all.
    const beside = [
      ...(el.closest('.slot, .lesson')?.querySelectorAll('button[data-a]:not(.tile)') || []),
    ].map((b) => {
      const { a, v } = b.dataset
      const rank = b.firstChild.nodeType === 3 ? ' ' + b.firstChild.nodeValue.trim().toLowerCase() : ''
      const label =
        a === 'learn' ? `Learn${rank} · ${b.querySelector('.coins').outerHTML}` : b.innerHTML
      return button(a, v, label, { off: b.disabled, cls: a === 'learn' ? 'main' : b.className })
    })
    const early = el.closest('.lesson')?.querySelector('.red')?.textContent
    const why = off && d.do ? reason(d, n?.textContent) : early ? 'Needs class ' + early.toLowerCase() : ''
    // The button says what the hint would, unless there is none.
    const text = explain(el, d.do ? '' : d.hint)
    return (
      `<div class="facts ${tone}"><div class="frame${el.closest('.damaged') ? ' damaged' : ''}">${el.querySelector('.art').outerHTML}${n?.outerHTML || ''}</div><div>${text}</div></div>` +
      (own || beside.length || why
        ? `<div class="do">${why ? `<small class="red">${why}</small>` : ''}${own}${beside.join('')}</div>`
        : '')
    )
  }

  // Marks on the cards of a fight, in words. Only the parts of a spell that last.
  const lasting = ['dot', 'hot', 'wall', 'weaken', 'expose', 'rally', 'keen', 'evade', 'taunt']
  function mark(em) {
    const n = em.textContent
    const line = (name, text) => `<div class="line">${em.outerHTML}<div><b>${name}</b><small>${text}</small></div></div>`
    if (em.matches('.aim')) return line('Target', 'The enemy attacks this member.')
    if (em.matches('.shield')) return line('Shield', `Absorbs the next ${n} damage.`)
    if (em.matches('.venom')) return line('Poison', `Takes ${n} health this round, then less each round.`)
    if (em.matches('.rest')) return line('Potion', `${n} ${n === '1' ? 'round' : 'rounds'} until the next one.`)
    const id = em.dataset.mark
    if (!id) return ''
    const rank = state().mastery[spells[id].type].spells[id] || 1
    const lines = effectsOf(id, rank).flatMap((e, i) =>
      lasting.includes(e.do) ? tell(id, rank)[i] : [],
    )
    return line(spells[id].name, `${n} ${n === '1' ? 'round' : 'rounds'} left. ${lines.join(' ')}`)
  }
  function card(el) {
    const name = el.querySelector('b').textContent
    const marks = [...el.querySelectorAll('.marks em')].map(mark).join('')
    const [life, power] = [...el.querySelectorAll('.meter')].map((m) => m.textContent)
    if (el.matches('.foe')) {
      const mood = el.querySelector('.fierce')
        ? '<small>Fierce: stronger than most of its kind.</small>'
        : el.querySelector('.frail')
          ? '<small>Frail: weaker than most of its kind.</small>'
          : ''
      return `<div class="facts"><div><span class="name">${name}</span><small>${el.querySelector('small').textContent} · ${life} health</small>${mood}${marks}</div></div>`
    }
    const kind = ['mana', 'rage', 'energy'].find((k) => el.querySelector('.meter.' + k))
    const threat = Math.round(parseFloat(el.querySelector('.threat i').style.width) || 0)
    return `<div class="facts"><canvas class="portrait" width="160" height="160"></canvas><div><span class="name">${name}</span><small>${el.querySelector('.threat small').textContent} · ${life} health${kind ? ` · ${power} ${kind}` : ''}</small><div class="line"><span class="share">${threat}%</span><div><b>Threat</b><small>Enemies attack whoever has the most. At 100% this member is the target.</small></div></div>${marks}</div></div>`
  }
  const notes = {
    'Recent wholesale prices': 'One bar for each market day, the newest on the right.',
  }
  const note = (el) =>
    `<div class="facts"><div><span class="name">${el.title}</span>${notes[el.title] ? `<small>${notes[el.title]}</small>` : ''}<div class="large">${el.matches('.trend') ? `<span class="trend">${el.innerHTML}</span>` : el.innerHTML}</div></div></div>`

  let drawn = ''
  function refresh() {
    if (shown) {
      const el = find(shown)
      if (!el) return vanish()
      const html =
        '<button class="close" data-sheet="close" aria-label="Close">×</button>' +
        (el.matches('.tile') ? details(el) : el.matches('.ally, .foe') ? card(el) : note(el))
      if (html !== drawn) {
        const top = sheet.querySelector('.facts')?.scrollTop || 0
        sheet.innerHTML = drawn = html
        sheet.querySelector('.facts').scrollTop = top
        const face = sheet.querySelector('canvas')
        if (face) face.getContext('2d').drawImage(el.querySelector('canvas'), 0, 0)
      }
    }
    settle()
    hint()
  }
  function open(key) {
    if (!find(key)) return
    shown = key
    drawn = ''
    refresh()
    shade.hidden = sheet.hidden = false
    sheet.style.translate = ''
    sheet.focus({ preventScroll: true })
  }
  // Tells whether there was anything to close.
  function close() {
    if (!shown) return false
    shown = null
    shade.hidden = sheet.hidden = true
    settle()
    return true
  }
  // The last one was sold. The shade stays for a moment, or the next of several quick
  // taps would hit whatever lies behind the button.
  function vanish() {
    close()
    shade.hidden = false
    setTimeout(() => (shade.hidden = !shown), 400)
  }
  // Marks and gauges change between two redraws of the game.
  setInterval(() => shown && refresh(), 250)

  // Holding. The timer only starts here, so lists still scroll under the finger.
  let press = null,
    held = null,
    swallow = false
  const drop = () => {
    clearTimeout(press?.timer)
    press = null
  }
  addEventListener(
    'pointerdown',
    (e) => {
      swallow = false
      held = null
      drop()
      if (e.pointerType === 'mouse' || !e.isPrimary) return
      const key = aim(e.target)
      if (!key) return
      const ripe = () => {
        drop()
        held = { at: e.timeStamp, fresh: !shown }
        swallow = true
        navigator.vibrate?.(12)
        learned()
        open(key)
      }
      const { clientX: x, clientY: y, timeStamp: at } = e
      press = { x, y, at, ripe, timer: setTimeout(ripe, 350) }
    },
    true,
  )
  addEventListener(
    'pointermove',
    (e) => press && Math.hypot(e.clientX - press.x, e.clientY - press.y) > 10 && drop(),
    true,
  )
  // On a slow frame the timer and the finger leaving can arrive in the wrong order, so
  // the time of the events has the last word.
  addEventListener(
    'pointerup',
    (e) => {
      if (press && e.timeStamp - press.at >= 350) press.ripe()
      else if (held?.fresh && e.timeStamp - held.at < 330) {
        swallow = false
        close()
      }
      held = null
    },
    true,
  )
  for (const name of ['pointerup', 'pointercancel', 'blur']) addEventListener(name, drop, true)
  // On the window, so that a tap that only opens the sheet reaches neither the game nor
  // its sounds.
  addEventListener(
    'click',
    (e) => {
      const stop = () => {
        e.stopPropagation()
        e.preventDefault()
      }
      const mine = e.target.closest('.sheet')
      if (swallow && e.detail) {
        swallow = false
        return stop()
      }
      if (e.target === shade || e.target.closest('[data-sheet]')) {
        stop()
        return close()
      }
      if (mine) {
        if (direct.includes(e.target.closest('[data-a]')?.dataset.a)) close()
        return
      }
      if (!fingered(e)) return
      const key = aim(e.target)
      if (!key || direct.includes(e.target.closest('.tile')?.dataset.a)) return
      stop()
      open(key)
    },
    true,
  )

  // Swiping the sheet down.
  let pulled = null
  sheet.addEventListener(
    'touchstart',
    (e) => {
      const list = e.target.closest('.facts')
      pulled = e.touches.length > 1 || list?.scrollTop > 0 ? null : { y: e.touches[0].clientY, by: 0 }
    },
    { passive: true },
  )
  sheet.addEventListener(
    'touchmove',
    (e) => {
      if (!pulled) return
      pulled.by = Math.max(0, e.touches[0].clientY - pulled.y)
      if (pulled.by && e.cancelable) e.preventDefault()
      sheet.style.translate = `0 ${pulled.by}px`
    },
    { passive: false },
  )
  for (const name of ['touchend', 'touchcancel'])
    sheet.addEventListener(name, () => {
      if (pulled?.by > 60) close()
      sheet.style.translate = ''
      pulled = null
    })

  // The back button. History holds one entry for each step that back would undo, and
  // none when nothing is open, so that the next one leaves the page. Every entry knows
  // its number, because browsers skip entries and reloads keep them.
  let moving = 0,
    stepping = false
  const total = () => steps() + (shown ? 1 : 0)
  const level = () => history.state?.steps || 0
  function settle() {
    if (moving || stepping) return
    const want = byFinger() ? total() : 0
    let have = level()
    if (want < have) {
      // Something was closed in the game. If the browser does not answer, go on.
      moving = setTimeout(() => (moving = 0), 700)
      history.go(want - have)
    }
    // Browsers limit how often this may happen.
    try {
      while (have < want) history.pushState({ steps: ++have }, '')
    } catch {}
  }
  addEventListener('popstate', () => {
    if (moving) {
      clearTimeout(moving)
      moving = 0
      return settle()
    }
    stepping = true
    for (let before; (before = total()) > level(); ) {
      back()
      if (total() >= before) break
    }
    stepping = false
    settle()
  })

  // Tiles that act at once give no sign that there is more to see. Said once, and not
  // to anyone who held something before.
  const told = 'ember-exchange-hint'
  let known = true
  try {
    known = !!localStorage.getItem(told)
  } catch {}
  function learned() {
    if (known) return
    known = true
    try {
      localStorage.setItem(told, '1')
    } catch {}
  }
  function hint() {
    if (known || !byFinger()) return
    if (!document.querySelector(direct.map((a) => `.tile[data-a="${a}"]`).join())) return
    learned()
    notify('Hold an item to see its details', 6000)
  }
  return { refresh, close }
}
