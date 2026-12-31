import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { openSpace, outOfScreen, password, signIn } from './person'

const who = (page: Page) => page.getByRole('region', { name: 'Who is learning?' })
const violations = async (page: Page) => (await new AxeBuilder({ page }).analyze()).violations

/** Profiles stay between two runs too. */
async function haveChildren(page: Page, ...names: string[]) {
  await expect(who(page).getByRole('textbox')).toBeVisible()
  for (const name of names) {
    const open = who(page).getByRole('button', { name: `Open ${name}`, exact: true })
    if (!(await open.isVisible())) {
      await who(page).getByRole('textbox').fill(name)
      await who(page).getByRole('textbox').press('Enter')
    }
    await expect(open).toBeVisible()
  }
}

const reach = (page: Page, path: string) =>
  page.evaluate(async (address) => {
    const response = await fetch(address)
    return { status: response.status, body: (await response.json()) as Record<string, unknown> }
  }, path)

/** The address of the sign-in page, as the server sends it. The visit starts a real attempt. */
async function addressToLeave(page: Page) {
  const asked = page.waitForRequest((request) => request.url().includes('/openid-connect/auth?'))
  await page.getByRole('link', { name: 'Back to the adult' }).click()
  return new URL((await asked).url())
}

const twoChildren = async ({ page }: { page: Page }) => {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Leo', 'Mia')
}

test.describe('the profiles of a family', { tag: '@up' }, () => {
  test.beforeEach(twoChildren)

  test('a child sees their own profile, and the password brings the adult back', async ({
    page,
  }) => {
    const spaces = (await reach(page, '/api/v1/me')).body.workspaces as { id: string }[]
    const list = `/api/v1/workspaces/${spaces[0]?.id}/profiles`
    expect((await reach(page, list)).status).toBe(200)

    await who(page).getByRole('button', { name: 'Open Leo', exact: true }).press('Enter')
    await expect(who(page).getByText('Leo', { exact: true })).toBeVisible()
    await expect(page.getByText('Mia')).toHaveCount(0)
    await expect(page.getByRole('textbox')).toHaveCount(0)
    expect((await reach(page, list)).status).toBe(403)
    expect((await reach(page, '/api/v1/me')).body.acting_as).toBe('learner')

    await page.getByRole('link', { name: 'Back to the adult' }).click()
    await expect(page.locator('#password')).toBeVisible()
    await page.goto('/')
    await expect(who(page).getByText('Leo', { exact: true })).toBeVisible()

    await page.getByRole('link', { name: 'Back to the adult' }).click()
    await page.locator('#password').fill(password())
    await page.locator('#kc-login').click()
    await expect(who(page).getByRole('button', { name: 'Open Mia', exact: true })).toBeVisible()
  })

  test('going back in the browser shows a child nothing of the adult', async ({ page }) => {
    await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
    await expect(page.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
    await page.goBack()
    await expect(page.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
    await expect(page.getByText('Mia')).toHaveCount(0)
  })

  for (const width of [320, 1440]) {
    test(`fits ${width} px and axe finds nothing, for the adult then for the child`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 800 })
      await page.emulateMedia({ reducedMotion: 'reduce' })
      expect(await outOfScreen(page)).toEqual([])
      expect(await violations(page)).toEqual([])
      await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
      await expect(page.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
      expect(await outOfScreen(page)).toEqual([])
      expect(await violations(page)).toEqual([])
    })
  }
})

test.describe('a child who tries to leave a profile', { tag: '@up' }, () => {
  test.beforeEach(twoChildren)

  test('a child who changes the address of the sign-in page stays in the profile', async ({
    page,
  }) => {
    // The password must be older than the half minute that the server accepts.
    test.setTimeout(70_000)
    await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
    await page.waitForTimeout(32_000)
    const address = await addressToLeave(page)
    expect(address.searchParams.get('prompt')).toBe('login')
    address.searchParams.delete('prompt')
    await page.goto(address.href)
    expect(new URL(page.url()).search).toBe('?lang=en&sign_in=failed')
    expect((await reach(page, '/api/v1/me')).body.acting_as).toBe('learner')

    // The adult is not locked out: a password typed now counts, although the service knew them before.
    await page.getByRole('link', { name: 'Back to the adult' }).click()
    await page.locator('#password').fill(password())
    await page.locator('#kc-login').click()
    await expect(who(page).getByRole('button', { name: 'Open Mia', exact: true })).toBeVisible()
  })

  for (const action of ['UPDATE_PASSWORD', 'CONFIGURE_TOTP', 'UPDATE_PROFILE', 'delete_account']) {
    test(`a child cannot ask the sign-in service for ${action}`, async ({ page }) => {
      await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
      const address = await addressToLeave(page)
      address.searchParams.delete('prompt')
      address.searchParams.set('kc_action', action)
      await page.goto(address.href)
      expect(page.url()).not.toContain('/login-actions/')
      await expect(page.locator('#password-new, #totp, #firstName')).toHaveCount(0)
    })
  }
})
