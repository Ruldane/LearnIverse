import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { A4, LETTER, pagesOf } from './paper'
import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'
import { places } from './places'

const MILLIMETRE = 96 / 25.4
const sheets = (page: Page) => page.getByRole('navigation', { name: 'One sheet for each place' })
const sizes = (page: Page, name: string) =>
  page.locator(name).evaluateAll((all) =>
    all.map((one) => {
      const { left, width, height } = one.getBoundingClientRect()
      return { left, width, height }
    }),
  )

/** Which sheet the server gives to the child of this session, in their place. */
const given = (page: Page) =>
  page.evaluate(async () => {
    const asked = '/api/v1/worksheets/unit_fractions?locale=en&world=chosen'
    return ((await (await fetch(asked)).json()) as { world: string }).world
  })

for (const [world, width] of [
  ['harbour', { a4: 267, letter: 249 }],
  ['workshop', { a4: 180, letter: 185 }],
] as const) {
  test(`two pages for the ${world}, on the two papers`, { tag: '@up' }, async ({ page }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    for (const lang of ['en', 'fr']) {
      for (const [paper, upright] of [
        ['a4', A4],
        ['letter', LETTER],
      ] as const) {
        await page.emulateMedia({ media: null })
        await page.goto(`/print?lang=${lang}&paper=${paper}&world=${world}`)
        await expect(page.locator('.printed ol > li')).toHaveCount(6)
        const size = world === 'harbour' ? upright.toReversed() : upright
        expect(await pagesOf(page), `${lang} ${paper}`).toEqual([size, size])

        // Between the margins of this paper, as the printer draws it.
        await page.emulateMedia({ media: 'print' })
        await page.setViewportSize({ width: Math.floor(width[paper] * MILLIMETRE), height: 900 })
        expect(await outOfScreen(page)).toEqual([])
        const strips = await sizes(page, 'li .strip')
        expect(strips).toHaveLength(6)
        expect(new Set(strips.map((one) => Math.round(one.left))).size).toBe(1)
        for (const strip of strips) expect(Math.round(strip.width / MILLIMETRE)).toBe(150)
        // A child writes a fraction there.
        const [name, least] = world === 'harbour' ? ['.paper-boat rect', 17] : ['.blank', 8]
        const toFill = await sizes(page, name)
        expect(toFill).toHaveLength(world === 'harbour' ? 6 : 12)
        for (const one of toFill) expect(one.height / MILLIMETRE).toBeGreaterThanOrEqual(least)
      }
    }
    await expect(page.getByRole('navigation')).toHaveCount(0)
    await page.emulateMedia({ media: 'screen' })
    for (const wide of [320, 768, 1440]) {
      await page.setViewportSize({ width: wide, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }
  })
}

test('a child prints the sheet of their place', { tag: '@up' }, async ({ page }) => {
  test.slow()
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Ruth')
  await who(page).getByRole('button', { name: 'Open Ruth', exact: true }).click()
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  const harbour = places(page).getByRole('button', { name: 'At the harbour' })
  await harbour.click()
  await expect(page.locator('.harbour')).toBeVisible()
  await expect.poll(() => given(page)).toBe('harbour')

  await page.goto('/print?lang=en&paper=letter')
  await expect(page.getByRole('img', { name: /^A boat to load/ })).toHaveCount(2)
  await expect(sheets(page).getByRole('link', { name: 'At the harbour' })).toHaveAttribute(
    'aria-current',
    'true',
  )
  const waiting = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Download the PDF' }).click()
  expect((await waiting).suggestedFilename()).toBe('learniverse-worksheet-harbour-1-en-letter.pdf')

  await sheets(page).getByRole('link', { name: 'In the workshop' }).click()
  await expect(page.locator('.to-finish')).toHaveCount(6)
  await page.getByRole('link', { name: 'Français' }).click()
  await expect(page.locator('.to-finish').first()).toContainText('est plus long que')
  // Another sheet moved nothing in the lesson.
  expect(await given(page)).toBe('harbour')
})
