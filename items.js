import { ITEMS } from './core.js'

// Every item is derived here from its kind, rank and rarity. Recipes and
// progression live in crafts.js, and what a hero does with the stats in combat.js.
export const rarities = ['common', 'uncommon', 'rare', 'epic', 'legendary']
export const statNames = [
  'attack',
  'health',
  'armor',
  'crit',
  'dodge',
  'mana',
  'fire',
  'frost',
  'poison',
]
// Each enchant has its own place and only works while its host slot is filled.
export const hosts = {
  weaponRune: 'weapon',
  armorRune: 'armor',
  wristRune: 'wrist',
}
export const equipment = [
  'weapon',
  'armor',
  'wrist',
  'head',
  'back',
  'trinket',
  ...Object.keys(hosts),
]
export const slotNames = {
  weapon: 'Weapon',
  armor: 'Chest',
  wrist: 'Wrist',
  head: 'Head',
  back: 'Back',
  trinket: 'Trinket',
  weaponRune: 'Weapon enchant',
  armorRune: 'Chest enchant',
  wristRune: 'Wrist enchant',
}
// Spread is how far a hit strays from the average. Venom multiplies poison.
export const weapons = {
  sword: { spread: 0.08 },
  axe: { spread: 0.45 },
  mace: { spread: 0.2 },
  dagger: { spread: 0.15, venom: 1.5 },
  bow: { spread: 0.2, ranged: true },
  gun: { spread: 0.35, ranged: true },
  staff: { spread: 0.25, ranged: true },
  wand: { spread: 0.12, ranged: true },
}
// Members store an index into this list. Only classes with bonus mana cast, and
// combat.js defines what each skill does. The table of duties in dungeons.js holds
// what a duty means for the stats.
export const classes = [
  {
    name: 'Orc warrior',
    duty: 'tank',
    skill: 'guard',
    role: 'Taunts enemies',
    armor: ['mail', 'plate'],
    weapons: ['sword', 'axe'],
    bonus: { health: 9 },
  },
  {
    name: 'Troll shaman',
    duty: 'healer',
    skill: 'heal',
    role: 'Heals allies',
    armor: ['cloth'],
    weapons: ['staff', 'mace'],
    bonus: { mana: 40 },
  },
  {
    name: 'Elf ranger',
    duty: 'damage',
    skill: 'aim',
    role: 'Aimed critical shots',
    armor: ['leather'],
    weapons: ['bow', 'gun'],
    bonus: { crit: 5, mana: 10 },
  },
  {
    name: 'Dwarf paladin',
    duty: 'tank',
    skill: 'shield',
    role: 'Shields allies',
    armor: ['mail', 'plate'],
    weapons: ['sword', 'mace'],
    bonus: { health: 9, mana: 10 },
  },
  {
    name: 'Human mage',
    duty: 'damage',
    skill: 'burst',
    role: 'Burst spells',
    armor: ['cloth'],
    weapons: ['staff', 'wand'],
    bonus: { mana: 20 },
  },
  {
    name: 'Gnome rogue',
    duty: 'damage',
    skill: 'toxin',
    role: 'Dodges and poisons',
    armor: ['leather'],
    weapons: ['dagger', 'sword'],
    bonus: { dodge: 5 },
  },
]
// Cloaks, goggles, trinkets and enchants have no type and fit everyone.
export function proficient(hero, id) {
  const { type } = goods[id]
  const { armor, weapons } = classes[hero]
  return !type || armor.includes(type) || weapons.includes(type)
}

// Retail copper per unit of reference value, independent of combat potency.
export const retail = 10
export const goods = {
  bottle: { name: 'Empty potion bottle', base: 1, rarity: 0 },
}
for (const [id, item] of Object.entries(ITEMS))
  if (item.type === 'Material')
    goods[id] = { name: item.name, base: item.base, rarity: 0 }
goods.crystal.rarity = 1
// Reagents make the masterworks of the Journeyman, Expert and Master ranks.
export const reagents = ['pearl', 'scale', 'heart']
goods.pearl = { name: 'Abyssal pearl', base: 60, rarity: 2 }
goods.scale = { name: 'Wyrm scale', base: 160, rarity: 3 }
goods.heart = { name: 'Ember heart', base: 400, rarity: 4 }
goods.junk = { name: 'Cracked fang', base: 1, rarity: 0 }
// What disenchanting leaves behind, one for each rank. Nobody sells them and no
// monster carries them.
export const essences = ['ash', 'filings', 'thread', 'glass', 'light']
goods.ash = { name: 'Rune ash', base: 3, rarity: 0 }
goods.filings = { name: 'Bright filings', base: 8, rarity: 1 }
goods.thread = { name: 'Echo thread', base: 18, rarity: 2 }
goods.glass = { name: 'Dream glass', base: 32, rarity: 3 }
goods.light = { name: 'Captive light', base: 55, rarity: 4 }

// Stats are the values of a Novice uncommon item and inputs its ingredients.
// Names run from Novice to Master.
const kinds = {
  loaf: {
    j: 0,
    slot: 'food',
    inputs: { grain: 2 },
    names: 'Seed loaf|Barley bread|Honey braid|Hearth loaf|Sunrise brioche',
  },
  stew: {
    j: 0,
    slot: 'food',
    inputs: { grain: 1, herb: 1 },
    names: 'Hearty stew|Rabbit stew|Pepper stew|Royal stew|Starfire stew',
  },
  tart: {
    j: 0,
    slot: 'food',
    inputs: { grain: 2, herb: 1 },
    names: 'Herb tart|Honey oat pie|Orchard tart|Harvest pie|Solstice tart',
  },
  roast: {
    j: 0,
    slot: 'food',
    inputs: { herb: 2, coal: 1 },
    names:
      'Campfire roast|Smoked haunch|Pepper roast|Royal roast|Phoenix feast',
  },
  dagger: {
    j: 1,
    slot: 'weapon',
    type: 'dagger',
    stats: { attack: 5, crit: 4 },
    inputs: { ore: 1, coal: 2 },
    names: 'Iron dagger|Steel dirk|Stiletto|Night kris|Dragonfang',
  },
  sword: {
    j: 1,
    slot: 'weapon',
    type: 'sword',
    stats: { attack: 7, dodge: 1.5 },
    inputs: { ore: 2, coal: 1 },
    names: 'Iron sword|Steel saber|Falchion|Frostbrand|Sunsteel greatsword',
  },
  mace: {
    j: 1,
    slot: 'weapon',
    type: 'mace',
    stats: { attack: 6, armor: 4 },
    inputs: { ore: 2, coal: 2 },
    names: 'Iron mace|Flanged mace|Morningstar|Runed maul|Titan maul',
  },
  axe: {
    j: 1,
    slot: 'weapon',
    type: 'axe',
    stats: { attack: 7.5, crit: 2 },
    inputs: { ore: 2, hide: 1 },
    names: 'Iron hatchet|War axe|Crescent axe|Frost axe|Dragon axe',
  },
  helm: {
    j: 1,
    slot: 'head',
    type: 'plate',
    stats: { health: 10, armor: 4 },
    inputs: { ore: 2, coal: 1 },
    names: 'Iron helm|Steel helm|Horned helm|Knight’s helm|Dragon helm',
  },
  mail: {
    j: 1,
    slot: 'armor',
    type: 'mail',
    stats: { health: 11, armor: 8 },
    inputs: { ore: 2, coal: 1, hide: 1 },
    names: 'Iron mail|Scale mail|Crystal mail|Moonsteel mail|Dawn mail',
  },
  plate: {
    j: 1,
    slot: 'armor',
    type: 'plate',
    stats: { health: 16, armor: 6 },
    inputs: { ore: 3, coal: 2 },
    names: 'Iron plate|Bronze cuirass|Steel plate|Knight’s plate|Dragon plate',
  },
  bracers: {
    j: 1,
    slot: 'wrist',
    type: 'mail',
    stats: { health: 5, armor: 3 },
    inputs: { ore: 1, hide: 1 },
    names:
      'Iron bracers|Steel bracers|Crystal vambraces|Knight’s vambraces|Dragon vambraces',
  },
  pistol: {
    j: 2,
    slot: 'weapon',
    type: 'gun',
    stats: { attack: 6, crit: 1.5, dodge: 1 },
    inputs: { ore: 1, coal: 2 },
    names: 'Flint pistol|Spring pistol|Repeater|Storm pistol|Thunder pistol',
  },
  rifle: {
    j: 2,
    slot: 'weapon',
    type: 'gun',
    stats: { attack: 9, crit: 1 },
    inputs: { ore: 2, coal: 2 },
    names:
      'Long rifle|Clockwork carbine|Bolt launcher|Spark cannon|Sunfire cannon',
  },
  goggles: {
    j: 2,
    slot: 'head',
    stats: { attack: 1.5, health: 4, crit: 2 },
    inputs: { ore: 1, hide: 1 },
    names:
      'Workshop goggles|Copper goggles|Surveyor goggles|Night goggles|Prism goggles',
  },
  gadget: {
    j: 2,
    slot: 'trinket',
    stats: { attack: 3, crit: 1 },
    inputs: { ore: 1, coal: 1, flax: 1 },
    names: 'Lucky cog|Wind-up mouse|Clockwork heart|Storm coil|Tiny sun',
  },
  ward: {
    j: 2,
    slot: 'trinket',
    stats: { health: 8, armor: 3 },
    inputs: { ore: 2, flax: 1 },
    names: 'Tin ward|Brass ward|Pulse ward|Barrier ward|Titan ward',
  },
  hood: {
    j: 3,
    slot: 'head',
    type: 'cloth',
    stats: { attack: 2, health: 5, mana: 6 },
    inputs: { flax: 2, herb: 1 },
    names: 'Linen hood|Wool hood|Silk hood|Runic hood|Starlit hood',
  },
  robe: {
    j: 3,
    slot: 'armor',
    type: 'cloth',
    stats: { attack: 3, health: 8, mana: 9 },
    inputs: { flax: 4, herb: 1 },
    names: 'Linen robe|Wool robe|Duskweave robe|Frostweave robe|Starlit robe',
  },
  cuffs: {
    j: 3,
    slot: 'wrist',
    type: 'cloth',
    stats: { attack: 2, health: 3, mana: 4 },
    inputs: { flax: 3 },
    names: 'Linen cuffs|Wool cuffs|Silk cuffs|Runic cuffs|Starlit cuffs',
  },
  cloak: {
    j: 3,
    slot: 'back',
    stats: { health: 5, dodge: 1.2 },
    inputs: { flax: 2, hide: 1 },
    names: 'Trail cloak|Scout cloak|Shadow cloak|Sky cloak|Phoenix cloak',
  },
  pack: {
    j: 3,
    slot: 'back',
    stats: { health: 9, mana: 2 },
    inputs: { hide: 2, flax: 1 },
    names: 'Belt pouch|Field pack|Scout pack|Silk satchel|Traveler’s vault',
  },
  draught: {
    j: 4,
    slot: 'health',
    inputs: { herb: 2 },
    names:
      'Healing draught|Rose draught|Ruby draught|Crimson balm|Life infusion',
  },
  tonic: {
    j: 4,
    slot: 'health',
    inputs: { herb: 2, grain: 1 },
    names: 'Bitter remedy|Healing tonic|Ruby tonic|Phoenix tonic|Heartblood',
  },
  cordial: {
    j: 4,
    slot: 'mana',
    inputs: { herb: 1, grain: 1 },
    names:
      'Mint cordial|Sage cordial|Blue tincture|Sapphire drops|Moon cordial',
  },
  flask: {
    j: 4,
    slot: 'mana',
    inputs: { herb: 2, flax: 1 },
    names: 'Mana elixir|Cloud flask|Dream mist|Astral flask|Celestial mist',
  },
  staff: {
    j: 5,
    slot: 'weapon',
    type: 'staff',
    stats: { attack: 7, health: 4, mana: 8 },
    inputs: { herb: 2, hide: 1 },
    names: 'Oak staff|Ember staff|Moon staff|Storm staff|Worldtree staff',
  },
  wand: {
    j: 5,
    slot: 'weapon',
    type: 'wand',
    stats: { attack: 7.5, crit: 1.5, mana: 5 },
    inputs: { herb: 2, ore: 1 },
    names: 'Willow wand|Spark wand|Crystal wand|Void wand|Phoenix wand',
  },
  ember: {
    j: 5,
    slot: 'weaponRune',
    stats: { fire: 3 },
    inputs: { coal: 2, herb: 1 },
    names: 'Cinder rune|Flame rune|Blaze rune|Volcanic rune|Inferno rune',
  },
  rime: {
    j: 5,
    slot: 'weaponRune',
    stats: { frost: 4 },
    inputs: { flax: 2, herb: 1 },
    names: 'Chill rune|Ice rune|Glacier rune|Blizzard rune|Winter rune',
  },
  venom: {
    j: 5,
    slot: 'weaponRune',
    stats: { poison: 2.5 },
    inputs: { herb: 3 },
    names: 'Nettle rune|Viper rune|Blight rune|Plague rune|Basilisk rune',
  },
  sigil: {
    j: 5,
    slot: 'armorRune',
    stats: { health: 8, armor: 2 },
    inputs: { ore: 1, herb: 1 },
    names: 'Wolf sigil|Bear sigil|Lion sigil|Titan sigil|Phoenix sigil',
  },
  seal: {
    j: 5,
    slot: 'wristRune',
    stats: { attack: 2, crit: 1 },
    inputs: { hide: 1, coal: 1 },
    names: 'Swift seal|Storm seal|Fury seal|Thunder seal|Dragon seal',
  },
  cap: {
    j: 6,
    slot: 'head',
    type: 'leather',
    stats: { health: 6, armor: 2, crit: 1, dodge: 1 },
    inputs: { hide: 2 },
    names: 'Leather cap|Studded cap|Ranger cap|Shadow cowl|Dragonhide cap',
  },
  jerkin: {
    j: 6,
    slot: 'armor',
    type: 'leather',
    stats: { health: 9, armor: 3, crit: 1.5, dodge: 1.5 },
    inputs: { hide: 3 },
    names:
      'Leather jerkin|Studded jerkin|Ranger jerkin|Shadow jerkin|Dragonhide jerkin',
  },
  bands: {
    j: 6,
    slot: 'wrist',
    type: 'leather',
    stats: { health: 4, armor: 1, crit: 0.7, dodge: 0.7 },
    inputs: { hide: 1, flax: 1 },
    names:
      'Leather bands|Studded bands|Ranger bands|Shadow bands|Dragonhide bands',
  },
  bow: {
    j: 6,
    slot: 'weapon',
    type: 'bow',
    stats: { attack: 7.5, crit: 3 },
    inputs: { hide: 2, flax: 1 },
    names: 'Short bow|Hunting bow|Recurve bow|Elven bow|Dragonbone bow',
  },
}
// The costliest recipes of each rank take an extra ingredient. They gain a
// bonus, and usually a higher rarity than the rest of the rank.
const masterworks = [
  'roast axe plate rifle pack flask staff wand jerkin',
  'roast mace helm pistol hood tonic ember seal bow',
  'roast dagger mail goggles cloak flask wand rime cap',
  'roast axe bracers ward cuffs tonic venom sigil jerkin',
  'roast sword plate rifle robe tonic staff ember bow',
].map((row) => row.split(' '))
const catalysts = [null, 'crystal', ...reagents]
const crystals = [0, 0, 1, 2, 3]
// Every enchant binds this much of its rank's essence.
const bound = [1, 1, 2, 2, 2]
// Crafted rarity for the cheapest recipe, the rest, and masterworks.
const crafted = [
  [1, 1, 2],
  [1, 2, 2],
  [2, 2, 3],
  [3, 3, 3],
  [3, 3, 4],
]
const strength = [1, 1.7, 2.6, 3.2, 3.9]
const amounts = [1, 1.8, 2.5, 3.2, 4]
const potency = [0.7, 1, 1.15, 1.35, 1.6]
const markup = [0.35, 1.35, 1.5, 1.7, 2]
const flair = 1.3
// Meals and potions restore an amount that follows their value.
export const yields = { food: 3, health: 3, mana: 1.45 }

export const cost = (inputs) =>
  Object.entries(inputs).reduce((sum, [id, n]) => sum + n * goods[id].base, 0)
function ingredients(kind, rank, masterwork) {
  const { inputs, slot } = kinds[kind]
  const out = {}
  for (const [id, n] of Object.entries(inputs))
    out[id] = Math.round(n * amounts[rank])
  // Crystals and reagents go into equipment, never into supplies.
  const gear = !(slot in yields)
  if (gear && crystals[rank]) out.crystal = crystals[rank]
  if (hosts[slot]) out[essences[rank]] = bound[rank]
  if (masterwork) {
    const extra = (gear && catalysts[rank]) || Object.keys(inputs)[0]
    out[extra] = (out[extra] || 0) + 1
  }
  return out
}
// Registers one version of a kind. Found and purchased versions have no recipe
// and carry their rarity in the id.
export function forge(kind, rank, rarity, details = {}) {
  const { slot, type, stats, names } = kinds[kind]
  const { id = [kind, rank, rarities[rarity]].join('_'), masterwork } = details
  const inputs = ingredients(kind, rank, masterwork)
  const scale = strength[rank] * potency[rarity] * (masterwork ? flair : 1)
  goods[id] = {
    name: details.name || names.split('|')[rank],
    base: details.base ?? Math.ceil(cost(inputs) * markup[rarity]),
    rarity,
    slot,
    kind,
    rank,
  }
  if (type) goods[id].type = type
  if (masterwork) goods[id].masterwork = true
  if (slot in yields)
    goods[id].power = Math.round(yields[slot] * goods[id].base ** 0.9)
  else
    goods[id].stats = Object.fromEntries(
      Object.entries(stats).map(([k, n]) => [
        k,
        Math.max(1, Math.round(n * scale)),
      ]),
    )
  return { id, inputs, scale }
}
// Recipes in order of cost within each profession and rank.
export const formulas = []
for (let rank = 0; rank < 5; rank++)
  for (let j = 0; j < 7; j++) {
    const list = Object.keys(kinds)
      .filter((kind) => kinds[kind].j === j)
      .map((kind) => {
        const masterwork = masterworks[rank].includes(kind)
        return {
          kind,
          masterwork,
          cost: cost(ingredients(kind, rank, masterwork)),
        }
      })
      .sort((a, b) => a.cost - b.cost)
    list.forEach(({ kind, masterwork }, place) => {
      const rarity = crafted[rank][masterwork ? 2 : Math.min(place, 1)]
      const id = kind + '_' + rank
      const { inputs, scale } = forge(kind, rank, rarity, { id, masterwork })
      // A bottle holds one dose at every rank and adds no potency.
      const { slot } = goods[id]
      if (slot === 'health' || slot === 'mana') inputs.bottle = 1
      formulas.push({ id, j, rank, inputs, scale, place, of: list.length })
    })
  }
// The hearthstone has no slot, no rank and no other versions. It closes the
// Enchanting recipes of the last rank.
const stone = { light: 14, crystal: 14, heart: 1 }
goods.hearthstone = {
  name: 'Hearthstone',
  base: Math.ceil(cost(stone) * markup[4]),
  rarity: 4,
  masterwork: true,
}
formulas.push({
  id: 'hearthstone',
  j: 5,
  rank: 4,
  inputs: stone,
  place: 7,
  of: 8,
})
// Plain goods sold by the merchants.
export const starters = Object.entries({
  sword: 'Worn sword',
  mace: 'Worn mace',
  dagger: 'Worn dagger',
  bow: 'Worn bow',
  staff: 'Worn staff',
  mail: 'Rusty mail',
  jerkin: 'Patched jerkin',
  robe: 'Plain robe',
  bracers: 'Rusty bracers',
  bands: 'Patched bands',
  cuffs: 'Plain cuffs',
}).map(([kind, name]) => forge(kind, 0, 0, { name }).id)
for (const [id, name, base, slot, power] of [
  ['bread', 'Brown bread', 1, 'food', 9],
  ['water', 'Spring water', 1, 'mana', 3],
  ['salve', 'Minor healing potion', 3, 'health', 14],
  ['dew', 'Minor mana potion', 3, 'mana', 7],
])
  goods[id] = { name, base, rarity: 0, slot, power }
// Worn and sturdy gear mostly drops in dungeons. Its value follows
// crafted gear of the same kind and similar strength.
function appraise(kind, scale) {
  const curve = formulas
    .filter(({ id }) => goods[id].kind === kind)
    .map((f) => [Math.log(f.scale), Math.log(goods[f.id].base)])
    .sort((a, b) => a[0] - b[0])
  const x = Math.log(scale)
  const i = Math.max(
    1,
    curve.findIndex(([at]) => at >= x),
  )
  const [[x0, y0], [x1, y1]] = [curve[i - 1], curve[i]]
  return Math.round(Math.exp(y0 + ((y1 - y0) * (x - x0)) / (x1 - x0)))
}
export const wearable = (id) => equipment.includes(goods[id].slot)
for (const [kind, { slot, names }] of Object.entries(kinds))
  if (equipment.includes(slot) && !hosts[slot])
    for (const [rank, name] of names.split('|').entries())
      for (const [rarity, prefix] of ['Worn', 'Sturdy'].entries()) {
        const id = [kind, rank, rarities[rarity]].join('_')
        if (goods[id] || goods[kind + '_' + rank].rarity === rarity) continue
        forge(kind, rank, rarity, {
          name: prefix + ' ' + name[0].toLowerCase() + name.slice(1),
          base: appraise(kind, strength[rank] * potency[rarity]),
        })
        // Rounding can give two versions the same stats, so they share a value.
        const same = (g) =>
          g.kind === kind &&
          statNames.every((k) => g.stats[k] === goods[id].stats[k])
        goods[id].base = Object.values(goods).find(same).base
      }
export const ids = Object.keys(goods)
