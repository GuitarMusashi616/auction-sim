// Redraws parts of the page. Only what differs from the markup before is touched, so
// that buttons keep their focus and their clicks, lists their scroll position, fields
// what was typed, and the browser does not lay out everything again.
const shown = new WeakMap()
const parse = (html) => {
  const box = document.createElement('template')
  box.innerHTML = html
  return box.content
}
// Replaces everything, even when the markup is the same.
export function replace(el, html) {
  el.innerHTML = html
  shown.set(el, { html })
}
// Compares the markup with the one before and not with the page, because bars, marks
// and fields are filled in later by others.
export function patch(el, html) {
  const old = shown.get(el)
  if (!old) return replace(el, html)
  if (old.html === html) return
  const next = parse(html)
  follow(el, old.nodes || parse(old.html), next)
  shown.set(el, { html, nodes: next })
}
// A button for something else is another button. A press that began on the old one must
// not count for the new one.
const marks = ['id', 'data-a', 'data-v', 'data-item', 'data-spell', 'data-hero']
const akin = (a, b) =>
  a.nodeName === b.nodeName &&
  (a.nodeType !== 1 || marks.every((k) => a.getAttribute(k) === b.getAttribute(k)))
function follow(el, before, after) {
  const old = [...before.childNodes],
    next = [...after.childNodes],
    live = [...el.childNodes]
  const copy = (node) => document.importNode(node, true)
  // Rows with a field that is gone leave first. The others keep their place then, and the
  // keyboard of a phone stays open for whoever is typing in one of them.
  if (live.length === old.length)
    for (let i = old.length - 1; i >= 0; i--) {
      const field = old[i].className === 'row' && old[i].querySelector('input[id]')
      if (!field || next.some((n) => n.nodeType === 1 && n.querySelector('#' + field.id))) continue
      live[i].remove()
      old.splice(i, 1)
      live.splice(i, 1)
    }
  if (live.length !== old.length) return el.replaceChildren(...next.map(copy))
  // What was added or removed lies between a part that stayed at the start and one at
  // the end.
  let a = 0,
    z = 0
  const most = Math.min(old.length, next.length)
  while (a < most && old[a].isEqualNode(next[a])) a++
  while (z < most - a && old.at(-1 - z).isEqualNode(next.at(-1 - z))) z++
  const gone = old.length - z,
    end = next.length - z,
    tail = live[gone] || null
  for (let i = a; i < Math.max(gone, end); i++) {
    if (i >= end) live[i].remove()
    else if (i >= gone) el.insertBefore(copy(next[i]), tail)
    else if (!akin(old[i], next[i])) live[i].replaceWith(copy(next[i]))
    else if (old[i].nodeType !== 1) live[i].nodeValue = next[i].nodeValue
    else {
      dress(live[i], old[i], next[i])
      follow(live[i], old[i], next[i])
    }
  }
}
function dress(el, old, next) {
  for (const { name } of [...old.attributes]) if (!next.hasAttribute(name)) el.removeAttribute(name)
  for (const { name, value } of next.attributes)
    if (old.getAttribute(name) !== value) el.setAttribute(name, value)
}
