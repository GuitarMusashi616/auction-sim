// Tells phone.css how much of the page a keyboard on the screen leaves free. The page
// itself keeps its size, and the browser only moves the part that is seen.
import { handheld } from './device.js'
const { visualViewport: seen, document: page } = globalThis
const typing = () => page.documentElement.hasAttribute('data-typing')
function measure() {
  const { style } = page.documentElement
  const field = page.activeElement?.matches('.window input:not([type=range])')
  // Zooming in shrinks what is seen as well.
  const open = !!field && seen.scale < 1.05 && innerHeight - seen.height > 120
  const before = typing()
  page.documentElement.toggleAttribute('data-typing', open)
  style.setProperty('--seen', seen.height + 'px')
  style.setProperty('--seen-top', seen.offsetTop + 'px')
  if (open && !before) page.activeElement.scrollIntoView({ block: 'center' })
}
if (handheld && seen) for (const name of ['resize', 'scroll']) seen.addEventListener(name, measure)
