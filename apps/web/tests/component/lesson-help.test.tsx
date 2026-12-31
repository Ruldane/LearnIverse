import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import {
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
} from './lesson-page'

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

const WRONG = (said = 'waiting') => at(2, 'incorrect', question(3, 6, 'strips'), 'asking', said)
const HOW = 'Not this one. How did you choose?'

test.each([
  ['6 is bigger than 3', 'bigger_number', /^It is true that 6 is bigger than 3\./],
  ['I guessed', 'guess', /^Thank you for saying it/],
  ['I touched the wrong one', 'slip', /^That happens/],
  ['Another idea', 'other', /^Thank you\. Compare/],
])('a child says "%s", and the help answers', async (button, said, words) => {
  const { page, sent } = open({ submit: [says(WRONG())], explain: [says(WRONG(said))] })
  await pick(/second strip/)
  await confirm()
  const asked = await screen.findByText(HOW)
  await waitFor(() => expect(asked.parentElement).toHaveFocus())
  expect(
    screen.getByText(/What you say is kept, and the adults of your family can read it/),
  ).toBeVisible()
  expect(cuts(page)).toBe(0)
  expect(screen.queryByRole('radio')).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: button }))
  const help = await screen.findByText(words)
  await waitFor(() => expect(help.parentElement).toHaveFocus())
  expect(cuts(page)).toBe(2)
  expect(screen.queryByText(/^Not this one/)).toBeNull()
  expect(sent('explanation_submit')).toEqual([
    {
      session_id: SESSION,
      turn: 2,
      explanation: said,
      locale: 'en',
      request_id: expect.any(String),
    },
  ])
})

test('a child can say nothing, and is asked again after another mistake', async () => {
  const { page, sent } = open({
    get: [says({ session: WRONG() })],
    submit: [says(at(3, 'incorrect', question(8, 4, 'strips'), 'asking', 'waiting'))],
  })
  await userEvent.click(await screen.findByRole('button', { name: 'Go on without saying' }))
  const words = screen.getByText(/^Not this one\. Here are the strips/)
  expect(words.parentElement).toHaveFocus()
  expect(cuts(page)).toBe(2)
  await pick(/second strip/)
  await confirm()
  expect(await screen.findByText(HOW)).toBeVisible()
  expect(sent('explanation_submit')).toHaveLength(0)
})

test.each([
  [7, 9],
  [9, 7],
])('the numbers are the ones of the question: %i and %i', async (first, second) => {
  const back = question(first, second, 'strips')
  open({
    get: [says({ session: at(2, 'incorrect', back, 'asking', 'waiting') })],
    explain: [says(at(2, 'incorrect', back, 'asking', 'bigger_number'))],
  })
  await userEvent.click(await screen.findByRole('button', { name: '9 is bigger than 7' }))
  expect(await screen.findByText(/^It is true that 9 is bigger than 7\./)).toBeVisible()
})

test('says where the lesson is when the explanation is lost', async () => {
  open({ get: [says({ session: WRONG() })], explain: [cut] })
  await userEvent.click(await screen.findByRole('button', { name: 'I guessed' }))
  expect(await screen.findByText(/no clear answer/)).toBeVisible()
  expect(screen.getByText(HOW)).toBeVisible()
})
