// The tool against small projects of its own, in the system's temporary folder:  node --test
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  realpathSync,
  rmSync,
  writeFileSync,
} from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { after, test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { bones, matcher } from '../lockstep.mjs'

const TOOL = fileURLToPath(new URL('../lockstep.mjs', import.meta.url))
const made = []
after(() => made.forEach((dir) => rmSync(dir, { recursive: true, force: true })))

const CONFIG = `export default {
  name: 'Sample',
  versions: {
    page: { title: 'Page', from: ['src/**'], gives: 'dist/page.txt', make: ['cat src/*.ts > "{out}"'], try: ['grep -q draw "{out}"'] },
    app: { title: 'App', from: ['app/**'], after: 'page', gives: 'dist/app.txt', make: ['cat "{page}" app/draw.swift > "{out}"'] },
    far: { title: 'Far', from: ['app/**'], gives: 'dist/far.txt', needs: [{ command: 'no-such-tool-here', help: 'the far kit' }], make: ['true'] },
  },
  twins: {
    drawing: { title: 'Drawing', source: ['src/draw.ts'], copies: {
      app: { title: 'App', files: ['app/draw.swift'], proof: 'grep -q "$(tail -1 src/draw.ts)" app/draw.swift' },
      port: { title: 'Port', files: ['port/*.cpp'] },
    } },
  },
  made: { table: { title: 'Table', from: ['src/table.ts'], gives: ['app/table.txt'], by: 'cp src/table.ts app/table.txt' } },
}
`
function project(files = {}, config = CONFIG) {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), 'lockstep-test-')))
  made.push(dir)
  const git = (...a) =>
    spawnSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd: dir, encoding: 'utf8' })
  const put = (path, text) => {
    mkdirSync(dirname(join(dir, path)), { recursive: true })
    writeFileSync(join(dir, path), text)
  }
  const all = {
    '.gitignore': 'dist/\nbuild/\n',
    'lockstep.config.mjs': config,
    'src/draw.ts': '// how it is drawn\ndraw(1)\n',
    'src/table.ts': 'one\n',
    'app/draw.swift': 'draw(1)\n',
    'app/table.txt': 'one\n',
    'port/draw.cpp': 'draw(1);\n',
    ...files,
  }
  for (const [path, text] of Object.entries(all)) put(path, text)
  const save = (m = 'x') => (
    git('add', '-A'),
    git('commit', '-qm', m),
    git('rev-parse', 'HEAD').stdout.trim()
  )
  git('init', '-q')
  save('first')
  const run = (...a) => {
    const r = spawnSync(process.execPath, [TOOL, ...a], {
      cwd: dir,
      encoding: 'utf8',
      env: { ...process.env, NO_COLOR: '1' },
    })
    return { code: r.status, said: r.stdout + r.stderr }
  }
  const text = (path) => readFileSync(join(dir, path), 'utf8')
  /** Everything noted once, as in a project that is in order. */
  const settle = () => {
    assert.equal(run('agree', 'drawing', 'app').code, 0)
    assert.equal(run('agree', 'drawing', 'port', '--because', 'read side by side').code, 0)
    assert.equal(run('remade', 'table').code, 0)
    return save('settled')
  }
  return { dir, git, put, save, run, text, settle }
}

test('patterns', () => {
  const m = matcher(['a/**', 'b/*.{ts,js}', 'c/**/x.h', '!a/skip/**'])
  for (const p of ['a/x', 'a/b/c', 'b/q.ts', 'b/q.js', 'c/x.h', 'c/d/e/x.h']) assert.ok(m(p), p)
  for (const p of ['a/skip/x', 'ab/x', 'b/q.tsx', 'b/c/q.ts', 'c/x_h', 'c/yx.h']) assert.ok(!m(p), p)
})

test('only whole lines of comment are left out', () => {
  assert.equal(bones('// a\n  b() // c\n\n#include <x>\n', 'x.cpp'), 'b() // c\n#include <x>')
  assert.equal(bones('#!/bin/sh\n# a\nb # c\n', 'x.sh'), '#!/bin/sh\nb # c')
  assert.equal(bones('// a\n', 'x.json'), '// a\n')
})

test('a copy that was never compared does not pass', () => {
  const p = project()
  const r = p.run('check')
  assert.equal(r.code, 1)
  assert.match(r.said, /never compared/)
})

test('agree: the proof decides, or a reason does', () => {
  const p = project()
  assert.equal(p.run('agree', 'drawing', 'port').code, 2, 'without a proof it asks for a reason')
  p.settle()
  assert.equal(p.run('check').code, 0)
  p.put('src/draw.ts', 'draw(2)\n')
  const r = p.run('agree', 'drawing', 'app')
  assert.equal(r.code, 1)
  assert.match(r.said, /NOT NOTED/)
  assert.equal(p.run('check').code, 1, 'a proof that failed notes nothing')
  p.put('app/draw.swift', 'draw(2)\n')
  assert.equal(p.run('agree', 'drawing', 'app').code, 0)
  assert.match(p.run('check').said, /BEHIND {2}Drawing, Port/)
  assert.doesNotMatch(p.run('check').said, /Drawing, App/)
})

test('a change in the original leaves its copies behind, committed or not; a comment does not', () => {
  const p = project()
  p.settle()
  p.put('src/draw.ts', '// said in another way\n\n  draw(1)\n')
  assert.equal(p.run('check').code, 0)
  p.put('src/draw.ts', '// how it is drawn\ndraw(3)\n')
  assert.equal(p.run('check').code, 1)
  p.save()
  assert.equal(p.run('check').code, 1)
  const d = p.run('diff', 'drawing', 'port').said
  assert.match(d, /-draw\(1\)/)
  assert.match(d, /\+draw\(3\)/)
  p.put('src/draw.ts', '// how it is drawn\ndraw(1)\n')
  assert.equal(p.run('check').code, 0, 'taken back is in step again')
})

test('a copy changed by itself is said and does not stop anybody', () => {
  const p = project()
  p.settle()
  p.put('port/draw.cpp', 'draw(1); faster();\n')
  assert.equal(p.run('check').code, 0)
  assert.match(p.run('status').said, /changed by itself: port\/draw.cpp/)
})

test('new and deleted files of the original count', () => {
  const p = project({}, CONFIG.replace("['src/draw.ts']", "['src/*.ts', '!src/table.ts']"))
  p.settle()
  p.put('src/more.ts', 'more()\n')
  assert.match(p.run('check').said, /src\/more.ts/)
  rmSync(join(p.dir, 'src/more.ts'))
  assert.equal(p.run('check').code, 0)
})

test('a new file of the original that no twin speaks of is named', () => {
  const p = project(
    {},
    CONFIG.replace("name: 'Sample',", "name: 'Sample', whole: ['src/*.ts', '!src/table.ts'],"),
  )
  p.settle()
  assert.equal(p.run('check').code, 0)
  p.put('src/snow.ts', 'snow()\n')
  assert.match(p.run('status').said, /In no twin yet\n +src: snow.ts/)
  const r = p.run('check')
  assert.equal(r.code, 1)
  assert.match(r.said, /IN NO TWIN {2}src: snow.ts/)
})

test('the original can be read from another branch, now and at a time gone by', () => {
  const p = project()
  const then = p.settle()
  p.git('checkout', '-qb', 'main2')
  p.put('src/draw.ts', 'draw(9)\n')
  p.save()
  p.git('checkout', '-q', '-')
  assert.equal(p.run('check').code, 0)
  assert.match(p.run('status', '--source', 'main2').said, /BEHIND by \+1 -2 lines: src\/draw.ts/)
  assert.match(p.run('diff', 'drawing', 'port', '--source', 'main2').said, /\+draw\(9\)/)
  p.git('merge', '-q', 'main2')
  assert.equal(p.run('check').code, 1)
  assert.equal(p.run('agree', 'drawing', 'port', '--at', then, '--because', 'it was made from that').code, 0)
  assert.match(p.run('check').said, /Drawing, Port: BEHIND/, 'agreed with then is behind now')
  assert.equal(p.run('status', '--source', 'nowhere').code, 2)
})

test('files made by a program are made again by make, and noted', () => {
  const p = project()
  p.settle()
  p.put('src/table.ts', 'two\n')
  assert.match(p.run('check').said, /OLD {2}Table/)
  assert.equal(p.run('make', 'page').code, 0)
  assert.equal(p.text('app/table.txt'), 'two\n')
  assert.equal(p.run('check').code, 0)
  p.put('src/table.ts', 'three\n')
  assert.match(p.run('agree', 'drawing', 'app').said, /Table: made again/, 'a proof never looks at old ones')
  assert.equal(p.text('app/table.txt'), 'three\n')
})

test('make: in order, once, and again only for what a change reaches', () => {
  const p = project()
  p.settle()
  const r = p.run('make')
  assert.equal(r.code, 0)
  assert.match(r.said, /2 made; 1 left out: far/)
  assert.match(r.said, /the far kit/)
  assert.match(p.text('dist/app.txt'), /draw\(1\)[\s\S]*draw\(1\)/)
  assert.match(p.run('make').said, /0 made/)
  p.put('app/draw.swift', 'draw(1) // app\n')
  assert.match(p.run('status').said, /Page +up to date[\s\S]*App +BEHIND: app\/draw.swift/)
  assert.match(p.run('make').said, /1 made/)
  p.put('src/other.ts', 'draw(0)\n')
  assert.match(p.run('make').said, /2 made/, 'what the page is made of reaches the app too')
  assert.match(p.run('make', 'app', '--again').said, /1 made/)
  assert.match(p.run('make', 'page', '--again').said, /1 made/)
  assert.match(
    p.run('status').said,
    /App +BEHIND: Page was made again/,
    'the app still holds the page before',
  )
  assert.match(p.run('make').said, /as it is {2}Page[\s\S]*1 made/)
})

test('made in a hurry: another way to make it, not tried, and tried the next time', () => {
  const p = project(
    {},
    CONFIG.replace("gives: 'dist/page.txt',", `gives: 'dist/page.txt', quick: 'echo quick > "{out}"',`),
  )
  p.settle()
  assert.match(p.run('make', 'page', '--quick').said, /1 made/, 'it would not pass, and nobody asks')
  assert.equal(p.text('dist/page.txt'), 'quick\n')
  assert.match(p.run('status').said, /Page +up to date, not tried/)
  assert.match(p.run('make', 'page', '--quick').said, /0 made/)
  assert.match(p.run('make', 'page').said, /1 made/)
  assert.match(p.text('dist/page.txt'), /draw/)
  assert.doesNotMatch(p.run('status').said, /not tried/)
})

test('what fails or does not pass leaves the one before in place, and is told', () => {
  const p = project()
  p.settle()
  p.run('make')
  const before = p.text('dist/page.txt')
  p.put('src/draw.ts', 'nothing\n')
  const r = p.run('make')
  assert.equal(r.code, 1)
  assert.match(r.said, /DID NOT PASS {2}Page/)
  assert.match(r.said, /left out {2}App/)
  assert.equal(p.text('dist/page.txt'), before)
  assert.match(p.run('status').said, /Page +BEHIND/)
})

test('the one before is kept', () => {
  const p = project()
  p.settle()
  p.run('make')
  p.put('src/draw.ts', '// how it is drawn\ndraw(5)\n')
  p.run('make', 'page')
  const kept = readdirSync(join(p.dir, 'build/lockstep/before'), { recursive: true }).filter((f) =>
    f.endsWith('page.txt'),
  )
  assert.equal(kept.length, 1)
  assert.match(p.text(join('build/lockstep/before', kept[0])), /draw\(1\)/)
})

test('a file saved while a version is being made is noticed', () => {
  const p = project(
    {},
    CONFIG.replace('cat src/*.ts > "{out}"', 'cat src/*.ts > "{out}"; echo "draw(1) //" > src/late.ts'),
  )
  p.settle()
  assert.match(p.run('make', 'page').said, /changed while it was being made/)
  assert.match(p.run('status').said, /Page +BEHIND/)
})

test('what was made on another machine and copied over is used, not refused', () => {
  const p = project(
    {},
    CONFIG.replace(
      "app: { title: 'App', from: ['app/**'], after: 'page'",
      "app: { title: 'App', from: ['app/**'], after: 'far'",
    ).replace('cat "{page}"', 'cat "{far}"'),
  )
  p.settle()
  assert.match(p.run('make').said, /left out {2}Far[\s\S]*left out {2}App/)
  p.put('dist/far.txt', 'from over there\n')
  assert.match(p.run('status').said, /Far +brought from another machine/)
  assert.match(p.run('make').said, /brought {2}Far[\s\S]*made {2}App/)
  assert.match(p.text('dist/app.txt'), /from over there/)
  assert.match(p.run('make').said, /0 made/)
})

test('how much there is to carry over is said in lines', () => {
  const p = project()
  p.settle()
  p.put('src/draw.ts', '// how it is drawn\ndraw(2)\ndraw(3)\n')
  assert.match(
    p.run('status').said,
    /Drawing +App +BEHIND by \+2 -1 lines: src\/draw.ts/,
    'not saved in git yet',
  )
  p.save()
  assert.match(p.run('status').said, /BEHIND by \+2 -1 lines/)
  p.git('checkout', '-q', '-b', 'other')
  p.put('src/draw.ts', 'draw(9)\n')
  p.save()
  p.git('checkout', '-q', '-')
  assert.match(p.run('status', '--source', 'other').said, /BEHIND by \+1 -2 lines/)
})

test('mistakes in the words or the config are said, not guessed', () => {
  const p = project()
  for (const a of [
    ['make', 'nope'],
    ['agree', 'nope'],
    ['diff', 'drawing', 'nope'],
    ['nope'],
    ['status', '--nope'],
    ['remade', 'nope'],
  ])
    assert.equal(p.run(...a).code, 2, a.join(' '))
  p.put('lockstep.config.mjs', CONFIG.replace('src/draw.ts', 'src/gone.ts'))
  assert.match(p.run('status').said, /no file matches src\/gone.ts/)
  assert.ok(!existsSync(join(p.dir, 'lockstep.lock.json')))
})

test('a config in a folder below, with paths from the folder above', () => {
  const p = project()
  p.put(
    'port/lockstep.config.mjs',
    `export default { root: '..', twins: { drawing: { source: ['src/draw.ts'], copies: { port: { files: ['port/*.cpp'], proof: 'test -f draw.cpp' } } } } }\n`,
  )
  assert.equal(p.run('agree', 'drawing', '--config', 'port/lockstep.config.mjs').code, 0)
  assert.equal(p.run('check', '--config', 'port/lockstep.config.mjs').code, 0)
  assert.ok(existsSync(join(p.dir, 'port/lockstep.lock.json')))
})
