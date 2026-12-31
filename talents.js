// One talent tree per class. Talents work for every recruit of the class.

// Points that have to be in the tree before a row opens.
export const rows = [0, 4, 8, 12]
// max    points it takes
// at     row and column in the tree, with free space below what others need
// needs  a talent that has to be full first
// gives  what every point adds. Party.js adds the stats and combat.js the rest
//
//   attack, health, armor, mana    percent
//   crit, dodge                    percentage points
//   guard       percent less damage taken, and grit the same below 35% health
//   threat      percent more threat, or less when negative
//   blow        percent more damage from spells that hit, lasting from those that
//               work over time, healing from heals and warding from shields
//   skill       percent more from the skill the class has from the start
//   thrift      percent off the cost of spells, and haste rounds off their wait
//   fury        percent more rage, breath energy a round, and flow percent of all
//               mana a round
//   crush       percent more damage from critical hits
//   drain       percent of the damage dealt that heals the attacker
//   The name of a spell gives percent more from that spell
const table = [
  // Orc warrior
  {
    hide: { name: 'Thick Skin', max: 4, at: [0, 0], gives: { armor: 4 } },
    hands: { name: 'Heavy Hands', max: 4, at: [0, 3], gives: { attack: 3 } },
    voice: { name: 'Loud Voice', max: 3, at: [1, 1], gives: { threat: 10, health: 1 } },
    boil: { name: 'Slow Boil', max: 3, at: [1, 2], gives: { fury: 12 } },
    scars: { name: 'Old Scars', max: 3, at: [2, 0], needs: 'hide', gives: { health: 3 } },
    edge: { name: 'Jagged Edge', max: 3, at: [2, 3], needs: 'hands', gives: { lasting: 15, crit: 1 } },
    unbroken: { name: 'Unbroken', max: 1, at: [3, 0], needs: 'scars', gives: { grit: 25 } },
    drill: { name: 'Daily Drill', max: 4, at: [3, 2], gives: { thrift: 5, blow: 4 } },
  },
  // Troll shaman
  {
    herbs: { name: 'Bitter Herbs', max: 4, at: [0, 0], gives: { healing: 3 } },
    pool: { name: 'Still Pool', max: 4, at: [0, 3], gives: { mana: 5 } },
    roots: { name: 'Deep Roots', max: 3, at: [1, 1], gives: { warding: 8, health: 2 } },
    quiet: { name: 'Quiet Steps', max: 3, at: [1, 2], gives: { threat: -8, dodge: 1 } },
    soothe: { name: 'Gentle Hands', max: 3, at: [2, 0], needs: 'herbs', gives: { skill: 4 } },
    coals: { name: 'Banked Coals', max: 3, at: [2, 2], gives: { attack: 2, lasting: 10 } },
    elders: { name: 'Voice of Elders', max: 1, at: [3, 0], needs: 'soothe', gives: { haste: 1, healing: 4 } },
    river: { name: 'Endless River', max: 4, at: [3, 3], needs: 'pool', gives: { flow: 0.8, thrift: 2 } },
  },
  // Elf ranger
  {
    eye: { name: 'Keen Eye', max: 4, at: [0, 0], gives: { crit: 1.5 } },
    string: { name: 'Taut String', max: 4, at: [0, 3], gives: { attack: 2 } },
    quiver: { name: 'Full Quiver', max: 3, at: [1, 1], gives: { thrift: 5, mana: 3 } },
    padded: { name: 'Soft Soles', max: 3, at: [1, 2], gives: { threat: -7, dodge: 1.5 } },
    heads: { name: 'Hooked Heads', max: 3, at: [2, 2], gives: { lasting: 15 } },
    patience: { name: 'Patience', max: 3, at: [2, 0], needs: 'eye', gives: { crush: 6 } },
    oneshot: { name: 'One Clean Shot', max: 1, at: [3, 0], needs: 'patience', gives: { seeker: 20, skill: 10 } },
    pack: { name: 'Lone Wolf', max: 4, at: [3, 3], needs: 'string', gives: { blow: 4, health: 2 } },
  },
  // Dwarf paladin
  {
    plate: { name: 'Polished Plate', max: 4, at: [0, 0], gives: { armor: 4 } },
    faith: { name: 'Plain Faith', max: 4, at: [0, 3], gives: { healing: 5, mana: 3 } },
    oath: { name: 'Sworn Oath', max: 3, at: [1, 1], gives: { threat: 10, health: 1 } },
    candle: { name: 'Vigil Candle', max: 3, at: [1, 2], gives: { flow: 0.8 } },
    anvil: { name: 'Anvil Heart', max: 3, at: [2, 0], needs: 'plate', gives: { health: 3 } },
    judge: { name: 'Fair Judge', max: 3, at: [2, 2], gives: { attack: 4, blow: 4 } },
    bulwark: { name: 'Bulwark', max: 1, at: [3, 0], needs: 'anvil', gives: { guard: 6 } },
    wing: { name: 'Under One Roof', max: 4, at: [3, 3], needs: 'faith', gives: { warding: 7, skill: 4 } },
  },
  // Human mage
  {
    study: { name: 'Long Study', max: 4, at: [0, 0], gives: { attack: 2 } },
    vessel: { name: 'Deep Vessel', max: 4, at: [0, 3], gives: { mana: 5 } },
    kindling: { name: 'Dry Kindling', max: 3, at: [1, 1], gives: { lasting: 15, cinder: 5 } },
    hush: { name: 'Hush', max: 3, at: [1, 2], gives: { threat: -8, thrift: 2 } },
    focus: { name: 'Burning Lens', max: 3, at: [2, 0], needs: 'study', gives: { crit: 2, crush: 3 } },
    frost: { name: 'Cold Blood', max: 3, at: [2, 2], gives: { warding: 12, health: 2 } },
    overload: { name: 'Overload', max: 1, at: [3, 0], needs: 'focus', gives: { skill: 8, comet: 15 } },
    script: { name: 'Neat Script', max: 4, at: [3, 3], needs: 'vessel', gives: { flow: 0.6, blow: 3 } },
  },
  // Gnome rogue
  {
    whet: { name: 'Fine Whetstone', max: 4, at: [0, 0], gives: { crit: 1.5 } },
    vial: { name: 'Second Vial', max: 4, at: [0, 3], gives: { skill: 6 } },
    wind: { name: 'Second Wind', max: 3, at: [1, 1], gives: { breath: 4 } },
    shade: { name: 'Shadow’s Friend', max: 3, at: [1, 2], gives: { dodge: 1.5, threat: -7 } },
    twist: { name: 'Twist the Knife', max: 3, at: [2, 0], needs: 'whet', gives: { crush: 6 } },
    brew: { name: 'Slow Brew', max: 3, at: [2, 3], needs: 'vial', gives: { lasting: 15 } },
    leech: { name: 'Red Smile', max: 1, at: [3, 0], needs: 'twist', gives: { drain: 5 } },
    nimble: { name: 'Nimble Fingers', max: 4, at: [3, 2], gives: { attack: 2, thrift: 3 } },
  },
]
// Talents and spells share one set of pictures, so their names must differ too.
export const talents = Object.fromEntries(
  table.flatMap((list, type) =>
    Object.entries(list).map(([id, talent]) => [id, { id, type, ...talent }]),
  ),
)
export const talentsOf = (type) => Object.keys(table[type])
// What the talents of a recruit's class add up to for one of the keys above.
export function talentBonus(m, key) {
  let sum = 0
  for (const id in m?.talents) sum += (talents[id]?.gives[key] || 0) * m.talents[id]
  return sum
}
const lines = {
  attack: '+% attack',
  health: '+% health',
  armor: '+% armor',
  mana: '+% mana',
  crit: '+% critical chance',
  dodge: '+% dodge',
  guard: '−% damage taken',
  grit: '−% damage taken below 35% health',
  threat: '+% threat',
  blow: '+% damage from spells that strike',
  lasting: '+% damage over time',
  healing: '+% healing from spells',
  warding: '+% shields from spells',
  skill: '+% from the class skill',
  thrift: '−% spell costs',
  haste: '−# round on every spell’s cooldown',
  fury: '+% rage gained',
  breath: '+# energy each round',
  flow: '+% of all mana each round',
  crush: '+% critical damage',
  drain: 'Heals for % of the damage dealt',
}
// What a talent gives with some points in it, one line for each effect. Names turns
// the id of a spell into its name.
export const explain = (id, count, names = (id) => id) =>
  Object.entries(talents[id].gives).map(([key, n]) => {
    const total = Math.round(Math.abs(n * count) * 10) / 10
    const line = lines[key] || '+% from ' + names(key)
    return line
      .replace('+', n < 0 ? '−' : '+')
      .replace(/%|#/, (sign) => total + (sign === '%' ? '%' : ''))
  })
