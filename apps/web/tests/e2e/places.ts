import { AxeBuilder } from '@axe-core/playwright'
import { expect, type Locator, type Page } from '@playwright/test'

import { outOfScreen } from './person'

export const places = (page: Page) =>
  page.getByRole('navigation', { name: 'Where do you want to work?' })

/** A former run may have left the child at the harbour. */
export const onTheMat = (page: Page) =>
  places(page).getByRole('button', { name: 'On the mat' }).click()

/** Less people or less parts: a longer piece. The numbers are read on the page, as a child does. */
export async function longer(pieces: Locator) {
  await expect(pieces).toHaveCount(2)
  const parts = (await pieces.allInnerTexts()).map((text) =>
    Number(/1\/(\d+)|(\d+) friends/.exec(text)?.slice(1).find(Boolean)),
  )
  const [first = 0, second = 0] = parts
  return pieces.nth(first < second ? 0 : 1)
}

/** At four widths: no sideways scroll, no fault for the automatic check, and nothing too small to touch. */
export async function fits(page: Page) {
  for (const width of [320, 360, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    for (const target of await page
      .locator('main button, .places button, .how-to-see button, footer button, .listen button')
      .all()) {
      expect((await target.boundingBox())?.height).toBeGreaterThanOrEqual(48)
    }
  }
}
