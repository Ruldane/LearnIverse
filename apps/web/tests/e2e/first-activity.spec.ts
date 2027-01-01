import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, password, signIn, startWith, who } from './person'

const today = (page: Page) => page.getByRole('region', { name: 'What can you do here today?' })
const button = (page: Page, name: string) => today(page).getByRole('button', { name, exact: true })

async function open(page: Page, child: string) {
  await who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()
  await expect(who(page).getByText(child, { exact: true })).toBeVisible()
}

/** The stack keeps its answers: whatever an earlier run left, this starts at the first question. */
async function fromTheStart(page: Page) {
  const unsure = button(page, 'I don’t know')
  const again = button(page, 'Do it again')
  await expect(unsure.or(again)).toBeVisible()
  for (let turn = 0; turn < 10 && (await unsure.isVisible()); turn++) {
    const judged = page.waitForResponse((response) => response.url().endsWith('problem_submit'))
    await unsure.click()
    await judged
    await expect(button(page, 'Checking…')).toBeHidden()
  }
  await again.click()
  await expect(unsure).toBeVisible()
}

async function write(page: Page, question: string, number: number) {
  await today(page).getByRole('textbox', { name: question, exact: true }).fill(String(number))
  await page.keyboard.press('Enter')
}

async function isFineToUse(page: Page) {
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  }
}

test('two children of one family get two different problems', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Ada', 'Tom')
  await startWith(page, 'Ada', 'A challenge')
  await startWith(page, 'Tom', 'What was missed')

  // The page of the adult has read everything: what comes from here on is for the child.
  const used = page.getByRole('group', { name: 'Used today in maths' })
  await expect(used.getByText(/“What was missed” is written above/).first()).toBeVisible()
  const received: Promise<string>[] = []
  page.on('response', (response) => {
    if (response.url().includes('/api/')) received.push(response.text().catch(() => ''))
  })
  await open(page, 'Ada')
  await fromTheStart(page)
  await expect(today(page).getByText(/675\sg/)).toBeVisible()
  await isFineToUse(page)
  expect((await Promise.all(received)).join()).not.toMatch(/accelerate|rebuild|steady/)

  await page.getByRole('link', { name: 'Back to the adult' }).click()
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
  await open(page, 'Tom')
  await fromTheStart(page)
  await expect(today(page).getByText(/12 biscuits/)).toBeVisible()
})

test('a child finds the recipe after a difficulty', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Iris')
  await startWith(page, 'Iris', 'A challenge')
  await open(page, 'Iris')
  await fromTheStart(page)

  await write(page, 'For how many people can you cook?', 8)
  await expect(today(page).getByText('Here is a smaller question first.')).toBeVisible()
  await write(page, 'How many grams of flour for one person?', 75)
  await expect(today(page).getByText('The question comes back, with help.')).toBeVisible()
  // Another visit: the place is the same.
  await page.reload()
  await expect(today(page).getByText(/One person needs 75 g/)).toBeVisible()
  await write(page, 'For how many people can you cook?', 9)
  await expect(today(page).getByText('Yes, that’s it, with the help.')).toBeVisible()
  await write(page, 'For how many people can you cook, with the flour and the fruit?', 7)
  await today(page).getByRole('radio', { name: 'There is not enough fruit' }).check()
  await isFineToUse(page)
  await button(page, 'This is my answer').click()
  await expect(today(page).getByText('Finished. You found each answer.')).toBeVisible()
  await isFineToUse(page)
})

test('a fair share is shown on plates', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Nils')
  await startWith(page, 'Nils', 'What was missed')
  await open(page, 'Nils')
  await fromTheStart(page)

  await write(page, 'How many biscuits does one person get?', 4)
  await write(page, 'Give one biscuit to each person. How many biscuits are left?', 8)
  const plates = today(page).getByRole('img', { name: /^4 plates .* 8 left/ })
  await expect(plates).toBeVisible()
  await isFineToUse(page)
  await write(page, 'How many biscuits does one person get?', 3)
  await expect(plates).toBeHidden()
  await today(page).getByRole('radio', { name: '12 ÷ 4' }).check()
  await button(page, 'This is my answer').click()
  await write(page, 'How many grams of chocolate for 6 people?', 150)
  await expect(today(page).getByText('Finished. You found each answer.')).toBeVisible()
})
