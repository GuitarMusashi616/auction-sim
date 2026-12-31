import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'

// The scenes only run in a browser, so nothing else here would notice a module
// that asks another one for something it no longer has.
test('every imported name exists and is used', async () => {
  const files = ['.', 'areas'].flatMap((dir) =>
    readdirSync(dir)
      .filter((f) => f.endsWith('.js') && !f.endsWith('.test.js'))
      .map((f) => join(dir, f)),
  )
  const engine = Object.keys(await import('./assets/engine.js'))
  const exported = (file) => {
    if (file.startsWith('assets/engine')) return engine
    const code = readFileSync(file, 'utf8')
    const lists = [...code.matchAll(/^export \{([^}]*)\}/gm)]
    return [
      ...lists.flatMap((m) => m[1].split(',').map((n) => n.trim().split(' as ').at(-1))),
      ...[...code.matchAll(/^export (?:async )?(?:const|let|function\*?|class) (?:([\w$]+)|\{([^}]*)\})/gm)].flatMap(
        (m) => m[1] || m[2].split(',').map((n) => n.trim().split(/[:=]/)[0].trim()),
      ),
      // More names of the same declaration.
      ...[...code.matchAll(/^export (?:const|let) [\s\S]*?(?=^\S)/gm)].flatMap(([list]) =>
        [...list.matchAll(/^  ([\w$]+) =/gm)].map((m) => m[1]),
      ),
      ...[...code.matchAll(/^export (?:const|let) (.*)$/gm)].flatMap(([, line]) =>
        [...line.matchAll(/(?:^|, )([\w$]+) =/g)].map((m) => m[1]),
      ),
    ]
  }
  for (const file of files) {
    if (file === 'engine.js') continue
    const code = readFileSync(file, 'utf8')
    for (const [, list, from] of code.matchAll(/^import \{([^}]*)\} from '(\.[^']+)'/gm)) {
      const names = exported(join(dirname(file), from))
      for (const part of list.split(',').map((n) => n.trim()).filter(Boolean)) {
        const [name, local = name] = part.split(' as ')
        assert.ok(names.includes(name), `${file} imports ${name} from ${from}`)
        const uses = code.match(new RegExp('(?<![\\w$])' + local.replace('$', '\\$') + '(?![\\w$])', 'g'))
        assert.ok(uses.length > 1, `${file} never uses ${local}`)
      }
    }
  }
})
test('the page asks for every module at once', () => {
  const found = ['main.js']
  for (const file of found)
    for (const [, from] of readFileSync(file, 'utf8').matchAll(/^(?:import|export)(?: [^'"]*? from)? '(\.[^']+)'/gm)) {
      const path = join(dirname(file), from)
      if (!found.includes(path)) found.push(path)
    }
  const page = readFileSync('index.html', 'utf8')
  const listed = [...page.matchAll(/"modulepreload" href="([^"]+)"/g)].map((m) => m[1])
  assert.deepEqual(listed.sort(), found.sort())
})
// These start before any module runs, so a name that is gone would go unnoticed.
test('the first files of the page are those of the auction house', () => {
  const [, names] = readFileSync('index.html', 'utf8').match(/of '([^']+)'\.split/)
  const list = names.split(' ')
  for (const name of list)
    assert.ok(existsSync(`assets/${name}.glb`) || existsSync(`assets/${name}.bin`), name)
  const [, needed] = readFileSync('halls.js', 'utf8').match(/^  auction: \['(halls_[^\]]+)'\]/m)
  for (const name of needed.split("', '")) assert.ok(list.includes(name), name)
})
test('only phones get the phone version', () => {
  const [, rule] = readFileSync('index.html', 'utf8').match(/if \(\/(.+)\/\.test\(navigator\.userAgent\)\)/)
  const mozilla = (system, rest) => `Mozilla/5.0 (${system}) ${rest}`
  const chrome = 'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0'
  const safari = 'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5'
  const phones = {
    'Chrome on Android': mozilla('Linux; Android 10; K', chrome + ' Mobile Safari/537.36'),
    'Samsung Internet': mozilla('Linux; Android 10; K', 'AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 Mobile Safari/537.36'),
    'Firefox on Android': mozilla('Android 15; Mobile; rv:145.0', 'Gecko/145.0 Firefox/145.0'),
    'Safari on an iPhone': mozilla('iPhone; CPU iPhone OS 18_5 like Mac OS X', safari + ' Mobile/15E148 Safari/604.1'),
    'Chrome on an iPhone': mozilla('iPhone; CPU iPhone OS 18_5 like Mac OS X', 'AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/143.0.0.0 Mobile/15E148 Safari/604.1'),
  }
  const others = {
    Windows: mozilla('Windows NT 10.0; Win64; x64', chrome + ' Safari/537.36'),
    Mac: mozilla('Macintosh; Intel Mac OS X 10_15_7', safari + ' Safari/605.1.15'),
    Linux: mozilla('X11; Linux x86_64; rv:145.0', 'Gecko/20100101 Firefox/145.0'),
    Chromebook: mozilla('X11; CrOS x86_64 14541.0.0', chrome + ' Safari/537.36'),
    iPad: mozilla('iPad; CPU OS 18_5 like Mac OS X', safari + ' Mobile/15E148 Safari/604.1'),
    'Android tablet': mozilla('Linux; Android 10; K', chrome + ' Safari/537.36'),
    'Firefox on an Android tablet': mozilla('Android 15; Tablet; rv:145.0', 'Gecko/145.0 Firefox/145.0'),
  }
  for (const [name, agent] of Object.entries(phones)) assert.match(agent, new RegExp(rule), name)
  for (const [name, agent] of Object.entries(others)) assert.doesNotMatch(agent, new RegExp(rule), name)
})
