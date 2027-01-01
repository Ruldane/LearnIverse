import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

const clean = async (page: Page) => {
  expect(await outOfScreen(page)).toEqual([])
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
}

test(
  'a child tells the owner with the keyboard, and the family finds no trace of it',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Nour')
    await who(page).getByRole('button', { name: 'Open Nour', exact: true }).press('Enter')
    await page.goto('/learn')
    await page.getByRole('link', { name: 'Talk to someone' }).press('Enter')
    await expect(page.getByRole('heading', { level: 1, name: 'Talk to someone' })).toBeVisible()
    const sentence = page.getByRole('button', { name: 'Something else worries me' })
    await expect(sentence).toBeVisible()
    for (const width of [320, 768, 1440]) {
      await page.setViewportSize({ width, height: 800 })
      await clean(page)
    }
    const answer = page.waitForResponse('**/actions/alert_raise')
    await sentence.press('Enter')
    expect(await (await answer).json()).toEqual({ kept: true })
    await expect(page.getByText(/^It is written down/)).toBeFocused()
    await clean(page)
    // Nothing is kept in the page: it asks again, and never says that somebody asked for help before.
    await page.reload()
    await expect(sentence).toBeVisible()
    await expect(page.getByText(/^It is written down/)).toHaveCount(0)
  },
)

for (const lang of ['en', 'fr']) {
  test(`${lang}: every country fits the narrowest phone`, { tag: '@up' }, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 800 })
    await page.goto(`/talk?lang=${lang}`)
    await page.locator('summary').click()
    await expect(page.getByRole('link', { name: '1-800-422-4453' })).toBeVisible()
    await clean(page)
  })
}

test('the numbers are there when the server is down', { tag: '@down' }, async ({ page }) => {
  await page.goto('/talk?lang=fr')
  await page.locator('summary').click()
  await expect(page.getByRole('link', { name: '119', exact: true })).toBeVisible()
  await expect(page.getByRole('link', { name: '119', exact: true })).toHaveAttribute(
    'href',
    'tel:119',
  )
  await expect(page.getByRole('button')).toHaveCount(0)
})
