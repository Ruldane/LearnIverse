import { expect, test, type Page } from '@playwright/test'

import { again, answer, goOn, startAgain } from './lesson'
import { haveChildren, openSpace, signIn, who } from './person'
import { fits, longer, onTheMat, places } from './places'

const pieces = (page: Page) => page.locator('.exhibit')
const clues = (page: Page) => page.locator('.clue')
const sentence = (page: Page) => page.locator('.sentence')
const conclude = (page: Page) => page.getByRole('button', { name: 'This is my conclusion' })
const turnAround = (page: Page) => page.getByRole('button', { name: 'Turn the sentence around' })
const inTheWorkshop = (page: Page) => places(page).getByRole('button', { name: 'In the workshop' })

async function openLesson(page: Page, child: string) {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, child)
  await who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await onTheMat(page)
  await startAgain(page)
}

test('a child builds a sentence with its two pieces', { tag: '@up' }, async ({ page }) => {
  test.slow()
  const problems: string[] = []
  page.on('console', (message) => {
    if (message.type() === 'error') problems.push(message.text())
  })
  await openLesson(page, 'Noor')
  const asked = await page.locator('.statement').innerText()
  await inTheWorkshop(page).click()
  await expect(page.locator('.workshop')).toBeVisible()
  await expect(page.locator('.statement')).toHaveText(asked)
  await expect(page.locator('.exhibit .taken')).toHaveCount(0)
  await fits(page)

  // The wrong way round, read again, then turned around.
  const first = await longer(pieces(page))
  const other = pieces(page).and(page.locator('[aria-pressed=false]'))
  await first.click()
  await turnAround(page).click()
  await expect(sentence(page)).toHaveText(/piece \? is longer/)
  await conclude(page).click()
  await expect(page.getByRole('alert')).toHaveText('Put the two pieces in the sentence first.')
  await other.click()
  await fits(page)
  await turnAround(page).click()
  await conclude(page).click()
  await expect(page.getByText('Yes, that’s it.')).toBeVisible()
  await expect(clues(page)).toHaveCount(1)
  await fits(page)
  await goOn(page).click()

  // The place is kept, and so are the clues.
  await page.reload()
  await expect(inTheWorkshop(page)).toHaveAttribute('aria-pressed', 'true')
  await expect(clues(page)).toHaveCount(1)
  await page.getByRole('link', { name: 'Français' }).click()
  await expect(page.getByText('Indices trouvés : 1')).toBeVisible()
  await expect(sentence(page)).toHaveText(/^Le morceau \? est plus long que le morceau \?\.$/)
  await page.getByRole('link', { name: 'English' }).click()

  await page.getByRole('button', { name: 'I don’t know' }).click()
  await expect(page.getByText(/^That’s fine/)).toBeVisible()
  await expect(clues(page)).toHaveCount(1)
  await fits(page)

  // From here, the keyboard alone. The second piece goes to the gap that is left.
  while (!(await again(page).isVisible())) {
    const right = await longer(pieces(page))
    await right.focus()
    await page.keyboard.press('Enter')
    await expect(right).toHaveAttribute('aria-pressed', 'true')
    await pieces(page).and(page.locator('[aria-pressed=false]')).focus()
    await page.keyboard.press('Space')
    while (!(await conclude(page).evaluate((one) => one === document.activeElement)))
      await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await expect(goOn(page)).toBeVisible()
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await expect(goOn(page)).toHaveCount(0)
  }
  await expect(page.locator('.trail.tied')).toBeVisible()
  await fits(page)
  await onTheMat(page)
  await expect(clues(page)).toHaveCount(0)
  await expect(answer(page)).toHaveCount(0)
  expect(problems).toEqual([])
})

test.describe('on a phone', () => {
  test.use({ hasTouch: true, viewport: { width: 360, height: 800 }, reducedMotion: 'reduce' })

  test('a finger builds the sentence', { tag: '@up' }, async ({ page }) => {
    await openLesson(page, 'Ilan')
    await inTheWorkshop(page).tap()
    await (await longer(pieces(page))).tap()
    await pieces(page).and(page.locator('[aria-pressed=false]')).tap()
    expect(await page.evaluate(() => document.getAnimations().length)).toBe(0)
    await conclude(page).tap()
    await expect(page.getByText('Yes, that’s it.')).toBeVisible()
  })
})
