#!/usr/bin/env node
// One change, every version. Knows which versions of a project there are, how each is made, and which code
// is written more than once; says what a change leaves behind, and makes everything again.
// No packages. Needs Node 22 and git. The project describes itself in lockstep.config.mjs: see README.md.
import { spawn, spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, renameSync, rmSync } from 'node:fs'
import { createWriteStream, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, dirname, extname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HELP = `One change, every version.

  status [--source REF]            what is up to date and what a change has left behind
  diff TWIN [COPY] [--source REF]  what changed in the original since that copy last agreed with it
  agree TWIN [COPY]                run the copy's proof and, if it passes, note that both agree again
  agree TWIN [COPY] --because "…"  the same on your word, with your reason, where there is no proof
  remade NAME                      note that files made by a program are fresh (make does this by itself)
  make [VERSION…] [--again]        make every version that is behind, or the ones named; then try them
  check                            for scripts: exit 1 if a copy is behind or a made file is old

  --config FILE   default: lockstep.config.mjs, here or in a folder above
  --source REF    hold the copies against the original as it is in that branch or commit
  --at REF        with agree: the original as it was there, not as it is now
  --quick         with make: do not try what was made; the next make without it does`

class Fault extends Error {}
const no = (why) => {
  throw new Fault(why)
}
const list = (x) => (x === undefined ? [] : Array.isArray(x) ? x : [x])
const short = (id) => id.slice(0, 7)
const day = (iso) =>
  new Date(iso).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
const some = (names, n = 3) =>
  names.slice(0, n).join(', ') + (names.length > n ? ` and ${names.length - n} more` : '')

const folders = (paths) =>
  Map.groupBy(paths, dirname)
    .entries()
    .map(([dir, l]) => [dir, l.map((p) => basename(p))])

const colour = process.stdout.isTTY && !process.env.NO_COLOR
const paint = (n) => (s) => (colour ? `\x1b[${n}m${s}\x1b[0m` : s)
const [good, bad, warn, dim, bold] = [32, 31, 33, 2, 1].map(paint)

// ---------------------------------------------------------------- files, as git knows them

/** `a/**` is everything below a, `*` stays inside one folder, `!` in front takes away. */
export function matcher(globs) {
  const one = (glob) =>
    new RegExp(
      '^' +
        glob.replace(/[.+^$()|[\]\\]|\*\*\/|\*\*|\*|\?|\{[^}]*\}/g, (m) =>
          m === '**/'
            ? '(?:.*/)?'
            : m === '**'
              ? '.*'
              : m === '*'
                ? '[^/]*'
                : m === '?'
                  ? '[^/]'
                  : m[0] === '{'
                    ? `(?:${m
                        .slice(1, -1)
                        .split(',')
                        .map((w) => w.replace(/[.+^$()|[\]\\]/g, '\\$&'))
                        .join('|')})`
                    : `\\${m}`,
        ) +
        '$',
    )
  const take = globs.filter((g) => g[0] !== '!').map(one)
  const leave = globs.filter((g) => g[0] === '!').map((g) => one(g.slice(1)))
  return (path) => take.some((r) => r.test(path)) && !leave.some((r) => r.test(path))
}

class Files {
  constructor(root) {
    this.root = root
    this.now = null
    this.refs = new Map()
  }
  git(args, { input, raw, may } = {}) {
    const r = spawnSync('git', args, { cwd: this.root, input, maxBuffer: 1 << 30 })
    if (r.error) no(`git does not run: ${r.error.message}`)
    if (r.status !== 0) return may ? null : no(`git ${args[0]}: ${r.stderr.toString().trim()}`)
    return raw ? r.stdout : r.stdout.toString()
  }
  /** Path to content id for every file in the working copy that git does not ignore. A file that a sparse checkout left out counts as git has it. */
  current() {
    if (this.now) return this.now
    const all = new Map()
    for (const line of this.git(['ls-files', '-s', '-z', '--', '.']).split('\0')) {
      const m = /^\d+ ([0-9a-f]+) \d\t(.*)$/s.exec(line)
      if (m) all.set(m[2], m[1])
    }
    const changed = this.git(['diff-files', '--name-only', '--relative', '-z', '--', '.']).split('\0')
    const fresh = this.git(['ls-files', '-o', '-z', '--exclude-standard', '--', '.']).split('\0')
    const read = []
    for (const path of new Set([...changed, ...fresh])) {
      if (!path || /[\n\r]/.test(path)) continue
      if (!existsSync(join(this.root, path))) all.delete(path)
      else if (!realpathSync(join(this.root, path)).startsWith(this.root + sep)) continue
      else read.push(path)
    }
    if (read.length) {
      const args = ['hash-object', '--no-filters', '--stdin-paths']
      const ids = this.git(args, { input: read.join('\n') + '\n' }).trim()
      ids.split('\n').forEach((id, i) => all.set(read[i], id))
    }
    return (this.now = all)
  }
  at(ref) {
    if (!ref) return this.current()
    if (this.refs.has(ref)) return this.refs.get(ref)
    const all = new Map()
    for (const line of this.git(['ls-tree', '-r', '-z', ref, '--', '.']).split('\0')) {
      const m = /^\d+ blob ([0-9a-f]+)\t(.*)$/s.exec(line)
      if (m) all.set(m[2], m[1])
    }
    this.refs.set(ref, all)
    return all
  }
  /** The files these patterns mean, as { path: id }, in order. */
  pick(globs, ref) {
    const wanted = matcher(list(globs))
    return Object.fromEntries(
      [...this.at(ref)].filter(([p]) => wanted(p)).sort(([a], [b]) => (a < b ? -1 : 1)),
    )
  }
  text(id, path, ref) {
    const here = join(this.root, path)
    if (!ref && existsSync(here) && this.current().get(path) === id) return readFileSync(here, 'utf8')
    return this.git(['cat-file', 'blob', id], { may: true })
  }
  /** How many lines differ between two states of a file, as [new, gone]. A file that came or went counts whole. */
  size({ path, was, is }, ref) {
    const count = (id, r) => (id ? (this.text(id, path, r) ?? '').split('\n').length - 1 : 0)
    if (!was || !is) return [count(is, ref), count(was, 'old')]
    // the working copy may hold what git has not stored yet, so it is compared as a file
    const stored = this.git(['cat-file', '-e', is], { may: true }) !== null
    const args = ['diff', '--numstat', was, ...(stored ? [is] : ['--', path])]
    const m = /^(\d+)\t(\d+)/.exec(this.git(args, { may: true }) ?? '')
    return m ? [+m[1], +m[2]] : [0, 0]
  }
  forget() {
    this.now = null
  }
  commit(ref = 'HEAD') {
    return this.git(['rev-parse', '--verify', '-q', `${ref}^{commit}`], { may: true })?.trim() ?? ''
  }
  dirty() {
    return this.git(['status', '--porcelain', '--', '.']).trim() !== ''
  }
}

const SLASHES = new Set(
  '.c .cc .cpp .h .hpp .inl .m .mm .metal .glsl .hlsl .swift .java .kt .js .mjs .ts .tsx'.split(' '),
)
const HASHES = new Set('.py .sh .yml .yaml .cmake'.split(' '))
/** Code without empty lines, spaces at the ends and lines that are only a comment: a change in those asks nothing of a copy. A comment behind code counts as code. */
export function bones(text, path) {
  const kind = extname(path)
  const mark = SLASHES.has(kind) ? '//' : HASHES.has(kind) ? '#' : null
  if (!mark) return text
  return text
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l && !(l.startsWith(mark) && !l.startsWith('#!')))
    .join('\n')
}

const digest = (x) => createHash('sha256').update(JSON.stringify(x)).digest('hex').slice(0, 16)

/** What differs between two { path: id }: files whose code changed, came or went. */
function changes(files, was, is, ref) {
  const out = []
  for (const path of new Set([...Object.keys(was), ...Object.keys(is)])) {
    if (was[path] === is[path]) continue
    if (was[path] && is[path]) {
      const [a, b] = [files.text(was[path], path, 'old'), files.text(is[path], path, ref)]
      if (a !== null && b !== null && bones(a, path) === bones(b, path)) continue
    }
    out.push({ path, was: was[path], is: is[path] })
  }
  return out
}

// ---------------------------------------------------------------- the project

export class Project {
  static async open(file) {
    if (!existsSync(file)) no(`there is no ${file}`)
    return new Project(realpathSync(file), (await import(pathToFileURL(resolve(file)).href)).default)
  }
  constructor(file, config) {
    this.here = dirname(file)
    this.config = config
    this.root = realpathSync(resolve(this.here, config.root ?? '.'))
    this.files = new Files(this.root)
    this.lockFile = join(this.here, 'lockstep.lock.json')
    this.out = resolve(this.here, config.out ?? 'build/lockstep')
    this.bookFile = join(this.out, 'made.json')
    this.lock = this.read(this.lockFile, { twins: {}, made: {} })
    this.book = this.read(this.bookFile, {})
    this.twins = config.twins ?? {}
    this.made = config.made ?? {}
    this.versions = config.versions ?? {}
    for (const [name, v] of Object.entries(this.versions))
      for (const n of list(v.after))
        if (!this.versions[n]) no(`${name} comes after ${n}, which is no version`)
  }
  read(file, otherwise) {
    if (!existsSync(file)) return otherwise
    try {
      return JSON.parse(readFileSync(file, 'utf8'))
    } catch {
      return no(`${file} is damaged: take it back from git`)
    }
  }
  write(file, data) {
    mkdirSync(dirname(file), { recursive: true })
    writeFileSync(`${file}.new`, JSON.stringify(data, null, 2) + '\n')
    renameSync(`${file}.new`, file)
  }
  pick(globs, ref, what) {
    const got = this.files.pick(globs, ref)
    if (!Object.keys(got).length)
      no(`${what}: no file matches ${list(globs).join(' ')}${ref ? ` in ${ref}` : ''}`)
    return got
  }

  // ---- code that is written more than once

  copies(ref) {
    return Object.entries(this.twins).flatMap(([twin, t]) => {
      const source = ref ? this.files.pick(t.source, ref) : this.pick(t.source, null, twin)
      return Object.entries(t.copies).map(([copy, c]) => {
        const own = this.pick(c.files, null, `${twin}, ${copy}`)
        const was = this.lock.twins[twin]?.[copy]
        const base = { twin, copy, title: t.title ?? twin, name: c.title ?? copy, source, own, was, c }
        if (!was) return { ...base, state: 'never', behind: [], touched: [] }
        const behind = changes(this.files, was.source, source, ref)
        const touched = changes(this.files, was.copy, own)
        return {
          ...base,
          behind,
          touched,
          state: behind.length ? 'behind' : touched.length ? 'touched' : 'same',
        }
      })
    })
  }
  /** Files of the original that belong to no twin: somebody added them, and nobody has said yet who else needs them. */
  strays(ref) {
    const known = Object.values(this.twins).map((t) => matcher(list(t.source)))
    return Object.keys(this.files.pick(this.config.whole ?? [], ref)).filter((p) => !known.some((k) => k(p)))
  }
  named(twin, copy) {
    const t = this.twins[twin] ?? no(`there is no twin ${twin ?? ''}: ${Object.keys(this.twins).join(', ')}`)
    if (copy && !t.copies[copy]) no(`${twin} has no copy ${copy}: ${Object.keys(t.copies).join(', ')}`)
    return (q) => q.twin === twin && (!copy || q.copy === copy)
  }
  async agree(twin, copy, { because, at } = {}) {
    const chosen = this.named(twin, copy)
    // a copy may lean on files a program writes: the proof is only fair if they are fresh
    if (!because && !(await this.remake())) return false
    const wanted = this.copies(at).filter(chosen)
    let failed = 0
    for (const q of wanted) {
      const label = `${q.title}, ${q.name}`
      const proof = !because && q.c.proof
      if (!because && !proof) no(`${label} has no proof: say why they agree with --because "…"`)
      if (proof && !(await this.run(proof, `proof-${twin}-${q.copy}`)).ok) {
        console.log(`${bad('NOT NOTED')}  ${label}: the proof did not pass`)
        failed++
        continue
      }
      this.lock.twins[twin] = {
        ...this.lock.twins[twin],
        [q.copy]: {
          on: new Date().toISOString(),
          at: short(this.files.commit(at)),
          ...(because ? { because } : { proof }),
          source: q.source,
          copy: q.own,
        },
      }
      this.write(this.lockFile, this.lock)
      console.log(`${good('noted')}  ${label}: ${because ? 'on your word' : 'the proof passed'}`)
    }
    return !failed
  }
  diff(twin, copy, ref) {
    const dir = mkdtempSync(join(tmpdir(), 'lockstep-'))
    try {
      for (const q of this.copies(ref).filter(this.named(twin, copy))) {
        if (!q.was) {
          console.log(
            `${q.title}, ${q.name}: never compared. The original: ${Object.keys(q.source).join(', ')}`,
          )
          continue
        }
        const to = Object.keys(q.own)
        console.log(bold(`${q.title}: to be carried over to ${q.name} (${some(to, 6)})`))
        if (q.c.how) console.log(dim(q.c.how))
        if (!q.behind.length) console.log(good('nothing: they agree'))
        for (const f of q.behind) {
          const sides = [f.was, f.is].map((id, i) => {
            const text = id ? this.files.text(id, f.path, i ? ref : 'old') : ''
            const name = join(dir, i ? 'now' : 'then', f.path)
            mkdirSync(dirname(name), { recursive: true })
            writeFileSync(name, text ?? '')
            if (text === null)
              console.log(warn(`${f.path}: git no longer has the text of then; all of it is shown`))
            return relative(dir, name)
          })
          const args = [
            'diff',
            '--no-index',
            '--no-prefix',
            '-U2',
            colour ? '--color' : '--no-color',
            ...sides,
          ]
          console.log(spawnSync('git', args, { cwd: dir, encoding: 'utf8', maxBuffer: 1 << 28 }).stdout)
        }
      }
    } finally {
      rmSync(dir, { recursive: true })
    }
  }

  // ---- files that a program writes and git keeps

  products() {
    return Object.entries(this.made).map(([name, m]) => {
      const from = this.pick(m.from, null, name)
      const own = this.pick(m.gives, null, name)
      const was = this.lock.made[name]
      const behind = was ? changes(this.files, was.from, from) : []
      const touched = was ? changes(this.files, was.gives, own) : []
      const state = !was ? 'never' : behind.length ? 'behind' : touched.length ? 'touched' : 'same'
      return { name, title: m.title ?? name, m, from, own, behind, touched, state }
    })
  }
  remade(name) {
    const q = this.products().find((p) => p.name === name)
    if (!q) no(`nothing here is called ${name ?? ''}: ${Object.keys(this.made).join(', ')}`)
    this.lock.made[name] = { on: new Date().toISOString(), from: q.from, gives: q.own }
    this.write(this.lockFile, this.lock)
  }
  async remake() {
    for (const q of this.products()) {
      if (q.state === 'same' || !q.m.by) continue
      console.log(`${q.title}: made again (${q.m.by})`)
      if (!(await this.run(q.m.by, `made-${q.name}`)).ok) return false
      this.files.forget()
      this.remade(q.name)
    }
    return true
  }

  // ---- the versions

  /** Everything a version is made of: its files, its commands, and the same for what it is made from. */
  inputs(name) {
    const v = this.versions[name]
    const files = this.pick(v.from, null, name)
    const before = list(v.after).map((n) => this.inputs(n))
    const all = Object.assign({}, ...before.map((b) => b.files), files)
    return { files: all, id: digest([all, before.map((b) => b.id), v.make, v.quick, v.env, this.config.env]) }
  }
  gives(name) {
    return resolve(this.here, this.versions[name].gives)
  }
  state(name) {
    const was = this.book[name]
    const is = this.inputs(name)
    const missing = this.missing(name)
    const there = existsSync(this.gives(name))
    // it cannot be made here, but somebody has put it here: made on another machine and copied over
    if (!was && there && missing.length) return { name, state: 'brought', is, was, behind: [], missing }
    if (!was || !there) return { name, state: 'never', is, was, behind: [], missing }
    // made from another one: if that was made anew, even from the same files, this one still holds the old
    const older = list(this.versions[name].after).filter((n) => was.after?.[n] !== this.book[n]?.on)
    if (was.id === is.id)
      return {
        name,
        state: was.moved || older.length ? 'behind' : 'same',
        is,
        was,
        behind: [],
        older,
        missing,
      }
    const all = [...new Set([...Object.keys(was.files), ...Object.keys(is.files)])]
    return {
      name,
      state: 'behind',
      is,
      was,
      behind: all.filter((p) => was.files[p] !== is.files[p]),
      older,
      missing,
    }
  }
  /** What this machine lacks for a version, in words. */
  missing(name) {
    return list(this.versions[name].needs).flatMap((n) => {
      const need = typeof n === 'string' ? { command: n } : n
      if (need.on && !list(need.on).includes(process.platform))
        return [need.help ?? `it is made on ${need.on}`]
      if (need.file && !existsSync(resolve(this.here, this.fill(need.file)))) return [need.help ?? need.file]
      if (need.env && !process.env[need.env]) return [need.help ?? `${need.env} is not set`]
      if (need.command && !this.has(need.command)) return [need.help ?? need.command]
      return []
    })
  }
  has(command) {
    const [ask, args] =
      process.platform === 'win32' ? ['where', [command]] : ['sh', ['-c', `command -v "${command}"`]]
    return spawnSync(ask, args, { env: this.env(), stdio: 'ignore' }).status === 0
  }
  /** {out}: where this version goes. {NAME}: where version NAME lies. {stamp}: time and commit of this run. */
  fill(text, more = {}) {
    return text.replace(
      /\{([\w-]+)\}/g,
      (all, key) => more[key] ?? (this.versions[key] ? this.gives(key) : all),
    )
  }
  env(more = {}) {
    const own = Object.entries(this.config.env ?? {}).map(([k, v]) => [k, process.env[k] ?? this.fill(v)])
    return { ...process.env, ...Object.fromEntries(own), ...more }
  }
  /** Runs commands one after the other in the config's folder; what they say goes to a file and, if one fails, its end to the screen. */
  async run(commands, name, { words = {}, env = {} } = {}) {
    const log = join(this.out, 'logs', `${name}.txt`)
    mkdirSync(dirname(log), { recursive: true })
    const to = createWriteStream(log)
    const began = Date.now()
    let tail = ''
    let ok = true
    for (const c of list(commands)) {
      const line = this.fill(c, words)
      to.write(`$ ${line}\n`)
      const code = await new Promise((done) => {
        const p = spawn(line, {
          shell: true,
          cwd: this.here,
          env: this.env(env),
          stdio: ['ignore', 'pipe', 'pipe'],
        })
        for (const s of [p.stdout, p.stderr])
          s.on('data', (d) => {
            to.write(d)
            tail = (tail + d).slice(-3000)
          })
        p.on('error', (e) => {
          tail += e.message
          done(1)
        })
        p.on('close', done)
      })
      if (code !== 0) {
        ok = false
        console.log(`${bad('FAILED')}  ${line}\n${tail.trim()}\n${dim(`all of it: ${log}`)}`)
        break
      }
    }
    await new Promise((done) => to.end(done))
    const last = tail.trim().split('\n').at(-1) ?? ''
    return { ok, seconds: Math.round((Date.now() - began) / 1000), last, log }
  }
  order(names) {
    const out = []
    const add = (n, path = []) => {
      if (!this.versions[n]) no(`there is no version ${n}: ${Object.keys(this.versions).join(', ')}`)
      if (path.includes(n)) no(`${[...path, n].join(' after ')}: that goes in a circle`)
      for (const b of list(this.versions[n].after)) add(b, [...path, n])
      if (!out.includes(n)) out.push(n)
    }
    names.forEach((n) => add(n))
    return out
  }
  stamp() {
    const d = new Date()
    const two = (n) => String(n).padStart(2, '0')
    const date = `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}-${two(d.getHours())}${two(d.getMinutes())}`
    return `${date}-${short(this.files.commit()) || 'none'}${this.files.dirty() ? '-changed' : ''}`
  }

  /** Makes what is behind. A version that fails leaves the one before where it was, and the others go on. */
  async make(names, { again = false, quick = false } = {}) {
    const asked = names.length
      ? names
      : Object.keys(this.versions).filter((n) => !this.versions[n].onlyWhenAsked)
    const order = this.order(asked)
    if (!(await this.remake())) return { failed: ['made files'], made: [], left: [] }
    const late = this.copies().filter((q) => q.state === 'behind' || q.state === 'never')
    for (const q of late)
      console.log(`${warn('BEHIND')}  ${q.title}: ${q.name}. ${dim(`diff ${q.twin} ${q.copy}`)}`)
    const stamp = this.stamp()
    const [made, failed, left] = [[], [], []]
    const jobs = new Map()
    const lanes = Math.max(1, this.config.atOnce ?? 1)
    const waiting = []
    let free = lanes
    const turn = async (work) => {
      if (free > 0) free--
      else await new Promise((go) => waiting.push(go))
      try {
        return await work()
      } finally {
        const next = waiting.shift()
        if (next) next()
        else free++
      }
    }
    for (const name of order) {
      const job = (async () => {
        const before = await Promise.all(list(this.versions[name].after).map((n) => jobs.get(n)))
        const title = this.versions[name].title ?? name
        if (before.includes('failed') || before.includes('left')) {
          console.log(`${warn('left out')}  ${title}: what it is made from is not there`)
          left.push(name)
          return 'left'
        }
        const s = this.state(name)
        if (s.state === 'brought') {
          console.log(`${dim('brought')}  ${title}: from another machine, not looked into`)
          return 'same'
        }
        const wanted = again && (names.length ? names.includes(name) : true)
        if (s.state === 'same' && !wanted && (quick || !s.was.quick)) {
          console.log(`${dim('as it is')}  ${title}`)
          return 'same'
        }
        if (s.missing.length) {
          console.log(`${warn('left out')}  ${title}: ${s.missing.join('; ')}`)
          left.push(name)
          return 'left'
        }
        const ok = await turn(() => this.one(name, s.is, { stamp, quick }))
        ;(ok ? made : failed).push(name)
        return ok ? 'made' : 'failed'
      })()
      jobs.set(name, job)
    }
    await Promise.all(jobs.values())
    return { made, failed, left }
  }
  async one(name, is, { stamp, quick }) {
    const v = this.versions[name]
    const to = this.gives(name)
    const title = v.title ?? name
    const commands = list((quick && v.quick) || v.make)
    const staged = commands.some((c) => c.includes('{out}'))
    const next = staged ? join(this.out, 'next', `${stamp}-${process.pid}`, name, basename(to)) : to
    if (staged) mkdirSync(dirname(next), { recursive: true })
    const how = { words: { out: next, stamp, folder: dirname(next) }, env: v.env }
    const made = await this.run(commands, `make-${name}`, how)
    if (!made.ok) return false
    if (!existsSync(next)) {
      console.log(`${bad('FAILED')}  ${title}: nothing came out at ${next}`)
      return false
    }
    const tried = quick || !v.try ? null : await this.run(v.try, `try-${name}`, how)
    if (tried && !tried.ok) {
      const where = staged
        ? `the one before stays in place, this one lies in ${next}`
        : 'it is made again next time'
      console.log(`${bad('DID NOT PASS')}  ${title}: ${where}`)
      return false
    }
    if (staged) {
      if (existsSync(to)) {
        const old = join(this.out, 'before', this.book[name]?.stamp ?? 'unknown', name)
        let place = old
        for (let i = 2; existsSync(place); i++) place = `${old}-${i}`
        mkdirSync(place, { recursive: true })
        renameSync(to, join(place, basename(to)))
      }
      mkdirSync(dirname(to), { recursive: true })
      renameSync(next, to)
    }
    // somebody may have saved a file while this ran: then nobody knows which one is inside
    this.files.forget()
    const moved = this.inputs(name).id !== is.id
    const after = Object.fromEntries(list(v.after).map((n) => [n, this.book[n]?.on]))
    this.book[name] = {
      stamp,
      on: new Date().toISOString(),
      id: is.id,
      after,
      files: is.files,
      tried: !!tried,
    }
    if (quick && (v.try || v.quick)) this.book[name].quick = true
    if (moved) this.book[name].moved = true
    this.write(this.bookFile, this.book)
    const time = `${made.seconds} s${tried ? `, tried in ${tried.seconds} s` : ''}`
    console.log(`${good('made')}  ${title}: ${relative(process.cwd(), to) || to} ${dim(`(${time})`)}`)
    if (moved) console.log(warn(`      a file changed while it was being made: make it once more`))
    return true
  }

  // ---- what there is to say

  status(ref) {
    const head = `${this.files.commit() ? short(this.files.commit()) : 'no commit'}${this.files.dirty() ? ' with changes' : ''}`
    console.log(
      bold(this.config.name ?? basename(this.here)) + dim(`  ${head}${ref ? `, original from ${ref}` : ''}`),
    )
    const wide = (rows) => Math.max(...rows.map((r) => r.length)) + 2
    if (Object.keys(this.versions).length) {
      console.log(`\nVERSIONS`)
      const pad = wide(Object.entries(this.versions).map(([n, v]) => v.title ?? n))
      for (const [name, v] of Object.entries(this.versions)) {
        const s = this.state(name)
        const when = s.was ? dim(`${day(s.was.on)}  ${s.was.stamp.split('-').slice(4).join('-')}`) : ''
        const newer = s.older?.map((n) => this.versions[n].title ?? n).join(', ')
        const why = s.behind.length
          ? `: ${some(s.behind)}`
          : s.was?.moved
            ? ': files changed while it was made'
            : newer
              ? `: ${newer} was made again`
              : ''
        const fine = s.was?.quick ? warn('up to date, not tried') : good('up to date')
        const words = {
          same: fine,
          never: warn('not made here'),
          brought: good('brought from another machine'),
        }
        const word = words[s.state] ?? warn('BEHIND') + why
        const lacks =
          s.state !== 'same' && s.missing.length
            ? dim(`  (cannot be made here: ${s.missing.join('; ')})`)
            : ''
        console.log(`  ${(v.title ?? name).padEnd(pad)}${word}  ${when}${lacks}`)
      }
    }
    const copies = this.copies(ref)
    if (copies.length) {
      console.log(`\nWRITTEN MORE THAN ONCE`)
      const pad = wide(copies.map((q) => q.title))
      const pad2 = wide(copies.map((q) => q.name))
      let last = ''
      for (const q of copies) {
        console.log(
          `  ${(q.title === last ? '' : q.title).padEnd(pad)}${q.name.padEnd(pad2)}${this.word(q, ref)}`,
        )
        last = q.title
      }
      const strays = this.strays(ref)
      if (strays.length) console.log(`\n  ${warn('In no twin yet')}`)
      for (const [dir, names] of folders(strays)) console.log(`    ${dir}: ${names.join(', ')}`)
    }
    const products = this.products()
    if (products.length) {
      console.log(`\nWRITTEN BY PROGRAMS`)
      const pad = wide(products.map((q) => q.title))
      for (const q of products) console.log(`  ${q.title.padEnd(pad)}${this.word(q)}`)
    }
  }
  word(q, ref) {
    const paths = (l) => some(l.map((f) => f.path))
    if (q.state === 'same')
      return good(q.copy ? 'in step' : 'up to date') + (q.was ? dim(`  since ${day(q.was.on)}`) : '')
    if (q.state === 'never') return warn(q.copy ? 'never compared' : 'never noted')
    if (q.state === 'touched') return warn(`changed by itself: ${paths(q.touched)}`)
    const lines = q.behind
      .map((f) => this.files.size(f, ref))
      .reduce((a, b) => [a[0] + b[0], a[1] + b[1]], [0, 0])
    const what = `BEHIND by +${lines[0]} -${lines[1]} lines: ${paths(q.behind)}`
    if (q.copy) return bad(what) + dim(`  diff ${q.twin} ${q.copy}`)
    return (q.m.soft ? warn : bad)(what) + dim(`  ${q.m.help ?? q.m.by ?? ''}`)
  }
  check() {
    const late = this.copies().filter((q) => q.state === 'behind' || q.state === 'never')
    const old = this.products().filter((q) => q.state !== 'same')
    for (const q of late) console.log(`${bad('BEHIND')}  ${q.title}, ${q.name}: ${this.word(q)}`)
    for (const q of old) console.log(`${(q.m.soft ? warn : bad)('OLD')}  ${q.title}: ${this.word(q)}`)
    const strays = this.strays()
    for (const [dir, names] of folders(strays))
      console.log(`${bad('IN NO TWIN')}  ${dir}: ${names.join(', ')}`)
    const ok = !late.length && !strays.length && !old.some((q) => !q.m.soft)
    console.log(
      ok
        ? good('Every copy is in step.')
        : bad('Not in step yet. "status" shows everything, "diff" what to carry over.'),
    )
    return ok
  }
}

// ---------------------------------------------------------------- the command line

function above(from) {
  for (let dir = resolve(from); ; dir = dirname(dir)) {
    const file = join(dir, 'lockstep.config.mjs')
    if (existsSync(file)) return file
    if (dir === dirname(dir)) no('there is no lockstep.config.mjs here or in a folder above')
  }
}

export async function main(argv) {
  const [words, options] = [[], {}]
  const takes = new Set(['config', 'source', 'at', 'because'])
  const knows = new Set([...takes, 'again', 'quick', 'help'])
  for (let i = 0; i < argv.length; i++) {
    const m = /^--([\w-]+)(?:=(.*))?$/s.exec(argv[i])
    if (!m) words.push(argv[i])
    else if (!knows.has(m[1])) no(`--${m[1]} is not known\n\n${HELP}`)
    else if (takes.has(m[1])) options[m[1]] = m[2] ?? argv[++i] ?? no(`--${m[1]} needs a word behind it`)
    else options[m[1]] = true
  }
  const [what = 'status', ...rest] = words
  if (options.help || what === 'help') return console.log(HELP) ?? 0
  const project = await Project.open(options.config ? resolve(options.config) : above(process.cwd()))
  for (const ref of [options.source, options.at])
    if (ref && !project.files.commit(ref)) no(`git knows no ${ref}`)
  if (what === 'status') return project.status(options.source) ?? 0
  if (what === 'diff') return project.diff(rest[0], rest[1], options.source) ?? 0
  if (what === 'agree') return (await project.agree(rest[0], rest[1], options)) ? 0 : 1
  if (what === 'remade') return project.remade(rest[0]) ?? 0
  if (what === 'check') return project.check() ? 0 : 1
  if (what === 'make') {
    const { made, failed, left } = await project.make(rest, options)
    const say = [`${made.length} made`]
    if (left.length) say.push(`${left.length} left out: ${left.join(', ')}`)
    if (failed.length) say.push(`${failed.length} FAILED: ${failed.join(', ')}`)
    console.log(`\n${say.join('; ')}`)
    return failed.length ? 1 : 0
  }
  return no(`${what} is not known\n\n${HELP}`)
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url))
  main(process.argv.slice(2)).then(
    (code) => (process.exitCode = code),
    (e) => {
      console.error(e instanceof Fault ? e.message : e)
      process.exitCode = 2
    },
  )
