import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { openMat } from './library'
import { outOfScreen, signIn } from './person'
import { printedPage, printedPdf } from './school-page'

// One after the other: the server takes one file at a time from one person, and one reading at a time.
test.describe.configure({ mode: 'default' })

const LINES = [
  'Exercise 4. Sharing a cake.',
  'Lea cuts a round cake into eight equal parts and eats two of them.',
  'Her brother eats one part and gives one part to their neighbour.',
  'What fraction of the cake is left on the plate this evening?',
  'Page 12',
]
const text = (page: Page) => page.getByRole('region', { name: 'The text of this page' })
const line = (page: Page, number: number) =>
  text(page).getByRole('textbox', { name: `Line ${number}`, exact: true })
const row = (page: Page, number: number) =>
  text(page)
    .getByRole('listitem')
    .nth(number - 1)

/** A file is kept for this child, then its text is asked for and read for real. */
async function openText(page: Page, name: string, file?: { mimeType: string; buffer: Buffer }) {
  const kept = await openMat(page, name)
  const sent = file ?? { mimeType: 'image/jpeg', buffer: await printedPage(page, LINES) }
  await page.getByLabel('Choose files').setInputFiles({ name: 'x', ...sent })
  await page.getByRole('button', { name: `Keep it for ${name}` }).click()
  await kept.getByRole('button', { name: /^Text/ }).click()
  await expect(line(page, 1)).toBeVisible({ timeout: 25_000 })
  return kept
}

/** Each strip holds ink, and white paper above and under it. `red` counts the points of a red ink. */
async function inkOf(page: Page) {
  await expect(text(page).locator('canvas').first()).toBeVisible()
  const found = []
  for (const strip of await text(page).locator('canvas').all())
    found.push(
      await strip.evaluate((canvas: HTMLCanvasElement) => {
        const { width, height } = canvas
        const points = canvas.getContext('2d')?.getImageData(0, 0, width, height).data ?? []
        let [ink, edge, red] = [0, 0, 0]
        for (let y = 0; y < height; y += 1)
          for (let x = 0; x < width; x += 1) {
            const at = (y * width + x) * 4
            if ((points[at + 1] ?? 255) >= 120) continue
            ink += 1
            if (y === 0 || y === height - 1) edge += 1
            if ((points[at] ?? 0) > 150) red += 1
          }
        return { ink, edge, red }
      }),
    )
  return found
}

test(
  'a page is read, then corrected line by line under its own strips',
  { tag: '@up' },
  async ({ page }) => {
    const kept = await openText(page, 'Alba')
    await expect(text(page).getByRole('textbox')).toHaveCount(LINES.length)
    await expect(line(page, 1)).toHaveValue('Exercise 4. Sharing a cake.')
    for (const { ink, edge } of await inkOf(page)) {
      expect(ink).toBeGreaterThan(200)
      expect(edge).toBe(0)
    }

    // With the keyboard alone.
    await line(page, 1).focus()
    await page.keyboard.press('End')
    await page.keyboard.type(' (2)')
    await page.keyboard.press('Enter')
    await expect(line(page, 2)).toBeFocused()
    await expect(line(page, 2)).toHaveValue(LINES[1] ?? '')
    await expect(row(page, 1).getByText('Kept.')).toBeVisible()
    await line(page, 5).fill('')
    await page.keyboard.press('Enter')
    await expect(row(page, 5).getByText('This line is left out.')).toBeVisible()

    await text(page).getByRole('button', { name: 'Close the text' }).click()
    await expect(page.getByText('Put a page here')).toBeVisible()
    await expect(kept.getByRole('button', { name: /^Text/ })).toBeFocused()
    await page.reload()
    await page.getByRole('radio', { name: 'Alba', exact: true }).check()
    await kept.getByRole('button', { name: /^Text/ }).click()
    await expect(line(page, 1)).toHaveValue('Exercise 4. Sharing a cake. (2)')
    await expect(line(page, 5)).toHaveValue('')
    await row(page, 5)
      .getByRole('button', { name: /^Put back/ })
      .click()
    await expect(line(page, 5)).toHaveValue('Page 12')
  },
)

test(
  'each page of a PDF is shown in strips, and only the page that is being read',
  { tag: '@up' },
  async ({ page }) => {
    const back = ['Answers for the adults.', 'Two parts of eight are left.']
    const buffer = await printedPdf(page, [
      { ink: '#111111', lines: LINES },
      { ink: '#c00000', lines: back },
    ])
    await openText(page, 'Dora', { mimeType: 'application/pdf', buffer })
    await expect(text(page).getByText('Page 1 of 2')).toBeVisible()
    await expect(line(page, 2)).toHaveValue(LINES[1] ?? '')
    const first = await inkOf(page)
    expect(first.length).toBeGreaterThanOrEqual(LINES.length)
    for (const { ink, edge, red } of first) {
      expect(ink).toBeGreaterThan(200)
      expect([edge, red]).toEqual([0, 0])
    }
    await text(page).getByRole('button', { name: 'Next page' }).click()
    await expect(text(page).getByText('Page 2 of 2')).toBeVisible()
    await expect(line(page, 1)).toHaveValue(back[0] ?? '')
    const second = await inkOf(page)
    expect(second.length).toBeGreaterThanOrEqual(back.length)
    for (const { ink, edge, red } of second) {
      expect(red).toBeGreaterThan(ink / 2)
      expect(edge).toBe(0)
    }
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  },
)

test(
  'two people correct one line together, and the second one chooses',
  { tag: '@up' },
  async ({ page, browser }) => {
    await openText(page, 'Basile')
    const other = await (await browser.newContext()).newPage()
    await signIn(other, 'demo-parent')
    await other.goto('/library/import?lang=en')
    await other.getByRole('radio', { name: 'Basile', exact: true }).check()
    await other.getByRole('button', { name: /^Text/ }).click()
    await expect(line(other, 4)).toBeVisible()

    await line(page, 4).fill('What fraction is left: 1/6 or 1/8?')
    await line(other, 4).fill('What fraction is left?')
    await line(other, 3).focus()
    await expect(row(other, 4).getByText('Kept.')).toBeVisible()
    await line(page, 3).focus()
    await expect(row(page, 4).getByText(/^Another adult changed this line/)).toBeVisible()
    await expect(row(page, 4).getByText('What fraction is left?', { exact: true })).toBeVisible()
    await expect(line(page, 4)).toHaveValue('What fraction is left: 1/6 or 1/8?')
    // Two different lines do not meet.
    await line(other, 2).fill('Lea cuts a cake.')
    await line(other, 3).focus()
    await expect(row(other, 2).getByText('Kept.')).toBeVisible()

    await row(page, 4)
      .getByRole('button', { name: /^Keep mine/ })
      .click()
    await expect(row(page, 4).getByText('Kept.')).toBeVisible()
    await other.reload()
    await other.getByRole('radio', { name: 'Basile', exact: true }).check()
    await other.getByRole('button', { name: /^Text/ }).click()
    await expect(line(other, 4)).toHaveValue('What fraction is left: 1/6 or 1/8?')
    await expect(line(other, 2)).toHaveValue('Lea cuts a cake.')
    await other.context().close()
  },
)

for (const width of [320, 1440]) {
  test(`the text fits ${width} px and axe finds nothing`, { tag: '@up' }, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    await openText(page, `Cleo ${width}`)
    await line(page, 2).fill('')
    await line(page, 1).fill('Exercise 5.')
    await line(page, 3).focus()
    await expect(row(page, 1).getByText('Kept.')).toBeVisible()
    expect(await outOfScreen(page)).toEqual([])
    // On a narrow screen a long strip is folded, and nothing lies over the words that were read.
    const first = row(page, 1).locator('canvas')
    const lowest = await first.evaluateAll((all) =>
      Math.max(...all.map((one) => one.getBoundingClientRect().bottom)),
    )
    expect(lowest).toBeLessThanOrEqual((await line(page, 1).boundingBox())?.y ?? 0)
    expect(await row(page, 3).locator('canvas').count()).toBeGreaterThan(width === 320 ? 1 : 0)
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  })
}
