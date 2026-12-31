// Handcrafted saves that reach every panel and every kind of fight, for shoot.mjs.
import { start } from '../town.js'
import { goods, ids, classes, equipment } from '../items.js'
import { enter, step } from '../combat.js'
import { spellsOf } from '../spells.js'
import { totals, brief, welcome, spellSlots } from '../mastery.js'
import { plans } from '../crafts.js'
import { obstacle } from '../party.js'
const recruit = (type, tier, lv, cost) => ({ type, tier, lv, cost, gear: {} })
export function rich({ skills = 4, d = 2, crew = [0, 1, 4], belt = 8 } = {}) {
  const s = start()
  s.gold = 1234567
  s.cleared = 3
  s.dungeon = d
  for (const j of [1, 5, 0, 4, 2, 3, 6].slice(0, skills)) s.skills[j] = { rank: 2, level: 92 }
  s.known = Object.values(plans).filter((p) => p.rank < 3 && s.skills[p.j]).slice(0, 60).map((p) => p.id)
  Object.assign(s.inv, { ore: 40, coal: 30, flax: 22, hide: 12, grain: 25, herb: 18, crystal: 4, pearl: 2, bottle: 9, junk: 7, bread: 5, water: 4, salve: 3, dew: 3, hearthstone: 1, ash: 3, stew_1: 2, draught_1: 4, tonic_1: 3, sword_1: 1, helm_1: 2, mail_1: 1, robe_1: 2, staff_1: 1, cloak_1: 1, bow_1_uncommon: 1, wand_2: 1, hood_1: 1 })
  s.broken = ['axe_1', 'helm_1_common', 'cloak_0', 'cloak_0']
  s.belt = ['stew_1', 'draught_1', 'draught_1', 'tonic_1', 'tonic_1', 'salve', 'dew', 'bread'].slice(0, belt)
  s.mastery.forEach((m, type) => {
    m.xp = totals[14]
    spellsOf(type).slice(0, 5).forEach((id, i) => (m.spells[id] = 1 + (i % 3)))
    m.loadout = spellsOf(type).slice(0, 4)
  })
  crew.forEach((type, i) => {
    const m = recruit(type, i, 16 + i, 700)
    for (const slot of equipment) {
      const id = ids.find((id) => goods[id].slot === slot && goods[id].rarity === 2 && !obstacle(m, id))
      if (id) m.gear[slot] = id
    }
    welcome(s, m)
    m.potions = classes[type].bonus.mana ? { health: 'draught_1', mana: 'tonic_1' } : { health: 'draught_1' }
    s.parties[d].push(m)
  })
  s.listings.push({ id: 'sword_1', qty: 1, min: 1200, buy: 3400, due: 99, key: ++s.serial })
  const lot = s.lots.find((l) => l.id === 'ore'); lot.bid = lot.min; lot.due = 99
  s.receipts = [{ id: 'ore', qty: 8, amount: 1234, status: 'Won' }, { id: 'helm_1', qty: 1, amount: 23456, status: 'Sold' }]
  return s
}
export function fighting({ camp = false, wave = 0, rounds = 3, hurt = true, ...o } = {}) {
  const s = rich(o)
  enter(s)
  s.fight.loot = [{ id: 'ore', qty: 6 }, { id: 'crystal', qty: 2 }, { id: 'pearl', qty: 1 }]
  s.fight.gold = 123456
  s.manual = true
  for (let i = 0; i < rounds && s.fight; i++) step(s)
  if (camp) Object.assign(s.fight, { camp: true, cheer: 10, fed: false, wave })
  if (hurt) s.parties[s.dungeon].forEach((m, i) => { m.hp = Math.ceil(m.hp * [0.7, 0.25, 0.5][i]); m.mana = Math.floor((m.mana || 0) / 2) })
  // Long enough that nobody dies while pictures are taken.
  if (!camp) Object.assign(s.fight, { hp: 99999, max: 120000, attack: 1 })
  s.haste = 1
  return s
}
// Home again, with the report open.
export function home() {
  const s = rich()
  s.parties[2] = []
  s.report = { won: true, dungeon: 2, wave: 3, loot: [{ id: 'ore', qty: 6 }, { id: 'pearl', qty: 3 }, { id: 'sword_1', qty: 1 }], gold: 54321, gear: ['helm_1', 'mail_1', 'sword_1', 'cloak_1', 'staff_1', 'robe_1', 'bow_1'], belt: ['stew_1', 'salve', 'dew'], fallen: [1], classes: [{ type: 0, xp: 130, from: 13, to: 14 }, { type: 1, xp: 130, from: 13, to: 13 }] }
  return s
}
// The clicks that lead from one panel to the next, in this order.
export const panels = [
  ['auction', []], ['talk', ['[data-a=talk]']], ['browse', ['.window [data-v=browse]']], ['chosen', ['.window [data-v=ore]']], ['bids', ['[data-a=bids]']],
  ['sell', ['[data-a=close]', '[data-a=talk]', '.window [data-v=sell]']], ['sellform', ['.window [data-a=select]']], ['mine', ['[data-v="My auctions"]']], ['minebids', ['.window [data-a=choose]']],
  ['trainers', ['[data-a=close]', 'nav [data-v="1"]']], ['trainer', ['[data-a=talk][data-v="1"]']], ['lessons', ['.window [data-v=lessons]']],
  ['classes', ['[data-a=close]', 'nav [data-v="2"]']], ['class', ['[data-a=talk]']], ['talents', ['[data-v=talents]']],
  ['workshop', ['[data-a=close]', 'nav [data-v="3"]']], ['bench', ['[data-a=bench][data-v="1"]']], ['ench', ['[data-a=close]', '[data-a=bench][data-v="5"]']], ['altar', ['.window [data-v=disenchant]']],
  ['market', ['[data-a=close]', 'nav [data-v="4"]']], ['shop', ['[data-a=talk][data-v="1"]', '.window [data-v=shop]']], ['repair', ['.window [data-v=repair]']],
  ['dungeons', ['[data-a=close]', 'nav [data-v="5"]']], ['map', ['.dock [data-v=map]']], ['hire', ['[data-a=close]', '.dock [data-v=hire]']], ['party', ['.window [data-v=party]']], ['gear', ['.window [data-a=gear]']], ['pack', ['[data-a=close]', '.dock [data-v=pack]']],
  ['book', ['[data-a=close]', '.book']], ['guide', ['[data-a=close]', '[data-a=guide]']], ['bag', ['[data-a=close]', '[data-a=bag]']],
]
