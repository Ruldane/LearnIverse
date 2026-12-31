import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SPACE = '019b0000-0000-7000-8000-000000000001'
const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
const down = () => new Response('', { status: 502 })
const refused = (status: number, code: string) => () => Response.json({ code }, { status })
const adult = {
  id: 'someone',
  acting_as: 'adult',
  workspaces: [{ id: SPACE, kind: 'family', role: 'guardian' }],
  profile: null,
}
const learner = { ...adult, acting_as: 'learner', workspaces: [], profile: leo }

type Answer = () => Response | Promise<Response>

function open(
  answers: { me?: unknown; list?: Answer; add?: Answer; signedIn?: boolean },
  { locale = 'en', search = '' }: { locale?: 'en' | 'fr'; search?: string } = {},
) {
  history.replaceState(null, '', `/${search}`)
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, init) => {
    if (address === '/api/v1/auth/session') {
      return Response.json({ signed_in: answers.signedIn ?? true })
    }
    if (address === '/api/v1/me') return Response.json(answers.me ?? adult)
    if (address === PROFILES) {
      return (init?.method === 'POST' ? answers.add : answers.list)?.() ?? down()
    }
    return Response.json({ status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  const region = (en: string, fr: string) =>
    within(screen.getByRole('region', { name: locale === 'en' ? en : fr }))
  const asked = (method?: string) =>
    fetch.mock.calls.filter(([address, init]) => address === PROFILES && init?.method === method)
  return {
    who: region('Who is learning?', 'Qui apprend\u00a0?'),
    family: region('Do you have a family space?', 'Avez-vous un espace famille\u00a0?'),
    asked,
  }
}

const list = (...profiles: unknown[]) => vi.fn<Answer>(() => Response.json(profiles))

afterEach(() => history.replaceState(null, '', '/'))

test('asks nothing about children before a person signs in and has a space', async () => {
  const signedOut = open({ signedIn: false })
  expect(await signedOut.who.findByText('Sign in first.')).toBeVisible()
  expect(signedOut.who.queryByRole('textbox')).toBeNull()
  expect(signedOut.asked()).toHaveLength(0)
})

test('asks for a family space first', async () => {
  const { who, asked } = open({ me: { ...adult, workspaces: [] } })
  expect(await who.findByText('Open the family space first.')).toBeVisible()
  expect(who.queryByRole('textbox')).toBeNull()
  expect(asked()).toHaveLength(0)
})

test('adds several children in a row, without touching the mouse', async () => {
  const add = vi
    .fn<Answer>()
    .mockReturnValueOnce(Response.json(leo, { status: 201 }))
    .mockReturnValueOnce(Response.json(mia, { status: 201 }))
  const { who, asked } = open({ list: list(), add }, { locale: 'fr' })
  expect(await who.findByText('Personne encore.')).toBeVisible()
  const field = who.getByRole('textbox', { name: 'Surnom de l’enfant' })
  expect(field).toHaveAccessibleDescription(/jamais le vrai nom/)

  await userEvent.type(field, 'Léo{Enter}')
  expect(await who.findByRole('button', { name: 'Ouvrir Léo' })).toBeVisible()
  expect(field).toHaveValue('')
  expect(field).toHaveFocus()
  await userEvent.type(field, 'Mia{Enter}')
  expect(await who.findByRole('button', { name: 'Ouvrir Mia' })).toBeVisible()

  expect(who.queryByText('Personne encore.')).toBeNull()
  expect(asked('POST').map(([, init]) => init?.body)).toEqual([
    '{"alias":"Léo"}',
    '{"alias":"Mia"}',
  ])
})

test('opens a profile with a form, so that the whole page starts again', async () => {
  const { who } = open({ list: list(leo, mia) })
  const form = (await who.findByRole('button', { name: 'Open Mia' })).closest('form')
  expect(form).toHaveAttribute('method', 'post')
  expect(form).toHaveAttribute('action', `${PROFILES}/${mia.id}/enter?lang=en`)
})

test.each([
  ['alias_taken', 409, /already used/],
  ['alias_invalid', 422, /1 to 30/],
])('explains %s and keeps what was written', async (code, status, message) => {
  const { who } = open({ list: list(leo), add: refused(status, code) })
  const field = await who.findByRole('textbox')
  await userEvent.type(field, 'Léo{Enter}')
  expect(await who.findByRole('alert')).toHaveTextContent(message)
  expect(field).toHaveValue('Léo')
  expect(field).toHaveFocus()
})

test.each<[string, Answer, RegExp]>([
  ['an unclear answer', down, /look at the list/i],
  ['a child added from another device', refused(409, 'alias_taken'), /already used/],
])('after %s, shows the list as the server has it', async (_case, add, message) => {
  const lists = vi
    .fn<Answer>()
    .mockReturnValueOnce(Response.json([]))
    .mockReturnValueOnce(Response.json([leo]))
  const { who } = open({ list: lists, add })
  await userEvent.type(await who.findByRole('textbox'), 'Léo{Enter}')
  expect(await who.findByRole('alert')).toHaveTextContent(message)
  expect(await who.findByRole('button', { name: 'Open Léo' })).toBeVisible()
})

test.each<[string, Answer]>([
  ['the server is down', down],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
  ['the answer is not a list', () => Response.json({})],
  ['a profile has no name', () => Response.json([{ id: 'x' }])],
])('claims nothing about the children when %s', async (_case, answer) => {
  const { who } = open({ list: answer })
  expect(await who.findByText('Impossible to say.')).toBeVisible()
  expect(who.queryByText('Nobody yet.')).toBeNull()
  expect(who.queryByRole('textbox')).toBeNull()
})

test('says that a profile could not be opened', async () => {
  const { who } = open({ list: list(leo) }, { search: '?lang=en&profile=unavailable' })
  expect(await who.findByRole('alert')).toHaveTextContent(/could not be opened/)
})

test('shows a child their own profile and nothing for adults', async () => {
  const { who, family, asked } = open({ me: learner }, { locale: 'fr' })
  expect(await who.findByText('Léo')).toBeVisible()
  expect(who.queryByRole('button')).toBeNull()
  expect(who.queryByRole('textbox')).toBeNull()
  expect(who.getByRole('link', { name: 'Revenir à l’adulte' })).toHaveAttribute(
    'href',
    '/api/v1/auth/login?lang=fr',
  )
  expect(family.getByText('Un adulte s’en occupe.')).toBeVisible()
  expect(family.queryByRole('button')).toBeNull()
  expect(asked()).toHaveLength(0)
})

test('never takes a child for an adult when the profile is out of reach', async () => {
  const { who, family } = open({ me: { ...learner, profile: null } })
  expect(await who.findByText('This profile is closed.')).toBeVisible()
  expect(who.getByRole('link', { name: 'Back to the adult' })).toBeVisible()
  expect(family.queryByRole('button')).toBeNull()
})

test('claims nothing when the server does not say who is acting', async () => {
  const { who, family } = open({ me: { ...adult, acting_as: 'robot' } })
  expect(await who.findByText('Impossible to say.')).toBeVisible()
  expect(family.queryByRole('button')).toBeNull()
})

test('going back in the browser does not show the page of the adult to a child', async () => {
  const { who } = open({ list: list(leo, mia) })
  expect(await who.findByRole('button', { name: 'Open Mia' })).toBeVisible()
  vi.stubGlobal(
    'fetch',
    vi.fn(async (address: unknown) =>
      Response.json(address === '/api/v1/me' ? learner : { signed_in: true }),
    ),
  )

  act(() => void window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })))

  expect(screen.queryByText('Mia')).toBeNull()
  expect(await screen.findByRole('link', { name: 'Back to the adult' })).toBeVisible()
})
