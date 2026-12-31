import { readFileSync } from 'node:fs'

import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const password = () => readFileSync('/run/secrets/identity_demo_password', 'utf8').trim()

async function fillIn(page: Page, name: string, secret = password()) {
  await page.locator('#username').fill(name)
  await page.locator('#password').fill(secret)
  await page.locator('#kc-login').click()
}

const me = (page: Page) =>
  page.evaluate(async () => {
    const response = await fetch('/api/v1/me')
    return { status: response.status, body: (await response.json()) as { id?: string } }
  })

test.describe('with the sign-in service running', { tag: '@up' }, () => {
  test('a person signs in and out in French, by keyboard, and the next one starts from nothing', async ({
    page,
  }) => {
    await page.goto('/?lang=fr')
    await page.getByRole('link', { name: 'Se connecter' }).press('Enter')
    await expect(page.locator('html')).toHaveAttribute('lang', 'fr')
    await page.locator('#username').fill('demo-parent')
    await page.locator('#password').fill(password())
    await page.locator('#password').press('Enter')

    await expect(page.getByText('Oui, vous l’êtes.')).toBeVisible()
    expect(new URL(page.url()).search).toBe('?lang=fr')
    const parent = await me(page)
    expect(parent.status).toBe(200)

    await page.getByRole('button', { name: 'Se déconnecter' }).press('Enter')
    await expect(page.getByText('Pas encore.')).toBeVisible()
    expect(new URL(page.url()).search).toBe('?lang=fr')
    expect((await me(page)).status).toBe(401)

    // The sign-in service forgot this browser too: it asks who comes next.
    await page.getByRole('link', { name: 'Se connecter' }).click()
    await fillIn(page, 'demo-teacher')
    await expect(page.getByText('Oui, vous l’êtes.')).toBeVisible()
    expect((await me(page)).body.id).not.toBe(parent.body.id)
  })

  test('nothing in the page can read the session, and no token stays in the browser', async ({
    page,
    context,
  }) => {
    await page.goto('/')
    await page.getByRole('link', { name: 'Sign in' }).click()
    await fillIn(page, 'demo-parent')
    await expect(page.getByText('Yes, you are.')).toBeVisible()

    expect(await page.evaluate(() => document.cookie)).toBe('')
    expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0)
    const ours = (await context.cookies()).filter(({ name }) => name.startsWith('learniverse'))
    expect(ours).toHaveLength(1)
    expect(ours[0]).toMatchObject({ httpOnly: true, sameSite: 'Lax', path: '/api/v1' })
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  })

  test('a wrong password opens nothing', async ({ page }) => {
    await page.goto('/')
    await page.getByRole('link', { name: 'Sign in' }).click()
    await fillIn(page, 'nobody-here', 'wrong')
    await expect(page.getByText(/invalid username or password/i)).toBeVisible()
    await page.goto('/')
    await expect(page.getByText('Not yet.')).toBeVisible()
  })

  test('another site cannot sign a person out', async ({ page, baseURL }) => {
    await page.goto('/')
    await page.getByRole('link', { name: 'Sign in' }).click()
    await fillIn(page, 'demo-parent')
    await expect(page.getByText('Yes, you are.')).toBeVisible()

    const action = `${baseURL}/api/v1/auth/logout`
    await page.goto('about:blank')
    await page.setContent(
      `<form method="post" action="${action}"><button>Win a prize</button></form>`,
    )
    const answer = page.waitForResponse(action)
    await page.getByRole('button').click()
    expect((await answer).status()).toBe(403)
    await page.goto('/')
    await expect(page.getByText('Yes, you are.')).toBeVisible()
  })
})

test.describe('the page of the sign-in service', { tag: '@up' }, () => {
  test('is the only part of that service which can be reached from outside', async ({ page }) => {
    await page.goto('/')
    const realms = '/identity/realms'
    const closed = [
      '/identity/admin/',
      `${realms}/master/protocol/openid-connect/auth`,
      `${realms}/learniverse/account/`,
      `${realms}/learniverse/protocol/openid-connect/token`,
      `${realms}/learniverse/protocol/openid-connect/userinfo`,
      '/identity/resources/..%2frealms/master',
    ]
    const statuses = await page.evaluate(
      (paths) => Promise.all(paths.map(async (path) => (await fetch(path)).status)),
      closed,
    )
    expect(statuses).toEqual(closed.map(() => 404))
  })

  for (const width of [320, 1440]) {
    test(`logs no error, fits ${width} px and axe finds nothing`, async ({ page }) => {
      const errors: string[] = []
      page.on('console', (message) => {
        if (message.type() === 'error') errors.push(message.text())
      })
      await page.setViewportSize({ width, height: 800 })
      await page.goto('/')
      await page.getByRole('link', { name: 'Sign in' }).click()
      await expect(page.locator('#username')).toBeVisible()
      expect(errors).toEqual([])
      // axe cannot judge a contrast on a drawn background.
      await expect(page.locator('#kc-header-wrapper')).toHaveCSS('color', 'rgb(35, 48, 107)')
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      expect(overflow).toBe(0)
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    })
  }
})

test.describe('with the sign-in service stopped', { tag: '@identity-down' }, () => {
  test('the page opens, and says what to do when a person tries', async ({ page }) => {
    await page.goto('/?lang=fr')
    await page.getByRole('link', { name: 'Se connecter' }).click()
    await expect(page.getByRole('alert')).toContainText('Attendez une minute')
    await expect(page.getByText('Oui, il répond.')).toBeVisible()
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
  })
})
