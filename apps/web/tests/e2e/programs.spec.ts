import { AxeBuilder } from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

test(
  'an adult sees where official texts ask for the lesson, and a child does not',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Nora')
    await page.getByRole('link', { name: 'See the texts' }).press('Enter')
    await expect(page.getByRole('heading', { name: 'What schools ask for' })).toBeVisible()
    const of = (name: string) => page.getByRole('region', { name })
    await expect(of('France').getByRole('article', { name: 'CE1' })).toContainText(
      'Asks for this, and for more.',
    )
    // No robot went out from here, or it found the same: the sentence depends on the installation.
    await expect(of('France').getByText('Since then')).toHaveCount(1)
    await expect(of('England').getByRole('article', { name: 'Year 3' })).toBeVisible()
    await expect(of('British Columbia, Canada').getByText(/^Close, but/)).toHaveCount(2)
    await expect(of('California, United States')).toContainText('We could not open this text')
    await expect(page.getByText('Checked by a named')).toHaveCount(0)
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }

    await page.getByRole('link', { name: 'Français' }).click()
    const ce1 = of('France').getByRole('article', { name: 'CE1' })
    await expect(ce1).toContainText('À partir de la quatrième période')
    await expect(of('Angleterre').getByRole('heading', { name: 'Year 3' })).toHaveAttribute(
      'lang',
      'en',
    )

    await page.goto('/')
    await who(page).getByRole('button', { name: 'Open Nora', exact: true }).click()
    await expect(page.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
    await page.goto('/programs')
    await expect(page.getByText('This is for an adult.')).toBeVisible()
    await expect(page.getByRole('article')).toHaveCount(0)
  },
)
