// The spells each class can learn from its trainer. Costs and effects are data, so
// that the rules in combat.js and the tooltips always tell the same story.
import { pointsIn, raised, talentBonus } from './talents.js'

// What each class pays with, in the order of the class table.
export const resources = ['rage', 'mana', 'mana', 'mana', 'mana', 'energy']
export const resourceOf = (m) => resources[m.type]

// level     class level that unlocks the first rank
// cost      rage or energy, and for mana a multiple of what the class skill costs
// wait      rounds until it can be used again
// effects   what it does, in order. The first one decides when it is useful
//
// Numbers in lists belong to the ranks. X is a multiple of the caster's attack and
// n a number of percent. Effects:
//   hit      damage, several times over, with a better chance to crit, past armor
//            when pure, and only on an enemy below some share of its health
//   dot      damage each round
//   taunt    the enemy has to attack the caster
//   wall     the caster takes less damage
//   stun     the enemy loses its next turn
//   weaken   the enemy hits less hard, and expose has it take more damage
//   heal     the most wounded ally or all of them, at once, and hot over time
//   shield   absorbs damage for the most wounded ally, the caster or all
//   rally    more attack for the caster or all, and keen more critical hits
//   evade    more dodge for the caster
//   fade     the caster loses threat
//   mana     gives the caster back a share of all mana
const table = [
  // Orc warrior
  {
    jeer: { name: 'Jeer', level: 1, cost: 10, wait: 8, effects: [{ do: 'taunt', rounds: 1 }, { do: 'weaken', n: [4, 5, 6], rounds: 2 }] },
    gash: { name: 'Gash', level: 3, cost: 30, wait: 6, effects: [{ do: 'dot', x: [0.18, 0.2, 0.22], rounds: 3, kind: 'bleed' }, { do: 'hit', x: [0.8, 0.83, 0.86] }] },
    brace: { name: 'Stand Fast', level: 5, cost: 30, wait: 8, effects: [{ do: 'wall', n: [18, 21, 24], rounds: 2 }] },
    hobble: { name: 'Hobble', level: 8, cost: 30, wait: 8, effects: [{ do: 'weaken', n: [6, 7, 8], rounds: 3 }, { do: 'hit', x: [0.7, 0.74, 0.78] }] },
    knock: { name: 'Skull Knock', level: 11, cost: 35, wait: 14, effects: [{ do: 'stun' }, { do: 'hit', x: [0.4, 0.45, 0.5] }] },
    warcry: { name: 'War Cry', level: 14, cost: 50, wait: 12, effects: [{ do: 'rally', n: [5, 6, 7], rounds: 3, all: true }] },
    finish: { name: 'Final Blow', level: 17, cost: 55, wait: 7, effects: [{ do: 'hit', x: [1.7, 1.8, 1.9], below: 0.3 }] },
  },
  // Troll shaman
  {
    stream: { name: 'Mending Stream', level: 1, cost: 0.9, wait: 5, effects: [{ do: 'hot', x: [0.7, 0.76, 0.82], rounds: 3 }] },
    lash: { name: 'Ember Lash', level: 3, cost: 0.8, wait: 9, effects: [{ do: 'dot', x: [0.2, 0.22, 0.24], rounds: 3, kind: 'burn' }, { do: 'hit', x: [0.6, 0.63, 0.66], pure: true }] },
    bark: { name: 'Bark Skin', level: 5, cost: 1, wait: 8, effects: [{ do: 'shield', x: [1.7, 1.9, 2.08] }] },
    rain: { name: 'Warm Rain', level: 8, cost: 1.1, wait: 6, effects: [{ do: 'heal', x: [1.2, 1.35, 1.5], all: true }] },
    hex: { name: 'Numbing Hex', level: 11, cost: 0.6, wait: 8, effects: [{ do: 'weaken', n: [11, 12, 13], rounds: 3 }] },
    spring: { name: 'Deep Well', level: 14, cost: 0, wait: 11, effects: [{ do: 'hot', x: [0.32, 0.36, 0.4], rounds: 3, all: true }, { do: 'mana', n: [12, 14, 16] }] },
    tide: { name: 'Spirit Tide', level: 17, cost: 1.4, wait: 8, effects: [{ do: 'heal', x: [2.5, 2.8, 3.1], below: 0.6 }, { do: 'hot', x: [0.3, 0.34, 0.38], rounds: 2 }] },
  },
  // Elf ranger
  {
    barb: { name: 'Barbed Arrow', level: 1, cost: 0.8, wait: 4, effects: [{ do: 'dot', x: [0.3, 0.34, 0.38], rounds: 3, kind: 'bleed' }, { do: 'hit', x: [0.9, 0.96, 1.02] }] },
    mark: { name: 'Hunter’s Mark', level: 3, cost: 0.8, wait: 10, effects: [{ do: 'expose', n: [4, 5, 6], rounds: 4 }, { do: 'hit', x: [1, 1.05, 1.1] }] },
    twin: { name: 'Twin Shot', level: 5, cost: 1.1, wait: 6, effects: [{ do: 'hit', x: [1.14, 1.22, 1.28], times: 2 }] },
    snare: { name: 'Snare', level: 8, cost: 0.8, wait: 8, effects: [{ do: 'weaken', n: [8, 9, 10], rounds: 3 }, { do: 'hit', x: [1.1, 1.15, 1.2] }] },
    breath: { name: 'Steady Breath', level: 11, cost: 0.8, wait: 8, effects: [{ do: 'keen', n: [20, 22, 24], rounds: 3 }, { do: 'hit', x: [1.2, 1.26, 1.32] }] },
    leaves: { name: 'Into the Leaves', level: 14, cost: 0.7, wait: 9, effects: [{ do: 'fade', n: [30, 35, 40] }, { do: 'evade', n: [15, 17, 20], rounds: 2 }, { do: 'hit', x: [1.1, 1.15, 1.2] }] },
    seeker: { name: 'Heartseeker', level: 17, cost: 1.4, wait: 7, effects: [{ do: 'hit', x: [2.8, 3, 3.18], crit: 25 }] },
  },
  // Dwarf paladin
  {
    rebuke: { name: 'Rebuke', level: 1, cost: 0.8, wait: 12, effects: [{ do: 'taunt', rounds: 1 }, { do: 'hit', x: [0.8, 0.86, 0.92], pure: true }] },
    prayer: { name: 'Short Prayer', level: 3, cost: 0.4, wait: 6, effects: [{ do: 'heal', x: [3.2, 3.6, 4], below: 0.55 }] },
    vow: { name: 'Vow of Stone', level: 5, cost: 0.5, wait: 7, effects: [{ do: 'shield', x: [1.4, 1.5, 1.6], self: true }, { do: 'wall', n: [10, 12, 14], rounds: 3 }] },
    toll: { name: 'Bell Toll', level: 8, cost: 0.7, wait: 12, effects: [{ do: 'stun' }, { do: 'hit', x: [1, 1.1, 1.2], pure: true }] },
    hallow: { name: 'Hallowed Ground', level: 11, cost: 0.9, wait: 9, effects: [{ do: 'dot', x: [0.28, 0.31, 0.34], rounds: 3, kind: 'burn' }, { do: 'weaken', n: [4, 5, 6], rounds: 3 }] },
    shelter: { name: 'Shelter', level: 14, cost: 1.4, wait: 10, effects: [{ do: 'shield', x: [1.1, 1.2, 1.3], all: true }] },
    grace: { name: 'Last Grace', level: 17, cost: 0.7, wait: 8, effects: [{ do: 'heal', x: [8, 9, 10], below: 0.35 }] },
  },
  // Human mage
  {
    cinder: { name: 'Cinder Bolt', level: 1, cost: 0.8, wait: 4, effects: [{ do: 'dot', x: [0.25, 0.28, 0.31], rounds: 2, kind: 'burn' }, { do: 'hit', x: [1.15, 1.22, 1.3], pure: true }] },
    lance: { name: 'Frost Lance', level: 3, cost: 0.9, wait: 7, effects: [{ do: 'weaken', n: [7, 9, 10], rounds: 2 }, { do: 'hit', x: [1.4, 1.48, 1.56], pure: true }] },
    rime: { name: 'Rime Coat', level: 5, cost: 0.8, wait: 12, effects: [{ do: 'shield', x: [0.35, 0.39, 0.43], self: true }] },
    stars: { name: 'Falling Stars', level: 8, cost: 1.2, wait: 8, effects: [{ do: 'hit', x: [0.7, 0.74, 0.78], times: 3, pure: true }] },
    freeze: { name: 'Deep Freeze', level: 11, cost: 1, wait: 13, effects: [{ do: 'stun' }, { do: 'hit', x: [1.2, 1.28, 1.36], pure: true }] },
    clear: { name: 'Clear Mind', level: 14, cost: 0, wait: 11, effects: [{ do: 'mana', n: [16, 19, 22] }, { do: 'rally', n: [14, 16, 18], rounds: 3 }] },
    comet: { name: 'Comet', level: 17, cost: 2, wait: 10, effects: [{ do: 'hit', x: [2.3, 2.4, 2.5], pure: true }] },
  },
  // Gnome rogue
  {
    cuts: { name: 'Quick Cuts', level: 1, cost: 50, wait: 5, effects: [{ do: 'hit', x: [0.6, 0.63, 0.66], times: 2 }] },
    fester: { name: 'Festering Cut', level: 3, cost: 45, wait: 5, effects: [{ do: 'dot', x: [0.2, 0.22, 0.24], rounds: 3, kind: 'poison' }, { do: 'hit', x: [0.8, 0.83, 0.86] }] },
    low: { name: 'Low Blow', level: 5, cost: 55, wait: 14, effects: [{ do: 'stun' }, { do: 'hit', x: [0.6, 0.65, 0.7] }] },
    smoke: { name: 'Smoke Step', level: 8, cost: 30, wait: 7, effects: [{ do: 'fade', n: [32, 36, 40] }, { do: 'evade', n: [20, 23, 25], rounds: 2 }, { do: 'hit', x: [1, 1.06, 1.12] }] },
    seam: { name: 'Find the Seam', level: 11, cost: 45, wait: 10, effects: [{ do: 'expose', n: [5, 6, 7], rounds: 4 }, { do: 'hit', x: [0.8, 0.84, 0.88] }] },
    rush: { name: 'Blood Rush', level: 14, cost: 45, wait: 10, effects: [{ do: 'rally', n: [10, 12, 14], rounds: 3 }, { do: 'hit', x: [0.9, 0.95, 1] }] },
    throat: { name: 'Cutthroat', level: 17, cost: 65, wait: 8, effects: [{ do: 'hit', x: [1.7, 1.8, 1.9], below: 0.3 }] },
  },
]
export const spells = Object.fromEntries(
  table.flatMap((list, type) =>
    Object.entries(list).map(([id, spell]) => [id, { id, type, ...spell }]),
  ),
)
export const spellsOf = (type) => Object.keys(table[type])
export const maxRank = 3
// The class level each rank asks for. Late spells have their ranks closer together.
export function gatesOf(id) {
  const { level } = spells[id]
  const gap = Math.min(4, Math.floor((20 - level) / 2))
  return Array.from({ length: maxRank }, (_, i) => level + i * gap)
}
// What the trainer asks for something of this class level, in copper.
export const lessonFee = (level) => Math.round((250 * level ** 1.5) / 50) * 50

// A number of a spell at some rank, from 1 up.
const at = (value, rank) => (Array.isArray(value) ? value[rank - 1] : value)
export const effectsOf = (id, rank = 1) =>
  spells[id].effects.map((e) =>
    Object.fromEntries(Object.entries(e).map(([k, v]) => [k, at(v, rank)])),
  )
// The kind of damage or help that talents may add to.
const kinds = { hit: 'blow', dot: 'lasting', heal: 'healing', hot: 'healing', shield: 'warding' }
// The points of one, from the attack of a recruit. A roll still moves each hit.
export const amountOf = (m, id, effect, attack) =>
  raised(
    attack * effect.x,
    talentBonus(m, kinds[effect.do]) + talentBonus(m, id),
    pointsIn(m, kinds[effect.do]) + pointsIn(m, id),
  )
// What a spell costs this recruit. Base is the mana a class skill costs.
export function costOf(m, id, base) {
  const { cost, type } = spells[id]
  const full = resources[type] === 'mana' ? cost * base : cost
  return Math.round(full * (1 - talentBonus(m, 'thrift') / 100))
}
export const waitOf = (m, id) =>
  Math.max(2, spells[id].wait - talentBonus(m, 'haste'))

const rounds = (n) => n + (n === 1 ? ' round' : ' rounds')
const below = (n) => Math.round(n * 100) + '% health'
// One short sentence per effect. Without a recruit, amounts are shares of attack.
export function tell(id, rank = 1, m, attack) {
  const list = effectsOf(id, rank)
  const amount = (e) =>
    m ? amountOf(m, id, e, attack) : Math.round(e.x * 100) + '% of attack'
  const say = {
    hit: (e) =>
      `Hits${e.times ? ` ${e.times} times` : ''} for ${amount(e)}` +
      (e.crit ? `, +${e.crit}% critical chance` : '') +
      (e.pure ? ', ignores armor' : '') +
      (e.below ? `. Only below ${below(e.below)}` : ''),
    dot: (e) => `${{ bleed: 'Bleeds', burn: 'Burns', poison: 'Poisons' }[e.kind]} for ${amount(e)} a round, ${rounds(e.rounds)}`,
    taunt: (e) => `Forces the enemy to attack the caster for ${rounds(e.rounds)}`,
    wall: (e) => `The caster takes ${e.n}% less damage for ${rounds(e.rounds)}`,
    stun: () => 'The enemy loses its next turn',
    weaken: (e) => `The enemy deals ${e.n}% less damage for ${rounds(e.rounds)}`,
    expose: (e) => `The enemy takes ${e.n}% more damage for ${rounds(e.rounds)}`,
    heal: (e) =>
      `Heals ${e.all ? 'everyone' : 'the most wounded'} for ${amount(e)}` +
      (e.below ? `. Only below ${below(e.below)}` : ''),
    hot: (e) => `Heals ${e.all ? 'everyone' : 'the most wounded'} for ${amount(e)} a round, ${rounds(e.rounds)}`,
    shield: (e) => `Shields ${e.all ? 'everyone' : e.self ? 'the caster' : 'the most wounded'}, absorbing ${amount(e)}`,
    rally: (e) => `+${e.n}% attack${e.all ? ' for everyone' : ''}, ${rounds(e.rounds)}`,
    keen: (e) => `+${e.n}% critical chance, ${rounds(e.rounds)}`,
    evade: (e) => `+${e.n}% dodge, ${rounds(e.rounds)}`,
    fade: (e) => `Drops ${e.n}% of the caster’s threat`,
    mana: (e) => `Restores ${e.n}% of all mana`,
  }
  const lines = list.map((e) => say[e.do](e) + '.')
  if (!list.some((e) => e.do === 'hit')) lines.push('Attacks with the weapon as well.')
  return lines
}
