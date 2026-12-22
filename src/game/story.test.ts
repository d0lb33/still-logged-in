import { correction, partitionPins } from './casework'
import assert from 'node:assert/strict'
import test from 'node:test'
import { story } from '../story'
import { newGame, required, restore, step, type GameState } from './engine'

const { items, people, suspects, culprit, questions, endings } = story

test('the episode has an unambiguous cast and readable, reachable records', () => {
  const cast = new Set(people.map((person) => person.id))
  assert.equal(cast.size, people.length)
  assert.ok(cast.has(story.owner))
  assert.ok(suspects.includes(culprit))
  for (const id of suspects) {
    assert.ok(cast.has(id), id)
    if (id !== culprit) assert.ok(story.rebuttals[id]?.trim(), id)
  }
  assert.equal(new Set(items.map((item) => item.id)).size, items.length)
  for (const item of items) {
    const unlock = item.unlock ?? 0
    assert.ok(Number.isInteger(unlock) && unlock >= 0 && unlock <= questions.length, item.id)
    assert.ok(item.body?.trim() || item.image || item.lines?.length, item.id)
    assert.ok((item.label || item.title).trim(), item.id)
  }
})

test('the final hint always names a complete set of evidence as it appears on the phone', () => {
  for (const q of questions) {
    const hint = q.hints[q.hints.length - 1]
    assert.ok(
      q.solutions.some((set) =>
        set.every((id) => {
          const item = items.find((i) => i.id === id)
          return item && hint?.includes(item.title)
        }),
      ),
      q.title,
    )
  }
})

test('every deduction can be made on the phone, including alternate evidence pairs, after a reload at each step', () => {
  const reload = (s: GameState) => {
    const loaded = restore(story, JSON.stringify(s))
    assert.deepEqual(loaded, s)
    return loaded
  }
  let state = step(story, newGame(), { type: 'start' })
  assert.ok(questions.length)
  for (const [index, q] of questions.entries()) {
    assert.equal(state.solved, index)
    assert.ok(q.hints.length && q.hints.every((h) => h.trim()), q.title)
    assert.ok(q.solutions.length && required(q) > 0, q.title)
    const start = state
    for (const solution of q.solutions) {
      assert.equal(solution.length, required(q), q.title)
      assert.equal(new Set(solution).size, required(q), q.title)
      state = start
      for (const id of solution) {
        const item = items.find((i) => i.id === id)
        assert.ok(item && (item.unlock ?? 0) <= state.solved, q.title + ' needs ' + id)
        state = step(story, state, { type: 'read', id })
        if (!state.pins.includes(id)) state = step(story, state, { type: 'pin', id })
        state = reload(state)
      }
      for (const id of [...solution].reverse()) {
        state = reload(step(story, state, { type: 'select', id }))
      }
      state = reload(step(story, state, { type: 'check' }))
      assert.ok(state.revealing, q.title)
      assert.equal(state.reconstructing, Boolean(q.reconstruction))
      if (q.reconstruction) {
        assert.equal(step(story, state, { type: 'continue' }), state)
        state = reload(step(story, state, { type: 'reconstructed' }))
        assert.equal(state.reconstructing, false)
      }
      state = reload(step(story, state, { type: 'continue' }))
      assert.equal(state.solved, index + 1, q.title)
    }
  }
  assert.ok(endings.length > 0)
  for (const [index, ending] of endings.entries()) {
    assert.ok(ending.paragraphs.length)
    assert.equal(reload(step(story, state, { type: 'finish', index })).ending, index)
  }
})

test('each highlighted passage is present verbatim in its cited record', () => {
  for (const q of questions) {
    assert.ok(q.excerpts, q.title)
    assert.deepEqual(new Set(Object.keys(q.excerpts)), new Set(q.solutions.flat()), q.title)
    for (const [id, excerpt] of Object.entries(q.excerpts)) {
      const item = items.find((entry) => entry.id === id)!
      const text = [item.body, ...(item.lines ?? []).map((line) => line.text)].join('\n')
      assert.ok(text.includes(excerpt), id + ' needs ' + excerpt)
    }
  }
})

test('wrong matches keep valid leads, including alternate clips, without revealing unearned answers', () => {
  for (const q of questions) {
    for (const route of q.solutions) {
      for (const id of route) {
        const feedback = correction(q, ['mom', id])
        assert.deepEqual(feedback.keep, [id])
        const missing = items.find((i) => i.id === route.find((other) => other !== id))!
        assert.ok(!feedback.reason.includes(missing.title))
        assert.ok(!feedback.reason.includes('The evidence leaves a gap'))
      }
    }
  }
  const q = questions[0]
  assert.notEqual(correction(q, ['diet', 'siblings']).reason, correction(q, ['diet', 'show']).reason)
})

test('the case journal groups filed pins without hiding active selections', () => {
  const ids = ['take', 'ovation', 'mom', 'rain']
  const pins = ids.map((id) => items.find((i) => i.id === id)!)
  const { active, used } = partitionPins(pins, [['ovation', 'take']], ['take'])
  assert.deepEqual(
    active.map((item) => item.id),
    ['take', 'mom', 'rain'],
  )
  assert.deepEqual(
    used.map((item) => item.id),
    ['ovation'],
  )
})

test('first impressions work only at halfway and do not change the solution', () => {
  const started = step(story, newGame(), { type: 'start' })
  const pick = { type: 'theory', id: 'kit' } as const
  assert.equal(step(story, started, pick), started)
  const halfway = restore(
    story,
    JSON.stringify({ ...started, solved: 3, proofs: questions.slice(0, 3).map((q) => q.solutions[0]) }),
  )
  assert.equal(halfway.solved, 3)
  assert.equal(step(story, halfway, { type: 'theory', id: 'maya' }), halfway)
  for (const id of [...suspects, 'open']) {
    const withTheory = step(story, halfway, { type: 'theory', id })
    assert.deepEqual(withTheory, { ...halfway, theory: id })
    assert.equal(step(story, withTheory, pick), withTheory)
    assert.deepEqual(restore(story, JSON.stringify(withTheory)), withTheory)
    assert.equal(step(story, withTheory, { type: 'reset' }).theory, null)
  }
})

test('a finished first-release case keeps its ending, while new cases require the photograph', () => {
  for (const witness of ['strip', 'samStrip']) {
    const old = {
      started: true,
      solved: 6,
      ending: 1,
      proofs: [...questions.slice(0, 5).map((q) => q.solutions[0]), [witness, 'jam']],
    }
    const resumed = restore(story, JSON.stringify(old))
    assert.equal(resumed.ending, 1)
    assert.deepEqual(resumed.proofs[5], ['print', 'jam'])
    assert.ok(resumed.readIds.includes('print'))
    const fresh = restore(story, JSON.stringify({ ...old, theory: null }))
    assert.equal(fresh.ending, null)
    assert.equal(fresh.solved, 5)
  }
})

test('late receipt ties both clocks to the actual print and only brackets the impact after conversion', async () => {
  const { closure, drift, adjustTime } = await import('../story/lastReceipt')
  const log = items.find((i) => i.id === 'jam')!.body!
  for (const t of closure.exposures) assert.ok(log.includes(t))
  assert.ok(log.includes(closure.file))
  assert.ok(log.includes('Booth ' + closure.booth))
  assert.ok(log.toLowerCase().includes('session ' + closure.session))
  assert.equal(adjustTime(closure.camera, drift), closure.terminal)
  assert.equal(adjustTime(closure.camera, -15), '8:53:00')
  const fits = []
  for (let n = -15; n <= 15; n++) {
    const times = closure.exposures.map((t) => adjustTime(t, n))
    if (times[1] < closure.fall && times[2] > closure.fall) fits.push(n)
  }
  assert.deepEqual(fits, [drift])
})

test('closing the game remembers the draft, clock and confession only after six verified proofs', () => {
  const save = { started: true, solved: questions.length, proofs: questions.map((q) => q.solutions[0]) }
  const start = restore(story, JSON.stringify(save))
  const test = (value: NonNullable<GameState['checkpoint']>) =>
    step(story, start, { type: 'checkpoint', value })
  const draft = { scene: 'accuse' as const, suspect: 'kit', adjustment: 3, frame: 0 }
  assert.equal(step(story, newGame(), { type: 'checkpoint', value: draft }).checkpoint, null)
  assert.equal(test({ ...draft, suspect: 'maya' }), start)
  assert.equal(test({ ...draft, adjustment: 123 }), start)
  assert.equal(test({ ...draft, scene: 'confession' }), start)
  for (const scene of ['accuse', 'confession', 'ring', 'call'] as const) {
    const value =
      scene === 'accuse'
        ? draft
        : { ...draft, suspect: story.culprit, scene, adjustment: 7, frame: scene === 'confession' ? 2 : 0 }
    const state = test(value)
    assert.deepEqual(restore(story, JSON.stringify(state)).checkpoint, value)
    assert.equal(step(story, state, { type: 'finish', index: 0 }).checkpoint, null)
    assert.equal(step(story, state, { type: 'reset' }).checkpoint, null)
  }
})
