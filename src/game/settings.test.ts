import assert from 'node:assert/strict'
import test from 'node:test'
import { defaults, readSettings } from '../mobile/settings'

test('New players start with sound, openings and haptics', () => {
  assert.deepEqual(readSettings(null, null), defaults)
  assert.equal(defaults.sound, true)
})
test('Choices from the old version carry over, except a sound setting that was never chosen', () => {
  const s = readSettings(null, JSON.stringify({ sound: false, still: true, haptics: false }))
  assert.equal(s.sound, true)
  assert.equal(s.still, true)
  assert.equal(s.haptics, 'off')
})
test('Saved settings win over the old version', () => {
  const s = readSettings(JSON.stringify({ sound: false, music: 0, openings: 'never' }), JSON.stringify({ still: true }))
  assert.equal(s.sound, false)
  assert.equal(s.music, 0)
  assert.equal(s.openings, 'never')
  assert.equal(s.still, false)
})
test('Damaged values fall back one at a time', () => {
  const s = readSettings(JSON.stringify({ master: 4, effects: 'loud', quality: 'ultra', seen: [1, 'a'], ambience: 0.2 }), 'x')
  assert.equal(s.master, defaults.master)
  assert.equal(s.effects, defaults.effects)
  assert.equal(s.quality, defaults.quality)
  assert.equal(s.ambience, 0.2)
  assert.deepEqual(s.seen, ['a'])
  assert.deepEqual(readSettings('{broken', null), defaults)
})
