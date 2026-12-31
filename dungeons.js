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
    rank: 0,
    levels: [3, 6, 8],
    swing: 0.41,
    slots: 3,
    hire: 300,
    health: 440,
    attack: 39,
    coins: 12000,
    goods: 11,
    haul: { crystal: 1.8, pearl: 0.1 },
  },
  {
    name: 'Howling Burrows',
    rank: 1,
    levels: [6, 10, 13],
    swing: 0.54,
    slots: 5,
    hire: 750,
    health: 1080,
    attack: 68,
    coins: 30000,
    goods: 23,
    haul: { crystal: 3.5, pearl: 0.6 },
  },
  {
    name: 'Drowned Mines',
    rank: 1,
    levels: [9, 14, 18],
    swing: 0.48,
    slots: 9,
    hire: 1600,
    health: 1800,
    attack: 114,
    coins: 50000,
    goods: 27,
    haul: { crystal: 3, pearl: 3 },
  },
  {
    name: 'Thornkeep',
    rank: 2,
    levels: [10, 17, 24],
    swing: 0.58,
    slots: 9,
    hire: 3500,
    health: 3180,
    attack: 168,
    coins: 100000,
    goods: 30,
    haul: { crystal: 5, pearl: 4.5, scale: 0.5 },
  },
  {
    name: 'Ashen Cathedral',
    rank: 3,
    levels: [18, 20, 28],
    swing: 0.53,
    slots: 9,
    hire: 7500,
    health: 3900,
    attack: 462,
    coins: 180000,
    goods: 45,
    haul: { crystal: 8, scale: 4.4, heart: 0.3 },
  },
  {
    name: 'Obsidian Spire',
    rank: 4,
    levels: [22, 24, 33],
    swing: 0.5,
    slots: 9,
    hire: 12000,
    health: 5150,
    attack: 606,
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
  { health: 0.88, attack: 1.12 },
  { health: 1, attack: 1.25 },
  { health: 1.1, attack: 1.3 },
  { health: 0.85, attack: 1.05 },
]
// What a member's duty multiplies. Threat counts for each point of damage or help.
export const duties = {
  tank: { name: 'Tank', health: 2, armor: 1.8, attack: 0.6, threat: 5 },
  healer: { name: 'Healer', health: 0.85, armor: 1, attack: 0.8, threat: 1 },
  damage: { name: 'Damage', health: 0.65, armor: 1, attack: 1.3, threat: 1 },
}
export const tiers = ['Novice', 'Veteran', 'Champion']
// Mercenary level by tier, from lowest to highest.
export const level = (d, tier = 1) => dungeons[d].levels[tier]
// Armor and frost lose value against stronger enemies.
export const grit = (d) => 40 + 24 * d
