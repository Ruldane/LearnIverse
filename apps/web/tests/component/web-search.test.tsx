import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { gives, given, label, open as openPage } from './given-addresses'
import { LEO, MIA, WEB, type Reply } from './pages-from-school'

const QUESTIONS = '/api/v1/web/questions'
const at = (hour: number) => `2027-01-02T0${hour}:05:00Z`
const change = (opens: string, hour: number, by_me = true) => ({ opens, by_me, at: at(hour) })
const stands = (...changes: ReturnType<typeof change>[]) =>
  gives({ opens: changes[0]?.opens, changes })
const question = (kind: string, of: string, words: string, over: object = {}) => ({
  id: `compare_unit_fractions.${kind}.${of}`,
  skill: 'compare_unit_fractions',
  kind,
  language: 'en',
  grade: null,
  jurisdiction: null,
  words,
  ...over,
})
const french = { language: 'fr', grade: 'CE1', jurisdiction: 'FR' }
const questions = (['explanation', 'exercises', 'game'] as const).flatMap((kind) => [
  question(kind, 'en', `compare unit fractions ${kind}`),
  question(kind, 'fr', `comparer des fractions ${kind}`, { language: 'fr' }),
  question(kind, 'fr-ce1', `comparer des fractions ${kind} CE1`, french),
])
const PAGE = {
  address: 'https://maths.example/parts',
  title: 'Parts of a cake',
  extract: 'Cut it.',
}
const found = (candidates: object[] = [PAGE], engine = 'fixture') =>
  gives({ engine, words: 'compare unit fractions explanation', candidates })

const open = (replies: Record<string, Reply> = {}, locale: 'en' | 'fr' = 'en') =>
  openPage(
    {
      [`GET ${WEB}`]: stands(change('searched', 9), change('given', 8)),
      [`GET ${QUESTIONS}`]: gives({ engine: 'fixture', questions }),
      [`POST ${WEB}/searches`]: found(),
      ...replies,
    },
    locale,
  )
const part = async () =>
  within(await screen.findByRole('group', { name: 'Search for a page' }, { timeout: 3_000 }))
const search = async () =>
  userEvent.click(await (await part()).findByRole('button', { name: 'Search the web' }))

test('an open door lets no search leave before an adult allows it', async () => {
  const { sent } = open({
    [`GET ${WEB}`]: stands(change('given', 8)),
    [`PUT ${WEB}`]: stands(change('searched', 9), change('given', 8)),
  })
  const web = await part()
  expect(web.getByText(/^No search leaves/)).toBeVisible()
  expect(web.queryByRole('radio')).toBeNull()
  expect(sent(`GET ${QUESTIONS}`)).toEqual([])
  await userEvent.click(web.getByRole('button', { name: 'Allow searches' }))
  expect(await web.findByRole('radio', { name: 'An explanation' })).toBeVisible()
  expect(screen.getByRole('group', { name: 'Search for a page' })).toHaveFocus()
  expect(sent(`PUT ${WEB}`).map(({ options }) => options.body)).toEqual(['{"opens":"searched"}'])
  expect(label().getByText(/^Opened by you, January 2, 2027 at \d+:05/)).toBeVisible()
})

test('the exact words are read before they leave, and only a name is sent', async () => {
  const { sent } = open()
  const web = await part()
  expect(await web.findByText('compare unit fractions explanation')).toBeVisible()
  await userEvent.click(web.getByRole('radio', { name: 'Exercises' }))
  const classes = web.getByRole('combobox', { name: 'For which class' })
  expect(within(classes).getByRole('group', { name: 'France' })).toBeVisible()
  await userEvent.selectOptions(classes, 'CE1')
  expect(web.getByText('comparer des fractions exercises CE1')).toBeVisible()
  expect(web.queryByText('compare unit fractions explanation')).toBeNull()
  expect(web.queryByRole('textbox')).toBeNull()
  expect(sent(`POST ${WEB}`)).toEqual([])
  await search()
  expect(sent(`POST ${WEB}/searches`).map(({ options }) => options.body)).toEqual([
    '{"question":"compare_unit_fractions.exercises.fr-ce1"}',
  ])
})

test('any class is searched in the language of the page', async () => {
  open({}, 'fr')
  const web = within(await screen.findByRole('group', { name: 'Chercher une page' }))
  expect(await web.findByText('comparer des fractions explanation')).toBeVisible()
  expect(web.getByRole('option', { name: 'Toutes, en français' })).toHaveProperty('selected', true)
})

test('what came back is a candidate, in words that nobody can click', async () => {
  open()
  await search()
  const web = await part()
  const list = within(await web.findByRole('list', { name: 'Pages to check' }))
  expect(web.getByText(/^1 page found for “compare unit fractions explanation”/)).toBeVisible()
  expect(web.getByText(/Nobody has opened/)).toBeVisible()
  expect(list.getByText('Parts of a cake')).toBeVisible()
  expect(list.getByText('maths.example')).toBeVisible()
  expect(list.getByText('Cut it.')).toBeVisible()
  expect(list.queryByRole('link')).toBeNull()
  expect(await web.findByRole('button', { name: 'Search the web' })).toHaveFocus()
})

test('a page comes to the folder of the child only when an adult brings it', async () => {
  const { sent } = open({
    [`POST ${LEO}/imports`]: gives(given('one', { address: PAGE.address }), 202),
    [`POST ${MIA}/imports`]: gives({ code: 'too_many_today' }, 409),
  })
  await search()
  const web = await part()
  const bring = async (name: string) =>
    userEvent.click(await web.findByRole('button', { name: new RegExp(`^Bring it for ${name}`) }))
  expect(sent(`POST ${LEO}/imports`)).toEqual([])
  await bring('Léo')
  expect(await web.findByText(/^It is on its way to the folder/)).toHaveTextContent(/ of Léo\.$/)
  expect(sent(`POST ${LEO}/imports`).map(({ options }) => options.body)).toEqual([
    `{"address":"${PAGE.address}"}`,
  ])
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  expect(web.queryByText(/on its way to the folder/)).toBeNull()
  await bring('Mia')
  expect(await web.findByText(/^The family gave 50 addresses/)).toBeVisible()
})

test('the invented engine says so before and after', async () => {
  open()
  const web = await part()
  expect(await web.findByText(/^This search engine is invented/)).toBeVisible()
  await search()
  expect(await web.findByText(/These pages do not exist/)).toBeVisible()
})

test('a real engine is named, with what it learns', async () => {
  open({
    [`GET ${QUESTIONS}`]: gives({ engine: 'Owl', questions }),
    [`POST ${WEB}/searches`]: found([PAGE], 'Owl'),
  })
  const web = await part()
  expect(await web.findByText(/^Owl learns these words/)).toBeVisible()
  await search()
  expect(await web.findByText(/^1 page found/)).toBeVisible()
  expect(web.queryByText(/invented|do not exist/)).toBeNull()
})

test.each<[string, Reply, RegExp]>([
  ['nothing was found', found([]), /^The engine found no page for/],
  ['the day is full', gives({ code: 'too_many_today' }, 409), /^The family asked for 20 searches/],
  ['the engine fails', gives({ code: 'unavailable' }, 503), /^There was no clear answer/],
  ['the network is cut', () => Promise.reject(new TypeError('net')), /^There was no clear answer/],
  ['the answer is not one', gives({ engine: 'fixture' }), /^There was no clear answer/],
  ['an address is missing', found([{ title: 'a', extract: '' }]), /^There was no clear answer/],
])('says what happened when %s', async (_case, reply, words) => {
  open({ [`POST ${WEB}/searches`]: reply })
  await search()
  const web = await part()
  expect(await web.findByText(words)).toBeVisible()
  expect(web.queryByRole('list', { name: 'Pages to check' })).toBeNull()
})

test('searches closed meanwhile are said, and the form goes', async () => {
  const { replies } = open({ [`POST ${WEB}/searches`]: gives({ code: 'search_closed' }, 409) })
  await (await part()).findByRole('button', { name: 'Search the web' })
  replies[`GET ${WEB}`] = stands(change('given', 9, false), change('searched', 8))
  await search()
  const web = await part()
  expect(await label().findByText(/^Searches were stopped meanwhile/)).toBeVisible()
  expect(web.getByRole('button', { name: 'Allow searches' })).toBeVisible()
  expect(web.queryByRole('radio')).toBeNull()
})

test('an adult stops searches, and the door stays open', async () => {
  const { sent } = open({
    [`PUT ${WEB}`]: stands(change('given', 9), change('searched', 8), change('given', 7, false)),
  })
  const web = await part()
  await userEvent.click(await web.findByRole('button', { name: 'Stop searches' }))
  expect(await web.findByRole('button', { name: 'Allow searches' })).toHaveFocus()
  expect(sent(`PUT ${WEB}`).map(({ options }) => options.body)).toEqual(['{"opens":"given"}'])
  // Who opened the door is not who stopped the searches.
  expect(label().getByText(/^Opened by another adult/)).toBeVisible()
  expect(web.getByText(/^Stopped by you/)).toBeVisible()
  expect(screen.getByLabelText(/^Address/)).toBeVisible()
})

test.each<[string, Reply]>([
  ['a question is not one', gives({ engine: 'fixture', questions: [{ id: 'x' }] })],
  [
    'one of them is not one',
    gives({
      engine: 'fixture',
      questions: [...questions, { id: 'x', skill: 'compare_unit_fractions' }],
    }),
  ],
  ['none is about our subject', gives({ engine: 'fixture', questions: [] })],
  [
    'they are about something else',
    gives({ engine: 'fixture', questions: [{ ...questions[0], skill: 'x' }] }),
  ],
  ['a kind has no name', gives({ engine: 'fixture', questions: [{ ...questions[0], kind: 'x' }] })],
  ['the engine has no name', gives({ questions })],
  ['the server is down', () => new Response('', { status: 502 })],
])('cannot tell when %s, and searches can still be stopped', async (_case, reply) => {
  open({ [`GET ${QUESTIONS}`]: reply })
  const web = await part()
  expect(await web.findByText(/^We cannot tell now which searches/)).toBeVisible()
  expect(web.queryByRole('button', { name: 'Search the web' })).toBeNull()
  expect(web.getByRole('button', { name: 'Stop searches' })).toBeVisible()
})

test('a door opened again speaks of no search from before', async () => {
  open({
    [`GET ${WEB}`]: stands(change('given', 9), change('closed', 8, false), change('searched', 7)),
  })
  const web = await part()
  expect(await web.findByText('No search leaves.')).toBeVisible()
  expect(web.queryByText(/^(Stopped|Allowed) by/)).toBeNull()
  expect(label().getByText(/^Opened by you/)).toBeVisible()
})

test('who chose is not said when it is older than what the server tells', async () => {
  const turns = Array.from({ length: 20 }, (_, at) => change(at % 2 ? 'searched' : 'given', 9))
  open({ [`GET ${WEB}`]: stands(...turns) })
  const web = await part()
  expect(await web.findByText(/^Stopped by you/)).toBeVisible()
  expect(label().queryByText(/^Opened by/)).toBeNull()
  expect(label().getByText('The door to the web is open.')).toBeVisible()
})

test('a page pressed twice is brought once', async () => {
  const { sent } = open({ [`POST ${LEO}/imports`]: () => new Promise(() => undefined) })
  await search()
  await userEvent.dblClick(
    await (await part()).findByRole('button', { name: /^Bring it for Léo Parts/ }),
  )
  expect(sent(`POST ${LEO}/imports`)).toHaveLength(1)
})

test('another search takes away what the last one found', async () => {
  const { replies } = open()
  await search()
  const web = await part()
  await web.findByRole('list', { name: 'Pages to check' })
  replies[`POST ${WEB}/searches`] = () => new Promise(() => undefined)
  await search()
  expect(await web.findByText('Searching…')).toBeVisible()
  expect(web.queryByRole('list', { name: 'Pages to check' })).toBeNull()
  expect(web.queryByText(/1 page found/)).toBeNull()
})

test('a search pressed twice leaves once', async () => {
  const { sent } = open({ [`POST ${WEB}/searches`]: () => new Promise(() => undefined) })
  await userEvent.dblClick(await (await part()).findByRole('button', { name: 'Search the web' }))
  expect(sent(`POST ${WEB}/searches`)).toHaveLength(1)
})
