import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const RAISE = '/api/v1/actions/alert_raise'
const child = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const learner = { acting_as: 'learner', workspaces: [], profile: child }
const adult = { acting_as: 'adult', workspaces: [], profile: null }

type Reply = () => Response | Promise<Response>

function open(
  options: { me?: unknown; keep?: Reply; down?: boolean; locale?: 'en' | 'fr'; at?: string } = {},
) {
  history.replaceState(null, '', options.at ?? '/talk')
  const fetch = vi.fn<typeof globalThis.fetch>(async (address) => {
    if (options.down) throw new TypeError('no server')
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(options.me ?? learner)
    if (address === RAISE) return (options.keep ?? (() => Response.json({ kept: true })))()
    return Response.json({ status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={options.locale ?? 'en'} />)
  return () =>
    fetch.mock.calls
      .filter(([address]) => address === RAISE)
      .map(([, init]) => (JSON.parse(init?.body as string) as { reason: string }).reason)
}

const from = (...languages: string[]) =>
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(languages)
/** Of the country that comes first. */
const shown = () =>
  Array.from(screen.getAllByRole('list')[0]?.querySelectorAll('a') ?? []).map((link) => [
    link.textContent,
    link.getAttribute('href'),
  ])

beforeEach(() => void from('en-GB'))

test('the numbers are there when nothing answers', () => {
  open({ down: true })
  expect(shown()).toEqual([
    ['999', 'tel:999'],
    ['0800 1111', 'tel:08001111'],
  ])
  expect(screen.getByText(/It is not your fault/)).toBeVisible()
  expect(screen.getByText(/Tell an adult you trust/)).toBeVisible()
})

test.each([
  [['fr-FR'], ['112', '114', '119', '3114']],
  [['fr'], ['112', '114', '119', '3114']],
  [
    ['fr-CA', 'en-GB'],
    ['911', '1-800-668-6868', '686868', '988'],
  ],
  [['en-US'], ['911', '1-800-422-4453', '988']],
])('%j finds the numbers of their country first', (languages, numbers) => {
  from(...languages)
  open({ locale: languages[0]?.startsWith('fr') ? 'fr' : 'en' })
  expect(shown().map(([number]) => number)).toEqual(numbers)
})

test('a page in French does not believe a browser in American English', () => {
  from('en-US', 'en')
  open({ locale: 'fr' })
  expect(shown().map(([number]) => number)).toEqual(['112', '114', '119', '3114'])
})

test('the word to send is the one of the language', () => {
  from('fr-CA')
  open({ locale: 'fr' })
  expect(screen.getByText(/le mot PARLER/)).toBeVisible()
  expect(screen.getByText('Au Canada')).toBeVisible()
})

test('the other countries are one touch away, whatever the browser says', async () => {
  from('de-DE')
  open()
  const others = screen.getByText('I am in another country')
  expect(screen.getByText('119')).not.toBeVisible()
  await userEvent.click(others)
  expect(screen.getByText('119')).toBeVisible()
  expect(screen.getByText(/in every country of the European Union/)).toBeVisible()
})

test('one touch tells the owner, and the child reads what to do next', async () => {
  const asked = open()
  await userEvent.click(
    await screen.findByRole('button', { name: 'Someone hurts me or scares me' }),
  )
  expect(asked()).toEqual(['hurt'])
  expect(await screen.findByText(/It is written down/)).toHaveFocus()
  expect(screen.getByText(/Do not wait for an answer/)).toBeVisible()
  expect(screen.queryByRole('button')).toBeNull()
  expect(shown()).toHaveLength(2)
})

test('nothing is sent before a touch', async () => {
  const asked = open()
  expect(await screen.findAllByRole('button')).toHaveLength(3)
  expect(asked()).toEqual([])
})

test('a second touch while it leaves sends nothing more', async () => {
  let answer: (response: Response) => void = () => undefined
  const asked = open({ keep: () => new Promise((resolve) => (answer = resolve)) })
  const button = await screen.findByRole('button', { name: /feel very bad/ })
  await userEvent.click(button)
  await userEvent.click(button)
  await userEvent.click(screen.getByRole('button', { name: /Something else/ }))
  expect(asked()).toEqual(['very_bad'])
  answer(Response.json({ kept: true }))
  expect(await screen.findByText(/It is written down/)).toBeVisible()
})

test.each<[string, Reply]>([
  ['refused', () => Response.json({ code: 'no_active_profile' }, { status: 409 })],
  ['broken', () => new Response(null, { status: 503 })],
  ['not understood', () => Response.json({ kept: 'maybe' })],
])('when it is %s, the child is not told that it worked', async (_, keep) => {
  open({ keep })
  await userEvent.click(await screen.findByRole('button', { name: /Something else/ }))
  expect(await screen.findByRole('alert')).toHaveTextContent(/It did not go through/)
  expect(screen.queryByText(/It is written down/)).toBeNull()
  expect(screen.getAllByRole('button')).toHaveLength(3)
})

test('an adult reads the numbers and has nothing to touch', async () => {
  open({ me: adult })
  expect(await screen.findByText(/A child finds three sentences here/)).toBeVisible()
  expect(screen.queryByRole('button')).toBeNull()
  expect(shown()).toHaveLength(2)
})

test.each(['/', '/learn'])('a child finds the way from %s', async (at) => {
  open({ at })
  expect(await screen.findByRole('link', { name: 'Talk to someone' })).toHaveAttribute(
    'href',
    '/talk?lang=en',
  )
})
