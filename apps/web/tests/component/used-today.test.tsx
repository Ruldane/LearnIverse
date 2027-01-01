import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SPACE = '019b0000-0000-7000-8000-000000000001'
const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
const workspaces = [{ id: SPACE, kind: 'family', role: 'guardian' }]
const adult = { id: 'someone', acting_as: 'adult', workspaces, profile: null }
const child = { id: 'someone', acting_as: 'learner', workspaces: [], profile: leo }

type Reply = (sent?: RequestInit) => Response | Promise<Response>

function open(me: object, replies: Record<string, Reply>, locale: 'en' | 'fr' = 'en') {
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, sent) => {
    const reply = replies[address as string]
    if (reply) return reply(sent)
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(me)
    if (address === PROFILES) return Response.json([leo, mia])
    if (address === '/api/v1/assistant') return Response.json({ profile_id: null })
    const list = /\/(skills|lessons|briefs)$|\/problems\?/.test(address as string)
    return Response.json(list ? [] : { status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  return fetch
}

const used = (over: object = {}) => ({
  problem: 'chocolate',
  lesson: 'strips',
  because: 'usual',
  pace: null,
  waiting: false,
  proposal: null,
  ...over,
})
const TODAY = `${PROFILES}/${leo.id}/today`
const inBrief = async () =>
  within(
    await within(
      await screen.findByRole('region', { name: 'How should a lesson start?' }),
    ).findByRole('group', { name: 'Used today in maths' }),
  )

const USUAL = 'Because nothing written is used today.'
const SAID = 'Because “A challenge” is written above.'
const FLOUR = 'Flour, then fruit, for a recipe.'
const CHOCOLATE = 'Chocolate for six people.'
const STRIPS = 'It starts with strips.'
const PIZZAS = 'It starts with pizzas and closer numbers.'

test.each([
  [{}, `${CHOCOLATE} ${USUAL}`, `${STRIPS} ${USUAL}`],
  [
    { problem: 'biscuits', because: 'said', pace: 'rebuild' },
    'Sharing biscuits, then chocolate for six people. Because “What was missed” is written above.',
    `${STRIPS} Because “What was missed” is written above.`,
  ],
  [
    { problem: 'flour', lesson: 'pizzas', because: 'said', pace: 'accelerate' },
    `${FLOUR} ${SAID}`,
    `${PIZZAS} ${SAID}`,
  ],
  [
    { lesson: 'pizzas', because: 'found_again' },
    `${CHOCOLATE} ${USUAL}`,
    `${PIZZAS} Because the last lessons were found without help, on days far enough apart.`,
  ],
  [
    { problem: 'flour', because: 'stopped', pace: 'accelerate' },
    `${FLOUR} ${SAID}`,
    `${STRIPS} Because the last lesson stopped before the end. That comes before a challenge.`,
  ],
  [
    { lesson: 'accepted', because: 'accepted' },
    `${CHOCOLATE} ${USUAL}`,
    'The lesson that was accepted for this child. Because it was accepted. That comes before all the rest.',
  ],
])('an adult reads what is used today, each with its reason: %o', async (over, problem, lesson) => {
  open(adult, { [TODAY]: () => Response.json(used(over)) })
  const today = await inBrief()
  expect(await today.findByText('The problem')).toBeVisible()
  expect(today.getAllByRole('definition').map((one) => one.textContent)).toEqual([problem, lesson])
  expect(today.getByText(/never the reason/)).toBeVisible()
  expect(today.queryByText(/goes on first/)).toBeNull()
})

test('an adult reads that an open lesson goes on first', async () => {
  open(adult, { [TODAY]: () => Response.json(used({ waiting: true })) })
  expect(await (await inBrief()).findByText(/goes on first/)).toBeVisible()
})

test('it is read again after each change, and never kept from before', async () => {
  const brief = {
    subject: 'mathematics',
    pace: 'accelerate',
    first_help: 'question',
    minutes: 10,
    until: null,
    paused: false,
    counts: true,
    version: 'one',
    before: [],
  }
  const BRIEFS = `${PROFILES}/${leo.id}/briefs`
  let paused = false
  open(adult, {
    [BRIEFS]: () => Response.json([brief]),
    [`${BRIEFS}/mathematics`]: () => {
      paused = true
      return Response.json({ ...brief, paused, counts: false, version: 'two' })
    },
    [TODAY]: () =>
      Response.json(
        paused ? used() : used({ lesson: 'pizzas', because: 'said', pace: 'accelerate' }),
      ),
  })
  expect(await (await inBrief()).findByText(/starts with pizzas/)).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Pause' }))
  expect(await (await inBrief()).findByText(/starts with strips/)).toBeVisible()
})

test.each([
  { ...used(), lesson: 'cubes' },
  { ...used(), because: 'weak' },
  { ...used(), problem: 'later' },
  { ...used(), pace: 'slow' },
  { ...used(), waiting: 'no' },
  null,
])('what is not exact is not shown to an adult: %o', async (body) => {
  open(adult, { [TODAY]: () => Response.json(body) })
  expect(await (await inBrief()).findByText('This cannot be shown.')).toBeVisible()
})

const MINE = '/api/v1/actions/today_get'
const door = async (name = 'Used today') => within(await screen.findByRole('group', { name }))

test.each([
  [{ lesson: 'strips', waiting: false, again_on: null }, /starts with strips/],
  [{ lesson: 'pizzas', waiting: false, again_on: null }, /starts with pizzas/],
  [{ lesson: 'accepted', waiting: false, again_on: null }, /somebody of your family read/],
  [{ lesson: 'pizzas', waiting: true, again_on: null }, /goes on where you stopped/],
  [{ lesson: 'strips', waiting: false, again_on: '2027-01-08' }, /From January 8, 2027/],
])('a child reads what is used today, and whom to ask: %o', async (mine, words) => {
  const fetch = open(child, { [MINE]: () => Response.json(mine) })
  const today = await door()
  expect(await today.findByText(words)).toBeVisible()
  expect(today.getByText(/Ask them/)).toBeVisible()
  expect(today.queryAllByText(/starts with/)).toHaveLength(
    mine.waiting || mine.lesson === 'accepted' ? 0 : 1,
  )
  expect(fetch.mock.calls.find(([address]) => address === MINE)?.[1]?.body).toBe('{}')
})

test.each([
  null,
  { lesson: 'cubes', waiting: false, again_on: null },
  { lesson: 'strips', waiting: 1, again_on: null },
  { lesson: 'strips', waiting: false, again_on: 'soon' },
])('without an exact answer, the lesson can still be opened: %o', async (mine) => {
  open(child, { [MINE]: () => Response.json(mine) })
  expect(await (await door()).findByText('This cannot be shown.')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Open the lesson' })).toBeVisible()
})

test('in French, a child is spoken to', async () => {
  const mine = { lesson: 'strips', waiting: false, again_on: '2027-01-08' }
  open(child, { [MINE]: () => Response.json(mine) }, 'fr')
  const today = await door('Utilisé aujourd’hui')
  expect(await today.findByText(/commence par des bandes/)).toBeVisible()
  expect(today.getByText(/À partir du 8 janvier 2027/)).toBeVisible()
  expect(today.getByText(/Demande-leur/)).toBeVisible()
})
