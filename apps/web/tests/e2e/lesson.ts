import { expect, type Page } from '@playwright/test'

export const answer = (page: Page) => page.getByRole('button', { name: 'This is my answer' })
export const goOn = (page: Page) => page.getByRole('button', { name: 'Go on' })
export const again = (page: Page) => page.getByRole('button', { name: /^(Start|Do it again)$/ })

/** Less people or less parts: a longer piece. The numbers are read on the page, as a child does. */
export async function sides(page: Page) {
  const choices = page.getByRole('radio', { name: /strip|pizza/ })
  await expect(choices).toHaveCount(2)
  const parts = async (place: number) => {
    const text = await page.locator('.choice').nth(place).innerText()
    return Number(/1\/(\d+)|(\d+) friends/.exec(text)?.slice(1).find(Boolean))
  }
  const right = (await parts(0)) < (await parts(1)) ? 0 : 1
  return { right: choices.nth(right), wrong: choices.nth(1 - right) }
}

export async function answerRight(page: Page) {
  await (await sides(page)).right.check({ force: true })
  await answer(page).click()
  await goOn(page).click()
}

/** The lesson of a former run may be open: it is finished, then a new one starts. */
export async function startAgain(page: Page) {
  await expect(answer(page).or(again(page))).toBeVisible()
  while (!(await again(page).isVisible())) await answerRight(page)
  await again(page).click()
  await expect(answer(page)).toBeVisible()
}
