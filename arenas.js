// The six dungeon areas, one module each.
import * as cinder from './areas/0.js'
import * as burrows from './areas/1.js'
import * as mines from './areas/2.js'
import * as thornkeep from './areas/3.js'
import * as cathedral from './areas/4.js'
import * as spire from './areas/5.js'
export const areas = [cinder, burrows, mines, thornkeep, cathedral, spire]
// Every area keeps the floor flat at y = 0 around these places.
export const spots = {
  party: [
    [-1.45, 0.95],
    [-2.55, 0.1],
    [-3.55, -0.8],
  ],
  foe: [2.05, 0.2],
  camp: [0, 0.12],
}
// Upright screens are narrow, so everyone stands closer and one behind the other.
export const upright = {
  party: [
    [-0.4, 1.35],
    [-1.55, 0.45],
    [-0.95, -1.35],
  ],
  foe: [1.45, -0.1],
}
export const arena = (dungeon) => areas[dungeon].build()
// The colors of loose stone and of the dust it leaves, by dungeon.
export const grounds = [
  { rock: 0x4a3b35, shade: 0x1c1411, dust: 0x7d6455 },
  { rock: 0x5a4a38, shade: 0x1f1810, dust: 0x8a7456 },
  { rock: 0x47505a, shade: 0x12171c, dust: 0x66737c },
  { rock: 0x554e44, shade: 0x1a1713, dust: 0x82775f },
  { rock: 0x6b6159, shade: 0x201c1a, dust: 0x978a7d },
  { rock: 0x2f2d38, shade: 0x0f0e14, dust: 0x5e5a6c },
]
// What a monster's fire looks like. The dead burn with a colder flame.
const fires = {
  ember: { hot: 0xffd28a, cool: 0xff4a10, smoke: 0x1a1210 },
  corpse: { hot: 0xe6ffe2, cool: 0x3f9f86, smoke: 0x101816 },
  storm: { hot: 0xeaf2ff, cool: 0x5f86e0, smoke: 0x12141c },
}
// The breath of the Old Alpha: cold air and dust instead of fire.
export const howl = { hot: 0xe9f2f6, cool: 0x7d95a3, smoke: 0x3b342c }
export const flames = [
  fires.ember,
  fires.ember,
  fires.corpse,
  fires.ember,
  fires.ember,
  fires.storm,
]
