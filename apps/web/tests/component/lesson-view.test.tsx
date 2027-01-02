import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import {
  at,
  chose,
  confirm,
  cut,
  FIRST,
  open,
  pick,
  question,
  says,
  type Reply,
} from './lesson-page'

const sees = (letters: unknown, one_at_a_time: unknown) => says({ letters, one_at_a_time })
const CALM = [sees('usual', true)]
const never: Reply = () => new Promise(() => undefined)
const view = async () =>
  within(await screen.findByRole('region', { name: 'How do you want to see the lesson?' }))
const press = async (name: string) =>
  userEvent.click(await (await view()).findByRole('button', { name }))
const letters = () => document.documentElement.dataset.letters
const wishes = (sent: (action: string) => Record<string, unknown>[]) =>
  sent('view_choose').map(({ letters, one_at_a_time }) => [letters, one_at_a_time])
const goOn = () => userEvent.click(screen.getByRole('button', { name: 'Go on' }))

test('the letters grow at once, and the lesson stays where it was', async () => {
  const { sent } = open({ keepView: [never] })
  await pick(/first strip/)
  expect(letters()).toBe('usual')
  await press('Very large letters')
  expect(letters()).toBe('largest')
  expect((await view()).getByRole('button', { name: 'Very large letters' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  expect((await view()).getByRole('button', { name: 'Usual letters' })).toHaveAttribute(
    'aria-pressed',
    'false',
  )
  // The hand that looks for the right size stays on the buttons, and what was chosen stays chosen.
  expect((await view()).getByRole('button', { name: 'Very large letters' })).toHaveFocus()
  expect(screen.getByRole('radio', { name: /first strip/ })).toBeChecked()
  expect(wishes(sent)).toEqual([['largest', false]])
  expect(sent('view_choose')[0]?.request_id).toMatch(/^[0-9a-f-]{36}$/)
  expect(sent('lesson_get')).toHaveLength(1)
})

test('a child finds their letters again, and they stay on this page only', async () => {
  const { page, leave } = open({ view: [sees('large', false)] })
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  expect(letters()).toBe('large')
  expect(page.querySelector('.calm')).toBeNull()
  leave()
  expect(letters()).toBeUndefined()
})

test.each<[string, Reply]>([
  ['letters that this page does not know', sees('huge', false)],
  ['an answer that is not one', says({ letters: 'large' })],
  ['a broken server', says({}, 500)],
  ['a network that is cut', cut],
])('with %s, the page is as usual', async (_case, reply) => {
  const { page } = open({ view: [reply] })
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  expect(letters()).toBe('usual')
  expect(page.querySelector('.calm')).toBeNull()
})

test('the lesson waits until it knows how it is seen', async () => {
  const { sent } = open({ view: [never] })
  await vi.waitFor(() => expect(sent('lesson_get')).toHaveLength(1))
  await new Promise((done) => setTimeout(done, 50))
  expect(screen.queryByRole('radiogroup')).toBeNull()
  expect(screen.getByRole('status')).toHaveTextContent('Checking…')
})

test('one thing at a time: the question is read, then the pieces come', async () => {
  const { sent } = open({
    view: CALM,
    submit: [says(at(2, 'independent_correct', question(8, 4)))],
  })
  expect(await screen.findByText('Step 1 of 2')).toBeVisible()
  expect(screen.getByText('Compare 1/3 and 1/6.')).toBeVisible()
  expect(screen.queryByRole('radio')).toBeNull()
  expect(screen.queryByRole('button', { name: 'This is my answer' })).toBeNull()
  // What adults can read is said at each question.
  expect(screen.getByText(/The adults of your family can see your answers/)).toBeVisible()
  await goOn()
  const asked = screen.getByText('Compare 1/3 and 1/6.')
  expect(asked.closest('.slip')).toHaveFocus()
  expect(screen.getByText('Step 2 of 2')).toBeVisible()
  await pick(/first strip/)
  await confirm()
  expect(sent('attempt_submit')).toHaveLength(1)
  // The pieces that were compared, then the next question from its first step.
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  await goOn()
  expect(screen.getByText('Step 1 of 2')).toBeVisible()
  expect(screen.getByText('Compare 1/8 and 1/4.')).toBeVisible()
})

test.each([
  ['mat', 0],
  ['harbour', 1],
  ['workshop', 1],
])('what else can be done is behind one button (%s)', async (world, unsure) => {
  const helped = at(1, null, question(3, 6, 'strips', 'strips', true))
  const { page, sent } = open({ view: CALM, world: [says({ world })], help: [says(helped)] })
  await screen.findByText('Step 1 of 2')
  await goOn()
  const other = screen.getByText('Something else').closest('details')
  expect(other).not.toHaveAttribute('open')
  const inside = within(other as HTMLElement)
  expect(inside.queryAllByRole('button', { name: 'I don’t know', hidden: true })).toHaveLength(
    unsure,
  )
  // Outside of it, there is no other help, and nothing that leads elsewhere.
  expect(page.querySelectorAll('.help-first')).toHaveLength(1)
  expect(screen.queryByRole('navigation')).toBeNull()
  expect(screen.getByRole('link', { name: 'Back to my sheet' })).toBeVisible()
  expect(screen.getByRole('link', { name: /talk/i })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Something looks wrong' })).toBeVisible()

  await userEvent.click(screen.getByText('Something else'))
  await userEvent.click(inside.getByRole('button', { name: 'Help me first' }))
  expect(sent('hint_request')).toHaveLength(1)
  // The help is read first too, then used.
  expect(await screen.findByText(/Here are the strips/)).toBeVisible()
  expect(screen.getByText('Step 1 of 2')).toBeVisible()
  await goOn()
  expect(screen.queryByText(/Here are the strips/)).toBeNull()
  expect(page.querySelectorAll('.strip .taken')).toHaveLength(2)
  // On the mat, "I don't know" is one of the pieces to choose: nothing is left to put away.
  expect(screen.queryAllByText('Something else')).toHaveLength(unsure)
})

test('the tip of the teacher is read with the help, and not with the pieces', async () => {
  const helped = at(1, 'incorrect', question(3, 6, 'strips'))
  open({ view: CALM, get: [says({ session: helped })], teachers: [chose('Pico')] })
  expect(await screen.findByText('Pico says where to look.')).toBeVisible()
  await goOn()
  expect(screen.queryByText('Pico says where to look.')).toBeNull()
})

test('without the strips, no tip comes before the answer', async () => {
  open({ view: CALM, teachers: [chose('Pico')] })
  expect(await screen.findByText('Step 1 of 2')).toBeVisible()
  expect(await screen.findByText(/Pico/)).toBeVisible()
  expect(screen.queryByText('Pico says where to look.')).toBeNull()
})

const words = {
  by_ai: true,
  language: 'en',
  objective: 'The goal.',
  explanations: ['First idea.', 'Second idea.'],
  example: { first: 2, second: 5, longer: 'first' },
}

test('the words of an accepted lesson come one after the other', async () => {
  const session = at(1, null, question(3, 6), undefined, 'none', words)
  open({ view: CALM, get: [says({ session })] })
  expect(await screen.findByText('The goal.')).toBeVisible()
  expect(screen.getByText('Step 1 of 4')).toBeVisible()
  expect(screen.getByText(/An AI wrote this explanation/)).toBeVisible()
  expect(screen.queryByText('First idea.')).toBeNull()
  await goOn()
  expect(screen.getByText('First idea.')).toHaveAttribute('lang', 'en')
  expect(screen.getByText('First idea.').closest('.slip')).toHaveFocus()
  expect(screen.queryByText('The goal.')).toBeNull()
  await goOn()
  expect(screen.getByText('Second idea.')).toBeVisible()
  expect(screen.queryByRole('region', { name: 'An example' })).toBeNull()
  await goOn()
  expect(screen.getByText('Step 4 of 4')).toBeVisible()
  expect(screen.getByRole('region', { name: 'An example' })).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Go to the question' }))
  expect(screen.getByText('Step 1 of 2')).toBeVisible()
  await goOn()
  await userEvent.click(screen.getByText('Something else'))
  await userEvent.click(screen.getByRole('button', { name: 'Read the explanation again' }))
  expect(screen.getByText('Step 1 of 4')).toBeVisible()
})

test('a child turns it on and off in the middle of a question', async () => {
  const { sent } = open({ keepView: [sees('usual', true), sees('usual', false)] })
  await screen.findByRole('radiogroup')
  await press('One thing at a time')
  expect(screen.getByText('Step 1 of 2').closest('.slip')).toHaveFocus()
  expect((await view()).getByRole('button', { name: 'One thing at a time' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await press('One thing at a time')
  expect(screen.getByRole('radiogroup')).toBeVisible()
  expect(screen.queryByText(/^Step/)).toBeNull()
  expect(screen.getByRole('navigation', { name: 'Where do you want to work?' })).toBeVisible()
  await vi.waitFor(() =>
    expect(wishes(sent)).toEqual([
      ['usual', true],
      ['usual', false],
    ]),
  )
  expect(sent('lesson_get')).toHaveLength(1)
})

test('two wishes are kept together', async () => {
  const { sent } = open({ view: CALM, keepView: [sees('large', true), sees('large', false)] })
  await press('Large letters')
  await vi.waitFor(() => expect(wishes(sent)).toEqual([['large', true]]))
  expect(screen.getByText('Step 1 of 2')).toBeVisible()
  await press('One thing at a time')
  await vi.waitFor(() => expect(wishes(sent).at(-1)).toEqual(['large', false]))
  expect(letters()).toBe('large')
})

test('the page says when nobody knows if the view is kept', async () => {
  open({ keepView: [cut] })
  await press('Large letters')
  expect(await screen.findByRole('alert')).toHaveTextContent('We are not sure that this is kept')
  expect(letters()).toBe('large')
})

test('in French too', async () => {
  open({ view: CALM, locale: 'fr', get: [says({ session: FIRST })] })
  expect(await screen.findByText('Étape 1 sur 2')).toBeVisible()
  expect(screen.getByRole('region', { name: /^Comment veux-tu voir la leçon\s\?$/ })).toBeVisible()
})
