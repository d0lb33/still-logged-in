import assert from 'node:assert/strict'
import test from 'node:test'
import { correction } from './casework'
import { canPlay, catalog, listingFor, radio, seaside } from '../story/catalog'
import { newGame, restore, step, type GameState } from './engine'

test('the short stories are playable offline and each listing has its own save slot', () => {
  assert.equal(new Set(catalog.map(({ episode }) => episode.id)).size, catalog.length)
  for (const listing of [seaside, radio]) {
    assert.equal(listingFor(listing.episode), listing)
    assert.ok(canPlay(listing, new Set()))
  }
})

for (const { episode: story } of [seaside, radio]) {
  const { items, questions, suspects, culprit } = story
  const reload = (state: GameState) => restore(story, JSON.stringify(state))

  test(`${story.title} hints name available records and each excerpt is in the cited evidence`, () => {
    const records = new Map(items.map((item) => [item.id, item]))
    assert.equal(records.size, items.length)
    for (const [index, q] of questions.entries()) {
      assert.ok(
        q.solutions.some((proof) =>
          proof.every((id) => {
            const item = records.get(id)
            return item && q.hints.at(-1)?.includes(item.title)
          }),
        ),
        q.title,
      )
      // Later questions reward remembering a detail discovered earlier.
      if (index) {
        const gates = q.solutions[0].map((id) => records.get(id)?.unlock ?? 0)
        assert.ok(gates.includes(index) && gates.some((gate) => gate < index), q.title)
      }
      for (const id of q.solutions.flat()) {
        const item = records.get(id)
        assert.ok(item && (item.unlock ?? 0) <= index, id)
        assert.ok(correction(q, [id, 'unused']).reason !== correction(q, []).reason)
        const excerpt = q.excerpts?.[id]
        const text = [item.body, ...(item.lines ?? []).map((line) => line.text)].join('\n')
        assert.ok(excerpt?.trim() && text.includes(excerpt), id)
      }
    }
  })

  test(`${story.title} gates each batch through a saved reveal and resumes both endings independently`, () => {
    let state = step(story, newGame(), { type: 'start' })
    for (const [index, q] of questions.entries()) {
      const proof = [...q.solutions[0]].reverse()
      for (const id of proof) {
        if (!state.pins.includes(id)) state = step(story, state, { type: 'pin', id })
        state = step(story, state, { type: 'select', id })
      }
      const pending = reload(step(story, state, { type: 'check' }))
      assert.deepEqual(pending.revealing, proof, q.title)
      assert.equal(pending.solved, index)
      assert.equal(step(story, pending, { type: 'finish', index: 0 }).ending, null)
      state = reload(step(story, pending, { type: 'continue' }))
      assert.equal(state.solved, index + 1)
      for (const { id } of items.filter((item) => item.unlock === state.solved)) {
        assert.equal(step(story, pending, { type: 'pin', id }), pending)
        assert.ok(step(story, state, { type: 'pin', id }).pins.includes(id))
      }
    }

    assert.ok(suspects.includes(culprit))
    for (const suspect of suspects) {
      if (suspect !== culprit) assert.ok(story.rebuttals[suspect]?.trim(), suspect)
      const value = { scene: 'confession' as const, suspect, adjustment: 0, frame: story.solution.length - 1 }
      const saved = reload(step(story, state, { type: 'checkpoint', value }))
      assert.deepEqual(saved.checkpoint, suspect === culprit ? value : null)
    }
    assert.equal(story.endings.length, 2)
    for (const index of story.endings.keys()) {
      const ended = reload(step(story, state, { type: 'finish', index }))
      assert.equal(ended.ending, index)
      for (const { episode } of catalog) {
        if (episode === story) continue
        const foreign = restore(episode, JSON.stringify(ended))
        assert.equal(foreign.solved, 0)
        assert.equal(foreign.ending, null)
        assert.deepEqual(foreign.pins, [])
      }
    }
  })
}
