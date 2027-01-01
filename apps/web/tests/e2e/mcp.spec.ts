import { UnauthorizedError } from '@modelcontextprotocol/client'
import { expect, test, type Page } from '@playwright/test'

import { Assistant, openRelay } from './mcp-client'
import { haveChildren, openSpace, password, signIn, who } from './person'

const REALM = '/identity/realms/learniverse'

/** What the page says about the assistants, not about how a lesson starts. */
const assistants = (page: Page) => who(page).getByText(/^(Your assistants|Impossible to say what)/)

async function signInAgain(page: Page, address: string) {
  await page.goto(address)
  // The browser remembers this adult. The password is asked all the same.
  await expect(page.locator('#password')).toBeVisible()
  if (await page.locator('#username').isVisible())
    await page.locator('#username').fill('demo-parent')
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
  await expect(page.getByText('Go back to the application.')).toBeVisible()
}

type Client = Awaited<ReturnType<Assistant['connect']>>

async function readAboutLeo(client: Client) {
  expect((await client.listTools()).tools.map(({ name }) => name)).toEqual([
    'attempt_submit',
    'explanation_submit',
    'first_activity_get',
    'hint_request',
    'lesson_get',
    'lesson_start',
    'problem_get',
    'problem_submit',
    'profile_get',
    'teacher_choose',
    'teacher_list',
    'today_get',
    'worksheet_get',
  ])
  const answer = await client.callTool({ name: 'profile_get', arguments: {} })
  expect(answer.structuredContent).toEqual({ alias: 'Leo' })
  const problem = await client.callTool({
    name: 'first_activity_get',
    arguments: { locale: 'fr' },
  })
  expect(Object.keys(problem.structuredContent ?? {})).toEqual(['statement'])
}

/** The application gives an address. The person opens it where they are signed in. */
async function openTheWorksheet(client: Client, page: Page) {
  const sheet = await client.callTool({ name: 'worksheet_get', arguments: { locale: 'fr' } })
  const given = sheet.structuredContent as { title: string; page: string; exercises: unknown[] }
  expect(given.exercises).toHaveLength(6)
  await page.goto(given.page)
  await expect(page.getByRole('heading', { level: 1, name: given.title })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Télécharger le PDF' })).toBeVisible()
  await page.close()
}

/** Pico, then Bo, then the first request again: Bo stays. */
async function chooseTwice(client: Client) {
  const pico = { teacher: 'pico', request_id: crypto.randomUUID() }
  for (const wish of [pico, { teacher: 'bo', request_id: crypto.randomUUID() }, pico]) {
    const kept = await client.callTool({ name: 'teacher_choose', arguments: wish })
    expect(kept.structuredContent).toEqual({ teacher: wish.teacher })
  }
  const listed = await client.callTool({ name: 'teacher_list', arguments: { locale: 'fr' } })
  const { teachers } = listed.structuredContent as { teachers: { id: string; chosen: boolean }[] }
  expect(teachers.filter(({ chosen }) => chosen).map(({ id }) => id)).toEqual(['bo'])
}

interface Lesson {
  session_id: string
  turn: number
  last: string | null
  question: { help: string }
}

/** The lesson of a former run may be open, so the test says "I don't know" and looks at what follows. */
async function answerOnce(client: Client) {
  const ask = async (name: string, more: Record<string, unknown>) => {
    const given = await client.callTool({ name, arguments: { locale: 'fr', ...more } })
    return given.structuredContent
  }
  const wish = { lesson: 'unit_fractions', request_id: crypto.randomUUID() }
  const { session_id, turn } = (await ask('lesson_start', wish)) as unknown as Lesson
  const help = { session_id, turn, request_id: crypto.randomUUID() }
  const helped = (await ask('hint_request', help)) as unknown as Lesson
  expect([helped.turn, helped.question.help]).toEqual([turn, 'strips'])
  const answer = { session_id, turn, answer: 'unsure', request_id: crypto.randomUUID() }
  const after = (await ask('attempt_submit', answer)) as unknown as Lesson
  expect([after.turn, after.last]).toEqual([turn + 1, 'not_observed'])
  expect(await ask('attempt_submit', answer)).toEqual(after)
  expect(await ask('lesson_get', {})).toEqual({ session: after })
}

test.describe('an assistant of the family', { tag: '@up' }, () => {
  test('signs in from the address alone, reads one child, and loses the access', async ({
    page,
    context,
  }) => {
    const closeRelay = await openRelay()
    const assistant = await Assistant.start()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Leo', 'Mia')
    // The choice stays between two runs too.
    await expect(assistants(page)).toBeVisible()
    const close = who(page).getByRole('button', { name: /^Stop my assistants/ })
    if (await close.isVisible()) await close.click()
    await who(page).getByRole('button', { name: 'Open to my assistants Leo', exact: true }).click()
    await expect(assistants(page)).toContainText('Leo')
    // A token made in the same second as the choice is refused.
    await page.waitForTimeout(1_100)

    await expect(assistant.connect()).rejects.toThrow(UnauthorizedError)
    await signInAgain(await context.newPage(), String(assistant.signInPage))
    await assistant.finish()

    const client = await assistant.connect()
    await readAboutLeo(client)
    await chooseTwice(client)
    await answerOnce(client)
    await openTheWorksheet(client, await context.newPage())
    const refused = await client.callTool({ name: 'profile_get', arguments: { profile: 'Mia' } })
    expect(refused.isError).toBe(true)
    expect(JSON.stringify(refused.content)).toContain('invalid_input')

    await who(page).getByRole('button', { name: 'Open to my assistants Mia', exact: true }).click()
    await expect(assistants(page)).toContainText('Mia')
    await expect(client.callTool({ name: 'profile_get', arguments: {} })).rejects.toThrow(
      UnauthorizedError,
    )
    assistant.stop()
    closeRelay()
  })

  test('cannot register itself, reach the administration or skip the page', async ({ page }) => {
    await page.goto('/')
    const post = (path: string, form: Record<string, string> = {}) =>
      page.evaluate(
        async ([address, fields]) =>
          (await fetch(address, { method: 'POST', body: new URLSearchParams(fields) })).status,
        [path, form] as const,
      )
    for (const path of [
      `${REALM}/clients-registrations/openid-connect`,
      `${REALM}/protocol/openid-connect/certs`,
      `${REALM}/protocol/openid-connect/userinfo`,
      '/identity/realms/master/protocol/openid-connect/token',
      '/identity/admin/',
      '/health/ready',
    ]) {
      expect(await post(path), path).toBe(404)
    }
    const adult = { grant_type: 'password', username: 'demo-parent', password: password() }
    for (const client of ['admin-cli', 'account-console', 'learniverse-assistant']) {
      const status = await post(`${REALM}/protocol/openid-connect/token`, {
        ...adult,
        client_id: client,
      })
      expect([400, 401], client).toContain(status)
    }
  })
})
