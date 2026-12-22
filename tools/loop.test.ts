import { expect, test, type Locator, type Page } from '@playwright/test'
import { skipOpening } from './opening'

test.use({
  launchOptions: { channel: 'chrome' },
  viewport: { width: 390, height: 844 },
  hasTouch: true,
  isMobile: true,
})
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const tap = (page: Page, name: string) => button(page, name).tap()
const portrait = 'The last ticket'

async function openPhone(page: Page) {
  page.setDefaultTimeout(6500)
  await page.goto(process.env.GAME_URL || 'http://localhost:8081')
  await tap(page, 'Begin story')
  await skipOpening(page)
  for (const name of ['Continue', 'Continue', 'Open Maya’s phone']) await tap(page, name)
}

// No scrollIntoView or tap before the visibility check. A good result has
// both edges inside the phone's scroll area, in the original image ratio.
async function wholePhoto(target: Locator) {
  await expect(target).toBeInViewport({ ratio: 0.99 })
  await expect
    .poll(() =>
      target.evaluate((frame) => {
        const img = frame.querySelector('img')
        if (!img?.naturalHeight || frame.clientHeight < 44) return false
        return Math.abs(frame.clientWidth - (frame.clientHeight * img.naturalWidth) / img.naturalHeight) < 2
      }),
    )
    .toBe(true)
}

test('Loop fits portrait and landscape posts through rotation and Duo resizing', async ({ page }) => {
  await openPhone(page)
  await tap(page, 'Loop')
  await wholePhoto(button(page, 'One last bow').getByTestId('loop-preview'))
  await tap(page, portrait)
  const photo = button(page, 'Enlarge ' + portrait)
  await wholePhoto(photo)
  for (const [width, height] of [
    [320, 568],
    [650, 320],
    [951, 669],
    [382, 644],
  ]) {
    await page.setViewportSize({ width, height })
    await wholePhoto(photo)
  }
  await tap(page, 'Jump to comments')
  await expect(button(page, 'Back to post')).toBeInViewport()
  await tap(page, 'Back to post')
  await wholePhoto(photo)
  await photo.tap()
  await expect(button(page, 'Zoom in')).toBeVisible()
  await tap(page, 'Close photo')
  await wholePhoto(photo)
  await tap(page, 'Back to Loop')
  await tap(page, 'One last bow')
  await wholePhoto(button(page, 'Enlarge One last bow'))
  await expect(button(page, 'Play sound clue')).toBeVisible()
})

test('A filtered feed and hold preview contain the whole image on a small phone', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await openPhone(page)
  await tap(page, 'Loop')
  await page.getByRole('textbox', { name: 'Search Loop' }).fill(portrait)
  const preview = button(page, portrait).getByTestId('loop-preview')
  await wholePhoto(preview)
  const box = (await preview.boundingBox())!
  const session = await page.context().newCDPSession(page)
  await session.send('Input.dispatchTouchEvent', {
    type: 'touchStart',
    touchPoints: [{ x: box.x + box.width / 2, y: box.y + box.height / 2, id: 1 }],
  })
  await page.waitForTimeout(540)
  await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })
  const image = page.getByRole('dialog').getByTestId('loop-preview')
  await wholePhoto(image)
  await page.setViewportSize({ width: 650, height: 320 })
  await wholePhoto(image)
  await tap(page, 'Open ' + portrait)
  await wholePhoto(button(page, 'Enlarge ' + portrait))
})

test('A Loop result opened from Search still fits under a taller author line', async ({ page }) => {
  await openPhone(page)
  await tap(page, 'Search phone')
  await page.getByRole('textbox', { name: 'Search all apps' }).fill(portrait)
  await tap(page, portrait)
  const image = button(page, 'Enlarge ' + portrait)
  await wholePhoto(image)
  await page
    .getByText('Ruth Vale', { exact: true })
    .last()
    .evaluate((el) => (el.style.fontSize = '44px'))
  await wholePhoto(image)
  await tap(page, 'Back to Search')
  await expect(page.getByRole('textbox', { name: 'Search all apps' })).toHaveValue(portrait)
})

for (const [story, owner, post] of [
  ['Wish You Were Here', 'Theo', 'Miss Paloma'],
  ['Please Hold', 'Nina', 'One more minute'],
]) {
  test('Loop fits the first post on ' + owner + '’s phone', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 })
    page.setDefaultTimeout(6500)
    await page.goto(process.env.GAME_URL || 'http://localhost:8081')
    await tap(page, 'Story library')
    await tap(page, 'Begin story · ' + story)
    await skipOpening(page)
    for (const name of [
      'Continue',
      'Continue',
      'Open ' + owner + '’s phone',
      'Loop',
    ])
      await tap(page, name)
    await wholePhoto(button(page, post).getByTestId('loop-preview'))
    await tap(page, post)
    const photo = button(page, 'Enlarge ' + post)
    await wholePhoto(photo)
    await page.setViewportSize({ width: 951, height: 669 })
    await wholePhoto(photo)
  })
}
