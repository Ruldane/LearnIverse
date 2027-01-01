import { AxeBuilder } from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

import { again, answer, answerRight, sides, startAgain } from './lesson'
import { haveChildren, openSpace, outOfScreen, password, signIn, startWith, who } from './person'

test(
  'an adult reads what one child did, and the child was told',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Nora', 'Omar')
    await startWith(page, 'Nora', 'What was missed')
    await who(page).getByRole('button', { name: 'Open Nora', exact: true }).click()
    const asked: string[] = []
    page.on('request', (request) => asked.push(new URL(request.url()).pathname))
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await startAgain(page)
    await expect(page.getByText(/adults of your family can see your answers/)).toBeVisible()
    await (await sides(page)).wrong.check({ force: true })
    await answer(page).click()
    await page.getByRole('button', { name: 'I guessed' }).click()
    await expect(page.getByText(/^Thank you for saying it/)).toBeVisible()
    expect(asked.filter((path) => path.endsWith('/lessons'))).toEqual([])

    await page.getByRole('link', { name: 'Back to my sheet' }).click()
    await page.getByRole('link', { name: 'Back to the adult' }).click()
    await page.locator('#password').fill(password())
    await page.locator('#kc-login').click()
    const records = page.getByRole('region', { name: 'What was done in the lesson' })
    await records.getByRole('combobox', { name: 'Child' }).selectOption('Nora')
    const last = records.getByRole('group').first()
    await expect(last).toContainText('Not finished yet')
    await expect(last.getByText(/chose 1\/6/)).toBeHidden()
    await last.locator('summary').press('Enter')
    await expect(last.getByText('1/3 or 1/6: chose 1/6, not the bigger piece.')).toBeVisible()
    await expect(last.getByText('Then said: “I guessed”.')).toBeVisible()
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
      expect((await last.locator('summary').boundingBox())?.height).toBeGreaterThanOrEqual(48)
    }
    await records.getByRole('combobox', { name: 'Child' }).selectOption('Omar')
    await expect(records.getByText('No lesson yet.')).toBeVisible()
  },
)

test(
  'an adult reads what stays of a skill, after a whole lesson',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Ines')
    await who(page).getByRole('button', { name: 'Open Ines', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await startAgain(page)
    while (!(await again(page).isVisible())) await answerRight(page)
    await page.getByRole('link', { name: 'Back to my sheet' }).click()
    await page.getByRole('link', { name: 'Back to the adult' }).click()
    await page.locator('#password').fill(password())
    await page.locator('#kc-login').click()
    const records = page.getByRole('region', { name: 'What was done in the lesson' })
    await records.getByRole('combobox', { name: 'Child' }).selectOption('Ines')
    await expect(records.getByText(/^Found without help on .* again from/)).toBeVisible()
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }
  },
)
