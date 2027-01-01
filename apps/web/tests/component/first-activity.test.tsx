import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const learner = {
  acting_as: 'learner',
  workspaces: [],
  profile: { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' },
}
const adult = { acting_as: 'adult', workspaces: [], profile: null }

const question = (more: object = {}) => ({
  statement: 'Four people share 12 biscuits.',
  ask: 'How many for one person?',
  choices: [] as object[],
  smaller: false,
  help: null as string | null,
  drawing: null as object | null,
  ...more,
})
const at = (turn: number, last: string | null, more: object = {}) => ({
  problem: 'biscuits',
  run: 1,
  turn,
  state: 'asking',
  last,
  question: question() as unknown,
  solution: null as string | null,
  ...more,
})
const FIRST = at(1, null)
const CHOICES = {
  question: question({
    ask: 'Which calculation?',
    choices: [
      { id: 'subtract', text: '12 − 4' },
      { id: 'divide', text: '12 ÷ 4' },
    ],
  }),
}
const DONE = at(3, 'independent_correct', { state: 'done', question: null })

type Reply = () => Response | Promise<Response>
const says =
  (body: unknown, status = 200): Reply =>
  () =>
    Response.json(body, { status })
const cut: Reply = () => Promise.reject(new TypeError('network'))

/** Each list is played in order, and its last reply stays. */
function open(
  me: unknown,
  replies: { get: Reply[]; submit?: Reply[] },
  locale: 'en' | 'fr' = 'en',
) {
  const sent: Record<'get' | 'submit', Record<string, unknown>[]> = { get: [], submit: [] }
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, init) => {
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(me)
    const name = /problem_(get|submit)$/.exec(String(address))?.[1] as 'get' | 'submit' | undefined
    if (!name) return Response.json({ status: 'ok' })
    sent[name].push(JSON.parse(String(init?.body)) as Record<string, unknown>)
    const list = replies[name] ?? []
    const reply = list.length > 1 ? list.shift() : list[0]
    return reply ? reply() : new Response('', { status: 500 })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  const name =
    locale === 'en' ? 'What can you do here today?' : 'Que peut-on faire ici aujourd’hui\u00a0?'
  return { today: within(screen.getByRole('region', { name })), sent, user: userEvent.setup() }
}

const box = (today: ReturnType<typeof within>) =>
  today.findByRole('textbox', { name: 'How many for one person?' })
const SEND = { name: 'This is my answer' }

test('a child writes a number, and the server judges it', async () => {
  const { today, sent, user } = open(learner, {
    get: [says(FIRST)],
    submit: [says(at(2, 'independent_correct', CHOICES))],
  })
  await user.type(await box(today), ' 3 {Enter}')
  expect(await today.findByText('Yes, that’s it.')).toBeVisible()
  expect(sent.submit).toEqual([
    {
      problem: 'biscuits',
      run: 1,
      turn: 1,
      answer: 3,
      locale: 'en',
      request_id: expect.any(String) as string,
    },
  ])
  expect(today.getByRole('radiogroup', { name: 'Which calculation?' })).toBeVisible()
  expect(today.queryByRole('textbox')).toBeNull()
  expect(today.getByText('Yes, that’s it.').closest('[tabindex="-1"]')).toHaveFocus()
})

test.each([
  ['en', /adults of your family can read them/],
  ['fr', /adultes de ta famille peuvent les lire/],
] as const)('a child is told who reads before they answer: %s', async (locale, words) => {
  const { today, sent } = open(learner, { get: [says(FIRST)] }, locale)
  expect(await today.findByText(words)).toBeVisible()
  expect(sent.submit).toEqual([])
})

test('a choice is sent by its name, and only after it was confirmed', async () => {
  const { today, sent, user } = open(learner, {
    get: [says(at(2, 'independent_correct', CHOICES))],
    submit: [says(DONE)],
  })
  await user.click(await today.findByRole('radio', { name: '12 ÷ 4' }))
  expect(sent.submit).toEqual([])
  await user.click(today.getByRole('button', SEND))
  expect(await today.findByText('Finished. You found each answer.')).toBeVisible()
  expect(sent.submit[0]).toMatchObject({ turn: 2, answer: 'divide' })
})

test.each(['', 'three', '1.5', '-3', '1234567'])(
  'what is not a whole number is no mistake: %j',
  async (written) => {
    const { today, sent, user } = open(learner, { get: [says(FIRST)] })
    const answer = await box(today)
    if (written) await user.type(answer, written)
    await user.click(today.getByRole('button', SEND))
    expect(today.getByRole('alert')).toHaveTextContent('Write a whole number, with digits.')
    expect(answer).toHaveFocus()
    expect(answer).toHaveValue(written)
    expect(answer).toHaveAccessibleDescription('Write a whole number, with digits.')
    expect(sent.submit).toEqual([])
  },
)

test('a unit after the number is fine', async () => {
  const { today, sent, user } = open(learner, { get: [says(FIRST)], submit: [says(DONE)] })
  await user.type(await box(today), '150 g{Enter}')
  expect(await today.findByText('Finished. You found each answer.')).toBeVisible()
  expect(sent.submit[0]).toMatchObject({ answer: 150 })
})

test('nothing chosen is no mistake', async () => {
  const { today, sent, user } = open(learner, { get: [says(at(2, null, CHOICES))] })
  await user.click(await today.findByRole('button', SEND))
  expect(today.getByRole('alert')).toHaveTextContent('Choose one first.')
  expect(sent.submit).toEqual([])
})

test('a difficulty leads to a smaller question, then to the help and its drawing', async () => {
  const smaller = question({ ask: 'How many are left?', smaller: true })
  const helped = question({
    help: 'Give one more to each.',
    drawing: { plates: 4, beside: 8 },
  })
  const { today, sent, user } = open(learner, {
    get: [says(FIRST)],
    submit: [
      says(at(2, 'not_observed', { question: smaller })),
      says(at(3, 'incorrect', { question: helped })),
    ],
  })
  await user.click(await today.findByRole('button', { name: 'I don’t know' }))
  expect(await today.findByText('That’s fine. Here is a smaller question first.')).toBeVisible()
  expect(sent.submit[0]).toMatchObject({ answer: 'unsure' })
  await user.type(today.getByRole('textbox', { name: 'How many are left?' }), '5{Enter}')
  const back = await today.findByText('Not this one. The question comes back, with help.')
  expect(back).toBeVisible()
  expect(today.getByText('Give one more to each.')).toBeVisible()
  const drawing = today.getByRole('img', { name: '4 plates with one biscuit each, and 8 left.' })
  expect(drawing.querySelectorAll('.biscuit')).toHaveLength(12)
  expect(drawing.querySelectorAll('.plate')).toHaveLength(4)
  expect(today.getByRole('textbox')).toHaveValue('')
})

test('the end that was too hard shows a way to do it, and it can be done again', async () => {
  const over = at(4, 'incorrect', {
    state: 'to_see_again',
    question: null,
    solution: '12 ÷ 4 = 3.',
  })
  const { today, sent, user } = open(learner, {
    get: [says(over), says(at(1, null, { run: 2 }))],
  })
  expect(
    await today.findByText('That’s enough for this time. Here is one way to do it.'),
  ).toBeVisible()
  expect(today.getByText('12 ÷ 4 = 3.')).toBeVisible()
  await user.click(today.getByRole('button', { name: 'Do it again' }))
  expect(await box(today)).toBeVisible()
  expect(sent.get).toEqual([{ locale: 'en' }, { locale: 'en', again: true }])
  expect(today.queryByText('12 ÷ 4 = 3.')).toBeNull()
})

test('an answer that was lost leaves again once, the same', async () => {
  const { today, sent, user } = open(learner, { get: [says(FIRST)], submit: [cut, says(DONE)] })
  await user.type(await box(today), '3{Enter}')
  expect(await today.findByText('Finished. You found each answer.')).toBeVisible()
  expect(sent.submit).toHaveLength(2)
  expect(sent.submit[1]).toEqual(sent.submit[0])
})

test('without a clear answer, the page shows where the problem is now', async () => {
  const other = at(1, null, { problem: 'flour', question: question({ ask: 'For how many?' }) })
  const { today, user } = open(learner, {
    get: [says(FIRST), says(other)],
    submit: [says({ code: 'question_changed' }, 409)],
  })
  await user.type(await box(today), '3{Enter}')
  expect(await today.findByRole('alert')).toHaveTextContent(
    'There was no clear answer. Here is where your problem is now.',
  )
  expect(today.getByRole('textbox', { name: 'For how many?' })).toHaveValue('')
})

test('one answer leaves at a time', async () => {
  let arrive: (response: Response) => void = () => undefined
  const slow = new Promise<Response>((resolve) => {
    arrive = resolve
  })
  const { today, sent, user } = open(learner, { get: [says(FIRST)], submit: [() => slow] })
  await user.type(await box(today), '3{Enter}{Enter}')
  await user.click(today.getByRole('button', { name: 'I don’t know' }))
  expect(today.getByRole('button', { name: 'Checking…' })).toBeVisible()
  expect(sent.submit).toHaveLength(1)
  arrive(Response.json(DONE))
  expect(await today.findByText('Finished. You found each answer.')).toBeVisible()
})

test('speaks the language of the page', async () => {
  const { today, sent } = open(learner, { get: [says(FIRST)] }, 'fr')
  expect(await today.findByRole('button', { name: 'C’est ma réponse' })).toBeVisible()
  expect(today.getByText(/une feuille/)).toBeVisible()
  expect(sent.get).toEqual([{ locale: 'fr' }])
})

test('asks for no problem when an adult reads the page', async () => {
  const { today, sent } = open(adult, { get: [says(FIRST)] })
  expect(await screen.findByRole('button', { name: 'Open my family space' })).toBeVisible()
  expect(today.getByText('Open a profile for each child.')).toBeVisible()
  expect(sent.get).toEqual([])
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', cut],
  ['the profile is closed', says({ code: 'no_active_profile' }, 409)],
  ['the answer has another shape', says({ statement: 12 })],
  ['there is no question', says(at(1, null, { question: null }))],
  ['the question is empty', says(at(1, null, { question: question({ ask: ' ' }) }))],
  [
    'a choice has no text',
    says(at(1, null, { question: question({ choices: [{ id: 'divide' }] }) })),
  ],
  [
    'the drawing is too big',
    says(at(1, null, { question: question({ drawing: { plates: 900, beside: 1 } }) })),
  ],
  [
    'the end has no way to do it',
    says(at(4, 'incorrect', { state: 'to_see_again', question: null })),
  ],
])('says so when %s', async (_case, get) => {
  const { today } = open(learner, { get: [get] })
  expect(await today.findByText('Your problem cannot be shown.')).toBeVisible()
  expect(today.queryByRole('button')).toBeNull()
})
