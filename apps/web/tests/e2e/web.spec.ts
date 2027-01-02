import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Locator, type Page } from '@playwright/test'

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

/** What this test left, and what a run that was stopped left before. */
async function forgetAll(way: Locator) {
  const forget = way.getByRole('button', { name: /^Take it off the list/ })
  for (let left = await forget.count(); left > 0; left -= 1) {
    await forget.first().press('Enter')
    await expect(forget).toHaveCount(left - 1)
  }
}

// One door for the whole family: one test after the other.
test.describe.configure({ mode: 'serial' })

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

    await forgetAll(way)
    await expect(kept).toBeFocused()
    await button(page, 'Close the door').press('Enter')
    await expect(envelope.getByText(/^The door to the web is closed\./)).toBeVisible()
    await expect(button(page, 'Open the door')).toBeFocused()
  },
)

/** The engine is invented in the usual installation, and its addresses lead nowhere. */
test(
  'an adult allows searches, reads the exact words, and brings a page that was found',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const kept = await openMat(page, 'Anouk')
    const envelope = page.getByRole('region', { name: 'From the web' })
    const search = envelope.getByRole('group', { name: 'Search for a page' })
    await expect(envelope.getByText(/^The door to the web is (open|closed)/)).toBeVisible()
    if (await button(page, 'Close the door').isVisible())
      await button(page, 'Close the door').click()
    await expect(search).toHaveCount(0)
    await button(page, 'Open the door').press('Enter')
    await expect(search.getByText('No search leaves.')).toBeVisible()
    await fits(page)

    await search.getByRole('button', { name: 'Allow searches' }).press('Enter')
    await expect(search).toBeFocused()
    await expect(search.getByText('This search engine is invented')).toBeVisible()
    await page.keyboard.press('Tab')
    await page.keyboard.press('ArrowDown')
    await expect(search.getByRole('radio', { name: 'Exercises' })).toBeChecked()
    await search.getByRole('combobox').selectOption('CE2')
    await expect(search.locator('.words')).toHaveText(
      'comparer des fractions unitaires exercices CE2',
    )
    await search.getByRole('button', { name: 'Search the web' }).press('Enter')
    const found = search.getByText(/^3 pages found for .*These pages do not exist\.$/)
    const noMore = search.getByText(/^The family asked for 20 searches in one day/)
    await expect(found.or(noMore)).toBeVisible()
    // After many runs in one day on the same installation, the limit answers. A new one has all its searches.
    test.skip(await noMore.isVisible(), 'The 20 searches of this family for today are used')
    await fits(page)

    const first = search.getByRole('list', { name: 'Pages to check' }).getByRole('listitem').first()
    await first.getByRole('button', { name: /^Bring it for Anouk/ }).press('Enter')
    await expect(first.getByText('It is on its way to the folder of Anouk.')).toBeVisible()
    const way = kept.getByRole('list', { name: 'On its way' })
    await expect(way.getByText(/has no way to the web/).first()).toBeVisible({ timeout: 20_000 })
    await forgetAll(way)
    await expect(way).toHaveCount(0)

    await search.getByRole('button', { name: 'Stop searches' }).press('Enter')
    await expect(search.getByRole('button', { name: 'Allow searches' })).toBeFocused()
    await expect(envelope.getByText(/^The door to the web is open/)).toBeVisible()
    await button(page, 'Close the door').press('Enter')
    await expect(search).toHaveCount(0)
  },
)
