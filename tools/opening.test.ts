import { expect, test, type Page } from '@playwright/test'

test.use({ launchOptions: { channel: 'chrome' }, viewport: { width: 390, height: 844 } })
const url = process.env.GAME_URL || 'http://localhost:8081'
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const saved = (page: Page) =>
  page.evaluate(() => JSON.parse(localStorage.getItem('still-logged-in/settings/v2') ?? 'null'))

// Remember every sound the game starts, so a test can ask what is playing now.
async function listen(page: Page) {
  await page.addInitScript(() => {
    const players = new Set<HTMLMediaElement>()
    const play = HTMLMediaElement.prototype.play
    HTMLMediaElement.prototype.play = function () {
      players.add(this)
      return play.call(this)
    }
    Object.assign(window, {
      heard: () => [...players].filter((p) => !p.paused && p.volume > 0.01).map((p) => decodeURIComponent(p.currentSrc)),
    })
  })
  return () => page.evaluate(() => (window as unknown as { heard: () => string[] }).heard().join('\n'))
}

for (const [index, [title, film, first]] of [
  ['The Last Showing', 'marlow', 'You’re Jules Vale'],
  ['Wish You Were Here', 'tide', 'You’re Nell Hart'],
  ['Please Hold', 'pineglass', 'You’re Lou Crane'],
].entries())
  test('The opening of ' + title + ' is drawn live and hands over to the story', async ({ page }) => {
    test.setTimeout(70000)
    const errors: string[] = []
    page.on('pageerror', (e) => errors.push(e.message))
    page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
    const heard = await listen(page)
    await page.goto(url)
    for (let i = 0; i < index; i++) await button(page, 'Next story').click()
    await button(page, 'Begin story').click()
    await expect(page.locator('canvas')).toBeVisible()
    await expect.poll(heard, { timeout: 15000 }).toContain(film + '-opening')
    // Two moments of a moving picture are never the same.
    const early = await page.screenshot()
    await page.waitForTimeout(3000)
    expect((await page.screenshot()).equals(early)).toBe(false)
    await expect(page.getByText(first)).toBeVisible({ timeout: 45000 })
    await expect(page.locator('canvas')).toHaveCount(0)
    await expect.poll(heard).toContain(film + '-search')
    expect(await heard()).not.toContain('-opening')
    expect(errors).toEqual([])
  })

test('Openings can be limited to the first time or turned off', async ({ page }) => {
  await page.goto(url)
  const choose = async (name: string) => {
    await button(page, 'Story menu').click()
    await button(page, 'Settings').click()
    await page.getByRole('radio', { name: 'Opening scenes: ' + name }).click()
    await button(page, 'Done').click()
    await button(page, 'Close menu').click()
    await expect(button(page, 'Settings')).toHaveCount(0)
  }
  await choose('First time')
  await button(page, 'Begin story').click()
  await button(page, 'Skip opening').click()
  await expect(page.getByText('You’re Jules Vale')).toBeVisible()
  await expect.poll(async () => (await saved(page)).seen.length).toBe(1)
  await page.reload()
  await button(page, 'Begin story').click()
  await expect(page.getByText('You’re Jules Vale')).toBeVisible()
  await page.reload()
  await choose('Never')
  await button(page, 'Next story').click()
  await button(page, 'Begin story').click()
  await expect(page.getByText('You’re Nell Hart')).toBeVisible()
})

test('Reduced motion goes straight to the story', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto(url)
  await button(page, 'Begin story').click()
  await expect(page.getByText('You’re Jules Vale')).toBeVisible()
  await expect(page.locator('canvas')).toHaveCount(0)
})

test('Sound waits for a touch, follows its sliders and stays changed', async ({ page }) => {
  const heard = await listen(page)
  await page.goto(url)
  await expect(button(page, 'Begin story')).toBeVisible()
  await page.waitForTimeout(500)
  expect(await heard()).toBe('')
  await button(page, 'Story menu').click()
  await expect.poll(heard).toContain('marlow-theme')
  await expect.poll(heard).toContain('marlow-bed')
  await button(page, 'Settings').click()
  const music = page.getByRole('slider', { name: 'Music volume' })
  await music.focus()
  for (let i = 0; i < 16; i++) await page.keyboard.press('ArrowLeft')
  await expect(music).toHaveAttribute('aria-valuenow', '0')
  await expect.poll(heard).not.toContain('marlow-theme')
  await expect.poll(heard).toContain('marlow-bed')
  await page.getByRole('switch', { name: 'Sound' }).click()
  await expect.poll(heard).toBe('')
  await expect.poll(async () => (await saved(page)).sound).toBe(false)
  await page.reload()
  await expect(button(page, 'Play soundtrack')).toBeVisible()
  expect((await saved(page)).music).toBe(0)
})
