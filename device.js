// Whether this is a phone, which index.html finds out before anything is drawn. Everything
// else gets the computer version, whatever the size of its window or the way to point.
export const handheld = globalThis.document?.documentElement?.dataset.phone != null
// The input in use right now, for styles: html[data-input='touch'] or 'mouse'. Phones may
// have a mouse as well. Computers always count as using one.
if (globalThis.document?.documentElement) {
  const { dataset } = document.documentElement
  dataset.input = handheld ? 'touch' : 'mouse'
  if (handheld)
    addEventListener(
      'pointerdown',
      (e) => (dataset.input = e.pointerType === 'mouse' ? 'mouse' : 'touch'),
      true,
    )
}
