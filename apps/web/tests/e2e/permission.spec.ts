import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { openMat } from './library'
import { outOfScreen } from './person'
import { printedPage } from './school-page'

const LINES = ['Exercise 4. Sharing a cake.', 'Lea cuts a round cake into eight equal parts.']
const slip = (page: Page) => page.getByRole('region', { name: 'Permission slip for this page' })
const leaving = (page: Page) => page.getByRole('region', { name: 'What leaves with your request' })
const button = (page: Page, name: string | RegExp) => page.getByRole('button', { name })

async function fits(page: Page) {
  for (const width of [320, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }
}

async function openLessons(page: Page, child: string) {
  await page.goto('/lessons')
  await page.getByRole('combobox', { name: 'Child' }).selectOption(child)
}

test(
  'an adult takes a name out of a page, lets it leave, sees it in the lesson and takes it back',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const kept = await openMat(page, 'Nils')
    const buffer = await printedPage(page, LINES)
    await page
      .getByLabel('Choose files')
      .setInputFiles({ name: 'x', mimeType: 'image/jpeg', buffer })
    await button(page, 'Keep it for Nils').click()
    await kept.getByRole('button', { name: /^Text/ }).click()
    await expect(slip(page).locator('blockquote')).toContainText('Lea cuts', { timeout: 25_000 })

    const second = page.getByRole('textbox', { name: 'Line 2', exact: true })
    await second.fill('Somebody cuts a round cake into eight equal parts.')
    await second.press('Enter')
    await expect(slip(page).locator('blockquote')).not.toContainText('Lea')
    await fits(page)
    await button(page, 'Yes, this page may leave').press('Enter')
    await expect(slip(page).getByText(/^An adult said yes on/)).toBeVisible()
    await fits(page)

    await openLessons(page, 'Nils')
    const ask = button(page, /^Ask for (a|another) lesson$/)
    const no = button(page, /^Refuse it$/)
    await expect(ask.or(no)).toBeVisible()
    if (await no.isVisible()) await no.click()
    await expect(leaving(page).locator('blockquote')).toContainText('Somebody cuts a round cake')
    await expect(leaving(page).locator('blockquote')).not.toContainText('Lea')
    await fits(page)
    await ask.press('Enter')
    await expect(page.getByText('One page from school was given for it.')).toBeVisible({
      timeout: 30_000,
    })

    await no.click()
    await button(page, 'Take it back').press('Enter')
    await expect(leaving(page).getByText('No page from school leaves.')).toBeVisible()
  },
)
