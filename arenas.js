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
export const arena = (dungeon) => areas[dungeon].build()
