import { readFileSync } from 'node:fs'

import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const password = () => readFileSync('/run/secrets/identity_demo_password', 'utf8').trim()

async function signIn(page: Page, name: string) {
  await page.goto('/')
  await page.getByRole('link', { name: 'Sign in' }).click()
  await page.locator('#username').fill(name)
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
  await expect(page.getByText('Yes, you are.')).toBeVisible()
}

/** Accounts and spaces stay between two runs, so the space may be open already. */
async function openSpace(page: Page) {
  const answer = page.getByText(/^(Not opened yet|Yes, it is open)\.$/)
  await expect(answer).toBeVisible()
  if ((await answer.textContent())?.startsWith('Not')) {
    await page.getByRole('button', { name: 'Open my family space' }).press('Enter')
  }
  await expect(page.getByText('Yes, it is open.')).toBeVisible()
}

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
    await expect(page.getByText('Sign in first.')).toBeVisible()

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
