import { AxeBuilder } from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

import { outOfScreen, signIn } from './person'

test(
  'an adult who is not the owner learns only who the page is for',
  { tag: '@up' },
  async ({ page }) => {
    await page.goto('/alerts?lang=en')
    await expect(page.getByText(/^This page is for the person who runs/)).toBeVisible()
    await signIn(page, 'demo-teacher')
    const answer = page.waitForResponse('**/api/v1/alerts')
    await page.goto('/alerts?lang=en')
    expect(await (await answer).json()).toMatchObject({ owner: false, alerts: [] })
    await page.locator('summary').press('Enter')
    await expect(page.getByText(/learniverse\.entrypoints\.owner [0-9a-f-]{36}$/)).toBeVisible()
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 800 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }
  },
)
