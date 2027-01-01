import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { adult } from './pages-from-school'
import {
  copy, cut, DECISION, draft, failed, ID, LEO, LESSON, MIA, none, open, press, says, waiting,
} from './lessons-page' // prettier-ignore

afterEach(() => vi.useRealTimers())

const ASK = `POST ${LEO}`
const READ = `GET ${LEO}`
/** As the server does: what was asked for is what it says next. */
const asked = (before = none) => ({
  [READ]: [before, says(waiting())],
  [ASK]: [says(waiting(), 202)],
})

test('asks for a lesson in the language of the page, or in the other one', async () => {
  const { sent } = open(asked())
  expect(await screen.findByText('No lesson was asked for Léo yet.')).toBeVisible()
  expect(screen.getByText(/No name and no page from school is sent/)).toBeVisible()
  const language = screen.getByRole('combobox', { name: 'Written in' })
  expect(language).toHaveValue('en')
  await userEvent.selectOptions(language, 'Français')
  await press('Ask for a lesson')
  const status = await screen.findByText(/^The lesson is being written/)
  expect(sent(ASK)).toEqual([{ language: 'fr' }])
  await waitFor(() => expect(status.closest('.slip')).toHaveFocus())
  expect(screen.queryByRole('button', { name: /^Ask/ })).toBeNull()
})

test('follows the work by itself until it is written', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  const { sent } = open({ [READ]: [says(waiting()), says(waiting('running')), says(draft())] })
  await screen.findByText(/^The lesson is being written/)
  await act(() => vi.advanceTimersByTimeAsync(3_000))
  expect(await screen.findByText('A lesson waits for you. Léo does not see it.')).toBeVisible()
  await act(() => vi.advanceTimersByTimeAsync(20_000))
  expect(sent(READ)).toHaveLength(3)
})

test('a lesson that was just asked for is followed too', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  open({ ...asked(), [READ]: [none, says(waiting()), says(draft())] })
  await press('Ask for a lesson')
  await screen.findByText(/^The lesson is being written/)
  await act(() => vi.advanceTimersByTimeAsync(3_000))
  expect(await copy()).toBeTruthy()
})

test('stops asking about a child when another one is chosen', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  const { sent } = open({ [READ]: [says(waiting())] })
  await screen.findByText(/^The lesson is being written/)
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Child' }), 'Mia')
  await screen.findByText('No lesson was asked for Mia yet.')
  const before = sent(READ).length
  await act(() => vi.advanceTimersByTimeAsync(20_000))
  expect(sent(READ)).toHaveLength(before)
})

test('shows what the child would read, and the answers and passages next to it', async () => {
  open({ [READ]: [says(draft())] })
  const lesson = await copy()
  for (const text of [LESSON.objective, 'Regarde une seule part.', 'Comparer 1/3 et 1/6.']) {
    expect(lesson.getByText(text)).toHaveAttribute('lang', 'fr')
  }
  expect(lesson.getByText('Le fait que nous avons écrit.')).toHaveAttribute('lang', 'fr')
  expect(lesson.getByText(/no longer have the passage/)).toBeVisible()
  expect(lesson.getByText('1/5 of the first strip is the longer piece.')).toBeVisible()
  const answers = lesson.getAllByText(/^Answer:/).map((one) => one.textContent)
  expect(answers).toEqual([
    'Answer: 1/3 of the first strip',
    'Answer: 1/4 of the second strip',
    'Answer: Second pizza, 2 friends',
  ])
  expect(screen.getByText(/^An AI wrote these words/)).toBeVisible()
  expect(screen.getByText(/It cannot tell if a sentence is true/)).toBeVisible()
  expect(screen.getByText(/No teacher has read/)).toBeVisible()
})

test('says when no AI wrote the lesson', async () => {
  open({ [READ]: [says(draft({ invented: true }))] })
  expect(await screen.findByText(/^Nobody asked an AI/)).toBeVisible()
  expect(screen.queryByText(/^An AI wrote/)).toBeNull()
})

test('accepts, then takes back', async () => {
  const { sent } = open({
    [READ]: [says(draft())],
    [DECISION]: [says(draft({ decision: 'accepted' })), says(draft({ decision: 'refused' }))],
  })
  await press('Accept it')
  const status = await screen.findByText('Accepted. It is the next lesson that Léo starts.')
  await waitFor(() => expect(status.closest('.slip')).toHaveFocus())
  expect(screen.queryByRole('button', { name: /^(Accept|Refuse) it$/ })).toBeNull()
  expect(await copy()).toBeTruthy()
  await press('Take it back')
  expect(await screen.findByText('Refused. Léo does not see it.')).toBeVisible()
  expect(screen.queryByRole('article')).toBeNull()
  expect(screen.getByRole('button', { name: 'Ask for another lesson' })).toBeVisible()
  expect(sent(DECISION)).toEqual([{ decision: 'accepted' }, { decision: 'refused' }])
})

test('a decision without an answer is sent again once, then nothing is claimed', async () => {
  const { sent } = open({ [READ]: [says(draft())], [DECISION]: [cut] })
  await press('Refuse it')
  expect(await screen.findByRole('alert')).toHaveTextContent(/no clear answer/)
  expect(sent(DECISION)).toHaveLength(2)
  expect(screen.getByText('A lesson waits for you. Léo does not see it.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Accept it' })).toBeVisible()
})

test('shows what another adult decided before', async () => {
  const before = draft({ decision: 'refused' })
  open({
    [READ]: [says(draft()), says(before)],
    [DECISION]: [says({ code: 'draft_changed' }, 409)],
  })
  await press('Accept it')
  expect(await screen.findByRole('alert')).toHaveTextContent(/changed elsewhere/)
  expect(screen.getByText('Refused. Léo does not see it.')).toBeVisible()
})

test('a request for a lesson that was lost is sent again, and one that fails is said', async () => {
  const { sent } = open({ ...asked(), [ASK]: [cut, says(waiting(), 202)] })
  await press('Ask for a lesson')
  expect(await screen.findByText(/^The lesson is being written/)).toBeVisible()
  expect(sent(ASK)).toHaveLength(2)
})

test('keeps the chosen language when the request fails', async () => {
  open({ [ASK]: [cut] })
  await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Written in' }), 'fr')
  await press('Ask for a lesson')
  expect(await screen.findByRole('alert')).toHaveTextContent(/no clear answer/)
  expect(screen.getByRole('combobox', { name: 'Written in' })).toHaveValue('fr')
})

test('a new try takes the old sentence away', async () => {
  open({ ...asked(), [ASK]: [cut, cut, says(waiting(), 202)] })
  await press('Ask for a lesson')
  expect(await screen.findByRole('alert')).toBeVisible()
  await press('Ask for a lesson')
  expect(await screen.findByText(/^The lesson is being written/)).toBeVisible()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('two quick touches ask once', async () => {
  let answer: (said: Response) => void = () => undefined
  const later = new Promise<Response>((resolve) => (answer = resolve))
  const { sent } = open({ ...asked(), [ASK]: [() => later] })
  await userEvent.dblClick(await screen.findByRole('button', { name: 'Ask for a lesson' }))
  answer(Response.json(waiting(), { status: 202 }))
  await screen.findByText(/^The lesson is being written/)
  expect(sent(ASK)).toHaveLength(1)
})

test.each([
  ['unavailable', /could not be reached/],
  ['family_budget_spent', /limit of today/],
  ['budget_spent', /limit of today/],
  ['not_usable', /nothing usable/],
  ['something_new', /nothing usable/],
])('after %s, says why and offers another try', async (failure, words) => {
  const { sent } = open(asked(says(failed(failure))))
  expect(await screen.findByText(words)).toBeVisible()
  await press('Ask for a lesson')
  expect(await screen.findByText(/^The lesson is being written/)).toBeVisible()
  expect(sent(ASK)).toHaveLength(1)
})

test('each child has their own lesson', async () => {
  open({ [READ]: [says(draft())], [`GET ${MIA}`]: [none] })
  await copy()
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Child' }), 'Mia')
  expect(await screen.findByText('No lesson was asked for Mia yet.')).toBeVisible()
  expect(screen.queryByRole('article')).toBeNull()
})

test('the lesson of a child leaves before the answer about another one comes', async () => {
  open({ [READ]: [says(draft())], [`GET ${MIA}`]: [() => new Promise(() => undefined)] })
  await copy()
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Child' }), 'Mia')
  expect(screen.getByText('Checking…')).toBeVisible()
  expect(screen.queryByRole('article')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Accept it' })).toBeNull()
})

test('a child that is not found is not a child without a lesson', async () => {
  open({ [READ]: [says({ code: 'no_such_profile' }, 404)] })
  expect(await screen.findByText('This lesson cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('button', { name: /^Ask/ })).toBeNull()
})

test.each<[string, unknown]>([
  ['a state that the page does not know', draft({ state: 'maybe' })],
  ['a decision that the page does not know', draft({ decision: 'perhaps' })],
  ['a finished lesson without its text', draft({ lesson: null })],
  ['a question without its answer', draft({ lesson: { ...LESSON, parts: [[{}]] } })],
  [
    'an answer that is no side',
    draft({ lesson: { ...LESSON, example: { ...LESSON.example, longer: 'both' } } }),
  ],
  ['a language that the page does not know', draft({ language: 'xx' })],
  [
    'a passage that is not a text',
    draft({ lesson: { ...LESSON, explanations: [{ text: 'a', rests_on: [1] }] } }),
  ],
  ['a lesson about which nobody knows who wrote it', draft({ invented: null })],
  ['no number', draft({ id: 4 })],
  ['something else', []],
])('with %s, nothing is shown and it can be read again', async (_case, body) => {
  open({ [READ]: [says(body), says(draft())] })
  expect(await screen.findByText('This lesson cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('article')).toBeNull()
  expect(screen.queryByRole('button', { name: /^Ask/ })).toBeNull()
  await press('Look again')
  expect(await copy()).toBeTruthy()
})

test('a nickname is written as it is', async () => {
  open({}, { children: [{ id: LEO.split('/').at(-2), alias: '$& $1' }] })
  expect(await screen.findByText('No lesson was asked for $& $1 yet.')).toBeVisible()
})

test.each<[string, { me?: object; children?: object[] }, string]>([
  [
    'a child',
    { me: { ...adult, acting_as: 'learner', profile: { id: 'a', alias: 'Léo' } } },
    'This is for an adult.',
  ],
  ['a family without a child', { children: [] }, 'Add a child first.'],
  ['a person without a family space', { me: { ...adult, workspaces: [] } }, 'Add a child first.'],
])('says to %s what to do, and reads no lesson', async (_case, over, words) => {
  const { sent } = open({ [READ]: [says(draft())] }, over)
  expect(await screen.findByText(words)).toBeVisible()
  expect(sent(READ)).toEqual([])
})

test('asks a person who is signed out to sign in', async () => {
  const { sent } = open({ 'GET /api/v1/auth/session': [says({ signed_in: false })] })
  expect(await screen.findByText('Sign in first.')).toBeVisible()
  expect(sent(READ)).toEqual([])
  expect(ID).toBeTruthy()
})
