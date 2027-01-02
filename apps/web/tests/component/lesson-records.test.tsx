import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SPACE = '019b0000-0000-7000-8000-000000000001'
const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
const LEO = `${PROFILES}/${leo.id}/lessons`
const MIA = `${PROFILES}/${mia.id}/lessons`
const SKILLS = `${PROFILES}/${leo.id}/skills`
const me = {
  id: 'someone',
  acting_as: 'adult',
  workspaces: [{ id: SPACE, kind: 'family', role: 'guardian' }],
  profile: null,
}

const given = (over: object = {}) => ({
  first: 3,
  second: 6,
  helped: false,
  answer: 'second',
  observation: 'incorrect',
  explanation: null,
  by_assistant: false,
  ...over,
})
const lesson = (state: string, ...answers: unknown[]) => ({
  started_at: '2026-12-31T09:05:00Z',
  state,
  answers,
})

type Reply = () => Response | Promise<Response>
const says =
  (...lessons: unknown[]): Reply =>
  () =>
    Response.json(lessons)

async function open(replies: Record<string, Reply>, locale: 'en' | 'fr' = 'en') {
  const fetch = vi.fn<typeof globalThis.fetch>(async (address) => {
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(me)
    if (address === PROFILES) return Response.json([leo, mia])
    if (address === '/api/v1/assistant') return Response.json({ profile_id: null })
    const nothing = (address as string).endsWith('/skills') ? [] : { status: 'ok' }
    return replies[address as string]?.() ?? Response.json(nothing)
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  const name = locale === 'en' ? 'What was done' : 'Ce qui a été fait'
  return within(await screen.findByRole('region', { name }))
}

test('writes each answer as a fact, behind a gesture', async () => {
  const records = await open({
    [LEO]: says(
      lesson(
        'done',
        given({ explanation: 'bigger_number' }),
        given({ helped: true, answer: 'first', observation: 'assisted_correct' }),
        given({ first: 8, second: 4, answer: 'unsure', observation: 'not_observed' }),
        given({ first: 8, second: 4, observation: 'independent_correct', by_assistant: true }),
      ),
    ),
  })
  const summary = await records.findByText(/Finished, the last ones without help/)
  expect(summary).toHaveTextContent(/December 31, 2026/)
  expect(summary).toHaveTextContent(/Answers: 4/)
  expect(records.getByText(/chose 1\/6/)).not.toBeVisible()
  await userEvent.click(summary)
  expect(records.getAllByRole('listitem').map((one) => one.textContent)).toEqual([
    '1/3 or 1/6: chose 1/6, not the bigger piece. Then said: “6 is bigger than 3”.',
    '1/3 or 1/6, with the strips: chose 1/3, the bigger piece.',
    '1/8 or 1/4: said “I don’t know”.',
    '1/8 or 1/4: chose 1/4, the bigger piece. Sent by a connected application.',
  ])
  expect(records.getByText(/not a level/)).toBeVisible()
})

const wrong = (turn: number, first: number, second: number, what: string) => ({
  turn,
  first,
  second,
  what,
})

test('says what looked wrong to the child, and for which question', async () => {
  const troubles = [wrong(1, 3, 6, 'judged'), wrong(2, 8, 4, 'drawing')]
  const records = await open({ [LEO]: says({ ...lesson('asking', given()), troubles }) })
  const summary = await records.findByText(/Not finished yet/)
  // Seen without opening: an adult who does not open the lesson must know.
  expect(summary).toHaveTextContent('Something looked wrong to the child: 2.')
  expect(records.getByText(/the drawing/)).not.toBeVisible()
  await userEvent.click(summary)
  const list = within(records.getByRole('list', { name: 'What looked wrong to the child' }))
  expect(list.getAllByRole('listitem').map((one) => one.textContent)).toEqual([
    '1/3 or 1/6: what the page said about the answer.',
    '1/8 or 1/4: the drawing.',
  ])
  expect(records.getByText(/It is about the page, not about the child/)).toBeVisible()
})

test.each<[string, object]>([
  ['nothing looked wrong', { troubles: [] }],
  ['the server does not know it yet', {}],
])('says nothing about it when %s', async (_case, more) => {
  const records = await open({ [LEO]: says({ ...lesson('done', given()), ...more }) })
  expect(await records.findByText(/Finished/)).not.toHaveTextContent(/looked wrong/)
  expect(records.queryByText(/It is about the page/)).toBeNull()
})

test.each([
  ['asking', 'Not finished yet'],
  ['to_see_again', 'Stopped, to see again another day'],
])('says how a lesson ended: %s', async (state, words) => {
  const records = await open({ [LEO]: says(lesson(state, given())) })
  expect(await records.findByText(new RegExp(words))).toBeVisible()
})

test('shows one child at a time, and never the one before', async () => {
  let later: (response: Response) => void = () => undefined
  const slow = new Promise<Response>((resolve) => (later = resolve))
  const records = await open({ [LEO]: says(lesson('done', given())), [MIA]: () => slow })
  expect(await records.findByText(/Finished/)).toBeVisible()
  await userEvent.selectOptions(records.getByRole('combobox', { name: 'Child' }), 'Mia')
  expect(records.queryByText(/Finished/)).toBeNull()
  expect(records.getByText('Checking…')).toBeVisible()
  later(Response.json([]))
  expect(await records.findByText('No lesson yet.')).toBeVisible()
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
  ['the answer has another shape', () => Response.json({ lessons: [] })],
  ['a state is unknown', says(lesson('weak', given()))],
  ['an answer is unknown', says(lesson('done', given({ answer: 'both' })))],
  ['a word of the child is unknown', says(lesson('done', given({ explanation: 'weak' })))],
  ['a trouble is unknown', says({ ...lesson('done'), troubles: [wrong(1, 3, 6, 'child')] })],
  ['a trouble has no question', says({ ...lesson('done'), troubles: [{ what: 'words' }] })],
])('does not say "no lesson" when %s', async (_case, reply) => {
  const records = await open({ [LEO]: reply })
  expect(await records.findByText('The lessons cannot be shown.')).toBeVisible()
  expect(records.queryByText('No lesson yet.')).toBeNull()
  expect(records.queryByRole('listitem')).toBeNull()
})

test('writes the same facts in French', async () => {
  const records = await open(
    { [LEO]: says(lesson('done', given({ helped: true, explanation: 'guess' }))) },
    'fr',
  )
  await userEvent.click(await records.findByText(/31 décembre 2026/))
  expect(records.getByRole('listitem').textContent).toBe(
    '1/3 ou 1/6, avec les bandes\u00a0: a choisi 1/6, pas le plus grand morceau. A dit ensuite\u00a0: «\u00a0J’ai deviné\u00a0».',
  )
})

const skill = (state: string, days: number, over: object = {}) => ({
  skill: 'compare_unit_fractions',
  state,
  days,
  again_on: '2027-01-08',
  ...over,
})

test.each([
  ['found_once', 1, /^Found without help on one day\. .* from January 8, 2027/],
  ['still_there', 3, /^Found without help on 3 days, far enough apart\. .* from January 8, 2027/],
  ['to_see_again', 0, /^The last lesson stopped before the end\. .* from January 8, 2027/],
])('says what is remembered as days, and when to look again: %s', async (state, days, words) => {
  const records = await open({
    [LEO]: says(lesson('done', given())),
    [SKILLS]: says(skill(state, days)),
  })
  expect(await records.findByText(words)).toBeVisible()
  expect(records.getByText(/No teacher has checked these waits/)).toBeVisible()
})

test('a day is the one of the calendar, in French too', async () => {
  const replies = { [LEO]: says(lesson('done', given())), [SKILLS]: says(skill('found_once', 1)) }
  const records = await open(replies, 'fr')
  expect(
    await records.findByText(/^Trouvé sans aide un jour\. .* à partir du 8 janvier 2027/),
  ).toBeVisible()
})

test('nothing is said about a skill before a lesson is finished', async () => {
  const records = await open({ [LEO]: says(lesson('asking', given())) })
  expect(await records.findByText(/Not finished yet/)).toBeVisible()
  expect(records.queryByText(/waits/)).toBeNull()
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['a state is unknown', says(skill('weak', 1))],
  ['a skill is unknown', says(skill('found_once', 1, { skill: 'algebra' }))],
  ['a number is missing', says(skill('found_once', 1, { days: null }))],
  ['a day is not one', says(skill('found_once', 1, { again_on: 'soon' }))],
])('what is remembered is not guessed when %s', async (_case, reply) => {
  const records = await open({ [LEO]: says(lesson('done', given())), [SKILLS]: reply })
  expect(await records.findByText('The lessons cannot be shown.')).toBeVisible()
  expect(records.queryByText(/Found without help/)).toBeNull()
})
