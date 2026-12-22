import type { Page } from '@playwright/test'

// Openings play for everyone except players who ask for less motion.
export async function skipOpening(page: Page) {
  if (await page.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches)) return
  await page.getByRole('button', { name: 'Skip opening', exact: true }).click()
}
