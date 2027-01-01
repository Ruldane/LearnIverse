import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, password, signIn, startWith, who } from './person'

async function isFineToUse(page: Page) {
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }
}

test('the child and the adult each read what is used today', { tag: '@up' }, async ({ page }) => {
  test.slow()
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Lina')
  await startWith(page, 'Lina', 'A challenge')
  const used = page.getByRole('group', { name: 'Used today in maths' })
  const why = 'Because “A challenge” is written above.'
  await expect(used.getByText(`Flour, then fruit, for a recipe. ${why}`)).toBeVisible()
  await expect(used.getByText(`It starts with pizzas and closer numbers. ${why}`)).toBeVisible()
  await isFineToUse(page)

  await who(page).getByRole('button', { name: 'Open Lina', exact: true }).click()
  const mine = page.getByRole('group', { name: 'Used today' })
  await expect(mine.getByText('Your next lesson starts with pizzas.')).toBeVisible()
  await expect(mine.getByText(/Ask them/)).toBeVisible()
  await expect(page.getByText(/challenge/i)).toHaveCount(0)

  // Told before they answer. Whatever an earlier run left, one more answer is given.
  const today = page.getByRole('region', { name: 'What can you do here today?' })
  const unsure = today.getByRole('button', { name: 'I don’t know', exact: true })
  const again = today.getByRole('button', { name: 'Do it again', exact: true })
  await expect(unsure.or(again)).toBeVisible()
  if (await again.isVisible()) await again.click()
  await expect(today.getByText(/adults of your family can read them/)).toBeVisible()
  await isFineToUse(page)
  const kept = page.waitForResponse((response) => response.url().endsWith('problem_submit'))
  await unsure.click()
  await kept

  await page.getByRole('link', { name: 'Back to the adult' }).click()
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
  const records = page.getByRole('region', { name: 'What was done' })
  await records.getByRole('combobox', { name: 'Child' }).selectOption('Lina')
  const last = records.getByRole('group').first()
  await expect(last.getByText(/A recipe for 4 people/)).toBeHidden()
  await last.locator('summary').press('Enter')
  await expect(last.getByText(/A recipe for 4 people/).first()).toBeVisible()
  await expect(last.getByText(/aid “I don’t know”/).first()).toBeVisible()
  await isFineToUse(page)
})
