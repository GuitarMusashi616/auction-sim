// Everything that differs between dungeons, with money in copper.
// rank    recipe rank of the recommended kit and of dropped gear
// slots   how many equipment slots the recommended kit fills
// levels  mercenary level for each tier
// hire    fee for the highest tier
// swing   how far an enemy's strength strays from the average
// goods   reference value of the common materials left by each wave
// haul    average amount of rare materials from the boss
export const dungeons = [
  {
    name: 'Cinder Chasm',
    openingHealth: 0.75,
    rank: 0,
    levels: [3, 6, 9],
    swing: 0.52,
    slots: 3,
    hire: 300,
    health: 500,
    attack: 21,
    coins: 12000,
    goods: 11,
    haul: { crystal: 1.8, pearl: 0.1 },
  },
  {
    name: 'Howling Burrows',
    rank: 1,
    levels: [5, 8, 13],
    swing: 0.6,
    slots: 5,
    hire: 750,
    health: 1000,
    attack: 42,
    coins: 30000,
    goods: 23,
    haul: { crystal: 3.5, pearl: 0.6 },
  },
  {
    name: 'Drowned Mines',
    rank: 1,
    levels: [7, 12, 18],
    swing: 0.6,
    slots: 9,
    hire: 1600,
    health: 1670,
    attack: 62,
    coins: 50000,
    goods: 27,
    haul: { crystal: 3, pearl: 3 },
  },
  {
    name: 'Thornkeep',
    rank: 2,
    levels: [11, 17, 24],
    swing: 0.6,
    slots: 9,
    hire: 3500,
    health: 2760,
    attack: 105,
    coins: 100000,
    goods: 30,
    haul: { crystal: 5, pearl: 4.5, scale: 0.5 },
  },
  {
    name: 'Ashen Cathedral',
    rank: 3,
    levels: [19, 22, 26],
    swing: 0.3,
    slots: 9,
    hire: 7500,
    health: 4200,
    attack: 207,
    coins: 180000,
    goods: 45,
    haul: { crystal: 8, scale: 4.4, heart: 0.3 },
  },
  {
    name: 'Obsidian Spire',
    rank: 4,
    levels: [22, 26, 33],
    swing: 0.3,
    slots: 9,
    hire: 12000,
    health: 5750,
    attack: 295,
    coins: 260000,
    goods: 70,
    haul: { crystal: 10, scale: 1, heart: 2.6 },
  },
]
// Health and attack multiply the dungeon's own. Armor is a share of the
// dungeon's grit and only stops weapon damage.
export const foes = [
  {
    name: 'Cinder imp',
    trait: 'Crits often',
    health: 0.9,
    attack: 0.9,
    crit: 30,
  },
  {
    name: 'Dire wolf',
    trait: 'Bites twice',
    health: 0.95,
    attack: 0.56,
    strikes: 2,
    dodge: 10,
  },
  {
    name: 'Crypt guard',
    trait: 'Armored',
    health: 0.75,
    attack: 1,
    armor: 0.5,
  },
  {
    name: 'Fire spirit',
    trait: 'Burns everyone',
    health: 0.95,
    attack: 0.42,
    sweep: 1,
  },
  {
    name: 'Broodmother',
    trait: 'Poisonous',
    health: 1,
    attack: 0.75,
    venom: 0.35,
  },
  {
    name: 'Lord of Embers',
    trait: 'Fire blast',
    health: 1.4,
    attack: 1.05,
    armor: 0.2,
    crit: 15,
    sweep: 4,
  },
]
export const foeFor = (d, wave) => (wave === 3 ? 5 : (d + wave) % 5)
// Later enemies are tougher. The last wave is the boss.
export const waves = [
  { health: 0.85, attack: 1.1 },
  { health: 1, attack: 1.35 },
  { health: 1.1, attack: 1.4 },
  { health: 1, attack: 0.95 },
]
export const tiers = ['Novice', 'Veteran', 'Champion']
// Mercenary level by tier, from lowest to highest.
export const level = (d, tier = 1) => dungeons[d].levels[tier]
// Armor and frost lose value against stronger enemies.
export const grit = (d) => 40 + 24 * d
