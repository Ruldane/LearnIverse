import { expect, test } from '@playwright/test'

import { haveChildren, openSpace, signIn, who } from './person'

test(
  'an adult says how a child learns, and the child never receives it',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Leo', 'Mia')
    const brief = page.getByRole('region', { name: 'How should a lesson start?' })
    const line = (label: string) => brief.getByRole('combobox', { name: label })
    await line('Child').selectOption('Leo')
    await line('Subject').selectOption('Science')
    await expect(brief.getByRole('status')).toBeVisible()
    // What the last run wrote stays between two runs.
    const erase = brief.getByRole('button', { name: 'Erase' })
    if (await erase.isVisible()) await erase.click()
    await expect(brief.getByText('Nothing written yet.')).toBeVisible()

    await line('Start with').selectOption('A challenge')
    await line('When stuck, first give').selectOption('A drawing')
    await line('Time for a session').selectOption('20 minutes')
    await brief.getByRole('button', { name: 'Write it down' }).press('Enter')
    await expect(brief.getByText('Written down.')).toBeVisible()

    await page.reload()
    await line('Child').selectOption('Leo')
    await line('Subject').selectOption('Science')
    await expect(line('Start with')).toHaveValue('accelerate')
    const answers = page.waitForResponse((response) => response.url().endsWith('/briefs'))
    await line('Child').selectOption('Mia')
    const address = (await answers).url()
    await expect(line('Start with')).toHaveValue('')

    const received: string[] = []
    page.on('response', (response) => received.push(new URL(response.url()).pathname))
    await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
    await expect(page.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
    await expect(page.getByRole('combobox')).toHaveCount(0)
    expect(received.filter((path) => path.endsWith('/briefs'))).toEqual([])
    expect(await page.evaluate(async (path) => (await fetch(path)).status, address)).toBe(403)
  },
)
