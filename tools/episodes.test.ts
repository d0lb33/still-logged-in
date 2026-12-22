import { test, expect, type Page } from '@playwright/test'
import { skipOpening } from './opening'
import { seaside, radio, premiere, type Listing } from '../src/story/catalog'
import { story } from '../src/story'

test.use({
  launchOptions: { channel: 'chrome' },
  hasTouch: true,
  isMobile: true,
  viewport: { width: 390, height: 844 },
})
const button = (page: Page, name: string | RegExp) =>
  page.getByRole('button', { name, exact: typeof name === 'string' })
const tap = (page: Page, name: string | RegExp) => button(page, name).tap()
const url = process.env.GAME_URL || 'http://localhost:8081'
async function begin(page: Page, entry: Listing, action = 'Begin story') {
  await tap(page, 'Story library')
  await tap(page, action + ' · ' + entry.episode.title)
  if (action === 'Begin story') {
    await skipOpening(page)
    await tap(page, 'Continue')
    await tap(page, 'Continue')
    const owner = entry.episode.people.find((p) => p.id === entry.episode.owner)!
    await tap(page, 'Open ' + owner.name.split(' ')[0] + '’s phone')
  }
}
for (const listing of [seaside, radio])
  for (const path of [0, 1]) {
    const episode = listing.episode
    test(episode.title + ' • ' + episode.endings[path].title, async ({ page }) => {
      test.setTimeout(100000)
      page.setDefaultTimeout(7000)
      const errors: string[] = []
      page.on('pageerror', (e) => errors.push(e.message))
      const go = (name: string | RegExp) => tap(page, name)
      if (path) await page.setViewportSize({ width: 867, height: 635 })
      await page.emulateMedia({ reducedMotion: path ? 'no-preference' : 'reduce' })
      await page.goto(url)
      await begin(page, listing)
      await go('Case guide')
      await expect(page.getByRole('tab', { name: 'Lost film' })).toHaveCount(0)
      await page.getByRole('tab', { name: 'People' }).tap()
      await expect(button(page, 'Read about Maya Vale')).toHaveCount(0)
      await go('Close guide')
      for (const [index, q] of episode.questions.entries()) {
        if (index && !path) await go('Phone')
        const pair = q.solutions[0].map((id) => episode.items.find((i) => i.id === id)!)
        for (const item of pair) {
          await go('Search phone')
          await page.getByRole('textbox', { name: 'Search all apps' }).fill(item.title)
          await go(item.title)
          await go('Pin evidence')
          await go('Phone home')
        }
        if (!path) await go('Evidence board')
        await expect(page.getByText(q.prompt, { exact: true })).toBeVisible()
        for (const item of pair)
          await page.getByRole('checkbox', { name: item.label || item.title, exact: true }).tap()
        await go(/Connect.*2\/2/)
        await expect(page.getByText(q.reveal, { exact: true })).toBeVisible()
        await go('Continue')
      }
      await go('Final question')
      await expect(page.getByText(listing.finalQuestion, { exact: true })).toBeVisible()
      const name = (id: string) => episode.people.find((p) => p.id === id)!.name
      const wrong = episode.suspects.find((id) => id !== episode.culprit)!
      await go(name(wrong))
      await go('Check my answer')
      await expect(page.getByText(episode.rebuttals[wrong], { exact: true })).toBeVisible()
      await go(name(episode.culprit))
      await go('Check my answer')
      await go('Continue')
      await page.reload()
      await go('Resume story')
      await expect(page.getByText(episode.solution[1], { exact: true })).toBeVisible()
      await go('Continue')
      await go(listing === radio ? 'Pick up the phone' : 'Go back to the pool')
      await go(episode.endings[path].choice)
      await expect(page.getByText(episode.endings[path].title, { exact: true })).toBeVisible()
      await go('Continue')
      await go('Continue')
      await go('Return to title')
      await page.reload()
      await expect(button(page, 'View ending')).toBeVisible()
      await go('Story library')
      await expect(button(page, 'Begin story · ' + story.title)).toBeVisible()
      expect(errors).toEqual([])
    })
  }

test('Independent story saves survive switching, reloading and a different story reset', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto(url)
  await begin(page, premiere)
  await tap(page, 'Messages')
  await tap(page, 'Mom')
  await tap(page, 'Pin evidence')
  await tap(page, 'Story menu')
  await tap(page, 'Return to title')
  await begin(page, radio)
  await tap(page, 'Story menu')
  await tap(page, 'Restart story')
  await tap(page, 'Erase and restart')
  await tap(page, 'Back')
  await page.reload()
  await begin(page, premiere, 'Resume story')
  await tap(page, 'Messages')
  await tap(page, 'Mom')
  await expect(button(page, 'Unpin evidence')).toBeInViewport()
})
