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
