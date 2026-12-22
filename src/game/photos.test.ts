import assert from 'node:assert/strict'
import test from 'node:test'
import { fit, pageStep, zoomAt } from '../phone/photoMotion'

const size = { width: 360, height: 450 }
const center = { x: 0, y: 0 }

test('pinching keeps an off-center point under both fingers, including after a pan', () => {
  const focus = { x: 55, y: -40 }
  const mid = { x: 35, y: -10 }
  const pose = zoomAt(size, 0.8, fit, focus, mid, 2)
  assert.deepEqual(pose, { x: -75, y: 70, scale: 2 })
  const moved = zoomAt(size, 0.8, pose, mid, center, 2)
  assert.deepEqual(moved, { x: -110, y: 80, scale: 2 })
  assert.deepEqual(zoomAt(size, 0.8, moved, center, mid, 3), { x: -130, y: 110, scale: 3 })
})

test('fit, scale limit and panning respect the photo edges and letterboxing', () => {
  const edge = { x: 1000, y: -1000 }
  assert.deepEqual(zoomAt(size, 1.5, fit, center, edge, 1.5), { x: 90, y: 0, scale: 1.5 })
  const large = zoomAt(size, 2 / 3, fit, center, edge, 20)
  assert.deepEqual(large, { x: 570, y: -900, scale: 5 })
  assert.deepEqual(zoomAt(size, 2 / 3, large, edge, center, 0.4), fit)
})

test('a flick and a deliberate drag page in opposite directions but small shakes stay put', () => {
  assert.equal(pageStep(-52, 70, 390), 1)
  assert.equal(pageStep(120, 500, 390), -1)
  assert.equal(pageStep(20, 15, 390), 0)
  assert.equal(pageStep(-51, 220, 390), 0)
})
