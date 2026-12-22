import assert from 'node:assert/strict'
import test from 'node:test'
import { newGame, restore, step, type Action, type GameState } from './engine'
import type { Story } from '../model'

const fixture: Story = {
  id: 'test',
  title: '',
  teaser: '',
  intro: [],
  owner: 'test',
  people: [],
  items: ['a', 'b', 'c', 'd'].map((id) => ({
    id,
    app: 'mail',
    title: id,
    time: '',
    unlock: id === 'd' ? 1 : 0,
  })),
  questions: [
    {
      title: '',
      prompt: '',
      hints: ['one', 'two'],
      solutions: [
        ['a', 'b'],
        ['a', 'c'],
      ],
      reveal: '',
    },
    { title: '', prompt: '', hints: [], solutions: [['d']], reveal: '' },
  ],
  suspects: ['test'],
  culprit: 'test',
  rebuttals: {},
  incoming: [],
  solution: [],
  dilemma: '',
  endings: [
    { choice: 'one', title: '', paragraphs: [] },
    { choice: 'two', title: '', paragraphs: [] },
  ],
  clock: '',
  date: '',
}
const act = (state: GameState, ...actions: Action[]) =>
  actions.reduce<GameState>((s, a) => step(fixture, s, a), state)
const resume = (s: GameState) => restore(fixture, JSON.stringify(s))
const pin = (id: string): Action => ({ type: 'pin', id })
const select = (id: string): Action => ({ type: 'select', id })
const started = act(newGame(), { type: 'start' })
const pinned = act(started, pin('a'), pin('b'), pin('c'))
const firstProof = act(pinned, select('c'), select('a'), { type: 'check' })

test('unknown or locked content cannot be read, pinned, selected or used prematurely', () => {
  for (const id of ['ghost', 'd']) {
    assert.equal(act(started, { type: 'read', id }, pin(id), select(id)), started)
  }
  assert.equal(act(started, select('a'), { type: 'continue' }, { type: 'finish', index: 1 }), started)
})

test('read receipts are idempotent, unpinning removes a selection, clearing keeps pins', () => {
  assert.equal(act(pinned, { type: 'read', id: 'b' }), pinned)
  const one = act(pinned, select('a'), select('c'), pin('c'))
  assert.deepEqual(one.selected, ['a'])
  assert.deepEqual(one.readIds, ['a', 'b', 'c'])
  assert.deepEqual(act(one, { type: 'clear' }).pins, ['a', 'b'])
  assert.deepEqual(act(one, { type: 'clear' }).selected, [])
  assert.equal(act(one, { type: 'check' }), one)
})

test('a failed choice can be corrected without losing selections or hints, including after reload', () => {
  const attempt = act(pinned, select('b'), select('c'), select('a'), { type: 'check' })
  assert.deepEqual(attempt.selected, ['b', 'c'])
  assert.equal(attempt.failed, true)
  assert.equal(attempt.solved, 0)
  const helped = act(attempt, { type: 'hint' }, { type: 'hint' }, { type: 'hint' })
  assert.equal(helped.hints, 2)
  assert.deepEqual(resume(helped), helped)
  const corrected = act(resume(helped), select('c'), select('a'), { type: 'check' })
  assert.deepEqual(corrected.revealing, ['b', 'a'])
  assert.equal(corrected.hints, 0)
  assert.equal(corrected.failed, false)
})

test('alternate proof works in reverse order and only acknowledgement unlocks the next scene', () => {
  assert.deepEqual(firstProof.revealing, ['c', 'a'])
  assert.deepEqual(resume(firstProof), firstProof)
  assert.equal(act(firstProof, pin('d'), select('a'), { type: 'hint' }, { type: 'check' }), firstProof)
  const acknowledged = act(resume(firstProof), pin('a'), { type: 'continue' }, { type: 'continue' })
  assert.deepEqual(acknowledged.proofs, [['c', 'a']])
  assert.equal(acknowledged.solved, 1)
  assert.deepEqual(resume(acknowledged), acknowledged)
  assert.ok(act(acknowledged, pin('d')).pins.includes('d'))
})

test('endings are gated, persist across launches and clear on reset', () => {
  const final = act(firstProof, { type: 'continue' }, pin('d'), select('d'), { type: 'check' })
  assert.equal(act(final, { type: 'finish', index: 0 }), final)
  const solved = act(final, { type: 'continue' })
  assert.equal(act(solved, { type: 'finish', index: 2 }), solved)
  for (const index of [0, 1]) {
    const ended = act(solved, { type: 'finish', index })
    assert.equal(ended.ending, index)
    assert.deepEqual(resume(ended), ended)
    assert.equal(act(ended, { type: 'finish', index: 1 - index }), ended)
    assert.deepEqual(act(resume(ended), { type: 'reset' }), newGame())
  }
})

test('corrupt or stale saves recover only the playable prefix of the investigation', () => {
  for (const raw of [null, '', 'invalid', '[]', 'null']) {
    assert.deepEqual(restore(fixture, raw), newGame())
  }
  const stale = restore(
    fixture,
    JSON.stringify({
      started: true,
      solved: 2,
      proofs: [['a', 'b'], ['removed']],
      selected: ['d'],
      readIds: 45,
      pins: ['d', 'd', 'removed'],
      ending: 1,
      revealing: ['d'],
    }),
  )
  assert.equal(stale.solved, 1)
  assert.deepEqual(stale.pins, ['d'])
  assert.deepEqual(stale.selected, [])
  assert.equal(stale.revealing, null)
  assert.equal(stale.ending, null)
  assert.equal(act(stale, select('d'), { type: 'check' }, { type: 'continue' }).solved, 2)
  assert.deepEqual(resume({ ...started, readIds: ['d'], pins: ['d'], selected: ['d'] }), started)
})

test('retry retains the strongest partial proof and replaces a weak link in one tap', () => {
  const single = { ...fixture, questions: [{ ...fixture.questions[0], solutions: [['a', 'b']] }] }
  const full = act(pinned, select('b'), select('c'))
  const miss = step(single, full, { type: 'check' })
  assert.ok(miss.failed)
  assert.deepEqual(step(single, miss, { type: 'retry' }).selected, ['b'])
  const corrected = step(single, miss, select('a'))
  assert.deepEqual(corrected.selected, ['b', 'a'])
  assert.equal(corrected.failed, false)
  assert.deepEqual(step(single, corrected, { type: 'check' }).revealing, corrected.selected)
  const noMatch = step(single, { ...miss, selected: ['x', 'c'] }, { type: 'retry' })
  assert.deepEqual(noMatch.selected, [])
})

test('the optional projection survives a reload and clears only when restarting', () => {
  const unlocked = act(started, { type: 'project' })
  assert.equal(unlocked.projected, true)
  assert.equal(act(unlocked, { type: 'project' }), unlocked)
  assert.equal(resume(unlocked).projected, true)
  assert.equal(act(unlocked, { type: 'reset' }).projected, false)
  assert.equal(restore(fixture, JSON.stringify({ started: true })).projected, false)
})
