// What kind of device this is. For choices that have to be made before anyone touches
// anything, such as the graphics level. Input follows the pointerType of each event
// instead, because some laptops have touch screens.
const asks = (query) => !!globalThis.matchMedia?.(query).matches
// The main way to point is a finger: phones and tablets.
export const handheld = asks('(pointer: coarse)')
export const phone =
  handheld && Math.min(globalThis.screen?.width, globalThis.screen?.height) < 600
// The input in use right now, for styles: html[data-input='touch'] or 'mouse'.
if (globalThis.document?.documentElement) {
  const { dataset } = document.documentElement
  dataset.input = handheld ? 'touch' : 'mouse'
  addEventListener(
    'pointerdown',
    (e) => (dataset.input = e.pointerType === 'mouse' ? 'mouse' : 'touch'),
    true,
  )
}
