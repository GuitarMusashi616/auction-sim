// Item pictures rendered by models/icons.py from the models the heroes wear.
// Those of spells and talents come from models/icons_spells.py.
import { across, order } from './assets/icons/index.js'
import { order as magic } from './assets/icons/spells.js'
const sheets = (list, name) =>
  list.map((id, i) => [id, [i % across ** 2, name + Math.floor(i / across ** 2)]])
// Some spells share their short name with an item, so they are looked up apart.
const places = new Map(sheets(order, ''))
const spells = new Map(sheets(magic, 'spells'))
export const picture = (id) => draw(places, id)
export const emblem = (id) => draw(spells, id)
function draw(from, id) {
  const place = from.get(id)
  if (!place) throw Error('Missing picture ' + id)
  const [cell, sheet] = place
  const at = (n) => (n * 100) / (across - 1) + '%'
  return `<i class="art" aria-hidden="true" style="--sheet:url(assets/icons/${sheet}.webp);--at:${at(cell % across)} ${at(Math.floor(cell / across))}"></i>`
}
