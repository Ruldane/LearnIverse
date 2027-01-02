import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { openMat } from './library'
import { outOfScreen } from './person'

const ADDRESS = `https://school.example/${'a-long-name-'.repeat(8)}.pdf`
const button = (page: Page, name: string | RegExp) => page.getByRole('button', { name })

async function fits(page: Page) {
  for (const width of [320, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }
}

/** In the usual installation, a second door stays closed: nothing of this test reaches the Internet. */
test(
  'an adult opens the door, gives an address, reads why nothing came, and closes the door',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const kept = await openMat(page, 'Anouk')
    const envelope = page.getByRole('region', { name: 'From the web' })
    await expect(envelope.getByText(/^The door to the web is (open|closed)/)).toBeVisible()
    // The door stays between two runs, and so does an address that a stopped run left.
    if (await button(page, 'Close the door').isVisible())
      await button(page, 'Close the door').click()
    await expect(envelope.getByText('The door to the web is closed.')).toBeVisible()
    await expect(page.getByLabel('Address of a page, a PDF or a picture')).toHaveCount(0)
    await fits(page)

    await button(page, 'Open the door').press('Enter')
    await expect(envelope.getByText(/^The door to the web is open\. Opened by you/)).toBeVisible()
    await expect(page.getByLabel('Address of a page, a PDF or a picture')).toBeFocused()
    await page.keyboard.type(ADDRESS)
    await page.keyboard.press('Enter')
    await expect(envelope.getByText('It is on its way to the folder of Anouk.')).toBeVisible()
    const way = kept.getByRole('list', { name: 'On its way' })
    await expect(way.getByText(/has no way to the web/).first()).toBeVisible({ timeout: 20_000 })
    await expect(way.getByText('school.example').first()).toBeVisible()
    await fits(page)

    const forget = way.getByRole('button', { name: /^Take it off the list/ })
    for (let left = await forget.count(); left > 0; left -= 1) {
      await forget.first().press('Enter')
      await expect(forget).toHaveCount(left - 1)
    }
    await expect(kept).toBeFocused()
    await button(page, 'Close the door').press('Enter')
    await expect(envelope.getByText(/^The door to the web is closed\./)).toBeVisible()
    await expect(button(page, 'Open the door')).toBeFocused()
  },
)
