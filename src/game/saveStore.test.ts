import assert from 'node:assert/strict'
import test from 'node:test'
import { createSaveStore } from './saveStore'
import { newGame } from './engine'
import { story } from '../story'
import { canPlay, premiere } from '../story/catalog'

function device() {
  const values = new Map<string, string>()
  return {
    values,
    async getItem(key: string) {
      return values.get(key) ?? null
    },
    async setItem(key: string, value: string) {
      values.set(key, value)
    },
    async removeItem(key: string) {
      values.delete(key)
    },
  }
}
const active = { ...newGame(), started: true, readIds: ['mom'] }

test('device saves survive fresh sessions, preserve old keys and recover truncated primary data', async () => {
  const storage = device()
  const current = 'still-logged-in/v1/' + story.id
  await createSaveStore(storage, false).write(story.id, active)
  const mobile = createSaveStore(storage, true)
  assert.deepEqual(await mobile.read(story), active)
  await mobile.write(story.id, active)
  storage.values.set(current, '{"started":t')
  assert.deepEqual(await createSaveStore(storage, true).read(story), active)
})

test('quick reset clears both copies of only the selected story, even with pending writes', async () => {
  const storage = device()
  const saves = createSaveStore(storage, true)
  await Promise.all([
    saves.write(story.id, active),
    saves.write('other', active),
    saves.write(story.id, newGame()),
  ])
  assert.deepEqual(await saves.read(story), newGame())
  assert.deepEqual(await saves.read({ ...story, id: 'other' }), active)
  assert.equal(storage.values.size, 2)
})

test('a failed write reports the error but does not poison the queue', async () => {
  const storage = device()
  const write = storage.setItem
  storage.setItem = async () => {
    throw Error('device full')
  }
  const saves = createSaveStore(storage, true)
  await assert.rejects(saves.write(story.id, active), /device full/)
  storage.setItem = write
  await saves.write(story.id, active)
  assert.deepEqual(await saves.read(story), active)
})

test('the included story is available offline and progress cannot unlock paid entries', () => {
  const paid = { ...premiere, access: { kind: 'purchase', productId: 'example.entitlement' } as const }
  assert.equal(canPlay(premiere, new Set()), true)
  assert.equal(canPlay(paid, new Set([story.id])), false)
  assert.equal(canPlay(paid, new Set(['example.entitlement'])), true)
})
