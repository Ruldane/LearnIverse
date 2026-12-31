import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const family = { id: '019b0000-0000-7000-8000-000000000001', kind: 'family', role: 'guardian' }
const me = (...workspaces: unknown[]) =>
  Response.json({ id: 'someone', acting_as: 'adult', workspaces, profile: null })
const down = () => new Response('', { status: 502 })

type Answer = () => Response | Promise<Response>

function open(
  answers: { me?: Answer; post?: Answer; signedIn?: boolean },
  locale: 'en' | 'fr' = 'en',
) {
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, init) => {
    if (address === '/api/v1/auth/session') {
      return Response.json({ signed_in: answers.signedIn ?? true })
    }
    if (address === '/api/v1/me') return (answers.me ?? down)()
    if (address === '/api/v1/workspaces' && init?.method === 'POST') return (answers.post ?? down)()
    return Response.json({ status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  const name =
    locale === 'en' ? 'Do you have a family space?' : 'Avez-vous un espace famille\u00a0?'
  const asked = (address: string) => fetch.mock.calls.filter(([called]) => called === address)
  return { space: within(screen.getByRole('region', { name })), asked }
}

test('asks nothing about spaces before a person signs in', async () => {
  const { space, asked } = open({ signedIn: false })

  expect(await space.findByText('Sign in first.')).toBeVisible()
  expect(space.queryByRole('button')).toBeNull()
  expect(asked('/api/v1/me')).toHaveLength(0)
})

test('opens a space on demand, then keeps the keyboard on the answer', async () => {
  const { space } = open({ me: () => me(), post: () => Response.json(family) }, 'fr')
  expect(await space.findByText('Pas encore ouvert.')).toBeVisible()

  await userEvent.click(space.getByRole('button', { name: 'Ouvrir mon espace famille' }))

  const answer = await space.findByText('Oui, il est ouvert.')
  expect(answer.closest('[tabindex="-1"]')).toHaveFocus()
  expect(space.getByText(/base de données elle-même/)).toBeVisible()
  expect(space.queryByRole('button')).toBeNull()
})

test('finds the space that was opened before', async () => {
  const { space } = open({ me: () => me(family) })

  expect(await space.findByText('Yes, it is open.')).toBeVisible()
  expect(space.queryByRole('button')).toBeNull()
  expect(document.body).toHaveFocus()
})

test.each<[string, Answer]>([
  ['the server is down', down],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
  ['the session has just ended', () => new Response('{}', { status: 401 })],
  ['a page answers in its place', () => new Response('<!doctype html>')],
  ['the answer has no list', () => Response.json({ id: 'someone' })],
])('claims nothing and offers nothing when %s', async (_case, answer) => {
  const { space } = open({ me: answer })

  expect(await space.findByText('Impossible to say.')).toBeVisible()
  expect(space.queryByRole('button')).toBeNull()
})

test('says when opening did not work, and trying again is possible', async () => {
  const post = vi
    .fn<Answer>()
    .mockReturnValueOnce(down())
    .mockReturnValueOnce(Response.json(family))
  const { space, asked } = open({ me: () => me(), post })
  const button = await space.findByRole('button', { name: 'Open my family space' })

  await userEvent.click(button)
  expect(await space.findByRole('alert')).toHaveTextContent(/never get two spaces/)
  expect(space.getByText('Not opened yet.')).toBeVisible()

  await userEvent.click(button)
  expect(await space.findByText('Yes, it is open.')).toBeVisible()
  expect(space.queryByRole('alert')).toBeNull()
  expect(asked('/api/v1/workspaces')).toHaveLength(2)
})
