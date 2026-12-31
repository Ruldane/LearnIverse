import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

/** The desk hides what leaves it, so the page never scrolls sideways. Each part and each word is measured instead. */
const outOfScreen = (page: Page) =>
  page.evaluate(() => {
    const { clientWidth, scrollWidth } = document.documentElement
    const found = scrollWidth > clientWidth ? ['the page'] : []
    const nodes = document.createTreeWalker(document.body)
    for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
      const place = document.createRange()
      place.selectNode(node)
      if (place.getBoundingClientRect().right > clientWidth) found.push(node.textContent ?? '')
    }
    return found
  })

test.describe('with the API running', { tag: '@up' }, () => {
  test('the page gets its answer from the real API', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByText('Yes, it answers.')).toBeVisible()
  })

  test('the browser contacts nothing but this application and logs no error', async ({
    page,
    baseURL,
  }) => {
    const problems: string[] = []
    page.on('request', (request) => {
      if (!request.url().startsWith(`${baseURL}/`)) problems.push(request.url())
    })
    page.on('console', (message) => {
      if (message.type() === 'error') problems.push(message.text())
    })
    await page.goto('/')
    await expect(page.getByText('Yes, it answers.')).toBeVisible()
    await page.evaluate(() => document.fonts.ready)
    expect(problems).toEqual([])
  })

  for (const lang of ['en', 'fr']) {
    for (const width of [320, 360, 768, 1440]) {
      test(`${lang} at ${width} px: nothing overflows and axe finds nothing`, async ({ page }) => {
        await page.setViewportSize({ width, height: 800 })
        await page.emulateMedia({ reducedMotion: 'reduce' })
        await page.goto(`/?lang=${lang}`)
        await expect(page.getByRole('status')).toContainText(/answers|répond/)
        expect(await outOfScreen(page)).toEqual([])
        expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
      })
    }
  }

  test('a word that is too long would be noticed', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 800 })
    await page.goto('/')
    const question = page.getByRole('heading', { name: 'Are you signed in?' })
    await question.evaluate(
      (heading) => (heading.textContent = 'Donaudampfschifffahrtsgesellschaft'),
    )
    expect(await outOfScreen(page)).not.toEqual([])
  })

  test('handwriting on two lines is entirely visible once written', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 })
    await page.goto('/?lang=fr')
    const answer = page.getByText('Ouvrir un espace encore vide.')
    await answer.evaluate((node) => Promise.all(node.getAnimations().map((play) => play.finished)))
    await expect(answer).toHaveCSS('clip-path', 'none')
  })

  test('the language and the new check are reachable by keyboard alone', async ({ page }) => {
    await page.goto('/')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await expect(page.getByText('Oui, il répond.')).toBeVisible()

    await page.keyboard.press('Tab')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Tab')
    await expect(page.getByRole('button', { name: 'Vérifier à nouveau' })).toBeFocused()
  })
})

test.describe('with the API stopped', { tag: '@down' }, () => {
  test('the page still opens, says so and explains what to do', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByText('No, it cannot be reached.')).toBeVisible()
    await expect(page.getByText(/docker compose up/)).toBeVisible()
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  })
})
