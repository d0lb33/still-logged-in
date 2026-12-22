import test from 'node:test'
import assert from 'node:assert/strict'
import { caseLayout } from '../shell/layout'

const insets = { left: 0, right: 0, top: 0, bottom: 34 }

test('folded, upright and multitasking windows keep one usable pane', () => {
  for (const [w, h] of [
    [466, 678],
    [678, 466],
    [669, 951],
    [385, 571],
    [375, 720],
    [844, 390],
  ]) {
    assert.equal(caseLayout(w, h, insets).wide, false)
  }
})

test('side-by-side investigation respects both safe edges and keeps controls off the fold', () => {
  for (const side of ['left', 'right']) {
    const safe = { ...insets, [side]: 84 }
    const { wide, gap, margin, phoneWidth, width } = caseLayout(951, 669, safe)
    assert.equal(wide, true)
    assert.equal(width, 867)
    assert.equal(safe.left + margin + phoneWidth + gap / 2, 951 / 2)
    assert.ok(phoneWidth >= 330 && width - phoneWidth - gap - 2 * margin >= 330)
  }
  assert.ok(caseLayout(1300, 800, insets).desk)
  assert.equal(caseLayout(760, 590, { ...insets, right: 84 }).wide, false)
})
