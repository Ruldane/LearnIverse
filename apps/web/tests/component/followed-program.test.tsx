import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'
import { adult, PROFILES } from './pages-from-school'

const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
const LEO = `${PROFILES}/${leo.id}/programs`
const MIA = `${PROFILES}/${mia.id}/programs`
const ONE = '019b0000-0000-7000-8000-0000000000f1'
const TWO = '019b0000-0000-7000-8000-0000000000f2'

const GRADES = [
  { id: 'fr-ce1', jurisdiction: 'FR', language: 'fr', name: 'CE1' },
  { id: 'fr-cm2', jurisdiction: 'FR', language: 'fr', name: 'CM2' },
  { id: 'xx-ce1', jurisdiction: 'XX', language: 'en', name: 'CE1' },
]
const france = {
  jurisdiction: 'FR',
  passages: [
    {
      grade: 'CE1',
      language: 'fr',
      relation: 'broader',
      section: 'Cours élémentaire',
      page: 3,
      url: 'https://example.org/guide',
      says: 'Compare in simple cases.',
      label: 'found',
      source: {
        title: 'Guide',
        authority: 'Éduscol',
        url: 'https://example.org/guide',
        kind: 'guidance',
        languages: ['fr'],
        read_on: '2027-01-01',
        since_read: null,
      },
    },
  ],
  not_read: [],
}
const said = (follows: string, over: object = {}) => ({
  subject: 'mathematics',
  follows,
  said_on: '2026-09-02',
  version: ONE,
  ...over,
})

type Reply = () => Response | Promise<Response>
const json =
  (body: unknown, status = 200) =>
  () =>
    Response.json(body, { status })

/** Each address answers the given responses in order, then the last one again. */
function open(
  replies: Record<string, Reply[]>,
  { locale = 'en' as 'en' | 'fr', children = [leo, mia] } = {},
) {
  const all: Record<string, Reply[]> = {
    'GET /api/v1/auth/session': [json({ signed_in: true })],
    'GET /api/v1/me': [json(adult)],
    [`GET ${PROFILES}`]: [json(children)],
    [`GET /api/v1/programs/compare_unit_fractions?locale=${locale}`]: [json([france])],
    'GET /api/v1/grades': [json(GRADES)],
    [`GET ${LEO}`]: [json([])],
    [`GET ${MIA}`]: [json([])],
    ...replies,
  }
  const sent: unknown[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address, init) => {
      const method = init?.method ?? 'GET'
      if (method !== 'GET') {
        const body: unknown = init?.body ? JSON.parse(init.body as string) : null
        sent.push([method, address, body])
      }
      const left = all[`${method} ${address as string}`]
      const next = left && left.length > 1 ? left.shift() : left?.[0]
      return next ? next() : new Response('', { status: 502 })
    }),
  )
  history.replaceState(null, '', '/programs')
  render(<App locale={locale} />)
  return sent
}

const form = async (name = 'Which program does a child follow?') =>
  within(await screen.findByRole('region', { name }))
type Form = Awaited<ReturnType<typeof form>>
const program = (inside: Form) => inside.findByRole('combobox', { name: 'Program in maths' })
const pick = async (inside: Form, option: string) =>
  userEvent.selectOptions(await program(inside), option)
const save = (inside: Form) =>
  userEvent.click(inside.getByRole('button', { name: 'Write it down' }))

test('offers not to know, not to find, then each grade with its territory', async () => {
  open({})
  const choices = within(await program(await form())).getAllByRole('option')
  expect(choices.map((one) => one.textContent)).toEqual([
    'Choose…',
    'I don’t know',
    'Another one, not in this list',
    'France: CE1',
    'France: CM2',
    'XX: CE1',
  ])
  expect(screen.getByText('Nothing written yet. Nobody has to answer.')).toBeVisible()
})

test('writes the grade of a child, and leads to the passage noted for it', async () => {
  const sent = open({ [`PUT ${LEO}/mathematics`]: [json(said('fr-ce1'))] })
  const inside = await form()
  await pick(inside, 'France: CE1')
  expect(inside.getByText('Not written yet.')).toBeVisible()
  expect(inside.queryByText(/we noted/)).toBeNull()
  await save(inside)
  expect(await inside.findByText(/^Written down on September 2, 2026\./)).toBeVisible()
  expect(sent).toEqual([['PUT', `${LEO}/mathematics`, { follows: 'fr-ce1', after: null }]])
  expect(inside.getByText('For CE1, we noted this passage.')).toBeVisible()
  expect(inside.getByText('Asks for this, and for more.')).toBeVisible()
  const link = inside.getByRole('link', { name: 'See the passage for CE1' })
  const card = within(screen.getByRole('region', { name: 'France' })).getByRole('article')
  expect(link).toHaveAttribute('href', `#${card.id}`)
  expect(card).toHaveAttribute('tabindex', '-1')
})

test.each([
  ['fr-cm2', /^We noted no passage for CM2\./],
  // The same name somewhere else is not the same grade.
  ['xx-ce1', /^We noted no passage for CE1\./],
  ['unknown', /^That is fine\./],
  ['not_listed', /^We have not read the texts of this school yet\./],
  ['fr-old', 'This grade is no longer in our list. Choose again.'],
])('says what %s means, and keeps the texts below', async (follows, sentence) => {
  open({ [`GET ${LEO}`]: [json([said(follows)])] })
  const inside = await form()
  expect(await inside.findByText(sentence)).toBeVisible()
  expect(inside.queryByRole('link')).toBeNull()
  expect(screen.getByRole('article', { name: 'CE1' })).toBeVisible()
})

test('a grade that left the list is not shown as chosen', async () => {
  open({ [`GET ${LEO}`]: [json([said('fr-old')])] })
  expect(await program(await form())).toHaveDisplayValue('Choose…')
})

test('never passes an answer from one child to the other', async () => {
  open({ [`GET ${LEO}`]: [json([said('fr-ce1')])] })
  const inside = await form()
  expect(await program(inside)).toHaveDisplayValue('France: CE1')
  await pick(inside, 'France: CM2')
  await userEvent.selectOptions(inside.getByRole('combobox', { name: 'Child' }), 'Mia')
  expect(await program(inside)).toHaveDisplayValue('Choose…')
  expect(inside.getByText('Nothing written yet. Nobody has to answer.')).toBeVisible()
})

test('a failure keeps the choice, and the next try can succeed', async () => {
  const sent = open({
    [`GET ${LEO}`]: [json([said('fr-ce1')])],
    [`PUT ${LEO}/mathematics`]: [json({}, 503), json(said('fr-cm2', { version: TWO }))],
  })
  const inside = await form()
  await pick(inside, 'France: CM2')
  await save(inside)
  expect(await inside.findByRole('alert')).toHaveTextContent('Your choice is still here.')
  expect(await program(inside)).toHaveDisplayValue('France: CM2')
  await save(inside)
  expect(await inside.findByText(/^We noted no passage for CM2/)).toBeVisible()
  expect(inside.queryByRole('alert')).toBeNull()
  const wish = ['PUT', `${LEO}/mathematics`, { follows: 'fr-cm2', after: ONE }]
  expect(sent).toEqual([wish, wish])
})

test('an answer that is being changed does not keep its old meaning', async () => {
  open({ [`GET ${LEO}`]: [json([said('fr-ce1')])] })
  const inside = await form()
  expect(await inside.findByText('For CE1, we noted this passage.')).toBeVisible()
  await pick(inside, 'France: CM2')
  expect(inside.queryByText('For CE1, we noted this passage.')).toBeNull()
})

test('two presses send one answer', async () => {
  let arrive: (answer: Response) => void = () => {}
  const slow = () => new Promise<Response>((resolve) => (arrive = resolve))
  const sent = open({ [`PUT ${LEO}/mathematics`]: [slow] })
  const inside = await form()
  await pick(inside, 'France: CE1')
  await save(inside)
  await save(inside)
  arrive(Response.json(said('fr-ce1')))
  expect(await inside.findByText(/^Written down on/)).toBeVisible()
  expect(sent).toHaveLength(1)
})

test('says when somebody else changed the answer, and shows theirs', async () => {
  const now = said('not_listed', { version: TWO })
  const sent = open({
    [`GET ${LEO}`]: [json([said('fr-ce1')]), json([now])],
    [`PUT ${LEO}/mathematics`]: [json({ code: 'program_changed' }, 409), json(now)],
  })
  const inside = await form()
  await pick(inside, 'France: CM2')
  await save(inside)
  expect(await inside.findByRole('alert')).toHaveTextContent('This was changed elsewhere.')
  expect(await program(inside)).toHaveDisplayValue('Another one, not in this list')
  await save(inside)
  await waitFor(() => expect(sent).toHaveLength(2))
  expect(sent[1]).toEqual(['PUT', `${LEO}/mathematics`, { follows: 'not_listed', after: TWO }])
})

test('erases the answer, and the keyboard is not lost', async () => {
  const sent = open({
    [`GET ${LEO}`]: [json([said('fr-ce1')])],
    [`DELETE ${LEO}/mathematics`]: [() => new Response(null, { status: 204 })],
  })
  const inside = await form()
  await userEvent.click(await inside.findByRole('button', { name: 'Erase' }))
  expect(await inside.findByText(/^Nothing written yet\./)).toBeVisible()
  expect(inside.getByRole('button', { name: 'Write it down' })).toHaveFocus()
  expect(inside.queryByRole('button', { name: 'Erase' })).toBeNull()
  expect(sent).toEqual([['DELETE', `${LEO}/mathematics`, null]])
})

test('an erasure that failed leaves the answer there', async () => {
  open({ [`GET ${LEO}`]: [json([said('fr-ce1')])] })
  const inside = await form()
  await userEvent.click(await inside.findByRole('button', { name: 'Erase' }))
  expect(await inside.findByRole('alert')).toBeVisible()
  expect(await program(inside)).toHaveDisplayValue('France: CE1')
})

test.each([
  ['the grades', 'GET /api/v1/grades', [{ id: 'fr-ce1' }]],
  ['the answer', `GET ${LEO}`, [said('fr-ce1', { version: 3 })]],
  ['the day', `GET ${LEO}`, [said('fr-ce1', { said_on: 'yesterday' })]],
  ['the list', `GET ${LEO}`, {}],
])('never shows a doubt about %s as an empty answer', async (_, address, body) => {
  open({ [address]: [json(body)] })
  const inside = await form()
  expect(await inside.findByText('Cannot tell.')).toBeVisible()
  expect(inside.queryByRole('button')).toBeNull()
  expect(screen.getByRole('article', { name: 'CE1' })).toBeVisible()
})

test('a family without a child reads the texts and has no question', async () => {
  open({}, { children: [] })
  expect(await screen.findByRole('article', { name: 'CE1' })).toBeVisible()
  await waitFor(() => expect(fetch).toHaveBeenCalledWith(PROFILES, expect.anything()))
  expect(screen.queryByRole('combobox')).toBeNull()
})

test('speaks French, with the day of France', async () => {
  open({ [`GET ${LEO}`]: [json([said('fr-ce1')])] }, { locale: 'fr' })
  const inside = await form('Quel programme suit un enfant\u00a0?')
  expect(await inside.findByText(/^Noté le 2 septembre 2026\./)).toBeVisible()
  expect(inside.getByRole('combobox', { name: 'Programme de maths' })).toHaveDisplayValue(
    'France\u00a0: CE1',
  )
})

test('texts that cannot be shown offer to try again', async () => {
  open({ 'GET /api/v1/programs/compare_unit_fractions?locale=en': [json({})] })
  expect(await screen.findByText('Load this page again in a moment.')).toBeVisible()
})
