import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const ACCOUNT = '019b0000-0000-7000-8000-0000000000aa'
const waiting = {
  id: '019b0000-0000-7000-8000-000000000001',
  raised_at: '2027-01-01T17:00:00Z',
  reason: 'hurt',
  alias: 'Léo',
  account: 'abc-123',
  sent_at: '2027-01-01T17:01:00Z',
  read_at: null,
}
const unsent = {
  ...waiting,
  id: '019b0000-0000-7000-8000-000000000002',
  reason: 'very_bad',
  alias: null,
  account: null,
  sent_at: null,
}
const read = {
  ...waiting,
  id: '019b0000-0000-7000-8000-000000000003',
  reason: 'something_else',
  alias: 'Mia',
  read_at: '2026-12-30T10:00:00Z',
}
const adult = { acting_as: 'adult', workspaces: [], profile: null }
const learner = { acting_as: 'learner', workspaces: [], profile: { id: ACCOUNT, alias: 'Léo' } }

type Options = {
  me?: unknown
  signedIn?: boolean
  alerts?: unknown[]
  owner?: boolean
  broken?: boolean
  marks?: () => Response
  at?: string
  locale?: 'en' | 'fr'
}

function open(options: Options = {}) {
  history.replaceState(null, '', options.at ?? '/alerts')
  let alerts = options.alerts ?? [waiting, unsent, read]
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, init) => {
    if (address === '/api/v1/auth/session')
      return Response.json({ signed_in: options.signedIn ?? true })
    if (address === '/api/v1/me') return Response.json(options.me ?? adult)
    if (address === '/api/v1/alerts') {
      if (options.broken) return Response.json({}, { status: 503 })
      const owner = options.owner ?? true
      return Response.json({ owner, account: ACCOUNT, alerts: owner ? alerts : [] })
    }
    const marked = /^\/api\/v1\/alerts\/(.+)\/read$/.exec(address as string)?.[1]
    if (marked && init?.method === 'POST') {
      const answer = (options.marks ?? (() => new Response(null, { status: 204 })))()
      if (answer.ok) {
        const now = (one: unknown) => ({ ...(one as object), read_at: '2027-01-01T18:00:00Z' })
        const is = (one: unknown) => (one as { id: string }).id === marked
        alerts = [...alerts.filter((one) => !is(one)), ...alerts.filter(is).map(now)]
      }
      return answer
    }
    return Response.json({ status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={options.locale ?? 'en'} />)
  return fetch
}

const asked = (fetch: ReturnType<typeof open>) =>
  fetch.mock.calls.filter(([address]) => (address as string).startsWith('/api/v1/alerts'))
const toRead = () => screen.findByRole('region', { name: /to read$/ })

test('the owner reads who, what, when, and if the letter left', async () => {
  open()
  const region = await toRead()
  expect(within(region).getByRole('heading', { level: 2 })).toHaveTextContent('2 to read')
  const [first, second] = within(region).getAllByRole('listitem')
  expect(first).toHaveTextContent('Léo')
  expect(first).toHaveTextContent('Someone hurts me or scares me')
  expect(first).toHaveTextContent(/January 1, 2027|1 January 2027/)
  expect(first).toHaveTextContent('abc-123')
  expect(first).toHaveTextContent('An e-mail left for you.')
  expect(second).toHaveTextContent('A child whose profile was erased')
  expect(second).toHaveTextContent('The account was erased.')
  expect(second).toHaveTextContent('No e-mail has left yet.')
  const before = screen.getByRole('region', { name: 'Already read' })
  expect(before).toHaveTextContent('Mia')
  expect(within(before).queryByRole('button')).toBeNull()
})

test('an alert that is marked goes below, and the focus stays in the page', async () => {
  open()
  const region = await toRead()
  await userEvent.click(within(region).getByRole('button', { name: 'Mark as read: Léo' }))
  const left = await screen.findByRole('heading', { level: 2, name: '1 to read' })
  expect(left).toHaveFocus()
  expect(screen.getByRole('region', { name: 'Already read' })).toHaveTextContent('Léo')
})

test.each([500, 404])('an alert that could not be marked stays, after %i', async (status) => {
  open({ marks: () => Response.json({}, { status }) })
  const region = await toRead()
  await userEvent.click(within(region).getByRole('button', { name: 'Mark as read: Léo' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('This was not saved.')
  expect(within(await toRead()).getAllByRole('listitem')).toHaveLength(2)
})

test('two touches on a button send one request', async () => {
  let answer: (response: Response) => void = () => undefined
  const fetch = open()
  const region = await toRead()
  fetch.mockImplementationOnce(() => new Promise((resolve) => void (answer = resolve)))
  const button = within(region).getByRole('button', { name: 'Mark as read: Léo' })
  await userEvent.click(button)
  await userEvent.click(button)
  expect(asked(fetch).filter(([, init]) => init?.method === 'POST')).toHaveLength(1)
  answer(new Response(null, { status: 204 }))
  await vi.waitFor(() => expect(button).toHaveAttribute('aria-disabled', 'false'))
})

test('no alert to read is said, and is not a failure', async () => {
  open({ alerts: [] })
  expect(await screen.findByText('Nothing to read. No child asks for help.')).toBeVisible()
  expect(screen.queryByRole('region', { name: 'Already read' })).toBeNull()
})

test('another adult learns who the page is for, and the owner finds their command', async () => {
  open({ owner: false })
  expect(await screen.findByText('This page is for the person who runs Learniverse.')).toBeVisible()
  expect(screen.queryByText(/to read/)).toBeNull()
  expect(
    screen.getByText(
      `docker compose run --rm migrate python -m learniverse.entrypoints.owner ${ACCOUNT}`,
    ),
  ).toBeInTheDocument()
})

test('a failure never looks like nothing to read', async () => {
  open({ broken: true })
  expect(await screen.findByText(/The alerts cannot be read now/)).toBeVisible()
  expect(screen.queryByText(/Nothing to read/)).toBeNull()
})

test.each([{ me: learner }, { signedIn: false }])('%j asks for no alert', async (who) => {
  const fetch = open(who)
  expect(await screen.findByText('This page is for the person who runs Learniverse.')).toBeVisible()
  expect(asked(fetch)).toEqual([])
})

test('an answer in an unknown form is a failure', async () => {
  open({ alerts: [{ ...waiting, reason: 'other' }] })
  expect(await screen.findByText(/The alerts cannot be read now/)).toBeVisible()
})

test('the start page of the owner says how many alerts wait', async () => {
  open({ at: '/' })
  expect(
    await screen.findByRole('link', { name: 'Alerts from children to read: 2' }),
  ).toHaveAttribute('href', '/alerts?lang=en')
})

test.each([{ owner: false }, { alerts: [read] }, { broken: true }, { me: learner }])(
  'the start page says nothing of alerts for %j',
  async (who) => {
    const fetch = open({ at: '/', ...who })
    await vi.waitFor(() => expect(fetch.mock.calls.length).toBeGreaterThan(2))
    await new Promise((resolve) => setTimeout(resolve, 20))
    expect(screen.queryByRole('link', { name: /alert/i })).toBeNull()
  },
)

test('in French', async () => {
  open({ locale: 'fr', alerts: [waiting, read] })
  const region = await screen.findByRole('region', { name: /à lire$/ })
  expect(region).toHaveTextContent('Quelqu’un me fait du mal ou me fait peur')
  expect(region).toHaveTextContent('1 janvier 2027')
  expect(within(region).getByRole('button', { name: /^Marquer comme lue/ })).toBeVisible()
})

test('a danger that was written has no word of the child, and can be wrong', async () => {
  open({ alerts: [{ ...waiting, reason: 'written' }] })
  const [only] = within(await toRead()).getAllByRole('listitem')
  expect(only).toHaveTextContent('The child wrote something that looks like a danger.')
  expect(only).toHaveTextContent('does not keep the words, and it can be wrong')
  expect(only?.querySelector('blockquote')).toBeNull()
})
