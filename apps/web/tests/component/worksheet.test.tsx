import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SHEET = '/api/v1/worksheets/unit_fractions?locale=en&world=chosen'
const KEY = '/api/v1/worksheets/unit_fractions/answers?locale=en'
const sheet = {
  version: 1,
  title: 'Which piece is longer?',
  goal: 'I can compare.',
  idea: 'More parts, smaller parts.',
  example: { first: 3, second: 4, statement: '1/3 is bigger than 1/4.' },
  exercises: [
    { how: 'colour', first: 5, second: 3, statement: 'Colour one part of each strip.' },
    { how: 'cut', first: 2, second: 4, statement: 'Cut the strips.' },
    { how: 'think', first: 7, second: 5, statement: 'No drawing.' },
    { how: 'share', first: 3, second: 2, statement: 'Friends share pizzas.' },
  ],
  activity: 'Fold a strip.',
}
const key = {
  version: 1,
  title: 'Answer key',
  answers: [{ first: 5, second: 3, bigger: 3, because: '1/3. Fewer parts.' }],
  activity: '1/4. Two folds.',
  together: 'Compare together.',
}

type Reply = () => Response | Promise<Response>
function open(address: string, replies: Record<string, Reply>, languages = ['en-GB']) {
  history.replaceState(null, '', address)
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(languages)
  const fetch = vi.fn<typeof globalThis.fetch>(
    async (asked) => replies[asked as string]?.() ?? new Response('', { status: 404 }),
  )
  vi.stubGlobal('fetch', fetch)
  render(<App locale="en" />)
  return fetch
}
afterEach(() => history.replaceState(null, '', '/'))

test('shows the worksheet, and never asks for the key', async () => {
  const fetch = open('/print', { [SHEET]: () => Response.json(sheet) })
  expect(await screen.findByRole('heading', { name: sheet.title, level: 1 })).toBeVisible()
  expect(screen.getByText(sheet.example.statement)).toBeVisible()
  const exercises = within(screen.getByRole('list', { name: 'Exercises' })).getAllByRole('listitem')
  expect(exercises.map((one) => one.querySelectorAll('.strip').length)).toEqual([2, 2, 0, 0])
  // Only the first one is cut on the paper, and nothing is coloured in advance.
  expect(exercises.map((one) => one.querySelectorAll('.cut').length)).toEqual([4 + 2, 0, 0, 0])
  expect(exercises.map((one) => one.querySelectorAll('.taken').length)).toEqual([0, 0, 0, 0])
  expect(exercises.map((one) => one.querySelectorAll('.lines').length)).toEqual([0, 0, 1, 1])
  expect(screen.getByText(/No teacher has reviewed it/)).toBeVisible()
  expect(fetch.mock.calls.map(([asked]) => asked)).toEqual([SHEET])
})

test('shows the key apart', async () => {
  const fetch = open('/print/answers', { [KEY]: () => Response.json(key) })
  expect(await screen.findByRole('heading', { name: 'Answer key', level: 1 })).toBeVisible()
  expect(screen.getByText(/1\/3\. Fewer parts\./)).toBeVisible()
  expect(screen.getByText(key.together)).toBeVisible()
  expect(fetch.mock.calls.map(([asked]) => asked)).toEqual([KEY])
})

test('prints what is shown', async () => {
  const print = vi.fn()
  vi.stubGlobal('print', print)
  open('/print', { [SHEET]: () => Response.json(sheet) })
  await userEvent.click(await screen.findByRole('button', { name: 'Print' }))
  expect(print).toHaveBeenCalledOnce()
})

test.each<[string, string[], string, string]>([
  ['/print', ['fr-FR', 'en-US'], 'a4', 'A4'],
  ['/print', ['en-US'], 'letter', 'Letter'],
  ['/print', ['fr-CA'], 'letter', 'Letter'],
  ['/print', ['en'], 'a4', 'A4'],
  ['/print?paper=a4', ['en-US'], 'a4', 'A4'],
  ['/print?paper=letter', ['fr-FR'], 'letter', 'Letter'],
  ['/print?paper=poster', ['fr-FR'], 'a4', 'A4'],
])('%s with %s is on %s', async (address, languages, name, label) => {
  open(address, { [SHEET]: () => Response.json(sheet) }, languages)
  const paper = (await screen.findByRole('heading', { name: sheet.title })).closest('.printed')
  expect(paper).toHaveClass(name)
  const choice = within(screen.getByRole('navigation', { name: 'Paper' }))
  expect(choice.getByRole('link', { current: true })).toHaveTextContent(label)
  // Another language keeps the paper that was chosen.
  expect(screen.getByRole('link', { name: 'Français' })).toHaveAttribute(
    'href',
    `?lang=fr&paper=${name}`,
  )
})

test.each<[string, string, string, Reply]>([
  ['the server is down', '/print', SHEET, () => new Response('', { status: 502 })],
  ['the network is cut', '/print', SHEET, () => Promise.reject(new TypeError('network'))],
  [
    'the answer has another shape',
    '/print',
    SHEET,
    () => Response.json({ ...sheet, exercises: [1] }),
  ],
  [
    'a way is unknown',
    '/print',
    SHEET,
    () => Response.json({ ...sheet, exercises: [{ ...sheet.exercises[0], how: 'dance' }] }),
  ],
])('shows no half worksheet when %s', async (_case, address, asked, reply) => {
  open(address, { [asked]: reply })
  expect(await screen.findByText('The worksheet cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Print' })).toBeNull()
})

test('tells a child that the key is for an adult', async () => {
  open('/print/answers', { [KEY]: () => Response.json({ code: 'adult_only' }, { status: 403 }) })
  expect(await screen.findByText('The answer key cannot be shown.')).toBeVisible()
  expect(screen.getByText(/for an adult who is signed in/)).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Print' })).toBeNull()
})

test.each([
  ['adult', [{ id: 'space', kind: 'family', role: 'guardian' }], ['worksheet', 'answer key']],
  ['learner', [], ['worksheet']],
])('offers on the start page what the %s may open', async (acting, workspaces, offered) => {
  const profile = acting === 'learner' ? { id: 'leo', alias: 'Leo' } : null
  open('/', {
    '/api/v1/auth/session': () => Response.json({ signed_in: true }),
    '/api/v1/me': () => Response.json({ id: 'someone', acting_as: acting, workspaces, profile }),
  })
  const door = within(screen.getByRole('region', { name: 'Do you want it on paper?' }))
  await door.findByRole('link', { name: 'Open the worksheet' })
  expect(door.getAllByRole('link').map((one) => one.textContent)).toEqual(
    offered.map((name) => `Open the ${name}`),
  )
})
