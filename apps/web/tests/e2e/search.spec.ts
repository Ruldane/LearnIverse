import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { emptyFolder, openMat } from './library'
import { outOfScreen } from './person'
import { printedPdf } from './school-page'

// One after the other, like the corrections: one person sends one file at a time.
test.describe.configure({ mode: 'default' })

const ink = '#111111'
const filler = Array.from(
  { length: 12 },
  (_, at) => `Draw the line number ${at + 20} with a ruler.`,
)
const SHEETS = [
  { ink, lines: ['Exercise 1. The weather.', 'Is it raining today?'] },
  { ink, lines: ['Exercise 2. Measures.', ...filler, 'Léa partage un gâteau : 1/6 ou 1/8 ?'] },
  { ink, lines: ['Exercise 3. The map.', 'Where is the river?'] },
]
const text = (page: Page) => page.getByRole('region', { name: 'The text of this page' })

/** A booklet of three pages is kept for the child whose folder is open. */
async function keepBooklet(page: Page, name: string) {
  const kept = page.getByRole('region', { name: `Kept for ${name}` })
  const buffer = await printedPdf(page, SHEETS)
  const file = { name: 'x', mimeType: 'application/pdf', buffer }
  await page.getByLabel('Choose files').setInputFiles(file)
  await page.getByRole('button', { name: `Keep it for ${name}` }).click()
  await expect(kept.getByRole('button', { name: /^Text/ })).toBeVisible()
  return kept
}

const look = async (page: Page, words: string) => {
  await page.getByRole('searchbox', { name: 'Find a page' }).fill(words)
  await page.keyboard.press('Enter')
}
const says = (page: Page) => page.getByRole('search').getByRole('status')

for (const width of [320, 1440])
  test(
    `a page is found by its words, then opened at the line, ${width} px wide`,
    { tag: '@up' },
    async ({ page }) => {
      await page.setViewportSize({ width, height: 800 })
      const addresses: string[] = []
      page.on('request', (asked) => addresses.push(decodeURIComponent(asked.url())))
      await openMat(page, `Nour ${width}`)
      const kept = await keepBooklet(page, `Nour ${width}`)
      // Nobody asked for the text yet, and the page says it.
      await look(page, 'gateau')
      await expect(says(page)).toContainText('No page that was read holds all these words.')
      await expect(says(page)).toContainText('not searched: 1.')
      await page.getByRole('button', { name: 'Show every document' }).click()
      await kept.getByRole('button', { name: /^Text/ }).click()
      await expect(text(page).getByText('Page 1 of 3')).toBeVisible({ timeout: 25_000 })
      await text(page).getByRole('button', { name: 'Close the text' }).click()

      await look(page, 'GATEAUX 1/8')
      await expect(says(page)).toContainText('Pages found: 1.')
      await expect(kept.getByText('Léa partage un gâteau : 1/6 ou 1/8 ?')).toBeVisible()
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
      expect(addresses.filter((address) => /gateau/i.test(address))).toEqual([])

      await kept.getByRole('button', { name: /^Open page 2/ }).press('Enter')
      await expect(text(page).getByText('Page 2 of 3')).toBeVisible()
      await expect(text(page).locator('.found')).toBeFocused()
      // The strips come after the words, and push the line down.
      await expect(text(page).locator('canvas').first()).toBeAttached()
      await expect(text(page).locator('.found canvas').first()).toBeInViewport()
      await expect(text(page).locator('.found').getByRole('textbox')).toBeInViewport()
      await expect(text(page).locator('.found').getByRole('textbox')).toHaveValue(/gâteau/)
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    },
  )

for (const width of [320, 1440])
  test(`a page is found by its meaning, ${width} px wide`, { tag: '@up' }, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    await openMat(page, `Ines ${width}`)
    const kept = await keepBooklet(page, `Ines ${width}`)
    await kept.getByRole('button', { name: /^Text/ }).click()
    await expect(text(page).getByText('Page 1 of 3')).toBeVisible({ timeout: 25_000 })
    await text(page).getByRole('button', { name: 'Close the text' }).click()
    // The text comes first, the meaning a moment later.
    await expect(async () => {
      await look(page, 'will we need an umbrella')
      await expect(says(page)).toContainText('perhaps speak of the same thing', { timeout: 1_500 })
      await expect(says(page)).not.toContainText('not read yet', { timeout: 500 })
    }).toPass({ timeout: 25_000 })
    await expect(says(page)).toContainText('No page that was read holds all these words.')
    const first = kept.locator('.found-pages li').first()
    await expect(first).toContainText('Perhaps, by its meaning')
    await expect(first).toContainText('Is it raining today?')
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    await first.getByRole('button', { name: /^Open page 1 Perhaps/ }).press('Enter')
    await expect(text(page).locator('.found')).toBeFocused()
  })

test(
  'a correction is found at once, and never for another child',
  { tag: '@up' },
  async ({ page }) => {
    await openMat(page, 'Omar', 'Paula')
    const kept = await keepBooklet(page, 'Omar')
    await kept.getByRole('button', { name: /^Text/ }).click()
    const first = text(page).getByRole('textbox', { name: 'Line 1', exact: true })
    await expect(first).toBeVisible({ timeout: 25_000 })
    await first.fill('Exercise 1. The thunderstorm.')
    await first.press('Enter')
    await expect(text(page).getByText('Kept.', { exact: true })).toBeVisible()
    await look(page, 'thunderstorm')
    await expect(says(page)).toContainText('Pages found: 1.')
    await look(page, 'weather')
    await expect(says(page)).toContainText('No page that was read holds all these words.')

    await emptyFolder(page, 'Paula')
    await keepBooklet(page, 'Paula')
    await look(page, 'thunderstorm')
    await expect(says(page)).toContainText('No page that was read holds all these words.')
  },
)
