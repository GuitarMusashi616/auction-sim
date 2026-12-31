// The spells each class can learn from its trainer. Costs and effects are data, so
// that the rules in combat.js and the tooltips always tell the same story.
import { talentBonus } from './talents.js'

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
    jeer: { name: 'Jeer', level: 1, cost: 10, wait: 4, effects: [{ do: 'taunt', rounds: [2, 2, 3] }, { do: 'weaken', n: [5, 8, 10], rounds: 2 }] },
    gash: { name: 'Gash', level: 3, cost: 20, wait: 3, effects: [{ do: 'dot', x: [0.35, 0.45, 0.55], rounds: 3, kind: 'bleed' }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    brace: { name: 'Stand Fast', level: 5, cost: 25, wait: 5, effects: [{ do: 'wall', n: [25, 32, 40], rounds: 2 }] },
    hobble: { name: 'Hobble', level: 8, cost: 20, wait: 4, effects: [{ do: 'weaken', n: [10, 13, 16], rounds: 3 }, { do: 'hit', x: [0.9, 1, 1.1] }] },
    knock: { name: 'Skull Knock', level: 11, cost: 35, wait: 8, effects: [{ do: 'stun' }, { do: 'hit', x: [0.6, 0.9, 1.2] }] },
    warcry: { name: 'War Cry', level: 14, cost: 30, wait: 6, effects: [{ do: 'rally', n: [8, 10, 12], rounds: 3, all: true }] },
    finish: { name: 'Final Blow', level: 17, cost: 40, wait: 2, effects: [{ do: 'hit', x: [2.4, 2.8, 3.2], below: 0.35 }] },
  },
  // Troll shaman
  {
    stream: { name: 'Mending Stream', level: 1, cost: 0.8, wait: 3, effects: [{ do: 'hot', x: [0.16, 0.2, 0.24], rounds: 3 }] },
    lash: { name: 'Ember Lash', level: 3, cost: 0.7, wait: 4, effects: [{ do: 'dot', x: [0.3, 0.38, 0.46], rounds: 3, kind: 'burn' }, { do: 'hit', x: [0.6, 0.7, 0.8], pure: true }] },
    bark: { name: 'Bark Skin', level: 5, cost: 0.9, wait: 4, effects: [{ do: 'shield', x: [0.4, 0.5, 0.6] }] },
    rain: { name: 'Warm Rain', level: 8, cost: 1.5, wait: 5, effects: [{ do: 'heal', x: [0.2, 0.25, 0.3], all: true }] },
    hex: { name: 'Numbing Hex', level: 11, cost: 1, wait: 5, effects: [{ do: 'weaken', n: [12, 15, 18], rounds: 3 }] },
    spring: { name: 'Deep Well', level: 14, cost: 0, wait: 8, effects: [{ do: 'mana', n: [20, 25, 30] }] },
    tide: { name: 'Spirit Tide', level: 17, cost: 1.7, wait: 5, effects: [{ do: 'heal', x: [0.6, 0.7, 0.8], below: 0.5 }, { do: 'hot', x: [0.1, 0.12, 0.14], rounds: 2 }] },
  },
  // Elf ranger
  {
    barb: { name: 'Barbed Arrow', level: 1, cost: 0.8, wait: 3, effects: [{ do: 'dot', x: [0.3, 0.36, 0.42], rounds: 3, kind: 'bleed' }, { do: 'hit', x: [0.9, 1, 1.1] }] },
    mark: { name: 'Hunter’s Mark', level: 3, cost: 0.6, wait: 5, effects: [{ do: 'expose', n: [8, 11, 14], rounds: 4 }, { do: 'hit', x: [0.8, 0.8, 0.8] }] },
    twin: { name: 'Twin Shot', level: 5, cost: 1, wait: 3, effects: [{ do: 'hit', x: [0.85, 0.95, 1.05], times: 2 }] },
    snare: { name: 'Snare', level: 8, cost: 0.9, wait: 5, effects: [{ do: 'weaken', n: [10, 13, 16], rounds: 3 }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    breath: { name: 'Steady Breath', level: 11, cost: 0.8, wait: 6, effects: [{ do: 'keen', n: [20, 25, 30], rounds: 3 }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    leaves: { name: 'Into the Leaves', level: 14, cost: 0.6, wait: 6, effects: [{ do: 'fade', n: [40, 50, 60] }, { do: 'evade', n: [15, 20, 25], rounds: 2 }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    seeker: { name: 'Heartseeker', level: 17, cost: 1.6, wait: 5, effects: [{ do: 'hit', x: [2.2, 2.5, 2.8], crit: 25 }] },
  },
  // Dwarf paladin
  {
    rebuke: { name: 'Rebuke', level: 1, cost: 0.6, wait: 4, effects: [{ do: 'taunt', rounds: [2, 2, 3] }, { do: 'hit', x: [0.8, 1, 1.2], pure: true }] },
    prayer: { name: 'Short Prayer', level: 3, cost: 1, wait: 3, effects: [{ do: 'heal', x: [0.7, 0.85, 1] }] },
    vow: { name: 'Vow of Stone', level: 5, cost: 0.8, wait: 5, effects: [{ do: 'wall', n: [20, 26, 32], rounds: 3 }] },
    toll: { name: 'Bell Toll', level: 8, cost: 1.2, wait: 8, effects: [{ do: 'stun' }, { do: 'hit', x: [0.5, 0.7, 0.9], pure: true }] },
    hallow: { name: 'Hallowed Ground', level: 11, cost: 1, wait: 4, effects: [{ do: 'dot', x: [0.4, 0.5, 0.6], rounds: 3, kind: 'burn' }, { do: 'weaken', n: [5, 7, 9], rounds: 3 }] },
    shelter: { name: 'Shelter', level: 14, cost: 1.6, wait: 6, effects: [{ do: 'shield', x: [0.6, 0.75, 0.9], all: true }] },
    grace: { name: 'Last Grace', level: 17, cost: 1.8, wait: 6, effects: [{ do: 'heal', x: [1.8, 2.2, 2.6], below: 0.35 }] },
  },
  // Human mage
  {
    cinder: { name: 'Cinder Bolt', level: 1, cost: 0.8, wait: 2, effects: [{ do: 'dot', x: [0.25, 0.3, 0.35], rounds: 2, kind: 'burn' }, { do: 'hit', x: [1.1, 1.2, 1.3], pure: true }] },
    lance: { name: 'Frost Lance', level: 3, cost: 0.9, wait: 4, effects: [{ do: 'weaken', n: [8, 10, 12], rounds: 2 }, { do: 'hit', x: [1.3, 1.4, 1.5], pure: true }] },
    rime: { name: 'Rime Coat', level: 5, cost: 0.9, wait: 6, effects: [{ do: 'shield', x: [0.8, 1, 1.2], self: true }] },
    stars: { name: 'Falling Stars', level: 8, cost: 1.3, wait: 4, effects: [{ do: 'hit', x: [0.65, 0.72, 0.8], times: 3, pure: true }] },
    freeze: { name: 'Deep Freeze', level: 11, cost: 1.3, wait: 8, effects: [{ do: 'stun' }, { do: 'hit', x: [0.6, 0.8, 1], pure: true }] },
    clear: { name: 'Clear Mind', level: 14, cost: 0, wait: 8, effects: [{ do: 'mana', n: [25, 32, 40] }, { do: 'rally', n: [8, 10, 12], rounds: 3 }] },
    comet: { name: 'Comet', level: 17, cost: 2, wait: 5, effects: [{ do: 'hit', x: [2.6, 2.9, 3.2], pure: true }] },
  },
  // Gnome rogue
  {
    cuts: { name: 'Quick Cuts', level: 1, cost: 45, wait: 1, effects: [{ do: 'hit', x: [0.7, 0.77, 0.85], times: 2 }] },
    fester: { name: 'Festering Cut', level: 3, cost: 40, wait: 3, effects: [{ do: 'dot', x: [0.35, 0.42, 0.5], rounds: 3, kind: 'poison' }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    low: { name: 'Low Blow', level: 5, cost: 55, wait: 8, effects: [{ do: 'stun' }, { do: 'hit', x: [0.6, 0.8, 1] }] },
    smoke: { name: 'Smoke Step', level: 8, cost: 30, wait: 6, effects: [{ do: 'fade', n: [40, 50, 60] }, { do: 'evade', n: [20, 26, 32], rounds: 2 }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    seam: { name: 'Find the Seam', level: 11, cost: 35, wait: 5, effects: [{ do: 'expose', n: [8, 11, 14], rounds: 4 }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    rush: { name: 'Blood Rush', level: 14, cost: 30, wait: 6, effects: [{ do: 'rally', n: [15, 19, 23], rounds: 3 }, { do: 'hit', x: [0.8, 0.9, 1] }] },
    throat: { name: 'Cutthroat', level: 17, cost: 60, wait: 2, effects: [{ do: 'hit', x: [2.2, 2.5, 2.8], below: 0.35 }] },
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
// Damage, healing or shield of one effect in points. Talents may add to it.
const kinds = { hit: 'blow', dot: 'lasting', heal: 'healing', hot: 'healing', shield: 'warding' }
export const points = (m, id, effect, attack) =>
  Math.round(
    attack *
      effect.x *
      (1 + (talentBonus(m, kinds[effect.do]) + talentBonus(m, id)) / 100),
  )
// What a spell costs this recruit. Base is the mana a class skill costs.
export function costOf(m, id, base) {
  const { cost, type } = spells[id]
  const full = resources[type] === 'mana' ? cost * base : cost
  return Math.round(full * (1 - talentBonus(m, 'thrift') / 100))
}
export const waitOf = (m, id) =>
  Math.max(1, spells[id].wait - talentBonus(m, 'haste'))

const rounds = (n) => n + (n === 1 ? ' round' : ' rounds')
const below = (n) => Math.round(n * 100) + '% health'
// One short sentence per effect. Without a recruit, amounts are shares of attack.
export function tell(id, rank = 1, m, attack) {
  const list = effectsOf(id, rank)
  const amount = (e) =>
    m ? points(m, id, e, attack) : Math.round(e.x * 100) + '% of attack'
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
  return list.map((e) => say[e.do](e) + '.')
}
