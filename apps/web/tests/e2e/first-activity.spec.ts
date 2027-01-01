import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, password, signIn, startWith, who } from './person'

const today = (page: Page) => page.getByRole('region', { name: 'What can you do here today?' })

async function problemOf(page: Page, child: string) {
  await who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()
  await expect(who(page).getByText(child, { exact: true })).toBeVisible()
  await expect(today(page).getByText(/on paper/)).toBeVisible()
  return today(page).innerText()
}

test('two children of one family get two different problems', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Ada', 'Tom')
  await startWith(page, 'Ada', 'A challenge')
  await startWith(page, 'Tom', 'What was missed')

  const received: Promise<string>[] = []
  page.on('response', (response) => {
    if (response.url().includes('/api/')) received.push(response.text().catch(() => ''))
  })
  expect(await problemOf(page, 'Ada')).toMatch(/675\sg/)
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }
  expect((await Promise.all(received)).join()).not.toMatch(/accelerate|rebuild|steady/)

  await page.getByRole('link', { name: 'Back to the adult' }).click()
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
  expect(await problemOf(page, 'Tom')).toContain('12 biscuits')
})
