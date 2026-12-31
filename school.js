// The panels of the class hall: trainers with their spells and talents, the spell
// book and the spells a recruit takes along. Main.js hands over its building blocks.
import { emblem } from './art.js'
import { classes } from './items.js'
import { manaCost } from './combat.js'
import { stats } from './party.js'
import {
  hurdle,
  offerOf,
  openings,
  pointFee,
  pointsOf,
  progress,
  spellSlots,
  treeOf,
} from './mastery.js'
import { costOf, maxRank, resourceOf, resources, spells, spellsOf, tell, waitOf } from './spells.js'
import { explain, talents } from './talents.js'

// The three wings of the class hall and who teaches in them, by class.
export const wings = [
  ['vanguard', 'Vanguard', [0, 3]],
  ['mystic', 'Mystic', [4, 1]],
  ['shadow', 'Shadow', [2, 5]],
]
export const teachers = [
  ['Korga Splitshield', 'Stand where it hurts. Hit back harder. The rest is footwork.'],
  ['Zuvai Rainspeaker', 'The spirits always answer, child. The trick is to ask nicely.'],
  ['Sylle Longsight', 'You will miss a thousand arrows. I will count them.'],
  ['Hilda Oathbraid', 'A shield is a promise. Let’s see whether you can keep one.'],
  ['Magister Corwen', 'Fire is easy. Stopping where you meant to is the lesson.'],
  ['Nib Quickfinger', 'Check your pockets. That was lesson one.'],
]
const nameOf = (id) => spells[id].name
const short = (type, first) => {
  const name = classes[type].name.split(' ').at(-1)
  return first ? name[0].toUpperCase() + name.slice(1) : name
}

export function school({ btn, coins, join, title }) {
  const icon = (id, a, v, { cls = '', off, label = '', data = '' } = {}) =>
    `<button class="tile spell k${(spells[id] || talents[id]).type} ${cls}" data-spell="${id}" ${data} aria-label="${(spells[id] || talents[id]).name}${label}" ${a ? `data-do="${a}" data-v="${v}"` : ''} ${a && !off ? `data-a="${a}"` : 'aria-disabled="true"'}>${emblem(id)}`
  const bar = (s, type) => {
    const { level, have, need } = progress(s, type)
    return `<div class="mastery"><b>Level ${level}</b><progress max="${need || 1}" value="${need ? have : 1}" aria-label="Class experience"></progress><small>${need ? have + ' / ' + need : 'Highest level'}</small></div>`
  }
  const pips = (rank) =>
    `<span class="pips" role="img" aria-label="Rank ${rank} of ${maxRank}">${join(Array.from({ length: maxRank }), (_, i) => `<i class="${i < rank ? 'on' : ''}"></i>`)}</span>`

  const course = (s, type) =>
    join(spellsOf(type), (id) => {
      const { rank, level, fee, locked } = offerOf(s, id)
      const next = Math.min(rank + 1, maxRank)
      const button = !fee
        ? 'Mastered'
        : locked
          ? `<span class="red">Level ${level}</span>`
          : btn('learn', (rank ? 'Rank ' + next + ' ' : '') + coins(fee), id, s.gold < fee)
      return `<div class="row lesson${locked && !rank ? ' closed' : ''}">${icon(id, '', '', { data: `data-rank="${next}"` })}</button><div><b>${nameOf(id)}</b>${pips(rank)}<small>${tell(id, next).join(' ')}</small></div><div>${button}</div></div>`
    })
  function tree(s, type, asking) {
    const { used, left } = pointsOf(s, type),
      fee = pointFee(s, type),
      held = s.mastery[type].talents
    const cells = join(treeOf(type), ({ open, list }, row) => {
      const mark = `<small class="open ${used >= open ? 'green' : ''}" style="grid-area:${row + 1}/1" title="Points this row needs">${open || ''}</small>`
      return (
        mark +
        join(list, (id) => {
          const { at, max, needs } = talents[id],
            count = held[id] || 0,
            wait = hurdle(s, id)
          const off = !!wait || s.gold < fee
          const link = needs
            ? `<i class="link ${(held[needs] || 0) >= talents[needs].max ? 'on' : ''}" style="grid-area:${talents[needs].at[0] + 1}/${at[1] + 2}/${at[0] + 2}"></i>`
            : ''
          const cls = count === max ? 'full' : off && !count ? 'closed' : off ? '' : 'open'
          return (
            link +
            `<div style="grid-area:${at[0] + 1}/${at[1] + 2}">${icon(id, 'talent', id, { off, cls, label: ` ${count} of ${max}` })}<b class="count">${count}/${max}</b></button></div>`
          )
        })
      )
    })
    const sure = asking === 'untrain' + type
    return (
      `<p>${left} ${left === 1 ? 'point' : 'points'} left${left ? ' · Next costs ' + coins(fee) : ''}</p>` +
      `<div class="tree">${cells}</div>` +
      btn('untrain', sure ? 'Reset all? Coins stay spent' : 'Reset talents · Free', type, !used, sure ? 'active' : '')
    )
  }
  function trainer(s, type, tab, asking) {
    const [name, line] = teachers[type],
      { left } = pointsOf(s, type)
    return (
      title(name) +
      `<small>${classes[type].name} trainer</small>` +
      bar(s, type) +
      (tab === 'spells' ? `<blockquote>“${line}”</blockquote>` : '') +
      `<div class="tabs">${btn('subject', 'Spells', 'spells', false, tab === 'spells' ? 'active' : '')}${btn('subject', 'Talents' + (left ? ' · ' + left : ''), 'talents', false, tab === 'talents' ? 'active' : '')}</div>` +
      (tab === 'talents' ? tree(s, type, asking) : course(s, type))
    )
  }
  function book(s, type) {
    const known = s.mastery[type].spells
    const list = spellsOf(type).filter((id) => known[id])
    return (
      title('Spell book') +
      `<div class="tabs classes">${join(classes, (_, i) => btn('book', short(i, true), i, false, i === type ? 'active' : ''))}</div>` +
      bar(s, type) +
      `<div class="grid spells">${join(spellsOf(type), (_, i) =>
        list[i]
          ? icon(list[i], '', '', { data: `data-rank="${known[list[i]]}"` }) + pips(known[list[i]]) + '</button>'
          : '<div class="empty"></div>',
      )}</div>` +
      (list.length ? '' : `<p>No ${short(type)} spells yet.</p>`) +
      (s.fight ? '' : btn('trainer', 'Visit the trainer', type))
    )
  }
  // The spells a recruit takes along, in the order they are tried.
  function loadout(s, i) {
    const m = s.parties[s.dungeon][i],
      known = s.mastery[m.type].spells,
      list = m.spells || [],
      room = spellSlots(m)
    const places = join(openings, (lv, k) => {
      const id = list[k]
      if (id)
        return `<div class="slot">${icon(id, 'unready', id, { data: `data-rank="${m.ranks[id]}" data-hint="Remove"` })}</button>${k ? btn('sooner', '‹ Sooner', id) : 'First'}</div>`
      return k < room
        ? '<div class="slot"><div class="empty">+</div>Open</div>'
        : `<div class="slot closed"><div class="empty"></div>Lv ${lv}</div>`
    })
    const stock = spellsOf(m.type).filter((id) => known[id])
    return (
      title(`Spells · ${list.length}/${room}`) +
      `<div class="grid loadout">${places}</div>` +
      (stock.length
        ? '<small>The first one that is ready and helps is used, every other turn at most.</small>' +
          `<div class="grid spells">${join(stock, (id) => {
            const on = list.includes(id)
            return icon(id, 'ready', id, {
              off: !on && list.length >= room,
              cls: on ? 'active' : '',
              data: `data-rank="${known[id]}" data-hint="${on ? 'Remove' : list.length < room ? 'Take along' : 'No free slot'}"`,
            }) + '</button>'
          })}</div>`
        : `<small>Trainers in the Class Hall teach ${short(m.type)} spells.</small>`)
    )
  }
  // What the classes of the party learned on a run.
  const gains = ({ classes: list = [] }) =>
    list.length
      ? '<h3>Class experience</h3><div class="gains">' +
        join(
          list,
          ({ type, xp, from, to }) =>
            `<p>${classes[type].name} <b>+${xp}</b>${to > from ? ` <span class="green">Level ${to}</span>` : ''}</p>`,
        ) +
        '</div>'
      : ''
  const unit = { rage: 'rage', mana: 'mana', energy: 'energy' }
  // The tooltip. A recruit turns shares of attack into points.
  function about({ spell: id, rank, hint }, s, m) {
    if (talents[id]) {
      const { name, type, max } = talents[id],
        count = s.mastery[type].talents[id] || 0,
        wait = hurdle(s, id)
      const part = (n) => join(explain(id, n, nameOf), (line) => `<div>${line}</div>`)
      return (
        `<span class="name">${name}</span><small>${count} of ${max} points</small>` +
        (count ? part(count) : '') +
        (count < max ? `<small>${count ? 'Next point' : 'First point'}</small>${part(count + 1)}` : '') +
        `<small>${wait || 'Costs ' + coins(pointFee(s, type))}</small>`
      )
    }
    const { type, name } = spells[id],
      own = m?.type === type ? m : null,
      n = Number(rank) || 1
    const cost = own ? costOf(own, id, manaCost(own)) : spells[id].cost
    const price = !spells[id].cost
      ? 'Free'
      : own || resources[type] !== 'mana'
        ? cost + ' ' + unit[resourceOf({ type })]
        : Math.round(cost * 100) + '% of the class skill’s mana'
    const wait = waitOf(own || { type }, id)
    return (
      `<span class="name">${name}</span><small>Rank ${n} · ${price} · Cooldown ${wait}</small>` +
      join(tell(id, n, own, own && stats(own).attack), (line) => `<div>${line}</div>`) +
      (hint ? `<small>${hint}</small>` : '')
    )
  }
  return { trainer, book, loadout, gains, about }
}
