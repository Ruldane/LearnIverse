import { render, screen, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'
import { adult } from './pages-from-school'

const ON = '2027-01-09'

function open(since_read: unknown, label = 'found') {
  const source = {
    title: 'Guide',
    authority: 'Ministry',
    url: 'https://example.org/guide',
    kind: 'guidance',
    languages: ['en'],
    read_on: '2027-01-01',
    ...(since_read === undefined ? {} : { since_read }),
  }
  const passage = {
    grade: 'Year 3',
    language: 'en',
    relation: 'exact',
    section: 'Fractions',
    page: null,
    url: 'https://example.org/guide#fractions',
    says: 'Compare.',
    label,
    source,
  }
  const answers: Record<string, object> = {
    '/api/v1/auth/session': { signed_in: true },
    '/api/v1/me': adult,
  }
  const programs = [{ jurisdiction: 'GB-ENG', passages: [passage], not_read: [] }]
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address) => {
      const asked = String(address)
      if (asked.startsWith('/api/v1/programs/')) return Response.json(programs)
      return asked in answers ? Response.json(answers[asked]) : new Response('', { status: 502 })
    }),
  )
  history.replaceState(null, '', '/programs')
}

const since = async (title: string) => {
  const card = within(await screen.findByRole('article', { name: 'Year 3' }))
  return card.getByText(title).nextElementSibling
}

test.each([
  [null, 'Not looked at again yet.'],
  [{ found: 'same', on: ON }, 'On January 9, 2027, it was still the same.'],
  [
    { found: 'changed', on: ON },
    'On January 9, 2027, it was no longer what we read. Open it to see what it says now.',
  ],
  [{ found: 'gone', on: ON }, 'On January 9, 2027, the site said that it is no longer there.'],
])('says what a later look found: %o', async (found, sentence) => {
  open(found)
  render(<App locale="en" />)
  expect(await since('Since then')).toHaveTextContent(new RegExp(`^${sentence}$`))
  expect(screen.getByRole('link', { name: 'Guide' })).toBeVisible()
})

test('says it in French too, beside what is to be checked again', async () => {
  open({ found: 'gone', on: ON }, 'to_look_at_again')
  render(<App locale="fr" />)
  expect(await since('Depuis')).toHaveTextContent(
    'Le 9 janvier 2027, le site a répondu que ce texte n’est plus là.',
  )
  expect(screen.getByText(/^À vérifier de nouveau/)).toBeVisible()
})

test.each([
  [undefined],
  ['same'],
  [{ found: 'same' }],
  [{ found: 'same', on: 'soon' }],
  [{ found: 'unchanged', on: ON }],
  [{ found: 'changed', on: 7 }],
])('never guesses what an answer that is not one means: %o', async (found) => {
  open(found)
  render(<App locale="en" />)
  expect(await screen.findByText('These texts cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('article')).toBeNull()
})
