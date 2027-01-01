import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { again, answer, answerRight, goOn, sides, startAgain } from './lesson'
import { haveChildren, openSpace, outOfScreen, signIn, startWith, who } from './person'

/** Chooses a teacher on the start page, then opens the lesson. */
async function openWith(page: Page, teacher: string) {
  const teachers = page.getByRole('region', { name: 'Who helps to start?' })
  await teachers.getByRole('button', { name: teacher }).click()
  await expect(teachers.getByRole('button', { pressed: true })).toContainText(teacher)
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await expect(page.getByText(`You chose ${teacher}.`)).toBeVisible()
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

/** Where the keyboard is at the very moment when the page changes, before the browser draws. */
const focusWhenAnswered = (page: Page) =>
  page.evaluate(
    () =>
      new Promise<string | undefined>((resolve) => {
        new MutationObserver((_, observer) => {
          const buttons = Array.from(document.querySelectorAll('main button'))
          if (!buttons.some((button) => button.textContent === 'Go on')) return
          observer.disconnect()
          resolve(document.activeElement?.className)
        }).observe(document.body, { childList: true, subtree: true })
      }),
  )

async function answerAndKeepThePlace(page: Page) {
  const focus = focusWhenAnswered(page)
  await (await sides(page)).right.check({ force: true })
  await answer(page).click()
  expect(await focus).toContain('slip')
  await goOn(page).click()
}

test('a child does a whole lesson', { tag: '@up' }, async ({ page }) => {
  test.slow()
  const problems: string[] = []
  page.on('console', (message) => {
    if (message.type() === 'error') problems.push(message.text())
  })
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Maya')
  await startWith(page, 'Maya', 'What was missed')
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

  // A key pressed as soon as the answer is on the page must start from the answer.
  await answerAndKeepThePlace(page)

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

test(
  'a challenge starts with pizzas, and the end says from which day to do it again',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Eva')
    await startWith(page, 'Eva', 'A challenge')
    await who(page).getByRole('button', { name: 'Open Eva', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    // The last lesson of a former run may have stopped before its end: that one leads to strips.
    await startAgain(page)
    while (!(await again(page).isVisible())) await answerRight(page)
    await startAgain(page)
    await expect(page.locator('.pizza')).toHaveCount(2)
    await fits(page)
    while (!(await again(page).isVisible())) await answerRight(page)
    await expect(page.getByText(/^From \w+ \d+, do it again to see if it stays/)).toBeVisible()
    await fits(page)
  },
)

test('an adult finds no lesson, and a way back', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await page.goto('/learn')
  await expect(page.getByText('Your lesson cannot be shown.')).toBeVisible()
  await fits(page)
  await page.getByRole('link', { name: 'Back to my sheet' }).click()
  await expect(page.getByText('A lesson waits in each profile.')).toBeVisible()
})
