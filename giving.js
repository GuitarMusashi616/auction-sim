// Handing out a shared potion. The player picks it first and then who drinks it.
// Pick is { id, i }, the potion and its place on the belt.
import { goods } from './items.js'
import { stats } from './party.js'
import { cooldown, thirsty } from './supplies.js'
// Automatic drinking takes potions off the belt, so the others move up. Returns
// the pick at its new place, or null when no potion of the kind is left.
export function follow(s, pick) {
  if (!s.fight || !pick) return null
  const { id, i } = pick
  const at = s.belt.lastIndexOf(id, i)
  const now = at < 0 ? s.belt.indexOf(id) : at
  return now < 0 ? null : { id, i: now }
}
// Clicking a potion picks it, and clicking it again puts it back.
export const pickUp = (s, pick, i) =>
  pick?.i === i ? null : follow(s, { id: s.belt[i], i })
// Why a member cannot drink, or undefined when they can. The rules are ahead of
// the screen, so shown is the member as the player still sees them.
export function refusal(m, slot, shown = m) {
  if (!(shown.hp > 0)) return 'Fallen'
  if (thirsty(m, slot)) return
  const max = stats(m)[slot]
  if (!max) return 'No mana'
  const left = slot === 'mana' ? m.mana : m.hp
  if (left >= max) return 'Full'
  const rounds = cooldown(m)
  return rounds ? rounds + (rounds > 1 ? ' rounds' : ' round') : 'Waiting'
}
export const potion = (id) => ['health', 'mana'].includes(goods[id]?.slot)
