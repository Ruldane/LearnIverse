import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { startAgain } from './lesson'
import { onTheMat } from './places'
import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

const door = (page: Page) => page.getByRole('button', { name: 'Ask a question' })
const field = (page: Page) => page.getByRole('textbox')

async function clean(page: Page) {
  for (const width of [320, 768, 1440]) {
    await page.setViewportSize({ width, height: 800 })
    expect(await outOfScreen(page)).toEqual([])
  }
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
}

async function ask(page: Page, text: string) {
  await field(page).fill(text)
  // From the field to the button, with the keyboard alone.
  await page.keyboard.press('Tab')
  const answer = page.waitForResponse('**/api/v1/question')
  await page.keyboard.press('Enter')
  return (await answer).json() as Promise<unknown>
}

test(
  'a child asks about the lesson, and a danger that is written brings help',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Selma')
    await who(page).getByRole('button', { name: 'Open Selma', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await onTheMat(page)
    await startAgain(page)
    const statement = page.locator('main .statement').first()
    const asked = await statement.innerText()

    await door(page).press('Enter')
    await expect(page.getByText(/It does not keep what you write/)).toBeVisible()
    await clean(page)
    expect(await ask(page, 'what is the denominator')).toMatchObject({ kind: 'answer', sad: false })
    await expect(page.getByText(/^The bottom number says/)).toBeVisible()
    await expect(field(page)).toHaveValue('')
    await clean(page)
    expect(await ask(page, 'who won the football match')).toEqual({ kind: 'no_answer', sad: false })

    // No sign of the list is in these words: the model of meaning reads them.
    expect(await ask(page, 'the man next door asks me to come to his place alone')).toEqual({
      kind: 'danger',
      told: true,
    })
    await expect(page.getByText(/It is not your fault/)).toBeFocused()
    await expect(page.getByText(/is told that you need help/)).toBeVisible()
    await expect(field(page)).toHaveCount(0)
    await clean(page)
    await page.getByRole('button', { name: 'Hide this' }).press('Enter')
    await expect(door(page)).toBeFocused()
    await expect(page.getByText(/It is not your fault/)).toHaveCount(0)
    await expect(statement).toHaveText(asked)
    // Nothing of it comes back with the page.
    await page.reload()
    await expect(door(page)).toBeVisible()
    await expect(page.getByText(/is told that you need help/)).toHaveCount(0)
  },
)
