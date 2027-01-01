import { AxeBuilder } from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'

test(
  'an adult says which program one child follows, and nobody else receives it',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Leo', 'Mia')
    await page.goto('/programs')
    const form = page.getByRole('region', { name: 'Which program does a child follow?' })
    const child = form.getByRole('combobox', { name: 'Child' })
    const program = form.getByRole('combobox', { name: 'Program in maths' })
    // What the last run wrote stays between two runs.
    for (const name of ['Leo', 'Mia']) {
      await child.selectOption(name)
      await expect(program).toBeVisible()
      const erase = form.getByRole('button', { name: 'Erase' })
      if (await erase.isVisible()) await erase.click()
      await expect(form.getByText(/^Nothing written yet/)).toBeVisible()
    }

    await child.selectOption('Leo')
    await program.selectOption('France: CE1')
    await form.getByRole('button', { name: 'Write it down' }).press('Enter')
    await expect(form.getByText(/^Written down on/)).toBeVisible()
    await form.getByRole('link', { name: 'See the passage for CE1' }).press('Enter')
    await expect(page.getByRole('article', { name: 'CE1' })).toBeFocused()
    await expect(page.getByRole('article', { name: 'CE1' })).toBeInViewport()

    const answers = page.waitForResponse((response) =>
      /profiles\/.+\/programs$/.test(response.url()),
    )
    await page.goto('/programs')
    // The first child of the family is shown. Another test may have added one before Leo.
    const address = (await answers).url()
    const first = await child.inputValue()
    await child.selectOption('Leo')
    await expect(program).toHaveValue('fr-ce1')
    const addressOfLeo = address.replace(first, await child.inputValue())
    await child.selectOption('Mia')
    await expect(program).toHaveValue('')
    await program.selectOption('France: CM2')
    await form.getByRole('button', { name: 'Write it down' }).click()
    await expect(form.getByText(/^We noted no passage for CM2/)).toBeVisible()
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }

    await page.goto('/')
    await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
    await expect(page.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
    for (const path of [addressOfLeo, '/api/v1/grades']) {
      expect(await page.evaluate(async (to) => (await fetch(to)).status, path)).toBe(403)
    }
  },
)
