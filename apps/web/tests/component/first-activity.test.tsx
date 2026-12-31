import { render, screen, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const ACTION = '/api/v1/actions/first_activity_get'
const learner = {
  acting_as: 'learner',
  workspaces: [],
  profile: { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' },
}
const adult = { acting_as: 'adult', workspaces: [], profile: null }

type Reply = () => Response | Promise<Response>

function open(me: unknown, activity: Reply, locale: 'en' | 'fr' = 'en') {
  const fetch = vi.fn<typeof globalThis.fetch>(async (address) => {
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(me)
    if (address === ACTION) return activity()
    return Response.json({ status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  const question =
    locale === 'en' ? 'What can you do here today?' : 'Que peut-on faire ici aujourd’hui\u00a0?'
  return {
    today: within(screen.getByRole('region', { name: question })),
    asked: () => fetch.mock.calls.filter(([address]) => address === ACTION).map(([, init]) => init),
  }
}

test('gives a child their problem, in the language of the page', async () => {
  const { today, asked } = open(
    learner,
    () => Response.json({ statement: 'Quatre personnes partagent 12 biscuits.' }),
    'fr',
  )
  expect(await today.findByText('Quatre personnes partagent 12 biscuits.')).toBeVisible()
  expect(today.getByText(/sur papier/)).toBeVisible()
  expect(asked()).toHaveLength(1)
  expect(asked()[0]).toMatchObject({ method: 'POST', body: '{"locale":"fr"}' })
})

test('asks for no problem when an adult reads the page', async () => {
  const { today, asked } = open(adult, () => Response.json({ statement: 'A problem.' }))
  expect(await screen.findByRole('button', { name: 'Open my family space' })).toBeVisible()
  expect(today.getByText('Open a profile for each child.')).toBeVisible()
  expect(today.queryByText('A problem.')).toBeNull()
  expect(asked()).toHaveLength(0)
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
  ['the profile is closed', () => Response.json({ code: 'no_active_profile' }, { status: 409 })],
  ['the answer has another shape', () => Response.json({ statement: 12 })],
  ['the problem is empty', () => Response.json({ statement: ' ' })],
])('says so when %s', async (_case, activity) => {
  const { today } = open(learner, activity)
  expect(await today.findByText('Your problem cannot be shown.')).toBeVisible()
  expect(today.queryByText(/on paper/)).toBeNull()
})
