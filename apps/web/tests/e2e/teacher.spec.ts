import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, password, signIn, who } from './person'

const helper = (page: Page) => page.getByRole('region', { name: 'Who helps to start?' })
const chosen = (page: Page) => helper(page).getByRole('button', { pressed: true })

const open = (page: Page, child: string) =>
  who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()

async function backToTheAdult(page: Page) {
  await page.getByRole('link', { name: 'Back to the adult' }).click()
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
}

/** A choice stays between two runs, so another one is always made first. */
async function choose(page: Page, first: string, then: string) {
  for (const name of [first, then]) {
    await helper(page).getByRole('button', { name }).click()
    await expect(chosen(page)).toContainText(name)
  }
}

test('each child finds the teacher that they chose', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Ada', 'Tom')
  await open(page, 'Ada')
  await choose(page, 'Bo', 'Pico')
  await expect(helper(page).getByText(/draw/i).last()).toBeVisible()
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }

  await backToTheAdult(page)
  await open(page, 'Tom')
  await choose(page, 'Pico', 'Lina')
  await backToTheAdult(page)
  await open(page, 'Ada')
  await expect(chosen(page)).toContainText('Pico')
})
