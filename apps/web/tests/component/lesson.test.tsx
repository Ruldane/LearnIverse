import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import {
  FIRST,
  SESSION,
  at,
  choices,
  confirm,
  cut,
  cuts,
  open,
  pick,
  question,
  says,
  type Last,
  type Reply,
} from './lesson-page'

test('asks a question without giving anything away', async () => {
  const { page } = open({})
  expect(await screen.findByRole('radiogroup')).toHaveAccessibleName('Compare 1/3 and 1/6.')
  expect(choices().getAllByRole('radio')).toHaveLength(3)
  expect(choices().getByRole('radio', { name: /1\/3 of the first strip/ })).not.toBeChecked()
  expect(page.querySelectorAll('.strip')).toHaveLength(2)
  expect(cuts(page)).toBe(0)
  expect(screen.queryByText(/equal parts/)).toBeNull()
  expect(screen.getByText(/^Answer 1\. .*your place is kept/)).toBeVisible()
  expect(screen.getByText(/adults of your family can see your answers/)).toBeVisible()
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
  [
    'nobody knows what was said',
    says({ session: at(2, 'incorrect', question(3, 6, 'strips'), 'asking', 'weak') }),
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

test.each([
  ['done', 'From January 3, do it again to see if it stays. Earlier is fine too.'],
  ['to_see_again', 'This one takes time. Do it again from January 3, or do it with somebody.'],
])('at the end, says from which day to do it again: %s', async (state, words) => {
  open({
    get: [
      says({ session: { ...at(6, null, null), state, question: null, again_on: '2027-01-03' } }),
    ],
  })
  expect(await screen.findByText(words)).toBeVisible()
  expect(screen.getByRole('button', { name: 'Do it again' })).toBeEnabled()
})

test('at the end, without a day, says another day', async () => {
  open({ get: [says({ session: { ...at(6, null, null), state: 'done', question: null } })] })
  expect(await screen.findByText('Another day, try again to see if it stays.')).toBeVisible()
})

test('a day that is not one is not shown', async () => {
  open({
    get: [
      says({ session: { ...at(6, null, null), state: 'done', question: null, again_on: 'soon' } }),
    ],
  })
  expect(await screen.findByText('Your lesson cannot be shown.')).toBeVisible()
})
