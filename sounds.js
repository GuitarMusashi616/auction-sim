// Which sound belongs to what. Nothing here plays anything, audio.js does that.
import { goods } from './items.js'
import { spells } from './spells.js'
// How many recordings each effect has and how loud it is. All files are equally loud,
// so the level alone sets the balance.
export const effects = {
  // Buttons, panels and money.
  tap: [3, 0.3],
  page: [3, 0.3],
  open: [1, 0.35],
  close: [1, 0.3],
  bag: [1, 0.4],
  steps: [2, 0.35],
  pay: [3, 0.4],
  earn: [2, 0.45],
  bid: [1, 0.4],
  gavel: [1, 0.45],
  // Work and progress. The numbers are professions, in the order of crafts.js.
  'craft-0': [1, 0.45],
  'craft-1': [1, 0.4],
  'craft-2': [1, 0.35],
  'craft-3': [1, 0.4],
  'craft-4': [1, 0.45],
  'craft-5': [1, 0.35],
  'craft-6': [1, 0.45],
  'made-0': [1, 0.4],
  'made-1': [1, 0.35],
  'made-2': [1, 0.35],
  'made-3': [1, 0.4],
  'made-4': [1, 0.4],
  'made-5': [1, 0.35],
  'made-6': [1, 0.4],
  skill: [1, 0.3],
  learn: [1, 0.35],
  rank: [1, 0.4],
  repair: [1, 0.4],
  shatter: [1, 0.35],
  // The party before a run.
  cloth: [1, 0.45],
  leather: [1, 0.45],
  metal: [1, 0.4],
  blade: [1, 0.35],
  wood: [1, 0.4],
  gun: [1, 0.4],
  trinket: [1, 0.35],
  rune: [1, 0.35],
  hire: [1, 0.4],
  pack: [2, 0.4],
  eat: [2, 0.4],
  drink: [2, 0.4],
  horn: [1, 0.45],
  portal: [1, 0.5],
  hearth: [1, 0.45],
  // Weapons and spells, on their way and when they land.
  swing: [3, 0.35],
  heave: [2, 0.45],
  bow: [2, 0.45],
  shot: [2, 0.55],
  zap: [2, 0.4],
  spark: [1, 0.35],
  holy: [1, 0.35],
  ignite: [1, 0.45],
  smoke: [1, 0.45],
  cut: [3, 0.5],
  chop: [2, 0.55],
  bash: [2, 0.55],
  slice: [2, 0.45],
  arrow: [2, 0.5],
  burst: [2, 0.4],
  thunder: [1, 0.6],
  smite: [1, 0.55],
  blaze: [1, 0.6],
  crush: [1, 0.55],
  crit: [2, 0.45],
  miss: [2, 0.35],
  block: [2, 0.4],
  ward: [1, 0.35],
  heal: [1, 0.35],
  poison: [2, 0.35],
  // What the enemy does, and those who suffer it.
  claw: [2, 0.5],
  slam: [2, 0.55],
  'blast-fire': [1, 0.6],
  'blast-howl': [1, 0.6],
  'blast-ghost': [1, 0.6],
  'blast-storm': [1, 0.6],
  man: [3, 0.4],
  woman: [2, 0.4],
  'man-falls': [1, 0.45],
  'woman-falls': [1, 0.45],
  thud: [2, 0.5],
}
// Every kind of monster attacks, suffers and dies in a voice of its own.
export const voices = [
  'imp',
  'beast',
  'golem',
  'treant',
  'kobold',
  'undead',
  'wraith',
  'spider',
  'witch',
  'cultist',
  'drake',
  'lord',
]
for (const v of voices) {
  effects[v] = [2, 0.45]
  effects[v + '-hurt'] = [1, 0.4]
  effects[v + '-falls'] = [1, 0.5]
}
export const file = (name, k = 0) =>
  `assets/audio/effects/${name}${effects[name][0] > 1 ? k + 1 : ''}.mp3`
// Loops carry a little of their own end before the start and of their start after
// the end, so that a decoder may shift the sound without a gap at the seam. Time is
// the length of one pass and lead where it begins, in seconds. Pieces without a
// time play once.
export const lead = 0.25
export const music = {
  auction: { time: 80.74966 },
  guild: { time: 81.49 },
  workshop: { time: 49.95138 },
  market: { time: 64.86488 },
  portal: { time: 82.3 },
  camp: { time: 91.08399 },
  battle: { time: 68.57143 },
  pursuit: { time: 108 },
  boss: { time: 123.42859 },
  victory: {},
  defeat: {},
  retreat: {},
}
export const ambience = {
  crowd: { time: 34 },
  market: { time: 34 },
  forge: { time: 27 },
  cauldron: { time: 30 },
  fire: { time: 34 },
  night: { time: 34 },
  campfire: { time: 34 },
  dungeon0: { time: 19.5 },
  dungeon1: { time: 34 },
  dungeon2: { time: 40 },
  dungeon3: { time: 30 },
  dungeon4: { time: 32 },
  dungeon5: { time: 40 },
}
export const track = (kind, name) => `assets/audio/${kind}/${name}.mp3`
// Voices by dungeon and kind, like the names in creatures.js. Bosses are deeper.
const cast = [
  { 0: 'imp', 1: 'beast', 2: 'golem', 5: 'lord' },
  { 1: 'beast', 2: 'treant', 3: 'kobold', 5: 'beast' },
  { 2: 'undead', 3: 'wraith', 4: 'spider', 5: 'undead' },
  { 3: 'witch', 4: 'spider', 0: 'imp', 5: 'treant' },
  { 4: 'cultist', 0: 'undead', 1: 'beast', 5: 'cultist' },
  { 0: 'spider', 1: 'drake', 2: 'golem', 5: 'lord' },
]
export const voice = (dungeon, foe) => ({
  name: cast[dungeon][foe],
  rate: foe === 5 && cast[dungeon][foe] !== 'lord' ? 0.76 : 1,
})
const heavy = ['golem', 'treant', 'lord', 'cultist', 'witch']
// The breath of each boss. Lesser monsters that burn everybody share its flame.
const blasts = ['fire', 'howl', 'ghost', 'fire', 'fire', 'storm']
export const blast = (dungeon, foe) =>
  'blast-' + (dungeon === 1 && foe !== 5 ? 'fire' : blasts[dungeon])
// How the classes sound when they are hurt: orc, troll, elf, dwarf, mage, gnome.
export const people = [
  { name: 'man', rate: 0.84 },
  { name: 'man', rate: 0.95 },
  { name: 'woman', rate: 1.05 },
  { name: 'man', rate: 0.9 },
  { name: 'woman', rate: 1 },
  { name: 'man', rate: 1.24 },
]
const landing = {
  sword: 'cut',
  axe: 'chop',
  mace: 'bash',
  dagger: 'slice',
  bow: 'arrow',
  gun: 'bash',
  staff: 'burst',
  wand: 'burst',
}
// What a move sounds like: go is heard a moment before the blow, or from the
// start of the turn, and land when it hits. Weapon stands for that of the hero.
const strokes = {
  leap: { go: 'heave', ahead: 0.24, land: 'weapon', more: 'crush' },
  storm: { go: 'spark', from: 0.06, land: 'thunder' },
  pierce: { go: 'launch', ahead: 0.09, land: 'weapon' },
  hammer: { go: 'holy', from: 0.04, land: 'smite' },
  fireball: { go: 'ignite', from: 0.1, land: 'blaze' },
  vanish: { go: 'smoke', from: 0.04, land: 'slice' },
  swing: { go: 'swing', ahead: 0.13, land: 'weapon' },
  stab: { go: 'swing', ahead: 0.12, land: 'slice' },
  shoot: { go: 'launch', ahead: 0.1, land: 'weapon' },
  zap: { go: 'zap', ahead: 0.14, land: 'burst' },
  punch: { go: 'swing', ahead: 0.12, land: 'bash' },
  volley: { go: 'launch', ahead: 0.1, land: 'weapon' },
  flurry: { go: 'swing', ahead: 0.12, land: 'slice' },
  stars: { go: 'zap', ahead: 0.3, land: 'burst' },
  comet: { go: 'ignite', from: 0.2, land: 'blaze', more: 'crush' },
}
export function stroke(move, type) {
  const { go, land, ...rest } = strokes[move]
  return {
    ...rest,
    go: go === 'launch' ? (type === 'gun' ? 'shot' : 'bow') : go,
    // An aimed shot is an arrow even without a bow in hand.
    land:
      land === 'weapon'
        ? landing[type] || (go === 'launch' ? 'arrow' : 'bash')
        : land,
  }
}
// What spells add to the attack they come with, by the first thing they do.
const spice = {
  taunt: 'horn',
  wall: 'block',
  stun: 'bash',
  weaken: 'spark',
  expose: 'spark',
  rally: 'horn',
  keen: 'spark',
  fade: 'smoke',
  mana: 'holy',
}
const wounds = { bleed: 'slice', burn: 'ignite', poison: 'poison' }
export function savor(id) {
  const [{ do: what, kind }] = spells[id].effects
  return wounds[kind] || spice[what]
}
// All sounds of one round, in order. At is a time on the clock of the show, and
// side the half of the field it comes from.
export function score(show, dungeon) {
  const list = []
  const put = (at, name, side, rate = 1, gain = 1) =>
    list.push({ at: Math.max(0, at), name, side, rate, gain })
  const { beats, cues, party, fight, end } = show
  const foe = voice(dungeon, fight.foe)
  const landed = cues.filter((e) => e.kind === 'strike' && !e.miss)
  for (const b of beats) {
    if (b.foe) {
      const wide = b.move === 'sweep'
      const big = heavy.includes(foe.name)
      put(b.start + 0.04, foe.name, 1, foe.rate)
      for (const at of b.hits)
        if (wide) put(at - 0.12, blast(dungeon, fight.foe), 1)
        else put(at - 0.15, big ? 'heave' : 'swing', 1, 0.9)
      continue
    }
    const type = goods[party[b.by].gear.weapon]?.type
    const { go, land, from, ahead, more } = stroke(b.move, type)
    if (from != null) put(b.start + from, go, -1)
    b.hits.forEach((at) => {
      if (from == null) put(at - ahead, go, -1)
      if (b.miss) return
      put(at, land, 1)
      if (more) put(at, more, 1)
    })
    const extra = b.spell && savor(b.spell)
    if (extra) put(b.start + 0.12, extra, -1, 1, 0.7)
    if (b.miss) put(b.hits.at(-1), 'miss', 1)
    else if (b.crit) put(b.hits.at(-1), 'crit', 1)
  }
  // The enemy does not cry out at every blow.
  const last = landed.at(-1)
  for (const e of landed)
    if ((e.crit || e === last) && !(end != null && e.at > end - 0.3))
      put(e.at + 0.04, foe.name + '-hurt', 1, foe.rate)
  const strike = heavy.includes(foe.name) ? 'slam' : 'claw'
  let sick = -1
  for (const e of cues) {
    const { at, kind, i, n, absorbed = 0 } = e
    if (kind === 'heal' || (kind === 'boon' && e.do === 'hot')) put(at, 'heal', -1)
    if (kind === 'stunned') put(at, 'miss', 1, 1, 0.7)
    if (kind === 'shield') put(at, 'ward', -1)
    if (kind === 'health' || kind === 'mana') put(at, 'drink', -1)
    if (kind === 'dodge') put(at, 'miss', -1)
    // Poison bites several at once, but one sound is enough.
    if (['poison', 'venom', 'dot'].includes(kind) && n && at > sick + 0.3)
      put((sick = at), 'poison', kind === 'poison' ? -1 : 1)
    if (kind === 'hit' || kind === 'crit') {
      if (!e.sweep) put(at, strike, -1)
      if (kind === 'crit') put(at, 'crit', -1)
      if (absorbed) put(at, 'block', -1)
    }
    const who = party[i] && people[party[i].type]
    if (e.fatal) {
      put(at + 0.02, who.name + '-falls', -1, who.rate)
      put(at + 0.55, 'thud', -1)
    } else if ((kind === 'hit' || kind === 'crit') && n > absorbed)
      put(at + 0.05, who.name, -1, who.rate)
  }
  if (end != null) {
    put(end + 0.04, foe.name + '-falls', 1, foe.rate)
    put(end + 0.62, 'thud', 1, 0.85)
    put(end + 0.8, 'earn', 1)
  }
  return list.sort((a, b) => a.at - b.at)
}
// Everything a party may need in a dungeon, to have it ready before the fight.
export function kit(party, dungeon) {
  const names = ['swing', 'heave', 'miss', 'crit', 'block', 'ward', 'heal']
  names.push('poison', 'drink', 'claw', 'slam', 'thud', 'earn', 'horn')
  const skills = ['leap', 'storm', 'pierce', 'hammer', 'fireball', 'vanish']
  const basics = { bow: 'shoot', gun: 'shoot', staff: 'zap', wand: 'zap' }
  for (const { type, gear, spells: list = [] } of party) {
    names.push(...list.map(savor).filter(Boolean))
    if (list.length)
      names.push(...'ignite blaze crush burst zap slice bow arrow'.split(' '))
    const weapon = goods[gear.weapon]?.type
    for (const move of [skills[type], basics[weapon] || 'swing']) {
      const { go, land, more = land } = stroke(move, weapon)
      names.push(go, land, more)
    }
    names.push(people[type].name, people[type].name + '-falls')
  }
  for (const [foe, name] of Object.entries(cast[dungeon]))
    names.push(name, name + '-hurt', name + '-falls', blast(dungeon, +foe))
  return [...new Set(names)]
}
// What putting on or taking off an item sounds like.
const slots = {
  back: 'cloth',
  trinket: 'trinket',
  health: 'pack',
  mana: 'pack',
  weaponRune: 'rune',
  armorRune: 'rune',
  wristRune: 'rune',
}
const materials = {
  cloth: 'cloth',
  leather: 'leather',
  mail: 'metal',
  plate: 'metal',
  sword: 'blade',
  axe: 'blade',
  dagger: 'blade',
  mace: 'metal',
  gun: 'gun',
  bow: 'wood',
  staff: 'wood',
  wand: 'wood',
}
export const wear = (id) =>
  slots[goods[id]?.slot] || materials[goods[id]?.type] || 'leather'
// Buttons that only work when they can do what they say, by their data-a name.
const buttons = {
  tap: 'manual haste graphics mute give all stack disenchant retreat sooner',
  page: 'filter choose select bids cancel subject trainer',
  bag: 'bag book',
  earn: 'dump labor',
  pack: 'pack unpack ready unready',
  steps: 'dismiss',
  hire: 'hire',
  learn: 'study learn',
  rank: 'train talent',
  shatter: 'untrain',
  repair: 'repair',
}
const clicks = Object.fromEntries(
  Object.entries(buttons).flatMap(([name, list]) =>
    list.split(' ').map((a) => [a, name]),
  ),
)
// Everything outside of fights, the most common first. It is loaded early, because a
// button that answers late is worse than a silent one.
export const everyday = [
  ...'tap page open close bag steps pay earn bid gavel skill portal horn'.split(' '),
  ...new Set([...Object.values(clicks), ...Object.values(materials)]),
  ...'trinket rune eat drink shatter hearth'.split(' '),
  ...Object.keys(effects).filter((name) => /-\d$/.test(name)),
]
// The sound of a click, or nothing when the outcome is heard instead.
export function click(a, item) {
  if (a === 'equip' || a === 'unequip') return wear(item)
  if (a === 'use') return goods[item]?.slot === 'food' ? 'eat' : 'tap'
  return clicks[a]
}
// The music and the ambience for a view: the place, the fight as it is on screen,
// and how the last run ended. While a round is played back the rules already know
// the end, but nobody should hear it yet.
const halls = {
  auction: ['auction', 'crowd'],
  trainers: ['guild', 'forge'],
  masters: ['guild', 'cauldron'],
  home: ['workshop', 'fire'],
  market: ['market', 'market'],
  portal: ['portal', 'night'],
  vanguard: ['guild', 'forge'],
  mystic: ['guild', 'cauldron'],
  shadow: ['guild', 'fire'],
}
export function setting({ room, s }, playing) {
  const [tune, air] = halls[room]
  if (room !== 'portal') return { tune, air }
  const { fight, report, dungeon } = s
  if (report && !playing)
    return {
      tune: report.fled ? 'retreat' : report.won ? 'victory' : 'defeat',
      // On the way out the dungeon is still around the party.
      air: !fight ? air : fight.camp ? 'campfire' : 'dungeon' + dungeon,
      report,
    }
  if (!fight) return { tune, air }
  if (fight.camp) return { tune: 'camp', air: 'campfire' }
  return {
    tune: fight.wave === 3 ? 'boss' : ['battle', 'pursuit'][dungeon % 2],
    air: 'dungeon' + dungeon,
  }
}
