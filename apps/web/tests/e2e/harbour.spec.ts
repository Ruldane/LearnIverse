import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { again, answer, goOn, startAgain } from './lesson'
import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

const cargo = (page: Page) => page.locator('.cargo')
const boat = (page: Page) => page.getByRole('button', { name: /on the boat/ })
const parcels = (page: Page) => page.locator('.parcel')
const places = (page: Page) => page.getByRole('navigation', { name: 'Where do you want to work?' })

/** A former run may have left the child at the harbour. */
const onTheMat = (page: Page) => places(page).getByRole('button', { name: 'On the mat' }).click()

/** Less people or less parts: a longer piece. The numbers are read on the page, as a child does. */
async function longer(page: Page) {
  await expect(cargo(page)).toHaveCount(2)
  const parts = (await cargo(page).allInnerTexts()).map((text) =>
    Number(/1\/(\d+)|(\d+) friends/.exec(text)?.slice(1).find(Boolean)),
  )
  const [first = 0, second = 0] = parts
  return cargo(page).nth(first < second ? 0 : 1)
}

async function pullToTheBoat(page: Page, piece: Awaited<ReturnType<typeof longer>>, lands = true) {
  await piece.scrollIntoViewIfNeeded()
  const from = await piece.boundingBox()
  const to = await boat(page).boundingBox()
  if (!from || !to) throw new Error('nothing to pull')
  await page.mouse.move(from.x + 20, from.y + 15)
  await page.mouse.down()
  const target = lands ? [to.x + to.width / 2, to.y + 60] : [from.x + 40, from.y - 30]
  await page.mouse.move(target[0] ?? 0, target[1] ?? 0, { steps: 8 })
  await page.mouse.up()
}

async function fits(page: Page) {
  for (const width of [320, 360, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await outOfScreen(page)).toEqual([])
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    for (const target of await page.locator('main button, .places button').all()) {
      expect((await target.boundingBox())?.height).toBeGreaterThanOrEqual(48)
    }
  }
}

test(
  'a child loads a boat, and the same lesson is on the mat',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const problems: string[] = []
    page.on('console', (message) => {
      if (message.type() === 'error') problems.push(message.text())
    })
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Sam')
    await who(page).getByRole('button', { name: 'Open Sam', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await onTheMat(page)
    await startAgain(page)
    const asked = await page.locator('.statement').innerText()

    await places(page).getByRole('button', { name: 'At the harbour' }).click()
    await expect(page.locator('.statement')).toHaveText(asked)
    await expect(page.getByText('The boat is still empty.')).toBeVisible()
    await expect(page.locator('.taken')).toHaveCount(0)
    await fits(page)

    // With a mouse, side by side: a piece that is dropped on the land stays there.
    const first = await longer(page)
    await pullToTheBoat(page, first, false)
    await expect(first).toHaveAttribute('aria-pressed', 'false')
    await expect(goOn(page)).toHaveCount(0)
    await pullToTheBoat(page, first)
    await expect(goOn(page)).toBeVisible()
    await expect(parcels(page)).toHaveCount(1)
    await fits(page)
    await goOn(page).click()

    // One above the other, as on a phone, with a touch on the piece then on the boat.
    await page.setViewportSize({ width: 360, height: 800 })
    await (await longer(page)).click()
    await fits(page)
    await page.setViewportSize({ width: 360, height: 800 })
    await boat(page).click()
    await expect(parcels(page)).toHaveCount(2)
    await goOn(page).click()

    // Back on the mat, then here again: nothing is lost.
    await places(page).getByRole('button', { name: 'On the mat' }).click()
    await expect(answer(page)).toBeVisible()
    await expect(parcels(page)).toHaveCount(0)
    await places(page).getByRole('button', { name: 'At the harbour' }).click()
    await expect(parcels(page)).toHaveCount(2)
    await page.getByRole('link', { name: 'Français' }).click()
    await expect(page.getByText('Morceaux à bord : 2')).toBeVisible()
    await page.getByRole('link', { name: 'English' }).click()

    await page.getByRole('button', { name: 'I don’t know' }).click()
    await expect(page.getByText(/^That’s fine/)).toBeVisible()
    await expect(parcels(page)).toHaveCount(2)
    await fits(page)

    // From here, the keyboard alone.
    while (!(await again(page).isVisible())) {
      const piece = await longer(page)
      await piece.focus()
      await page.keyboard.press('Space')
      await expect(piece).toHaveAttribute('aria-pressed', 'true')
      while (!(await boat(page).evaluate((one) => one === document.activeElement)))
        await page.keyboard.press('Tab')
      await page.keyboard.press('Enter')
      await expect(goOn(page)).toBeVisible()
      await page.keyboard.press('Tab')
      await page.keyboard.press('Enter')
      await expect(goOn(page)).toHaveCount(0)
    }
    await expect(page.locator('.boat-drawing.leaving')).toBeVisible()
    await expect(page.getByText(/^Pieces on board: \d$/)).toBeVisible()
    await fits(page)
    expect(problems).toEqual([])
  },
)

test(
  'a child finds their place again on another device, and nobody else does',
  { tag: '@up' },
  async ({ page, browser }) => {
    const device = async (one: Page, child: string) => {
      await signIn(one, 'demo-parent')
      await openSpace(one)
      await haveChildren(one, 'Ravi', 'Uma')
      await who(one)
        .getByRole('button', { name: `Open ${child}`, exact: true })
        .click()
      await one.getByRole('link', { name: 'Open the lesson' }).click()
    }
    const at = (one: Page, name: string) =>
      expect(places(one).getByRole('button', { name })).toHaveAttribute('aria-pressed', 'true')
    await device(page, 'Ravi')
    await onTheMat(page)
    await at(page, 'On the mat')
    const kept = page.waitForResponse(
      (one) =>
        one.url().endsWith('world_choose') && !!one.request().postData()?.includes('harbour'),
    )
    await places(page).getByRole('button', { name: 'At the harbour' }).click()
    await expect(page.locator('.harbour')).toBeVisible()
    await expect(page.locator('.slip')).toBeFocused()
    expect((await kept).ok()).toBe(true)
    await page.getByRole('link', { name: 'Back to my sheet' }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await at(page, 'At the harbour')

    const [second, third] = await Promise.all(
      ['Ravi', 'Uma'].map(async () => (await browser.newContext()).newPage()),
    )
    if (!second || !third) throw new Error('no device')
    await device(second, 'Ravi')
    await at(second, 'At the harbour')
    await device(third, 'Uma')
    await at(third, 'On the mat')
  },
)

// Another child: the journeys run together, and a child has one lesson.
test.describe('on a phone', () => {
  test.use({ hasTouch: true, viewport: { width: 360, height: 800 }, reducedMotion: 'reduce' })

  test(
    'a finger takes, then puts, and nothing moves by itself',
    { tag: '@up' },
    async ({ page }) => {
      await signIn(page, 'demo-parent')
      await openSpace(page)
      await haveChildren(page, 'Zoe')
      await who(page).getByRole('button', { name: 'Open Zoe', exact: true }).click()
      await page.goto('/learn?lang=en')
      await onTheMat(page)
      await startAgain(page)
      await places(page).getByRole('button', { name: 'At the harbour' }).tap()
      const piece = await longer(page)
      await piece.tap()
      await expect(piece).toHaveAttribute('aria-pressed', 'true')
      const moving = page.evaluate(() => document.getAnimations().length)
      expect(await moving).toBe(0)
      await boat(page).tap()
      await expect(goOn(page)).toBeVisible()
      await expect(parcels(page)).toHaveCount(1)
    },
  )
})
