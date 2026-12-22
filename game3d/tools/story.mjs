// Copies the first story out of the TypeScript source into its pack, word for word.
//   node game3d/tools/story.mjs          writes packs/marlow/story.json and phone/waveforms.json
//   node game3d/tools/story.mjs --art    also copies its pictures and clips, and the phone's own fonts
// pack.json, evidence.json and phone/phone.json are written by hand and never touched here.
// Nothing here is story text. If a line needs changing, change it in src/ and run this again.
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { tsImport } from 'tsx/esm/api'

const game = join(dirname(fileURLToPath(import.meta.url)), '..')
const root = join(game, '..')
const pack = join(game, 'packs/marlow')
const load = (path) => tsImport(join(root, path), import.meta.url)
const read = (path) => readFileSync(join(root, path), 'utf8')

// Some lines live beside the screens that show them. Lift the literal itself so nothing is retyped.
function literal(path, name) {
  const text = read(path)
  const start = text.search(new RegExp('^const ' + name + '\\b', 'm'))
  if (start < 0) throw new Error(name + ' is not in ' + path)
  const open = text.slice(start).search(/= [[{]/) + start + 2
  let depth = 0
  let quote = ''
  for (let i = open; i < text.length; i++) {
    const ch = text[i]
    if (quote) {
      if (ch === '\\') i++
      else if (ch === quote) quote = ''
    } else if (ch === "'" || ch === '"' || ch === '`') quote = ch
    else if (ch === '/' && text[i + 1] === '/') i = text.indexOf('\n', i)
    else if ('[{'.includes(ch)) depth++
    else if (']}'.includes(ch) && --depth === 0) return new Function('return ' + text.slice(open, i + 1))()
  }
  throw new Error(name + ' never closes in ' + path)
}

const { story, nightShift } = await load('src/story/index.ts')
const { closure, drift, suspicion } = await load('src/story/lastReceipt.ts')
const { correction } = await load('src/game/casework.ts')

const accusation = read('src/shell/Accusation.tsx')
const quote = accusation.match(/“Found this in my coat[^”]*”/)?.[0].replace(/\s+/g, ' ')
if (!quote) throw new Error('The receipt letter has moved.')
const between = (text, from, to) => {
  const start = text.search(from)
  if (start < 0) throw new Error('Missing: ' + from)
  const after = start + text.match(from)[0].length
  return text.slice(after, text.indexOf(to, after)).replace(/\s+/g, ' ').trim()
}

const directions = literal('src/game/casework.ts', 'prompts')
const mine = new Set(story.questions.map((q) => q.solutions[0][0]))
const waves = JSON.parse(read('src/waveforms.json'))
const clips = ['take', 'ovation', 'rain', 'van']

const out = {
  ...story,
  items: story.items.map((item) => ({ unlock: 0, ...item })),
  suspicion,
  receipt: {
    ...closure,
    drift,
    letter: quote,
    unset: between(accusation, /adjust !== drift\) \{\s+cue\('miss'\)\s+fail\(\s+'/, "'"),
    help: [
      between(accusation, /help === 1\s+\? '/, "'"),
      between(accusation, /that many minutes\.'\s+: '/, "'"),
    ],
  },
  casework: {
    directions: Object.fromEntries(
      Object.entries(directions)
        .filter(([id]) => mine.has(id))
        .map(([id, d]) => [id, { distractions: {}, ...d }]),
    ),
    fallback: correction({ solutions: [['?']] }, []).reason,
  },
  leads: literal('src/shell/Theory.tsx', 'leads'),
  bios: Object.fromEntries(
    Object.entries(literal('src/shell/Guide.tsx', 'bios')).map(([id, [text, record]]) => [id, { text, record }]),
  ),
  nightShift,
  splice: literal('src/game/Reconstruction.tsx', 'clips').map(([speaker, words, original]) => ({
    speaker,
    words,
    ...(original && { original }),
  })),
  staff: literal('src/game/Records.tsx', 'staff').map(([id, name, job]) => ({ id, name, job })),
  keys: literal('src/game/Records.tsx', 'tags').map(({ id, answer }) => ({ id, answer })),
  faces: literal('src/game/Records.tsx', 'faces').map(([id, name, look]) => ({ id, name, look })),
  poses: literal('src/game/Records.tsx', 'poses'),
}
mkdirSync(join(pack, 'phone'), { recursive: true })
writeFileSync(join(pack, 'story.json'), JSON.stringify(out, null, 1) + '\n')
writeFileSync(join(pack, 'phone/waveforms.json'), JSON.stringify(Object.fromEntries(clips.map((id) => [id, waves[id]]))) + '\n')
console.log(out.items.length + ' records, ' + out.questions.length + ' questions')

if (process.argv.includes('--art')) {
  const to = join(pack, 'phone')
  const shared = join(game, 'Phone/PhoneAssets')
  mkdirSync(shared, { recursive: true })
  const used = new Set(['booth', 'marquee', 'house', 'curtain', 'locket', 'birthday'])
  for (const item of story.items) if (item.image) used.add(item.image)
  for (const person of story.people) if (person.avatar) used.add(person.avatar)
  for (const name of used) {
    const args = ['-s', 'format', 'heic', '-s', 'formatOptions', '80']
    // We never show Ruth's face. Her picture is what is beside it: silver hair, a gold hoop, a red curtain.
    if (name === 'ruth') args.push('--cropToHeightWidth', '372', '372', '--cropOffset', '304', '818')
    execFileSync('sips', [...args, join(root, 'assets', name + '.png'), '--out', join(to, name + '.heic')], { stdio: 'ignore' })
  }
  for (const id of clips) copyFileSync(join(root, 'assets', id + '.mp3'), join(to, id + '.mp3'))
  const fonts = join(root, 'node_modules/@expo-google-fonts/instrument-serif')
  copyFileSync(join(fonts, '400Regular/InstrumentSerif_400Regular.ttf'), join(shared, 'InstrumentSerif-Regular.ttf'))
  copyFileSync(join(fonts, '400Regular_Italic/InstrumentSerif_400Regular_Italic.ttf'), join(shared, 'InstrumentSerif-Italic.ttf'))
  copyFileSync(join(fonts, 'LICENSE_FONT'), join(shared, 'InstrumentSerif-LICENSE.txt'))
  console.log(used.size + ' pictures, ' + clips.length + ' clips')
}
