import { test, expect, type Locator, type Page } from '@playwright/test'
import { skipOpening } from './opening'
import { story } from '../src/story'

test.use({
  launchOptions: { channel: 'chrome' },
  viewport: { width: 390, height: 844 },
  hasTouch: true,
  isMobile: true,
})

const photos = story.items.filter((item) => item.app === 'photos' && !item.unlock)
const [first, second, third] = photos
const last = photos[photos.length - 1]
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

async function openPhoto(page: Page) {
  page.setDefaultTimeout(6500)
  await page.goto(process.env.GAME_URL || 'http://localhost:8081')
  await button(page, 'Begin story').tap()
  await skipOpening(page)
  for (const action of ['Continue', 'Continue', 'Open Maya’s phone', 'Photos', first.title])
    await button(page, action).tap()
  await expect(button(page, 'Enlarge ' + first.title)).toBeInViewport()
}

async function bounds(element: Locator) {
  const box = await element.boundingBox()
  if (!box) throw new Error('Expected a visible photo')
  return box
}

// Chromium sends these through the browser's touch pipeline, including browser zoom and cancellation.
async function gestures(page: Page, viewer: Page | Locator = page) {
  const session = await page.context().newCDPSession(page)
  const canvas = viewer.getByTestId('photo-canvas')
  const image = viewer.getByTestId('photo-current')
  const send = (
    type: 'touchStart' | 'touchMove' | 'touchEnd',
    ...touchPoints: { id: number; x: number; y: number }[]
  ) => session.send('Input.dispatchTouchEvent', { type, touchPoints })
  async function swipe(direction: 'left' | 'right' | 'down') {
    const { x, y, width, height } = await bounds(canvas)
    const finger = (offset: number) => ({
      id: 1,
      x: x + width * (0.5 + (direction === 'down' ? 0 : offset)),
      y: y + height * (0.5 + (direction === 'down' ? offset : 0)),
    })
    const step = direction === 'left' ? -0.1 : 0.1
    await send('touchStart', finger(-3 * step))
    for (let n = -2; n <= 3; ++n) await send('touchMove', finger(n * step))
    await send('touchEnd')
  }
  return { canvas, image, send, swipe }
}

test('Photo swipes respect library edges and preserve read and pin state', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await openPhoto(page)
  const { swipe } = await gestures(page)
  const selected = (title: string) => expect(button(page, 'Enlarge ' + title)).toBeInViewport()
  await swipe('right')
  await selected(first.title)
  await swipe('left')
  await selected(second.title)
  await button(page, 'Pin evidence').tap()
  await expect(button(page, 'Unpin evidence')).toBeVisible()
  await swipe('right')
  await selected(first.title)
  await expect(button(page, 'Pin evidence')).toBeVisible()
  await button(page, 'Show ' + last.title).tap()
  await selected(last.title)
  await swipe('left')
  await selected(last.title)
  await button(page, 'Back to Photos').tap()

  await page.reload()
  await button(page, 'Resume story').tap()
  await button(page, 'Photos').tap()
  await button(page, 'Show unread').tap()
  for (const item of [first, second, last]) await expect(button(page, item.title)).toHaveCount(0)
  await expect(button(page, third.title)).toBeVisible()
  await button(page, 'Show all').tap()
  await button(page, second.title).tap()
  await expect(button(page, 'Unpin evidence')).toBeVisible()
})

test('Pinching stays under the fingers, then lifting one finger pans without paging', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await openPhoto(page)
  const { image, send, swipe } = await gestures(page)
  const fit = await bounds(image)
  // A bitmap rendered at its intrinsic size crops the picture even at 1×.
  await expect.poll(() => bounds(image.locator(':scope > *'))).toEqual(fit)
  const point = (fraction: number, id = 1) => ({
    id,
    x: fit.x + fit.width * fraction,
    y: fit.y + fit.height / 2,
  })
  // Double the span with the focal point at 60% of the original image.
  await send('touchStart', point(0.5), point(0.7, 2))
  for (let n = 1; n <= 5; ++n) await send('touchMove', point(0.5 - n * 0.02), point(0.7 + n * 0.02, 2))
  await expect.poll(async () => (await bounds(image)).width / fit.width).toBeCloseTo(2, 1)
  const zoomed = await bounds(image)
  expect(Math.abs(zoomed.x + zoomed.width * 0.6 - point(0.6).x)).toBeLessThan(5)

  // Releasing just the right finger must not reset the left finger’s origin.
  await send('touchEnd', point(0.8, 2))
  await send('touchMove', point(0.45))
  await send('touchMove', point(0.55))
  await send('touchEnd')
  await expect
    .poll(async () => Math.abs((await bounds(image)).x - zoomed.x - 0.15 * fit.width))
    .toBeLessThan(5)
  await swipe('left')
  await expect(button(page, 'Enlarge ' + first.title)).toBeVisible()
  expect((await bounds(image)).width / fit.width).toBeCloseTo(2, 1)
  expect(await page.evaluate(() => window.visualViewport?.scale)).toBe(1)

  // Pinch back below 1×. The entire image should recenter, even after a long pan.
  await send('touchStart', point(0.25), point(0.75, 2))
  for (let n = 1; n <= 5; ++n) await send('touchMove', point(0.25 + n * 0.03), point(0.75 - n * 0.03, 2))
  await send('touchEnd')
  await expect.poll(() => bounds(image)).toEqual(fit)

  const { x, y } = point(0.5)
  const doubleTap = async () => {
    await page.touchscreen.tap(x, y)
    await page.touchscreen.tap(x, y)
  }
  for (const scale of [2.5, 1]) {
    await doubleTap()
    await expect.poll(async () => (await bounds(image)).width / fit.width).toBeCloseTo(scale, 1)
  }
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await swipe('left')
  await expect(button(page, 'Enlarge ' + second.title)).toBeInViewport()
})

test('Full-screen swiping updates the detail behind the viewer', async ({ page }) => {
  await openPhoto(page)
  await button(page, 'Enlarge ' + first.title).tap()
  const viewer = page.getByRole('dialog')
  const { canvas, swipe } = await gestures(page, viewer)
  await canvas.tap({ trial: true })
  await swipe('left')
  await expect(viewer.getByText(second.title, { exact: true })).toBeVisible()
  await button(page, 'Pin evidence').tap()
  await button(page, 'Close photo').tap()
  await expect(button(page, 'Enlarge ' + second.title)).toBeInViewport()
  await expect(button(page, 'Unpin evidence')).toBeVisible()

  await page.getByTestId('photo-canvas').tap()
  await expect(viewer.getByText(second.title, { exact: true })).toBeVisible()
  await canvas.tap({ trial: true })
  await button(page, 'Zoom in').tap()
  await canvas.tap()
  await expect(button(page, 'Close photo')).toHaveCount(0)
  await canvas.tap()
  await expect(button(page, 'Tap to fit')).toBeVisible()
  await swipe('down')
  await button(page, 'Tap to fit').tap()
  await swipe('down')
  await expect(viewer).toHaveCount(0)
  await expect(button(page, 'Enlarge ' + second.title)).toBeInViewport()
})
