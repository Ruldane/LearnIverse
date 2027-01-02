import { render, screen, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'
import { adult } from './pages-from-school'

const ASKED = '/api/v1/programs/compare_unit_fractions?locale='

const source = (over: object = {}) => ({
  title: 'Guide des fractions',
  authority: 'Éduscol',
  url: 'https://example.org/guide',
  kind: 'guidance',
  languages: ['fr'],
  read_on: '2027-01-01',
  since_read: null,
  ...over,
})
const passage = (over: object = {}) => ({
  grade: 'CE1',
  language: 'fr',
  relation: 'broader',
  section: 'Cours élémentaire',
  page: 3,
  url: 'https://example.org/guide',
  says: 'Compare in simple cases.',
  label: 'found',
  source: source(),
  ...over,
})
const france = (over: object = {}) => ({
  jurisdiction: 'FR',
  passages: [passage()],
  not_read: [],
  ...over,
})

function open(programs: unknown, over: { me?: object; signedIn?: boolean; at?: string } = {}) {
  const { me = adult, signedIn = true, at = '/programs' } = over
  const asked: string[] = []
  const answers: Record<string, () => Response> = {
    '/api/v1/auth/session': () => Response.json({ signed_in: signedIn }),
    '/api/v1/me': () => Response.json(me),
    [`${ASKED}en`]: () => Response.json(programs),
    [`${ASKED}fr`]: () => Response.json(programs),
  }
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address) => {
      asked.push(String(address))
      return answers[String(address)]?.() ?? new Response('', { status: 502 })
    }),
  )
  history.replaceState(null, '', at)
  return asked
}

const territory = async (name: string) => within(await screen.findByRole('region', { name }))
const card = async (place: string, grade: string) =>
  within((await territory(place)).getByRole('article', { name: grade }))

test('says what a text asks for, where it is, and that nobody checked it', async () => {
  open([france()])
  render(<App locale="en" />)
  const ce1 = await card('France', 'CE1')
  expect(ce1.getByRole('heading', { name: 'CE1' })).toHaveAttribute('lang', 'fr')
  expect(ce1.getByText('Asks for this, and for more.')).toBeVisible()
  expect(ce1.getByText('Compare in simple cases.')).toBeVisible()
  expect(ce1.getByText('Found, but no teacher has checked it yet.')).toBeVisible()
  expect(ce1.getByText('Cours élémentaire')).toHaveAttribute('lang', 'fr')
  expect(ce1.getByText(/, page 3 of the file$/)).toHaveTextContent(/^Cours élémentaire, page 3/)
  expect(ce1.getByText(/It explains the program and does not replace it/)).toBeVisible()
  expect(ce1.getByText('January 1, 2027')).toBeVisible()
  const link = ce1.getByRole('link', { name: 'Guide des fractions' })
  expect(link).toHaveAttribute('href', 'https://example.org/guide')
  expect(link).toHaveAttribute('lang', 'fr')
})

test('leads to the passage, not to the first page of the source', async () => {
  const there = passage({ url: 'https://example.org/grade-3', page: null })
  open([france({ passages: [there] })])
  render(<App locale="en" />)
  const ce1 = await card('France', 'CE1')
  expect(ce1.getByRole('link')).toHaveAttribute('href', 'https://example.org/grade-3')
  expect(ce1.queryByText(/of the file/)).toBeNull()
})

test('says each relation and each label in its own words', async () => {
  const passages = [
    passage({ grade: 'A', relation: 'exact', label: 'verified' }),
    passage({ grade: 'B', relation: 'narrower', label: 'to_look_at_again' }),
    passage({ grade: 'C', relation: 'related', source: source({ kind: 'program' }) }),
  ]
  open([france({ passages })])
  render(<App locale="en" />)
  const [a, b, c] = [
    await card('France', 'A'),
    await card('France', 'B'),
    await card('France', 'C'),
  ]
  expect(a.getByText('Asks for this.')).toBeVisible()
  expect(a.getByText('Checked by a named and qualified person.')).toBeVisible()
  expect(b.getByText('Asks for a part of this.')).toBeVisible()
  expect(b.getByText(/^To be checked again/)).toBeVisible()
  expect(c.getByText('Close, but does not ask for this.')).toBeVisible()
  expect(c.getByText('Official program')).toBeVisible()
})

test('says that a text was not opened, and never that it asks for nothing', async () => {
  const unread = source({ title: '3.NF.3.d', url: 'https://example.org/ca', read_on: null })
  open([
    { jurisdiction: 'US-CA', passages: [], not_read: [unread] },
    { jurisdiction: 'GB-ENG', passages: [], not_read: [] },
  ])
  render(<App locale="en" />)
  const california = await territory('California, United States')
  expect(california.getByText(/^We could not open this text/)).toBeVisible()
  expect(california.getByRole('link', { name: '3.NF.3.d' })).toBeVisible()
  expect(california.queryByText(/do not speak about it/)).toBeNull()
  const england = await territory('England')
  expect(england.getByText(/do not speak about it/)).toBeVisible()
})

test('shows a new territory by its code until it has a name', async () => {
  open([france({ jurisdiction: 'XX' })])
  render(<App locale="en" />)
  expect((await territory('XX')).getByRole('article')).toBeVisible()
})

test('asks for the sentences in the language of the page', async () => {
  const asked = open([france()])
  render(<App locale="fr" />)
  expect((await card('France', 'CE1')).getByText('Demande cela, et davantage.')).toBeVisible()
  expect(asked.filter((one) => one.startsWith('/api/v1/programs'))).toEqual([`${ASKED}fr`])
})

test.each([
  ['a server that is down', undefined],
  ['something else than a list', {}],
  ['a link that runs code', [france({ passages: [passage({ url: 'javascript:alert(1)' })] })]],
  ['another link that runs code', [france({ not_read: [source({ url: 'javascript:1' })] })]],
  [
    'a relation that the page does not know',
    [france({ passages: [passage({ relation: 'same' })] })],
  ],
  ['a label that the page does not know', [france({ passages: [passage({ label: 'sure' })] })]],
  [
    'a kind that the page does not know',
    [france({ passages: [passage({ source: source({ kind: 'blog' }) })] })],
  ],
  [
    'a passage that nobody opened',
    [france({ passages: [passage({ source: source({ read_on: null }) })] })],
  ],
])('shows nothing of %s', async (_, programs) => {
  open(programs)
  render(<App locale="en" />)
  expect(await screen.findByText('These texts cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('article')).toBeNull()
})

test.each([
  [
    'a child',
    { me: { ...adult, acting_as: 'learner', profile: { id: 'a', alias: 'Léo' } } },
    'This is for an adult.',
  ],
  ['somebody signed out', { signedIn: false }, 'Sign in first.'],
])('asks nothing for %s', async (_, over, sentence) => {
  const asked = open([france()], over)
  render(<App locale="en" />)
  expect(await screen.findByText(sentence)).toBeVisible()
  expect(asked.filter((one) => one.startsWith('/api/v1/programs'))).toEqual([])
})

test('opens for an adult who has no family space yet', async () => {
  open([france()], { me: { ...adult, workspaces: [] } })
  render(<App locale="en" />)
  expect(await card('France', 'CE1')).toBeTruthy()
})

test.each([
  ['an adult', {}, 1],
  ['a child', { me: { ...adult, acting_as: 'learner', profile: { id: 'a', alias: 'Léo' } } }, 0],
  ['somebody signed out', { signedIn: false }, 0],
])('the start page gives a link to %s: %#', async (_, over, links) => {
  open([], { ...over, at: '/' })
  render(<App locale="en" />)
  const door = within(await screen.findByRole('region', { name: 'What do schools ask for?' }))
  if (links) {
    expect(await door.findByRole('link')).toHaveAttribute('href', '/programs?lang=en')
  } else {
    await screen.findByText(/Not yet\.|This is for an adult\./)
    expect(door.queryByRole('link')).toBeNull()
  }
})
