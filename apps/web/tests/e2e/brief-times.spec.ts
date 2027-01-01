import { AxeBuilder } from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, startWith, who } from './person'

const tomorrow = () => new Date(Date.now() + 86_400_000).toISOString().slice(0, 10)

test(
  'what an adult said is put back, ends one day, and waits on pause',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Ugo')
    const brief = page.getByRole('region', { name: 'How should a lesson start?' })
    const button = (name: string) => brief.getByRole('button', { name })
    await brief.getByRole('combobox', { name: 'Child' }).selectOption('Ugo')
    await expect(button('Write it down')).toBeVisible()
    // What a former run left.
    if (await button('Erase').isVisible()) await button('Erase').click()
    await expect(brief.getByText('Nothing written yet.')).toBeVisible()

    await startWith(page, 'Ugo', 'What was missed')
    await startWith(page, 'Ugo', 'A challenge')
    await button('Put back What was missed').click()
    await button('Put back A challenge').click()
    await expect(brief.getByRole('listitem')).toHaveCount(1)
    await brief.getByLabel('Last day, if there is one').fill(tomorrow())
    await button('Write it down').click()
    await expect(brief.getByText(/Used until/)).toBeVisible()
    await button('Pause').click()
    await expect(brief.getByText(/^On pause/)).toBeVisible()
    for (const width of [320, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }

    await page.reload()
    await brief.getByRole('combobox', { name: 'Child' }).selectOption('Ugo')
    await expect(brief.getByText(/^On pause/)).toBeVisible()
    await expect(brief.getByLabel('Last day, if there is one')).toHaveValue(tomorrow())
    await who(page).getByRole('button', { name: 'Open Ugo', exact: true }).click()
    const sheet = page.getByRole('region', { name: 'What can you do here today?' })
    await expect(sheet.getByText(/Use paper/)).toBeVisible()
    await expect(sheet).not.toContainText('675')
  },
)
