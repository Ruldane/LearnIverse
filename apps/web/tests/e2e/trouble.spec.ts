import { expect, test, type Page } from '@playwright/test'

import { startAgain } from './lesson'
import { fits, onTheMat, places } from './places'
import { haveChildren, openSpace, outOfScreen, password, signIn, who } from './person'

const wrong = (page: Page) => page.getByRole('button', { name: 'Something looks wrong' })
const kept = (page: Page) => page.getByText(/^It is kept\./)

test(
  'a child says what looks wrong in each place, and an adult finds the question',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Wilma')
    await who(page).getByRole('button', { name: 'Open Wilma', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await onTheMat(page)
    await startAgain(page)
    const asked = await page.locator('.statement').first().innerText()

    for (const [place, sentence] of [
      ['On the mat', 'The drawing'],
      ['At the harbour', 'What is written'],
      ['In the workshop', 'Something else'],
    ] as const) {
      await places(page).getByRole('button', { name: place }).click()
      // With the keyboard alone: the panel follows its button.
      await wrong(page).focus()
      await page.keyboard.press('Enter')
      await expect(page.getByText(/The adults of your family can read it/)).toBeVisible()
      await fits(page)
      await page.keyboard.press('Tab')
      await expect(page.getByRole('button', { name: 'What is written' })).toBeFocused()
      await page.getByRole('button', { name: sentence, exact: true }).press('Enter')
      await expect(kept(page)).toBeFocused()
      await fits(page)
      await expect(page.locator('.statement').first()).toHaveText(asked)
      // A new visit: nothing keeps the child from saying something else.
      await page.reload()
      await expect(wrong(page)).toBeVisible()
    }

    await page.getByRole('link', { name: 'Back to my sheet' }).click()
    await page.getByRole('link', { name: 'Back to the adult' }).click()
    await page.locator('#password').fill(password())
    await page.locator('#kc-login').click()
    const records = page.getByRole('region', { name: 'What was done' })
    await records.getByRole('combobox', { name: 'Child' }).selectOption('Wilma')
    const last = records.getByRole('group').first()
    await expect(last).toContainText('Something looked wrong to the child: 3.')
    await last.locator('summary').press('Enter')
    for (const line of ['the drawing.', 'something else.', 'what is written.']) {
      await expect(last.getByText(`1/3 or 1/6: ${line}`)).toBeVisible()
    }
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
    }
  },
)
