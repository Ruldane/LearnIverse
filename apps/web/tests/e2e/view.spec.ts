import { expect, test, type Page } from '@playwright/test'

import { answer, goOn, startAgain } from './lesson'
import { fits, onTheMat, places } from './places'
import { haveChildren, openSpace, signIn, who } from './person'

const WORLDS = ['On the mat', 'At the harbour', 'In the workshop']
const view = (page: Page, name: string) =>
  page
    .getByRole('region', { name: 'How do you want to see the lesson?' })
    .getByRole('button', { name, exact: true })
const sizeOf = (page: Page) =>
  page.locator('.statement').evaluate((text) => parseFloat(getComputedStyle(text).fontSize))
const step = (page: Page, number: number) =>
  page.getByText(`Step ${String(number)} of 2`, { exact: true })

async function kept(page: Page, press: () => Promise<void>) {
  const answered = page.waitForResponse(/view_choose/)
  await press()
  expect((await answered).status()).toBe(200)
}

async function open(page: Page, child: string) {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Nell', 'Otto', 'Vera')
  await who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await expect(view(page, 'Usual letters')).toBeVisible()
}

/** The view of a former run can be kept: it is put back as usual, with a pause between two requests. */
async function asUsual(page: Page) {
  const calm = view(page, 'One thing at a time')
  if ((await calm.getAttribute('aria-pressed')) === 'true') await kept(page, () => calm.click())
  await kept(page, () => view(page, 'Usual letters').click())
}

test(
  'a child chooses how they see a lesson, and finds it again',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await page.setViewportSize({ width: 320, height: 720 })
    await open(page, 'Nell')
    await asUsual(page)
    await onTheMat(page)
    await startAgain(page)
    const before = await sizeOf(page)
    await kept(page, () => view(page, 'Very large letters').click())
    expect(await sizeOf(page)).toBeCloseTo(before * 1.5, 0)
    // The buttons moved under the mouse: only one looks chosen.
    for (const name of ['Usual letters', 'Large letters', 'One thing at a time']) {
      await view(page, name).hover()
      await expect(view(page, name)).toHaveCSS('background-color', 'rgb(255, 255, 255)')
    }

    for (const place of WORLDS) {
      await places(page).getByRole('button', { name: place }).click()
      // Pointed at is not chosen, here too.
      const other = places(page).locator('[aria-pressed="false"]').first()
      await other.hover()
      await expect(other).toHaveCSS('background-color', 'rgb(255, 255, 255)')
      await fits(page)
      await page.getByRole('link', { name: 'Français' }).click()
      await expect(page.getByRole('link', { name: 'English' })).toBeVisible()
      await expect(page.locator('.statement')).toBeVisible()
      await fits(page)
      await page.getByRole('link', { name: 'English' }).click()
      await expect(page.locator('.statement')).toBeVisible()
    }

    await expect(page.locator('.gap').first()).toBeVisible()
    const asked = await page.locator('.statement').innerText()
    await kept(page, () => view(page, 'One thing at a time').click())
    await expect(step(page, 1)).toBeVisible()
    await expect(page.locator('.statement')).toHaveText(asked)
    await expect(places(page)).toHaveCount(0)
    await fits(page)
    await goOn(page).click()
    await expect(step(page, 2)).toBeVisible()
    await page.getByText('Something else').click()
    await expect(page.getByRole('button', { name: 'I don’t know' })).toBeVisible()
    await fits(page)

    // On another device, with nothing kept in this browser.
    const other = await browser.newContext({ viewport: { width: 1280, height: 800 } })
    const there = await other.newPage()
    await open(there, 'Nell')
    await expect(step(there, 1)).toBeVisible()
    await expect(view(there, 'Very large letters')).toHaveAttribute('aria-pressed', 'true')
    await expect(there.locator('.statement')).toHaveText(asked)
    await other.close()

    // Somebody else of the family sees the usual page.
    const third = await browser.newContext()
    const sibling = await third.newPage()
    await open(sibling, 'Otto')
    await expect(view(sibling, 'Usual letters')).toHaveAttribute('aria-pressed', 'true')
    await expect(view(sibling, 'One thing at a time')).toHaveAttribute('aria-pressed', 'false')
    await third.close()
  },
)

test(
  'a whole question with the keyboard, one thing at a time',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    await open(page, 'Vera')
    await asUsual(page)
    await onTheMat(page)
    await startAgain(page)
    await view(page, 'One thing at a time').focus()
    await page.keyboard.press('Enter')
    await expect(page.locator('.slip')).toBeFocused()
    await page.keyboard.press('Tab')
    await expect(goOn(page)).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.locator('.slip')).toBeFocused()
    await page.keyboard.press('Tab')
    await page.keyboard.press('Space')
    await page.keyboard.press('Tab')
    await expect(answer(page)).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.locator('.slip')).toBeFocused()
    await expect(page.locator('.pieces .taken')).toHaveCount(2)
    await goOn(page).press('Enter')
    await expect(page.locator('.slip')).toBeFocused()
    await asUsual(page)
  },
)
