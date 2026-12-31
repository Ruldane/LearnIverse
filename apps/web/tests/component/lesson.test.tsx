import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

type Last = 'independent_correct' | 'assisted_correct' | 'incorrect' | 'not_observed' | null

const SESSION = '019b0000-0000-7000-8000-00000000000b'
const question = (
  first: number,
  second: number,
  help = 'none',
  scene = 'strips',
  help_asked = false,
) => ({
  scene,
  first,
  second,
  statement: `Compare 1/${first} and 1/${second}.`,
  help,
  help_asked,
})
const at = (
  turn: number,
  last: Last,
  asked: ReturnType<typeof question> | null,
  state?: string,
) => ({
  session_id: SESSION,
  lesson: 'unit_fractions',
  turn,
  state: state ?? 'asking',
  last,
  question: asked,
})
const FIRST = at(1, null, question(3, 6))

type Reply = () => Response | Promise<Response>
const says =
  (body: unknown, status = 200): Reply =>
  () =>
    Response.json(body, { status })
const cut: Reply = () => Promise.reject(new TypeError('network'))

/** Each list is played in order, and its last reply stays. */
function open(replies: { get?: Reply[]; start?: Reply[]; submit?: Reply[]; help?: Reply[] }) {
  window.history.replaceState(null, '', '/learn')
  const lists: Record<string, Reply[]> = {
    '/api/v1/actions/lesson_get': replies.get ?? [says({ session: FIRST })],
    '/api/v1/actions/lesson_start': replies.start ?? [],
    '/api/v1/actions/attempt_submit': replies.submit ?? [],
    '/api/v1/actions/hint_request': replies.help ?? [],
  }
  const fetch = vi.fn<typeof globalThis.fetch>(async (address) => {
    const list = lists[address as string]
    const reply = list && list.length > 1 ? list.shift() : list?.[0]
    return reply ? reply() : new Response('', { status: 500 })
  })
  vi.stubGlobal('fetch', fetch)
  const page = render(<App locale="en" />)
  const sent = (action: string) =>
    fetch.mock.calls
      .filter(([address]) => address === `/api/v1/actions/${action}`)
      .map(([, init]) => JSON.parse(init?.body as string) as Record<string, unknown>)
  return { sent, page: page.container }
}

const choices = () => within(screen.getByRole('radiogroup'))
const pick = async (name: RegExp) => userEvent.click(await screen.findByRole('radio', { name }))
const confirm = () => userEvent.click(screen.getByRole('button', { name: 'This is my answer' }))
const cuts = (page: HTMLElement) => page.querySelectorAll('.strip .taken').length

test('asks a question without giving anything away', async () => {
  const { page } = open({})
  expect(await screen.findByRole('radiogroup')).toHaveAccessibleName('Compare 1/3 and 1/6.')
  expect(choices().getAllByRole('radio')).toHaveLength(3)
  expect(choices().getByRole('radio', { name: /1\/3 of the first strip/ })).not.toBeChecked()
  expect(page.querySelectorAll('.strip')).toHaveLength(2)
  expect(cuts(page)).toBe(0)
  expect(screen.queryByText(/equal parts/)).toBeNull()
  expect(screen.getByText(/^Answer 1\. .*your place is kept/)).toBeVisible()
})

test('sends nothing before the child confirms', async () => {
  const { sent } = open({ submit: [says(at(2, 'independent_correct', question(8, 4)))] })
  await pick(/second strip/)
  await pick(/first strip/)
  expect(sent('attempt_submit')).toHaveLength(0)
  await confirm()
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(sent('attempt_submit')).toEqual([
    {
      session_id: SESSION,
      turn: 1,
      answer: 'first',
      locale: 'en',
      request_id: expect.stringMatching(/^[0-9a-f-]{36}$/),
    },
  ])
})

test('asks to choose when nothing is chosen', async () => {
  const { sent } = open({})
  await screen.findByRole('radiogroup')
  await confirm()
  expect(screen.getByRole('alert')).toHaveTextContent('Choose one first.')
  expect(sent('attempt_submit')).toHaveLength(0)
})

test('shows the pieces of the question that was answered, then the next one', async () => {
  const { page } = open({ submit: [says(at(2, 'independent_correct', question(8, 4)))] })
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(cuts(page)).toBe(2)
  expect(screen.getByText('1/3 of the first strip')).toBeVisible()
  expect(screen.queryByRole('radio')).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Go on' }))
  expect(screen.getByRole('radiogroup')).toHaveAccessibleName('Compare 1/8 and 1/4.')
  expect(cuts(page)).toBe(0)
})

test.each<[string, RegExp, Last, RegExp, string]>([
  ['a wrong answer', /second strip/, 'incorrect', /^Not this one/, 'second'],
  ['"I don’t know"', /don’t know/, 'not_observed', /^That’s fine/, 'unsure'],
])('after %s, the same question comes back with help', async (_case, name, last, words, answer) => {
  const { page, sent } = open({ submit: [says(at(2, last, question(3, 6, 'strips')))] })
  await pick(name)
  await confirm()
  expect(await screen.findByText(words)).toBeVisible()
  expect(sent('attempt_submit')[0]).toMatchObject({ answer })
  expect(screen.getByRole('radiogroup')).toHaveAccessibleName('Compare 1/3 and 1/6.')
  expect(screen.getByText('The strip is cut into 6 equal parts.')).toBeVisible()
  expect(cuts(page)).toBe(2)
  for (const choice of choices().getAllByRole('radio')) expect(choice).not.toBeChecked()
})

const askHelp = () => userEvent.click(screen.getByRole('button', { name: 'Help me first' }))

test.each<[string, Last]>([
  ['before the first answer', null],
  ['after a mistake in the question before', 'incorrect'],
])('shows the strips when the child asks, %s', async (_case, last) => {
  const { page, sent } = open({
    get: [says({ session: at(3, last, question(3, 6)) })],
    help: [says(at(3, last, question(3, 6, 'strips', 'strips', true)))],
  })
  await pick(/second strip/)
  expect(screen.getByText(/counts as an answer with help/)).toBeVisible()
  await askHelp()
  const words = await screen.findByText(/^Here are the strips/)
  expect(screen.queryByText(/Not this one|That’s fine/)).toBeNull()
  await waitFor(() => expect(words.parentElement).toHaveFocus())
  expect(cuts(page)).toBe(2)
  expect(screen.getByText(/^Answer 3\./)).toBeVisible()
  for (const choice of choices().getAllByRole('radio')) expect(choice).not.toBeChecked()
  expect(screen.queryByRole('button', { name: 'Help me first' })).toBeNull()
  expect(sent('attempt_submit')).toHaveLength(0)
  expect(sent('hint_request')).toEqual([
    { session_id: SESSION, turn: 3, locale: 'en', request_id: expect.any(String) },
  ])
})

test('says where the lesson is when the help does not come', async () => {
  open({ help: [cut] })
  await screen.findByRole('radiogroup')
  await askHelp()
  expect(await screen.findByText(/no clear answer/)).toBeVisible()
  expect(screen.getByRole('button', { name: 'Help me first' })).toBeVisible()
  expect(screen.queryByText('Choose one first.')).toBeNull()
})

test('a pizza is drawn whole, then compared as a strip', async () => {
  const { page } = open({
    get: [says({ session: at(4, null, question(6, 4, 'none', 'pizzas')) })],
    submit: [says(at(5, 'incorrect', question(6, 4, 'strips', 'pizzas')))],
  })
  await pick(/First pizza, 6 friends/)
  expect(page.querySelectorAll('.pizza')).toHaveLength(2)
  expect(page.querySelectorAll('.strip')).toHaveLength(0)
  await confirm()
  expect(await screen.findByText(/Each strip stands for a pizza/)).toBeVisible()
  expect(page.querySelectorAll('.pizza')).toHaveLength(0)
  expect(cuts(page)).toBe(2)
})

test('starts, and the keyboard continues on the question', async () => {
  const { sent } = open({ get: [says({ session: null })], start: [says(FIRST)] })
  const start = await screen.findByRole('button', { name: 'Start' })
  expect(document.body).toHaveFocus()
  await userEvent.click(start)
  const slip = (await screen.findByText('Compare 1/3 and 1/6.')).parentElement
  await waitFor(() => expect(slip).toHaveFocus())
  expect(sent('lesson_start')).toHaveLength(1)
  expect(sent('lesson_start')[0]).toMatchObject({ lesson: 'unit_fractions', locale: 'en' })
})

test.each([
  ['done', 'independent_correct', /without help/],
  ['to_see_again', 'incorrect', /enough for this time/],
] as const)('shows the last pieces, then the end: %s', async (state, last, words) => {
  open({ submit: [says(at(8, last, null, state))], start: [says(FIRST)] })
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByText(/coloured pieces/, { selector: '.note' })).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Go on' }))
  expect(screen.getByText(words)).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Do it again' }))
  expect(await screen.findByRole('radiogroup')).toBeVisible()
})

test('a lost answer leaves again as the same request', async () => {
  const { sent } = open({
    submit: [cut, says(at(2, 'independent_correct', question(8, 4)))],
  })
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  const [first, second] = sent('attempt_submit')
  expect(second).toEqual(first)
})

test.each<[string, Reply]>([
  ['the server is down', says('', 502)],
  ['the lesson went on somewhere else', says({ code: 'question_changed' }, 409)],
  ['the answer has another shape', says({ turn: 2 })],
])('shows where the lesson is when %s', async (_case, reply) => {
  open({
    get: [says({ session: FIRST }), says({ session: at(3, 'incorrect', question(9, 7)) })],
    submit: [reply],
  })
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByText(/no clear answer/)).toBeVisible()
  expect(screen.getByRole('radiogroup')).toHaveAccessibleName('Compare 1/9 and 1/7.')
  expect(screen.queryByText(/Yes, that’s it/)).toBeNull()
})

test('sends one answer at a time', async () => {
  let reply: (response: Response) => void = () => undefined
  const slow = new Promise<Response>((resolve) => (reply = resolve))
  const { sent } = open({ submit: [() => slow] })
  await pick(/first strip/)
  await confirm()
  await userEvent.click(screen.getByRole('button', { name: 'Checking…' }))
  reply(Response.json(at(2, 'independent_correct', question(8, 4))))
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(sent('attempt_submit')).toHaveLength(1)
})

test.each<[string, Reply]>([
  ['nobody is signed in', says({ code: 'session_required' }, 401)],
  ['an adult is there', says({ code: 'no_active_profile' }, 409)],
  ['the network is cut', cut],
  ['the answer has another shape', says({ session: { turn: 1 } })],
  [
    'nobody knows why the strips are cut',
    says({ session: at(1, null, { ...question(3, 6), help_asked: 'yes' as never }) }),
  ],
  ['a strip cannot be drawn', says({ session: at(1, null, question(0, 6)) })],
])('shows no lesson and a way back when %s', async (_case, get) => {
  open({ get: [get] })
  expect(await screen.findByText('Your lesson cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('radio')).toBeNull()
  expect(screen.getByRole('link', { name: 'Back to my sheet' })).toHaveAttribute(
    'href',
    '/?lang=en',
  )
})
