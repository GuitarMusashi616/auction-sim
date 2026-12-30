// Item pictures rendered by models/icons.py from the models the heroes wear.
import { across, order } from './assets/icons/index.js'
const places = new Map(order.map((id, i) => [id, i]))
export const picture = (id) => {
  const place = places.get(id)
  if (place == null) throw Error('Missing picture ' + id)
  const cell = place % across ** 2
  const at = (n) => (n * 100) / (across - 1) + '%'
  return `<i class="art" aria-hidden="true" style="--sheet:url(assets/icons/${Math.floor(place / across ** 2)}.webp);--at:${at(cell % across)} ${at(Math.floor(cell / across))}"></i>`
}
