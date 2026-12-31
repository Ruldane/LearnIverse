import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

/** What the printer would receive: the size of each page, in points. */
async function pagesOf(page: Page) {
  const pdf = (await page.pdf({ preferCSSPageSize: true })).toString('latin1')
  return [...pdf.matchAll(/\/MediaBox\s*\[\s*0 0 ([\d.]+) ([\d.]+)\s*\]/g)].map((found) =>
    found.slice(1).map((size) => Math.round(Number(size))),
  )
}

const A4 = [595, 842]
const LETTER = [612, 792]

test('a worksheet and its key are printed apart', { tag: '@up' }, async ({ page }) => {
  test.slow()
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Leo')
  await page.getByRole('link', { name: 'Open the answer key' }).click()
  await expect(page.getByRole('heading', { name: 'Answer key' })).toBeVisible()
  const solutions = await page.locator('.printed ol li').allInnerTexts()
  expect(solutions).toHaveLength(6)
  await page.goto('/print/answers?lang=en&paper=a4')
  await expect(page.getByRole('button', { name: 'Print' })).toBeVisible()
  expect(await pagesOf(page)).toEqual([A4])

  await page.goto('/')
  await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
  await expect(page.getByRole('link', { name: 'Open the worksheet' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Open the answer key' })).toHaveCount(0)
  const received: Promise<string>[] = []
  page.on('response', (response) => received.push(response.text().catch(() => '')))
  await page.getByRole('link', { name: 'Open the worksheet' }).click()
  await expect(page.getByRole('list', { name: 'Exercises' }).getByRole('listitem')).toHaveCount(6)
  await page.goto('/print/answers?lang=en')
  await expect(page.getByText('The answer key cannot be shown.')).toBeVisible()
  const texts = (await Promise.all(received)).join('\n')
  expect(texts).toContain('Colour one part of each strip')
  for (const solution of solutions) expect(texts).not.toContain(solution.trim())
})

test('the paper keeps each exercise whole', { tag: '@up' }, async ({ page }) => {
  test.slow()
  await signIn(page, 'demo-parent')
  for (const [lang, paper, size] of [
    ['en', 'a4', A4],
    ['en', 'letter', LETTER],
    ['fr', 'a4', A4],
    ['fr', 'letter', LETTER],
  ] as const) {
    await page.goto(`/print?lang=${lang}&paper=${paper}`)
    await expect(page.locator('.printed ol > li')).toHaveCount(6)
    expect(await pagesOf(page), `${lang} ${paper}`).toEqual([size, size])
  }
  await page.emulateMedia({ media: 'print' })
  const strips = await page.locator('.printed .strip').evaluateAll((all) =>
    all.map((one) => {
      const { left, width } = one.getBoundingClientRect()
      return [Math.round(left), Math.round((width / 96) * 25.4)]
    }),
  )
  expect(strips.length).toBe(8)
  expect(new Set(strips.map(String)).size).toBe(1)
  expect(strips[0]?.[1]).toBe(150)
  await expect(page.getByRole('navigation')).toHaveCount(0)
  await expect(page.getByRole('button')).toHaveCount(0)
  await page.emulateMedia({ media: 'screen' })
  for (const width of [320, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }
})
