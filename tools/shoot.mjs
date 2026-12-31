// Opens the game in headless Chromium and runs a script against it.
//   node tools/shoot.mjs script.mjs
// The script's default export receives { open, ev, press, shot, sleep, size, logs, phone,
// tap, hold, swipe, pinch, send }.
//   open(save)      load the game, optionally with a save object
//   ev(code)        evaluate code in the page and return its value
//   press(selector) click an element with the mouse, which counts as a gesture
//   shot(file)      write a .jpg or .png of the page
//   phone(w, h, dpr) act as a phone with a touch screen of this size, before open
//   tap(at)         touch an element for a moment. At is a selector or { x, y }. Returns
//                   false when the element is missing, disabled, off screen or covered
//   hold(at, ms, keep) the same for longer. With keep the finger stays, and the function
//                   that is returned lifts it. After half a second the element gets a
//                   contextmenu event, as on Android, and a click follows on release, as
//                   on some iPhones
//   swipe(from, to, ms) drag one finger, pinch(center, from, to) spread or close two
//   send(method, params) any other command of the DevTools protocol
// Set LOOK=path/page.html to open another page of the repository, and QUALITY=low,
// medium or auto to change the graphics setting, which is high here.
import { spawn } from 'node:child_process'
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { homedir, tmpdir } from 'node:os'
import { extname, join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const root = resolve(import.meta.dirname, '..')
const types = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg' }
const server = createServer((req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname)
  try {
    const body = readFileSync(join(root, path === '/' ? 'index.html' : path))
    res.writeHead(200, { 'content-type': types[extname(path)] || (path === '/' ? 'text/html' : 'application/octet-stream') }).end(body)
  } catch {
    res.writeHead(404).end()
  }
})
await new Promise((r) => server.listen(0, '127.0.0.1', r))
const base = `http://127.0.0.1:${server.address().port}/`
const cache = join(homedir(), '.cache/ms-playwright')
const build = readdirSync(cache).filter((d) => /^chromium-\d+$/.test(d)).sort().at(-1)
const profile = mkdtempSync(join(tmpdir(), 'look-'))
const flags = ['--headless=new', '--no-sandbox', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--use-angle=' + (process.env.ANGLE || 'swiftshader'), 'about:blank']
const chrome = spawn(join(cache, build, 'chrome-linux64/chrome'), flags, { stdio: 'ignore' })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
let socket
try {
  let port
  for (let i = 0; i < 80 && !port; i++) {
    await sleep(150)
    try {
      port = readFileSync(join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]
    } catch {}
  }
  const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((p) => p.type === 'page')
  socket = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((r) => (socket.onopen = r))
  const waiting = new Map(), logs = []
  let serial = 0
  socket.onmessage = ({ data }) => {
    const m = JSON.parse(data)
    if (m.id) waiting.get(m.id)(m.result || m.error)
    else if (m.method === 'Runtime.exceptionThrown') logs.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text)
    else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(m.params.args.map((a) => a.value || a.description).join(' ').slice(0, 1500))
  }
  const send = (method, params = {}) => new Promise((r) => { waiting.set(++serial, r); socket.send(JSON.stringify({ id: serial, method, params })) })
  await send('Runtime.enable'); await send('Page.enable')
  const size = (width, height, mobile = false) => send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile })
  await size(1280, 720)
  // Automatic would settle on the lowest level here, because nothing draws faster.
  const quality = process.env.QUALITY || 'high'
  await send('Page.addScriptToEvaluateOnNewDocument', { source: `localStorage.setItem('ember-exchange-graphics',${JSON.stringify(quality)})` })
  const ev = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (r.exceptionDetails) logs.push(r.exceptionDetails.exception?.description)
    return r.result?.value
  }
  const open = async (save) => {
    let script
    if (save) script = await send('Page.addScriptToEvaluateOnNewDocument', { source: `localStorage.setItem('ember-exchange-v3',${JSON.stringify(JSON.stringify(save))})` })
    await send('Page.navigate', { url: base + (process.env.LOOK || '') })
    for (let i = 0; i < 160; i++) {
      await sleep(250)
      if (process.env.LOOK ? await ev('document.readyState==="complete"') : await ev('document.body?.classList.contains("ready")')) break
    }
    await sleep(800)
    if (script) await send('Page.removeScriptToEvaluateOnNewDocument', { identifier: script.identifier })
  }
  const press = async (selector) => {
    const at = await ev(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (!el || el.disabled) return; el.scrollIntoView({ block: 'nearest' }); const r = el.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 } })()`)
    if (!at) return false
    for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, ...at, button: 'left', clickCount: 1 })
    return true
  }
  const phone = async (width, height, deviceScaleFactor = 3) => {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor, mobile: true, screenWidth: width, screenHeight: height })
    await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 })
    await send('Emulation.setEmitTouchEventsForMouse', { enabled: false })
    await send('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36', platform: 'Android' })
  }
  // Where a finger would land, unless something else is in the way there.
  const spot = async (at) => {
    if (typeof at !== 'string') return at
    return ev(`(() => { const el = document.querySelector(${JSON.stringify(at)}); if (!el || el.disabled) return; el.scrollIntoView({ block: 'nearest' }); const r = el.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, hit = document.elementFromPoint(x, y); return hit && (el.contains(hit) || hit.contains(el)) ? { x, y } : undefined })()`)
  }
  const touch = (type, ...points) => send('Input.dispatchTouchEvent', { type, touchPoints: points.map((p, id) => ({ id, ...p })) })
  const hold = async (at, ms = 700, keep = false) => {
    const p = await spot(at)
    if (!p) return false
    await touch('touchStart', p)
    // Android asks for a context menu after half a second, and headless Chromium does not.
    await sleep(Math.min(ms, 500))
    if (ms >= 500) {
      await ev(`document.elementFromPoint(${p.x}, ${p.y})?.dispatchEvent(new PointerEvent('contextmenu', { bubbles: true, cancelable: true, pointerType: 'touch', clientX: ${p.x}, clientY: ${p.y} }))`)
      await sleep(ms - 500)
    }
    const lift = () => touch('touchEnd')
    if (keep) return lift
    await lift()
    return true
  }
  const tap = (at) => hold(at, 50)
  const glide = async (ms, f) => {
    await touch('touchStart', ...f(0))
    const steps = Math.max(2, Math.round(ms / 16))
    for (let i = 1; i <= steps; i++) (await sleep(16), await touch('touchMove', ...f(i / steps)))
    await touch('touchEnd')
  }
  const swipe = (from, to, ms = 250) => glide(ms, (k) => [{ x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k }])
  const pinch = ({ x, y }, from, to, ms = 300) => glide(ms, (k) => [-1, 1].map((side) => ({ x: x + (side * (from + (to - from) * k)) / 2, y })))
  const shot = async (file) => {
    const png = file.endsWith('.png')
    const { data } = await send('Page.captureScreenshot', { format: png ? 'png' : 'jpeg', ...(png ? {} : { quality: 88 }) })
    writeFileSync(file, Buffer.from(data, 'base64'))
  }
  await (await import(pathToFileURL(resolve(process.argv[2])))).default({ open, ev, press, shot, sleep, size, logs, phone, tap, hold, swipe, pinch, send })
  console.log(logs.length ? [...new Set(logs)].join('\n') : 'no console errors')
} finally {
  socket?.close(); chrome.kill(); server.close()
  await sleep(300); rmSync(profile, { recursive: true, force: true, maxRetries: 5 })
}
