import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const PROBLEM = {
  problem: 'flour',
  run: 1,
  turn: 1,
  state: 'asking',
  last: null,
  question: {
    statement: 'A problem.',
    ask: 'How many?',
    choices: [],
    smaller: false,
    help: null,
    drawing: null,
  },
  solution: null,
}

const LIST = '/api/v1/actions/teacher_list'
const CHOICE = '/api/v1/actions/teacher_choose'
const child = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const learner = { acting_as: 'learner', workspaces: [], profile: child }
const adult = { acting_as: 'adult', workspaces: [], profile: null }

/** What the server holds. `chosen` changes when a choice is kept. */
function teachers(chosen: string | null) {
  return {
    teachers: ['bo', 'lina', 'pico'].map((id) => ({
      id,
      name: id.toUpperCase(),
      about: `${id} is a thing.`,
      opening: `${id} says how to start.`,
      looking: `${id} says where to look.`,
      chosen: id === chosen,
    })),
  }
}

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/
const sent = (calls: Parameters<typeof globalThis.fetch>[]) =>
  calls.map(([, init]) => JSON.parse(init?.body as string) as unknown)

type Reply = () => Response | Promise<Response>
const kept: Reply = () => Response.json({ teacher: 'any' })

function open(options: { me?: unknown; chosen?: string; list?: Reply; keep?: Reply } = {}) {
  let chosen = options.chosen ?? null
  const keep = options.keep ?? kept
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, init) => {
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(options.me ?? learner)
    if (address === LIST) return options.list?.() ?? Response.json(teachers(chosen))
    if (address === CHOICE) {
      const answer = await keep()
      if (answer.ok) chosen = (JSON.parse(init?.body as string) as { teacher: string }).teacher
      return answer
    }
    return Response.json({ ...PROBLEM, status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale="en" />)
  const calls = (to: string) => fetch.mock.calls.filter(([address]) => address === to)
  return { who: within(screen.getByRole('region', { name: 'Who helps to start?' })), calls }
}

test('shows three teachers and chooses none for the child', async () => {
  const { who, calls } = open()
  expect(await who.findAllByRole('button')).toHaveLength(3)
  expect(who.queryByRole('button', { pressed: true })).toBeNull()
  expect(who.getByText('Choose who helps you.')).toBeVisible()
  expect(who.getByText('pico is a thing.')).toBeVisible()
  expect(who.queryByText(/says how to start/)).toBeNull()
  expect(who.getByText(/not people/)).toBeVisible()
  expect(calls(LIST)[0]?.[1]).toMatchObject({ method: 'POST', body: '{"locale":"en"}' })
  expect(await screen.findByText('A problem.')).toBeVisible()
})

test('keeps the choice, and the keyboard stays on it', async () => {
  const { who, calls } = open()
  const pico = await who.findByRole('button', { name: /PICO/ })
  await userEvent.click(pico)
  expect(await who.findByText('pico says how to start.')).toBeVisible()
  expect(who.getByRole('button', { pressed: true })).toBe(pico)
  expect(pico).toHaveFocus()
  expect(calls(CHOICE)).toHaveLength(1)
  expect(calls(CHOICE)[0]?.[1]?.method).toBe('POST')
  expect(sent(calls(CHOICE))).toEqual([
    { teacher: 'pico', request_id: expect.stringMatching(UUID) },
  ])
})

test('finds the teacher again, and can change', async () => {
  const { who } = open({ chosen: 'bo' })
  expect(await who.findByText('bo says how to start.')).toBeVisible()
  await userEvent.click(who.getByRole('button', { name: /LINA/ }))
  expect(await who.findByText('lina says how to start.')).toBeVisible()
  expect(who.queryByText('bo says how to start.')).toBeNull()
  expect(who.getAllByRole('button', { pressed: true })).toHaveLength(1)
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
])('shows what the server holds when %s', async (_case, keep) => {
  const { who } = open({ chosen: 'bo', keep })
  await userEvent.click(await who.findByRole('button', { name: /PICO/ }))
  expect(await who.findByText(/no clear answer/)).toBeVisible()
  expect(who.getByText('bo says how to start.')).toBeVisible()
  expect(who.getByRole('button', { pressed: true })).toHaveAccessibleName(/BO/)
})

test('sends a lost choice again, as the same request', async () => {
  const replies: Reply[] = [() => Promise.reject(new TypeError('network')), kept]
  const { who, calls } = open({ chosen: 'bo', keep: () => (replies.shift() ?? kept)() })
  await userEvent.click(await who.findByRole('button', { name: /PICO/ }))
  expect(await who.findByText('pico says how to start.')).toBeVisible()
  expect(who.queryByText(/no clear answer/)).toBeNull()
  const [first, second] = sent(calls(CHOICE))
  expect(second).toEqual(first)
  expect(replies).toHaveLength(0)
})

test('gives each new wish its own identifier', async () => {
  const { who, calls } = open()
  for (const name of [/PICO/, /BO/, /PICO/]) {
    await userEvent.click(await who.findByRole('button', { name }))
    await waitFor(() =>
      expect(who.getByRole('button', { pressed: true })).toHaveAccessibleName(name),
    )
  }
  const wishes = sent(calls(CHOICE)) as { request_id: string }[]
  expect(new Set(wishes.map((wish) => wish.request_id)).size).toBe(3)
})

test('does not insist when the choice is refused', async () => {
  const keep = () => Response.json({ code: 'no_active_profile' }, { status: 409 })
  const { who, calls } = open({ chosen: 'bo', keep })
  await userEvent.click(await who.findByRole('button', { name: /PICO/ }))
  expect(await who.findByText(/no clear answer/)).toBeVisible()
  expect(calls(CHOICE)).toHaveLength(1)
})

test('sends one choice at a time', async () => {
  let answer: (response: Response) => void = () => undefined
  const slow = new Promise<Response>((resolve) => (answer = resolve))
  const { who, calls } = open({ keep: () => slow })
  await userEvent.click(await who.findByRole('button', { name: /PICO/ }))
  await userEvent.click(who.getByRole('button', { name: /LINA/ }))
  answer(Response.json({ teacher: 'any' }))
  expect(await who.findByText('pico says how to start.')).toBeVisible()
  expect(calls(CHOICE)).toHaveLength(1)
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the list is empty', () => Response.json({ teachers: [] })],
  ['a teacher has no words', () => Response.json({ teachers: [{ id: 'bo', chosen: true }] })],
  ['the answer has another shape', () => Response.json(['bo'])],
])('says so when %s, and the problem stays', async (_case, list) => {
  const { who } = open({ list })
  expect(await who.findByText('Your teachers cannot be shown.')).toBeVisible()
  expect(who.queryAllByRole('button')).toHaveLength(0)
  expect(await screen.findByText('A problem.')).toBeVisible()
})

test('tells an adult that each child chooses, and asks for no teacher', async () => {
  const { who, calls } = open({ me: adult })
  expect(await screen.findByRole('button', { name: 'Open my family space' })).toBeVisible()
  expect(who.getByText('Each child chooses.')).toBeVisible()
  expect(calls(LIST)).toHaveLength(0)
})
