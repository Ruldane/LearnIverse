import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { again, answer, goOn, sides } from './lesson'
import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

const OBJECTIVE = 'Invented for the trials: say which part is bigger.'
const button = (page: Page, name: string | RegExp) => page.getByRole('button', { name })

async function fits(page: Page) {
  for (const width of [320, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    for (const target of await page.locator('main button, main select').all()) {
      expect((await target.boundingBox())?.height).toBeGreaterThanOrEqual(48)
    }
  }
}

/** The lesson of a former run may be there, accepted or not: it is refused, then another one is asked. */
async function askAgain(page: Page) {
  const ask = button(page, /^Ask for (a|another) lesson$/)
  const no = button(page, /^(Refuse it|Take it back)$/)
  await expect(ask.or(no)).toBeVisible()
  if (await no.isVisible()) await no.click()
  await ask.press('Enter')
}

test(
  'an adult reads a lesson and accepts it, and the child finds its words before the first question',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const problems: string[] = []
    page.on('console', (message) => {
      // A child without a lesson is an answer 404, and the browser writes each one in its console.
      const noLesson = message.location().url.endsWith('/lesson-draft')
      if (message.type() === 'error' && !noLesson) problems.push(message.text())
    })
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Iris')
    await page.getByRole('link', { name: 'Open the lessons' }).press('Enter')
    await page.getByRole('combobox', { name: 'Child' }).selectOption('Iris')
    await askAgain(page)
    await expect(page.getByText('A lesson waits for you. Iris does not see it.')).toBeVisible({
      timeout: 30_000,
    })
    await expect(page.getByText(/^Nobody asked an AI/)).toBeVisible()
    const copy = page.getByRole('article', { name: 'The lesson, as Iris would read it' })
    await expect(copy.getByText(OBJECTIVE)).toBeVisible()
    await expect(copy.getByText(/^Answer:/)).toHaveCount(8)
    await expect(copy.locator('blockquote').first()).not.toBeEmpty()
    await fits(page)

    await page.reload()
    await page.getByRole('combobox', { name: 'Child' }).selectOption('Iris')
    await button(page, 'Accept it').press('Enter')
    await expect(page.getByText('Accepted. It is the next lesson that Iris starts.')).toBeVisible()
    await expect(page.locator('.where')).toBeFocused()
    await fits(page)

    await page.goto('/')
    await who(page).getByRole('button', { name: 'Open Iris', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await again(page).click()
    await expect(page.getByText(OBJECTIVE)).toBeVisible()
    await expect(page.getByRole('radio')).toHaveCount(0)
    await fits(page)
    await button(page, 'Go to the question').press('Enter')
    await expect(answer(page)).toBeVisible()
    await expect(page.locator('.taken')).toHaveCount(0)
    await fits(page)
    await button(page, 'Read the explanation again').click()
    await expect(page.getByText(OBJECTIVE)).toBeVisible()
    await button(page, 'Go to the question').click()
    await (await sides(page)).right.check({ force: true })
    await answer(page).click()
    await goOn(page).click()
    await expect(answer(page)).toBeVisible()

    await page.goto('/lessons')
    await expect(page.getByText('This is for an adult.')).toBeVisible()
    await expect(page.getByRole('article')).toHaveCount(0)
    expect(problems).toEqual([])
  },
)
