import { test, expect, type Locator, type Page } from '@playwright/test'
import { story } from '../src/story'
import { skipOpening } from './opening'

test.use({
  launchOptions: { channel: 'chrome' },
  viewport: { width: 390, height: 844 },
  hasTouch: true,
  isMobile: true,
})

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const input = (page: Page, name: string) => page.getByRole('textbox', { name, exact: true })
const tap = (page: Page, name: string) => button(page, name).tap()
async function start(page: Page) {
  page.setDefaultTimeout(6500)
  await page.goto(process.env.GAME_URL || 'http://localhost:8081')
  await tap(page, 'Begin story')
  await skipOpening(page)
  for (const name of ['Continue', 'Continue', 'Open Maya’s phone']) await tap(page, name)
  await expect(button(page, 'Messages')).toBeInViewport()
}

async function touch(page: Page) {
  const session = await page.context().newCDPSession(page)
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', x = 0, y = 0) =>
    session.send('Input.dispatchTouchEvent', {
      type,
      touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 1 }],
    })
  async function drag(x: number, y: number, dx: number, dy: number) {
    await send('touchStart', x, y)
    for (let i = 1; i <= 8; ++i) await send('touchMove', x + (i * dx) / 8, y + (i * dy) / 8)
    await send('touchEnd')
  }
  async function center(element: Locator) {
    await expect(element).toBeInViewport()
    const b = await element.boundingBox()
    if (!b) throw Error('Missing target')
    return { x: b.x + b.width / 2, y: b.y + b.height / 2 }
  }
  async function hold(name: string) {
    const { x, y } = await center(button(page, name))
    await send('touchStart', x, y)
    await page.waitForTimeout(570)
    await send('touchEnd')
  }
  async function bar(dx: number, dy: number) {
    const { x, y } = await center(button(page, 'Go to home screen'))
    await drag(x, y, dx, dy)
  }
  return { drag, hold, bar, center }
}

test('Home, app shortcuts, interactive back, app switching, and pull-down search', async ({ page }) => {
  await start(page)
  const { drag, bar, hold } = await touch(page)
  await hold('Messages')
  await tap(page, 'Open Mom')
  await tap(page, 'Show timestamps')
  await expect(button(page, 'Hide timestamps')).toBeVisible()
  await drag(7, 330, 150, 0)
  await expect(button(page, 'Mom')).toBeInViewport()
  await page.waitForTimeout(270)
  await drag(7, 290, 160, 0)
  await tap(page, 'Notes')
  await tap(page, 'Olive • revised again')
  await tap(page, 'Find in note')
  await input(page, 'Find text in note').fill('the')
  await tap(page, 'Next match')
  await tap(page, 'Done finding')
  await bar(110, 0)
  await expect(button(page, 'Show conversation details')).toBeVisible()
  await bar(0, -135)
  await tap(page, 'Recent apps')
  await tap(page, 'Resume Notes')
  await tap(page, 'Phone home')
  await page.waitForTimeout(260)
  await drag(185, 175, 0, 120)
  await expect(input(page, 'Search all apps')).toBeFocused()
})

test('A preview leaves its row unread and swipe actions work without opening it', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await start(page)
  const { hold, drag, center } = await touch(page)
  await tap(page, 'Messages')
  await hold('Mom')
  await tap(page, 'Close preview')
  await tap(page, 'Show unread')
  const { x, y } = await center(button(page, 'Mom'))
  await drag(x + 80, y, -86, 0)
  await tap(page, 'Pin Mom')
  await tap(page, 'Show all')
  await tap(page, 'Mom')
  await expect(button(page, 'Unpin evidence')).toBeVisible()
  await tap(page, 'Show conversation details')
  await expect(button(page, 'Hide conversation details')).toBeVisible()
  await drag(8, 285, 155, 0)
  await expect(input(page, 'Search Messages')).toBeVisible()
})

test('Duo resizing preserves the active pane, search, open conversation, and pin', async ({ page }) => {
  const resize = (width: number, height: number) => page.setViewportSize({ width, height })
  await resize(466, 678)
  await start(page)
  await tap(page, 'Messages')
  const search = input(page, 'Search Messages')
  await search.fill('mom')
  await resize(951, 669)
  await expect(page.getByText('Evidence board', { exact: true })).toBeVisible()
  await expect(search).toHaveValue('mom')
  await tap(page, 'Mom')
  await tap(page, 'Show timestamps')
  await tap(page, 'Pin evidence')
  for (const [w, h] of [
    [669, 951],
    [594, 432],
    [867, 635],
    [382, 644],
    [385, 571],
  ]) {
    await resize(w, h)
    await expect(button(page, 'Unpin evidence')).toBeInViewport()
    await expect(button(page, 'Hide timestamps')).toBeInViewport()
  }
  await tap(page, 'Back to Messages')
  await expect(search).toHaveValue('mom')
  await resize(951, 669)
  await tap(page, 'Show a hint')
  await resize(466, 678)
  await expect(button(page, 'Return to phone')).toBeInViewport()
  await tap(page, 'Return to phone')
  await expect(search).toHaveValue('mom')
  await tap(page, 'Clear search')
  await expect(search).toBeFocused()
})

test('Compact landscape keeps the dock, email headers, post comments, and sound controls usable', async ({
  page,
}) => {
  await page.setViewportSize({ width: 594, height: 432 })
  await start(page)
  await tap(page, 'Mail')
  await tap(page, 'Run of show • tonight')
  await tap(page, 'Show mail details')
  await expect(button(page, 'Hide mail details')).toBeVisible()
  await tap(page, 'Phone home')
  await tap(page, 'Loop')
  await tap(page, 'One last bow')
  await tap(page, 'Jump to comments')
  await expect(button(page, 'Back to post')).toBeInViewport()
  await tap(page, 'Back to post')
  await tap(page, 'Phone home')
  await tap(page, 'Memos')
  await tap(page, 'Kitchen floor, take 7')
  await tap(page, 'Playback speed')
  await tap(page, 'Skip ahead one second')
  await tap(page, 'Restart sound clue')
  await tap(page, 'Phone home')
  await expect(button(page, 'Recent apps')).toBeInViewport()
})

test('Notifications cycle without opening and sheets follow their drag handles', async ({ page }) => {
  await start(page)
  const { drag, center } = await touch(page)
  const alert = page.getByRole('button', { name: /Mom.*Olive/ })
  const { x, y } = await center(alert)
  await drag(x + 60, y, -132, 0)
  await expect(page.getByRole('button', { name: /Jules.*maya/ })).toBeInViewport()
  await expect(button(page, 'Messages')).toBeInViewport()
  await drag(175, 817, 0, -135)
  await expect(button(page, 'Return to phone')).toBeInViewport()
  await page.waitForTimeout(330)
  await drag(180, 20, 0, 126)
  await tap(page, 'Case guide')
  const guide = await center(button(page, 'Close guide'))
  await drag(180, guide.y, 0, 142)
  await expect(button(page, 'Close guide')).toHaveCount(0)
  await expect(button(page, 'Search phone')).toBeInViewport()
})

test('Messages opens at the latest text and lets the player read back without snapping down', async ({
  page,
}) => {
  await start(page)
  const { drag } = await touch(page)
  const history = page.getByTestId('message-history')
  const lines = story.items.find((item) => item.id === 'mom')!.lines!
  const first = history.getByText(lines[0].text!, { exact: true })
  const last = history.getByText(lines.at(-1)!.text!, { exact: true })
  const atLatest = async () => {
    await expect(last).toBeInViewport({ ratio: 0.98 })
    await expect
      .poll(() => history.evaluate((el) => Math.abs(el.scrollHeight - el.clientHeight - el.scrollTop)))
      .toBeLessThan(2)
    await expect(button(page, 'Show conversation details')).toBeInViewport()
  }
  await tap(page, 'Messages')
  await tap(page, 'Mom')
  await atLatest()
  await tap(page, 'Show timestamps')
  await atLatest()
  await drag(150, 295, 0, 380)
  await expect(first).toBeInViewport()
  await tap(page, 'Hide timestamps')
  await tap(page, 'Pin evidence')
  await expect(first).toBeInViewport()
  await expect(last).not.toBeInViewport()
  await tap(page, 'Back to Messages')
  await tap(page, 'Mom')
  await atLatest()
  await page.setViewportSize({ width: 951, height: 669 })
  await expect(button(page, 'Open Mom')).toBeVisible()
  await atLatest()
  await history.evaluate((el) => (el.scrollTop = 0))
  await expect(first).toBeInViewport()
  await tap(page, 'Open Mom')
  await atLatest()
  await tap(page, 'Phone home')
  await tap(page, 'Recent apps')
  await tap(page, 'Resume Messages')
  await atLatest()
})

test('A compact, reduced-motion phone opens search and notification threads at the bottom', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 568 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await start(page)
  await page.getByRole('button', { name: /Mom.*Olive/ }).tap()
  const history = page.getByTestId('message-history')
  await expect(history.getByText(/Olive will scratch/)).toBeInViewport({ ratio: 0.98 })
  await tap(page, 'Phone home')
  await tap(page, 'Search phone')
  await input(page, 'Search all apps').fill('urgent')
  await tap(page, 'Jules 🐦')
  await expect(history.getByText('maya?', { exact: true })).toBeInViewport({ ratio: 0.98 })
  await tap(page, 'Back to Search')
  await expect(input(page, 'Search all apps')).toHaveValue('urgent')
})

test('Contacts search links unlocked conversations, Loop comments, and mail', async ({ page }) => {
  await start(page)
  await tap(page, 'Contacts')
  await expect(button(page, 'Daniel Vale')).toHaveCount(0)
  await input(page, 'Search Contacts').fill('bell')
  await expect(button(page, 'Kit Reyes')).toHaveCount(0)
  await tap(page, 'Sam Bell')
  await expect(button(page, 'Open Sam • voicemail')).toHaveCount(0)
  await tap(page, 'Open Run of show • tonight')
  await tap(page, 'Pin evidence')
  await tap(page, 'Back to Contacts')
  await tap(page, 'Open Sam Bell')
  await expect(button(page, 'Show conversation details')).toBeVisible()
  await tap(page, 'Back to Contacts')
  await tap(page, 'Back to Contacts')
  await expect(input(page, 'Search Contacts')).toHaveValue('bell')
  await tap(page, 'Clear search')
  await tap(page, 'Kit Reyes')
  await tap(page, 'Open Please hold for leaves')
  await expect(button(page, 'Back to Contacts')).toBeInViewport()
})
test('Notification Center opens on a top-edge pull and removes only opened alerts', async ({ page }) => {
  await start(page)
  const { drag, center } = await touch(page)
  await page.waitForTimeout(360)
  await drag(135, 15, 0, 143)
  await expect(button(page, 'Notification · Mom')).toBeInViewport()
  await expect(button(page, 'Notification · Daniel Vale')).toHaveCount(0)
  await tap(page, 'Close notifications')
  await page.setViewportSize({ width: 867, height: 635 })
  const startPoint = await center(button(page, 'Notification Center'))
  await drag(startPoint.x, startPoint.y, 0, 127)
  await tap(page, 'Close notifications')
  await tap(page, 'Notification Center')
  await tap(page, 'Notification · Mom')
  await expect(button(page, 'Show conversation details')).toBeVisible()
  await tap(page, 'Phone home')
  await tap(page, 'Show notifications')
  await expect(button(page, 'Notification · Mom')).toHaveCount(0)
  await expect(button(page, 'Notification · Sam Bell')).toBeInViewport()
})
