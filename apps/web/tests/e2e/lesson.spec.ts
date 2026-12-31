import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

const answer = (page: Page) => page.getByRole('button', { name: 'This is my answer' })
const goOn = (page: Page) => page.getByRole('button', { name: 'Go on' })
const again = (page: Page) => page.getByRole('button', { name: /^(Start|Do it again)$/ })

/** Less people or less parts: a longer piece. The numbers are read on the page, as a child does. */
async function sides(page: Page) {
  const choices = page.getByRole('radio', { name: /strip|pizza/ })
  await expect(choices).toHaveCount(2)
  const parts = async (place: number) => {
    const text = await page.locator('.choice').nth(place).innerText()
    return Number(/1\/(\d+)|(\d+) friends/.exec(text)?.slice(1).find(Boolean))
  }
  const right = (await parts(0)) < (await parts(1)) ? 0 : 1
  return { right: choices.nth(right), wrong: choices.nth(1 - right) }
}

async function answerRight(page: Page) {
  await (await sides(page)).right.check({ force: true })
  await answer(page).click()
  await goOn(page).click()
}

/** Chooses a teacher on the start page, then opens the lesson. */
async function openWith(page: Page, teacher: string) {
  const teachers = page.getByRole('region', { name: 'Who helps to start?' })
  await teachers.getByRole('button', { name: teacher }).click()
  await expect(teachers.getByRole('button', { pressed: true })).toContainText(teacher)
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await expect(page.getByText(`You chose ${teacher}.`)).toBeVisible()
}

/** The lesson of a former run may be open: it is finished, then a new one starts. */
async function startAgain(page: Page) {
  await expect(answer(page).or(again(page))).toBeVisible()
  while (!(await again(page).isVisible())) await answerRight(page)
  await again(page).click()
  await expect(answer(page)).toBeVisible()
}

async function fits(page: Page) {
  for (const width of [320, 360, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    for (const target of await page.locator('.choice, main button').all()) {
      expect((await target.boundingBox())?.height).toBeGreaterThanOrEqual(48)
    }
  }
}

const widths = (page: Page, part: string) =>
  page.locator(part).evaluateAll((all) => all.map((one) => one.getBoundingClientRect().width))

test('a child does a whole lesson', { tag: '@up' }, async ({ page }) => {
  test.slow()
  const problems: string[] = []
  page.on('console', (message) => {
    if (message.type() === 'error') problems.push(message.text())
  })
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Maya')
  await who(page).getByRole('button', { name: 'Open Maya', exact: true }).click()
  await openWith(page, 'Pico')
  await startAgain(page)

  await expect(page.getByText(/Pico’s tip/)).toHaveCount(0)
  await expect(page.locator('.taken')).toHaveCount(0)
  await fits(page)
  await (await sides(page)).wrong.check({ force: true })
  await answer(page).click()
  await expect(page.getByText(/How did you choose/)).toBeVisible()
  await expect(page.locator('.taken')).toHaveCount(0)
  await fits(page)
  await page.getByRole('button', { name: /is bigger than/ }).click()
  await expect(page.getByText(/^It is true that/)).toBeVisible()
  await expect(page.getByText(/Pico’s tip/)).toBeVisible()
  await fits(page)
  const [first = 0, second = 0] = await widths(page, '.strip')
  expect(first).toBeGreaterThan(200)
  expect(first).toBeCloseTo(second, 1)
  const [third, sixth] = await widths(page, '.taken')
  expect(third).toBeCloseTo(first / 3, 0)
  expect(sixth).toBeCloseTo(first / 6, 0)

  await page.reload()
  await expect(page.getByText(/^It is true that/)).toBeVisible()
  await page.getByRole('link', { name: 'Français' }).click()
  await expect(page.getByText(/^C’est vrai que/)).toBeVisible()
  await expect(page.getByText(/Le conseil de Pico/)).toBeVisible()
  await page.getByRole('link', { name: 'English' }).click()

  await (await sides(page)).right.check({ force: true })
  await answer(page).click()
  await expect(page.getByText(/The strips helped/)).toBeVisible()
  await fits(page)
  await goOn(page).click()

  // Help before an answer: the strips are still there after a new visit.
  await page.getByRole('button', { name: 'Help me first' }).click()
  await expect(page.getByText(/^Here are the strips/)).toBeVisible()
  await page.getByRole('link', { name: 'Back to my sheet' }).click()
  await openWith(page, 'Lina')
  await expect(page.getByText(/Lina’s tip/)).toBeVisible()
  await expect(page.getByText(/^Here are the strips/)).toBeVisible()
  await fits(page)
  await (await sides(page)).right.check({ force: true })
  await answer(page).click()
  await expect(page.getByText(/The strips helped/)).toBeVisible()
  await goOn(page).click()
  await expect(page.locator('.taken')).toHaveCount(0)

  // From here, the keyboard alone.
  await page.getByRole('radio').first().focus()
  while (!(await again(page).isVisible())) {
    const { right } = await sides(page)
    await page.keyboard.press('Space')
    while (!(await right.isChecked())) await page.keyboard.press('ArrowDown')
    await page.keyboard.press('Enter')
    await expect(goOn(page)).toBeVisible()
    await page.keyboard.press('Tab')
    await expect(goOn(page)).toBeFocused()
    await page.keyboard.press('Enter')
    await page.keyboard.press('Tab')
  }
  await expect(page.getByText(/without help/)).toBeVisible()
  await fits(page)
  expect(problems).toEqual([])
})

test('an adult finds no lesson, and a way back', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await page.goto('/learn')
  await expect(page.getByText('Your lesson cannot be shown.')).toBeVisible()
  await fits(page)
  await page.getByRole('link', { name: 'Back to my sheet' }).click()
  await expect(page.getByText('A lesson waits in each profile.')).toBeVisible()
})
