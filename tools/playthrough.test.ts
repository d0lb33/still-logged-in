import { test, expect } from '@playwright/test'
import { skipOpening } from './opening'
import { nightShift, story } from '../src/story'

test.use({ launchOptions: { channel: 'chrome' } })
for (const [slot, viewport] of [
  { width: 1300, height: 800 },
  { width: 375, height: 720 },
  { width: 867, height: 635 },
].entries()) {
  const index = slot % 2
  test('Complete the case at ' + viewport.width, async ({ page }) => {
    test.setTimeout(130000)
    page.setDefaultTimeout(6500)
    const errors: string[] = []
    page.on('pageerror', (e) => errors.push(e.message))
    await page.setViewportSize(viewport)
    const btn = (name: string | RegExp) => page.getByRole('button', { name, exact: typeof name === 'string' })
    const click = (name: string | RegExp) => btn(name).click()
    const capture = async (label: string) => {
      if (!process.env.PREVIEW_DIR) return
      await page.waitForTimeout(930)
      await page.screenshot({ path: process.env.PREVIEW_DIR + '/' + label + viewport.width + '.png' })
    }
    const advance = async (count: number) => {
      for (let frame = 0; frame < count; frame++) await click('Continue')
    }
    const openPhone = async () => {
      await advance(2)
      await click('Open Maya’s phone')
    }
    const ending = story.endings[index]
    const readEnding = async (restored = false, direct = false) => {
      if (!direct) {
        await expect(page.getByText(ending.title, { exact: true })).toBeVisible()
        await advance(2)
        await expect(page.getByText(ending.paragraphs[4], { exact: true })).toBeVisible()
        await click('Watch the night shift')
      }
      await click('Pause film')
      for (let n = 0; n < 7; n++) await click('Next frame')
      await expect(
        page.getByText('For the first time in eighteen years, your sister turns hers off.', { exact: true }),
      ).toBeVisible()
      if (restored) {
        await click('Next frame')
        if (direct) await capture('sky')
        await expect(page.getByText(nightShift.codas[index][2], { exact: true })).toBeVisible()
        await expect(btn('Revisit Maya’s phone')).toBeVisible()
      } else {
        await expect(btn('Find Maya’s film')).toBeVisible()
      }
    }
    const narrow = viewport.width < 720
    await page.goto(process.env.GAME_URL || 'http://localhost:8081')
    if (narrow) await click('Mute soundtrack')
    await click('Begin story')
    await skipOpening(page)
    await openPhone()

    // Check the guide’s links to both the phone and the board, including spoiler gating.
    const tab = (name: string) => page.getByRole('tab', { name, exact: true })
    await click('Case guide')
    await expect(btn('Give me a hint')).toBeVisible()
    await capture('guide')
    await tab('People').click()
    await expect(btn('Read about Maya Vale')).toBeVisible()
    await expect(btn('Read about Daniel Vale')).toHaveCount(0)
    await click('Read about Ruth Vale')
    await expect(btn('Pin evidence')).toBeVisible()
    await click('Phone home')
    await click('Case guide')
    await tab('People').click()
    await tab('Help').click()
    await click('Open evidence board')
    await click('Show a hint')
    await expect(page.getByText(story.questions[0].hints[0], { exact: true })).toBeVisible()
    for (const [i, deduction] of story.questions.entries()) {
      await expect(page.getByText(deduction.prompt, { exact: true })).toBeVisible()
      if (i === 3) {
        await click('Case guide')
        await tab('People').click()
        await expect(btn('Read about Daniel Vale')).toBeVisible()
        await click('Close guide')
      }
      if (narrow) await click('Phone')
      const clues = (deduction.solutions[index] ?? deduction.solutions[0]).map((id) =>
        story.items.find((item) => item.id === id)!,
      )
      const tryStatement = narrow && deduction.reconstruction === 'photo'
      if (tryStatement) clues.push(story.items.find((item) => item.id === 'strip')!)
      for (const item of clues) {
        await click('Search phone')
        await page.getByRole('textbox', { name: 'Search all apps' }).fill(item.title)
        const title = page.getByText(item.title, { exact: true })
        await page.getByRole('button').filter({ has: title }).first().click()
        if (i < 2) {
          await click('Play sound clue')
          await expect(btn('Pause sound clue')).toBeVisible()
          if (item.id === 'take') await capture('audio')
          await click('Pause sound clue')
        }
        await click('Pin evidence')
        await expect(btn('Unpin evidence')).toBeVisible()
        await click('Phone home')
      }
      if (narrow) await click('Evidence board')
      const pick = (item: (typeof clues)[number]) =>
        page.getByRole('checkbox', { name: item.label || item.title, exact: true }).click()
      await pick(clues[0])
      if (tryStatement) {
        // Both phone testers proved the omission before finding its time.
        await pick(clues[2])
        await click(/Connect.*2\/2/)
        await expect(page.getByText(/The photos show what Kit left out.*time/)).toBeInViewport()
        await capture('timestamp')
      }
      await pick(clues[1])
      if (i === 0) await capture('pair')
      await click(/Connect.*2\/2/)
      if (deduction.reconstruction === 'sync') {
        await expect(btn('Move earlier')).toBeVisible()
        await capture('sync')
        if (narrow) {
          await page.reload()
          await click('Resume story')
          await click('Help me align')
          await click('Align for me')
        } else {
          for (let j = 0; j < 4; j++) await click('Move earlier')
        }
        await click('Lock time')
      }
      if (deduction.reconstruction === 'access') {
        await capture('access')
        if (narrow) {
          await click('Help me trace the pass')
          await click('Trace for me')
        } else {
          await click('Entry 9:09:41')
          await click('Exit 9:14:02')
        }
        await click('Check route')
        await capture('keys')
        if (narrow) {
          await click('Phone')
          await click('Evidence board')
          await click('Help me place the keys')
          await click('Place keys for me')
        } else {
          await click('Give star to Ruth Vale')
          await click('Give moon to Sam Bell')
          await click('Give sun to Kit Reyes')
        }
        await click('Confirm access')
      }
      if (deduction.reconstruction === 'photo') {
        await capture('faces')
        await expect(btn('Identify Sam Bell')).toBeInViewport({ ratio: 0.6 })
        if (narrow) {
          await click('Help me compare')
          await click('Match faces for me')
        } else {
          await click('Identify Sam Bell')
          await click('Identify Kit Reyes')
        }
        await click('Compare faces')
        if (narrow) {
          await click('Help me read the strip')
          await click('Select frames for me')
        } else {
          await click('Frame 3')
          await click('Frame 4')
        }
        await click('Save frames')
      }
      if (deduction.reconstruction === 'splice') {
        await click(/Clip 2/)
        await expect(page.getByText('That little hiccup is there both times.')).toBeVisible()
        if (narrow) {
          await click('Help me find the edit')
          await click('Restore for me')
        } else await click(/Clip 1/)
        await capture('splice')
        await click('Restore recording')
      }
      if (i === 5) await capture('proof')
      await expect(page.getByText(deduction.reveal, { exact: true })).toBeVisible()
      if (i === 1) {
        await page.reload()
        await click('Resume story')
        await expect(page.getByText(deduction.reveal, { exact: true })).toBeVisible()
      }
      await click('Continue')
      if (i === 2) {
        await expect(btn('Suspect Kit Reyes')).toBeVisible()
        await capture('theory')
        await expect(btn('Suspect Kit Reyes')).toBeInViewport({ ratio: 0.8 })
        if (narrow) {
          await click('Keep an open mind')
        } else {
          await click('Suspect Kit Reyes')
          const unseen = page.getByText('One photo could cost Kit’s family their home.', { exact: true })
          await expect(unseen).toHaveCount(0)
          await click('Read the conversation')
          const lastText = story.items.find((item) => item.id === 'kit')!.lines!.at(-1)!.text!
          await expect(
            page.getByTestId('message-history').getByText(lastText, { exact: true }),
          ).toBeInViewport()
          await click('Compare notes')
          await expect(unseen).toBeVisible()
          await click('Keep Kit as a lead')
        }
      }
    }
    await click('Name the killer')
    await page.getByRole('radio', { name: 'Kit Reyes' }).click()
    await capture('accuse')
    await click('Test my case')
    await expect(btn('Accuse Kit Reyes')).toBeVisible()
    await capture('clock')
    if (narrow) {
      await click('Accuse Kit Reyes')
      await expect(page.getByText(/two stamps record one instant/)).toBeVisible()
      await click('Help with the clocks')
      await click('Set time for me')
    } else {
      for (let n = 0; n < 7; n++) await click('Add a minute')
      await page.reload()
      await click('Resume story')
    }
    await expect(page.getByText('9:12:14', { exact: true })).toBeVisible()
    await expect(btn('Accuse Kit Reyes')).toBeVisible()
    for (const id of [...story.suspects.filter((id) => id !== story.culprit), story.culprit]) {
      const person = story.people.find((p) => p.id === id)!
      await page.getByRole('radio', { name: person.name }).click()
      await click('Accuse ' + person.name)
      if (id !== story.culprit)
        await expect(page.getByText(story.rebuttals[id], { exact: true })).toBeVisible()
    }
    await advance(2)
    await capture('confess')
    if (narrow) {
      await page.reload()
      await click('Resume story')
      await expect(page.getByText(story.solution[4], { exact: true })).toBeVisible()
    }
    await advance(1)
    await expect(page.getByText(story.solution[6], { exact: true })).toBeVisible()
    await capture('admission')
    await advance(2)
    await capture('ring')
    await click('Answer')
    await click(ending.choice)
    await readEnding()
    await click('Return to title')
    await page.reload()
    await click('View ending')
    await readEnding()

    // A finished save still has access to Maya’s phone and the optional film.
    await click('Find Maya’s film')
    const guide = page.getByRole('dialog')
    for (const [i, hint] of nightShift.hints.entries()) {
      await expect(guide.getByText(nightShift.title, { exact: true })).toBeVisible()
      await expect(guide.getByText(hint, { exact: true })).toBeVisible()
      await click('Show record links')
      await click('Open ' + story.items.find((item) => item.id === nightShift.ids[i])!.title)
      await expect(btn('Pin evidence')).toBeVisible()
      if (i === 0) {
        const photo = story.items.find((item) => item.id === nightShift.ids[i])!
        await click('Enlarge ' + photo.title)
        await click('Zoom in')
        await click(/Tap to fit/)
        await click('Close photo')
      }
      await click('Lost film')
    }
    await expect(guide.getByText(nightShift.reveal, { exact: true })).toBeVisible()
    if (narrow) {
      await click('Help me focus')
      await click('Set focus for me')
    } else {
      await click('Focus position 8')
      await expect(guide.getByText('Almost sharp')).toBeVisible()
      await click('Focus right')
    }
    await capture('focus')
    await click('Restore film')
    await guide.getByRole('button', { name: 'Watch extended cut', exact: true }).click()
    await readEnding(true, true)
    await click('Return to title')
    await page.reload()
    await click('View ending')
    await readEnding(true)
    await click('Return to title')
    await click('Story menu')
    await click('Restart story')
    await click('Erase and restart')
    await skipOpening(page)
    await openPhone()
    if (narrow) await click('Evidence board')
    await expect(page.getByText(story.questions[0].prompt, { exact: true })).toBeVisible()
    expect(errors).toEqual([])
  })
}

test('Small phone, reduced motion, guided correction without sound', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  page.setDefaultTimeout(6500)
  const press = async (name: string | RegExp) =>
    page.getByRole('button', { name, exact: typeof name === 'string' }).click()
  const select = async (name: string) => page.getByRole('checkbox', { name, exact: true }).click()
  await page.goto(process.env.GAME_URL || 'http://localhost:8081')
  await press('Begin story')
  await press('Continue')
  await press('Continue')
  await press('Open Maya’s phone')
  await press('Case guide')
  await page.getByRole('tab', { name: 'People' }).click()
  await press('Read about Ruth Vale')
  await press('Pin evidence')
  await press('Case guide')
  await press('Give me a hint')
  await press('Give me another hint')
  await press('Reveal the clues')
  await press('Open One last bow')
  await press('Pin evidence')
  await press('Evidence board')
  await select('Mom')
  await select('One last bow')
  await press(/Connect.*2\/2/)
  await press('Keep the lead')
  await expect(page.getByRole('button', { name: 'Deselect One last bow' })).toBeVisible()
  await press('View clue Kitchen floor, take 7')
  await press('Pin evidence')
  await press('Evidence board')
  await select('Kitchen floor, take 7')
  await press(/Connect.*2\/2/)
  await expect(page.getByText(story.questions[0].reveal, { exact: true })).toBeVisible()
  await press('Continue')
  await expect(page.getByText(story.questions[1].prompt, { exact: true })).toBeVisible()
})

// Fast-forward a private QA profile to a completed case so the reel can run
// in real time. Both choices and the save path are exercised end to end above.
test('The night shift plays through, can pause and rewind, and waits for reduced-motion readers', async ({
  page,
}) => {
  test.setTimeout(78000)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  const btn = (name: string) => page.getByRole('button', { name, exact: true })
  const click = (name: string) => btn(name).click()
  await page.addInitScript(({ key, value }) => localStorage.setItem(key, value), {
    key: 'still-logged-in/v1/' + story.id,
    value: JSON.stringify({
      started: true,
      solved: story.questions.length,
      proofs: story.questions.map((q) => q.solutions[0]),
      ending: 0,
      projected: true,
      readIds: nightShift.ids,
      theory: 'open',
    }),
  })
  await page.goto(process.env.GAME_URL || 'http://localhost:8081')
  await click('View ending')
  await click('Continue')
  await click('Continue')
  await click('Watch the night shift')
  await click('Pause film')
  await expect(page.getByText(nightShift.codas[0][0], { exact: true })).toBeVisible()
  await click('Next frame')
  await click('Next frame')
  await click('Previous frame')
  await expect(
    page.getByText('After the fire, you slept in your shoes. Every night Maya put stars on your ceiling.', {
      exact: true,
    }),
  ).toBeVisible()
  await click('Play film')
  await expect(page.getByText('Your window.', { exact: true })).toBeVisible({ timeout: 44000 })
  await expect(
    page.getByText('For the first time in eighteen years, your sister turns hers off.', { exact: true }),
  ).toBeVisible({ timeout: 8000 })
  await expect(page.getByText(nightShift.codas[0][2], { exact: true })).toBeVisible({ timeout: 8000 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await click('Replay film')
  await expect(btn('Pause film')).toHaveCount(0)
  await expect(page.getByText(nightShift.codas[0][0], { exact: true })).toBeVisible()
  for (let i = 0; i < 8; i++) await click('Next frame')
  await click('Return to title')
  await expect(btn('View ending')).toBeVisible()
})
