import assert from 'node:assert/strict'
import test from 'node:test'
import { story } from '../story'
import { correction } from './casework'

function record(id: string) {
  const item = story.items.find((item) => item.id === id)
  assert.ok(item, id)
  return item
}

test('the only round trip spanning the impact uses the spare left in the office', () => {
  const report = record('door').body!
  const events = Array.from(report.matchAll(/(\d:\d\d:\d\d)\s+(IN|OUT)\s+(\d+)\s+([^\n]+)/g))
  const entries = new Map<string, string>()
  const trips = []
  for (const [, time, direction, pass] of events) {
    if (direction === 'IN') {
      assert.equal(entries.has(pass), false)
      entries.set(pass, time)
    } else {
      const start = entries.get(pass)
      assert.ok(start)
      if (start < '9:12:16' && time > '9:12:16') trips.push([pass, start, time])
      entries.delete(pass)
    }
  }
  assert.deepEqual(trips, [['24', '9:09:41', '9:14:02']])
  assert.deepEqual([...entries.keys()], ['08'])
  assert.match(record('handover').lines![0].text, /cash office. Number 24/)
  assert.match(report, /9:16:03\s+Pass 24 returned by Kit Reyes/)
})

test('the key register and the staff handovers resolve the three key holders', () => {
  const roster = record('door').body!
  const changes = record('handover').lines!.filter((line) => /\b(moon|sun)\b/i.test(line.text))
  assert.match(roster, /^Star\s+Ruth Vale$/m)
  assert.match(roster, /^Moon\s+Denny$/m)
  assert.match(roster, /^Sun\s+Maya Vale$/m)
  assert.equal(changes.length, 2)
  const handovers = changes.map((line) => line.text).join('\n')
  assert.match(handovers, /moon.*sound/i)
  assert.match(handovers, /sun.*house manager/i)
  assert.match(story.people.find((p) => p.id === 'sam')!.role, /sound/i)
  assert.match(story.people.find((p) => p.id === 'kit')!.role, /house/i)
})

test('every provisional lead has a readable private thread before the halfway prompt', () => {
  for (const id of story.suspects) {
    const thread = record(id === 'ruth' ? 'mom' : id)
    assert.equal(thread.app, 'messages')
    assert.ok((thread.unlock ?? 0) <= 3)
    assert.ok(thread.lines?.some((line) => line.from === id))
    assert.ok(thread.lines?.some((line) => line.from === story.owner))
  }
})

test('the photo puzzle has four ordered camera times and can be solved without Kit’s message', () => {
  const q = story.questions.find((q) => q.reconstruction === 'photo')!
  assert.deepEqual(q.solutions, [['print', 'jam']])
  assert.match(q.prompt, /when|time/i)
  for (const pair of [['strip', 'print'], ['print', 'strip']]) {
    const reply = correction(q, pair)
    assert.deepEqual(reply.keep, ['print'])
    assert.match(reply.reason, /time/)
    assert.doesNotMatch(reply.reason, /9:12|seven minutes|alibi/i)
  }
  const times = Array.from(record('jam').body!.matchAll(/(\d:\d\d:\d\d) PM/g), (m) => m[1])
  assert.deepEqual(times, ['9:05:10', '9:05:14', '9:05:18', '9:05:22'])
  assert.match(record('print').body!, /4419/)
  assert.equal(record('print').image, 'strip')
  assert.ok(record('strip').lines?.some((line) => line.from === 'kit' && line.text.includes('two flashes')))
  assert.doesNotMatch(q.reveal, /9:12|seven minutes|alibi/i)
})
