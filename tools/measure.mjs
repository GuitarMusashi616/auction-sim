// Measures what a finger has to hit and an eye has to read, on every panel and screen.
//   SIZES=390x844,844x390 QUALITY=low node tools/shoot.mjs tools/measure.mjs
// Reports buttons and fields under 44 px, those with something else on top, pairs that
// overlap, text under 12 px, fields under 16 px, and whatever sticks out sideways.
import { fighting, home, panels, rich } from './states.mjs'
const sizes = process.env.SIZES || '360x640,390x844,430x932,640x360,844x390,932x430,768x1024,1024x768'
const inspect = () => {
  const found = [],
    { innerWidth: w, innerHeight: h } = window
  const name = (el) =>
    `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}.${el.className} ${el.dataset.a || ''} "${(el.getAttribute('aria-label') || el.textContent).trim().slice(0, 28)}"`
  const seen = (el) => el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
  const cover = document.querySelector('aside:not([hidden])') || document.querySelector('.window')
  const all = [...document.querySelectorAll('button, input')].filter(
    (el) => seen(el) && !el.closest('[inert]') && (!cover || cover.contains(el)),
  )
  const boxes = []
  for (const el of all) {
    el.scrollIntoView({ block: 'center', inline: 'center' })
    const r = el.getBoundingClientRect(),
      x = r.x + r.width / 2,
      y = r.y + r.height / 2
    if (r.width < 43.5 || r.height < 43.5) found.push(`small ${Math.round(r.width)}x${Math.round(r.height)} ${name(el)}`)
    const top = document.elementFromPoint(x, y)
    if (!top || !(el.contains(top) || el.parentElement.matches('label') && el.parentElement.contains(top)))
      found.push(`covered ${name(el)} by ${top ? name(top) : 'nothing, off screen'}`)
    if (r.left < -1 || r.right > w + 1) found.push(`outside ${name(el)}`)
  }
  for (const scroller of document.querySelectorAll('.window, aside, .tabs, .spoils')) scroller.scrollTop = scroller.scrollLeft = 0
  for (const el of all) boxes.push([el, el.getBoundingClientRect()])
  boxes.forEach(([a, p], i) => {
    for (const [b, q] of boxes.slice(i + 1)) {
      const wide = Math.min(p.right, q.right) - Math.max(p.left, q.left),
        high = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top)
      // Rows that scroll pass below the title, which is meant to be on top.
      if (wide > 2 && high > 2 && !a.matches('.close, .back, .crew *, .wide .tabs *') && !a.matches('.give') && !b.matches('.give') && !a.closest('.spoils') && !b.closest('.spoils'))
        found.push(`overlap ${Math.round(wide)}x${Math.round(high)} ${name(a)} and ${name(b)}`)
    }
  })
  const words = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  for (let n; (n = words.nextNode()); ) {
    const el = n.parentElement
    if (!n.data.trim() || !seen(el) || el.closest('script, .floats, .aim')) continue
    const px = parseFloat(getComputedStyle(el).fontSize)
    if (px < 11.9) found.push(`text ${px}px ${name(el)}`)
  }
  for (const el of document.querySelectorAll('input:not([type=range])')) if (parseFloat(getComputedStyle(el).fontSize) < 16) found.push('field ' + name(el))
  for (const el of document.querySelectorAll('.window, aside, body'))
    if (seen(el) && el.scrollWidth > el.clientWidth + 1) found.push(`wider by ${el.scrollWidth - el.clientWidth} ${el.tagName} ${el.className}`)
  const bars = ['header', 'nav', '.dock', '.allies', '.foe'].map((q) => {
    const el = document.querySelector(q),
      r = el && seen(el) && el.getBoundingClientRect()
    return r ? `${q} ${[r.x, r.y, r.right, r.bottom].map(Math.round)}` : ''
  })
  return { found, bars: bars.filter(Boolean).join('  ') }
}
export default async ({ open, ev, sleep, phone }) => {
  const click = (q) => ev(`document.querySelector(${JSON.stringify(q)})?.click()`)
  let sum = 0
  for (const size of sizes.split(',')) {
    await phone(...size.split('x').map(Number), 1)
    const look = async (at) => {
      const { found, bars } = await ev(`(${inspect})()`)
      sum += found.length
      if (!cover.has(at)) console.log(`${size} ${at}  ${bars}`)
      const many = Map.groupBy(found, (f) => f)
      for (const [f, { length }] of many) console.log(`  ${size} ${at}: ${f}${length > 1 ? ' × ' + length : ''}`)
    }
    const places = ['auction', 'trainers', 'classes', 'workshop', 'market', 'dungeons']
    const cover = new Set(panels.map(([n]) => n).filter((n) => !places.includes(n)))
    await open(rich({ skills: 7 }))
    for (const [name, steps] of panels) {
      for (const q of steps) await click(q)
      await sleep(150)
      if (places.includes(name)) {
        for (let i = 0; i < 80 && !(await ev('document.body.classList.contains("ready")')); i++) await sleep(250)
        await sleep(900)
      }
      await look(name)
    }
    for (const [name, save, use] of [['fight', fighting()], ['give', fighting(), 1], ['camp', fighting({ camp: true })], ['report', home()]]) {
      await open(save)
      if (use) await click('.run [data-v="1"]')
      await sleep(300)
      await look(name)
    }
  }
  console.log(sum + ' findings')
}
