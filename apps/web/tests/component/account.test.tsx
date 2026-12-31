import { render, screen, within } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'
import type { Locale } from '../../src/shared/i18n/locale'

const signedIn = () => Response.json({ signed_in: true })
const signedOut = () => Response.json({ signed_in: false })

function open(session: () => Response, locale: Locale = 'en', search = '') {
  history.replaceState(null, '', `/${search}`)
  const answer = async (address: unknown) =>
    address === '/api/v1/auth/session' ? session() : Response.json({ status: 'ok' })
  vi.stubGlobal('fetch', vi.fn(answer))
  render(<App locale={locale} />)
  const name = locale === 'en' ? 'Are you signed in?' : 'Êtes-vous connecté\u00a0?'
  return within(screen.getByRole('region', { name }))
}

afterEach(() => history.replaceState(null, '', '/'))

test('offers to sign in, in the language of the page', async () => {
  const account = open(signedOut, 'fr')

  expect(await account.findByText('Pas encore.')).toBeVisible()
  const link = account.getByRole('link', { name: 'Se connecter' })
  expect(link).toHaveAttribute('href', '/api/v1/auth/login?lang=fr')
  expect(account.queryByRole('button')).toBeNull()
})

test('offers to sign out with a form that works like any other', async () => {
  const account = open(signedIn)

  expect(await account.findByText('Yes, you are.')).toBeVisible()
  const form = account.getByRole('button', { name: 'Sign out' }).closest('form')
  expect(form).toHaveAttribute('method', 'post')
  expect(form).toHaveAttribute('action', '/api/v1/auth/logout?lang=en')
  expect(account.queryByRole('link')).toBeNull()
})

test.each([
  ['the server is down', () => new Response('', { status: 503 })],
  ['a page answers in its place', () => new Response('<!doctype html>')],
  ['the answer is unknown', () => Response.json({ signed_in: 'yes' })],
])('claims nothing when %s', async (_case, session) => {
  const account = open(session)

  expect(await account.findByText('Impossible to say.')).toBeVisible()
  expect(account.queryByRole('link')).toBeNull()
  expect(account.queryByRole('button')).toBeNull()
})

test.each([
  ['failed', /did not work/],
  ['unavailable', /does not answer/],
  ['sign_out_incomplete', /close the browser/],
])('explains the problem %s and what to do', async (problem, message) => {
  const account = open(signedOut, 'en', `?lang=en&sign_in=${problem}`)

  expect(await account.findByRole('alert')).toHaveTextContent(message)
})

test.each(['', '?sign_in=', '?sign_in=toString', '?sign_in=<b>hello</b>'])(
  'shows no alert for the address %s',
  async (search) => {
    const account = open(signedOut, 'en', search)

    expect(await account.findByText('Not yet.')).toBeVisible()
    expect(account.queryByRole('alert')).toBeNull()
  },
)
