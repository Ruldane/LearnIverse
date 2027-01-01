import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { at, confirm, cut, cuts, open, pick, question, says } from './lesson-page'

const WORDS = {
  by_ai: false,
  language: 'fr',
  objective: 'Dire quelle part est la plus grande.',
  explanations: [
    'Plus tu coupes de parts, plus chaque part est petite.',
    'Regarde une seule part.',
  ],
  example: { first: 5, second: 11, longer: 'first' },
}
const START = at(1, null, question(3, 6), undefined, 'none', WORDS)
const press = (name: string) => userEvent.click(screen.getByRole('button', { name }))

test('the words come before the first question, in their own language', async () => {
  const { page } = open({ get: [says({ session: START })] })
  for (const text of [WORDS.objective, ...WORDS.explanations]) {
    expect(await screen.findByText(text)).toHaveAttribute('lang', 'fr')
  }
  expect(screen.queryByRole('radiogroup')).toBeNull()
  expect(screen.getByText(/An adult of your family accepted/)).toBeVisible()
  expect(screen.getByText('1/5 of the first strip is the longer piece.')).toBeVisible()
  expect(screen.getByText('The strip is cut into 11 equal parts.')).toBeVisible()
  expect(cuts(page)).toBe(2)
})

test('a child reads that an AI wrote the words, and that it can be wrong', async () => {
  const words = { ...WORDS, by_ai: true }
  open({ get: [says({ session: { ...START, presentation: words } })] })
  expect(await screen.findByText(/^An AI wrote this explanation/)).toHaveTextContent(
    'It can be wrong.',
  )
  expect(screen.getByText(/An adult of your family accepted/)).toBeVisible()
})

test('no AI is named when none wrote', async () => {
  open({ get: [says({ session: START })] })
  await screen.findByText(WORDS.objective)
  expect(screen.queryByText(/AI/)).toBeNull()
})

test.each([undefined, 'no'])(
  'a lesson that does not say who wrote it is not shown: %s',
  async (by_ai) => {
    const words = { ...WORDS, by_ai }
    open({ get: [says({ session: { ...START, presentation: words } })] })
    expect(await screen.findByText(/^Your lesson cannot be shown/)).toBeVisible()
  },
)

test('the child goes to the question, and the keyboard with them', async () => {
  const { page, sent } = open({ get: [says({ session: START })] })
  await screen.findByText(WORDS.objective)
  await press('Go to the question')
  expect(screen.getByRole('radiogroup')).toHaveAccessibleName('Compare 1/3 and 1/6.')
  await waitFor(() => expect(screen.getByText('Compare 1/3 and 1/6.').parentElement).toHaveFocus())
  expect(cuts(page)).toBe(0)
  expect(screen.queryByText(WORDS.objective)).toBeNull()
  expect(sent('hint_request')).toEqual([])
})

test('the words can be read again at any question, and nothing is sent', async () => {
  const later = at(3, 'independent_correct', question(8, 4), undefined, 'none', WORDS)
  const { sent } = open({ get: [says({ session: later })] })
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  await press('Read the explanation again')
  const words = screen.getByText(WORDS.objective)
  await waitFor(() => expect(words.parentElement).toHaveFocus())
  await press('Go to the question')
  expect(screen.getByRole('radiogroup')).toHaveAccessibleName('Compare 1/8 and 1/4.')
  expect(sent('hint_request')).toEqual([])
})

test('a new lesson shows its words, even after another one', async () => {
  const end = at(8, 'independent_correct', null, 'done', 'none', WORDS)
  const next = { ...START, session_id: '019b0000-0000-7000-8000-0000000000ff' }
  open({ get: [says({ session: START })], submit: [says(end)], start: [says(next)] })
  await screen.findByText(WORDS.objective)
  await press('Go to the question')
  await pick(/first strip/)
  await confirm()
  await userEvent.click(await screen.findByRole('button', { name: 'Go on' }))
  expect(screen.queryByText(WORDS.objective)).toBeNull()
  await press('Do it again')
  expect(await screen.findByText(WORDS.objective)).toBeVisible()
})

test('after a wrong first answer, the help comes and not the words', async () => {
  const help = at(2, 'incorrect', question(3, 6, 'strips'), undefined, 'none', WORDS)
  open({ get: [says({ session: START })], submit: [says(help)] })
  await screen.findByText(WORDS.objective)
  await press('Go to the question')
  await pick(/second strip/)
  await confirm()
  expect(await screen.findByText(/^Not this one\. Here are the strips/)).toBeVisible()
  expect(screen.queryByText(WORDS.objective)).toBeNull()
  expect(screen.getByRole('button', { name: 'Read the explanation again' })).toBeVisible()
})

test('help that was asked before an answer stays in front of the words', async () => {
  const helped = at(1, null, question(3, 6, 'strips', 'strips', true), undefined, 'none', WORDS)
  open({ get: [says({ session: helped })] })
  expect(await screen.findByText(/^Here are the strips/)).toBeVisible()
  expect(screen.queryByText(WORDS.objective)).toBeNull()
})

test('another lesson that took the place of this one shows its own words', async () => {
  const other = { ...WORDS, objective: 'Un autre objectif.' }
  const instead = {
    ...at(1, null, question(2, 9), undefined, 'none', other),
    session_id: '019b0000-0000-7000-8000-0000000000ff',
  }
  open({
    get: [says({ session: START }), says({ session: instead })],
    submit: [says({ code: 'question_changed' }, 409)],
  })
  await screen.findByText(WORDS.objective)
  await press('Go to the question')
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByText('Un autre objectif.')).toBeVisible()
})

test('the written lesson has no words and offers none', async () => {
  open({})
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  expect(screen.queryByRole('button', { name: /explanation/ })).toBeNull()
})

test('a lesson that was taken back ends with the way to another one', async () => {
  open({
    get: [says({ session: START }), says({ session: null })],
    submit: [says({ code: 'question_changed' }, 409)],
    start: [says(at(1, null, question(3, 6)))],
  })
  await screen.findByText(WORDS.objective)
  await press('Go to the question')
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByRole('alert')).toHaveTextContent(/no clear answer/)
  await press('Start')
  expect(await screen.findByRole('radiogroup')).toBeVisible()
})

test.each([
  ['no words at all', undefined],
  ['a number that cannot be drawn', { ...WORDS, example: { ...WORDS.example, second: 40 } }],
  ['an example without its answer', { ...WORDS, example: { first: 5, second: 11 } }],
  ['an answer that is no side', { ...WORDS, example: { ...WORDS.example, longer: 'both' } }],
  ['a text that is not one', { ...WORDS, explanations: [{}] }],
  ['no explanation', { ...WORDS, explanations: [] }],
])('with %s, the lesson is not shown', async (_case, presentation) => {
  const session = { ...START, presentation }
  open({ get: [says({ session })], start: [cut] })
  expect(await screen.findByText('Your lesson cannot be shown.')).toBeVisible()
})
