import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, password, signIn, who } from './person'

const today = (page: Page) => page.getByRole('region', { name: 'What can you do here today?' })

/** What the adult said stays between two runs. */
async function startWith(page: Page, child: string, choice: string) {
  const brief = page.getByRole('region', { name: 'How should a lesson start?' })
  const line = (label: string) => brief.getByRole('combobox', { name: label })
  await line('Child').selectOption(child)
  await line('Subject').selectOption('Maths')
  await line('Start with').selectOption(choice)
  await line('When stuck, first give').selectOption('A question')
  await line('Time for a session').selectOption('15 minutes')
  await brief.getByRole('button', { name: 'Write it down' }).click()
  await expect(brief.getByText('Written down.')).toBeVisible()
}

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
