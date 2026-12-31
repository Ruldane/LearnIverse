import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { openSpace, signIn } from './person'

const spaces = (page: Page) =>
  page.evaluate(async () => {
    const body = (await (await fetch('/api/v1/me')).json()) as { workspaces: { id: string }[] }
    return body.workspaces.map(({ id }) => id)
  })

test.describe('a family space', { tag: '@up' }, () => {
  test('is found again later, and never by the other account', async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    const parent = await spaces(page)
    expect(parent).toHaveLength(1)
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    await page.reload()
    await expect(page.getByText('Yes, it is open.')).toBeVisible()
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByText('Sign in first.').first()).toBeVisible()

    await signIn(page, 'demo-teacher')
    expect(await spaces(page)).not.toContain(parent[0])
    await openSpace(page)
    expect(await spaces(page)).toHaveLength(1)
    expect(await spaces(page)).not.toEqual(parent)
    await page.getByRole('button', { name: 'Sign out' }).click()

    await signIn(page, 'demo-parent')
    expect(await spaces(page)).toEqual(parent)
  })
})
