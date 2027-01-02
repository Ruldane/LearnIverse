import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { at, confirm, cut, open, pick, question, says, SESSION, type Reply } from './lesson-page'

const KEPT = says({ kept: true })
const never: Reply = () => new Promise(() => undefined)
const show = async () =>
  userEvent.click(await screen.findByRole('button', { name: 'Something looks wrong' }))
const say = async (name: string) => userEvent.click(screen.getByRole('button', { name }))
const panel = () => within(screen.getByRole('group', { name: 'What looks wrong on this page?' }))
const said = (sent: (action: string) => Record<string, unknown>[]) =>
  sent('trouble_report').map(({ session_id, turn, what }) => [session_id, turn, what])

test.each(['mat', 'harbour', 'workshop'])(
  'a child says that something looks wrong, and the lesson does not move (%s)',
  async (world) => {
    const { sent } = open({ world: [says({ world })], trouble: [KEPT] })
    const button = await screen.findByRole('button', { name: 'Something looks wrong' })
    expect(button).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByText(/The adults of your family can read it/)).toBeNull()
    await userEvent.click(button)
    expect(button).toHaveAttribute('aria-expanded', 'true')
    // Who reads is said before the touch, and where to go when it is not about the page.
    expect(panel().getByText(/The adults of your family can read it/)).toBeVisible()
    expect(panel().getByRole('link', { name: 'Talk to someone' })).toBeVisible()
    expect(panel().getAllByRole('button')).toHaveLength(4)
    expect(panel().queryByRole('textbox')).toBeNull()
    expect(sent('trouble_report')).toEqual([])

    await say('The drawing')
    const kept = await screen.findByText(/^It is kept/)
    expect(kept).toHaveFocus()
    expect(screen.queryByRole('button', { name: 'The drawing' })).toBeNull()
    expect(said(sent)).toEqual([[SESSION, 1, 'drawing']])
    expect(sent('trouble_report')[0]?.request_id).toMatch(/^[0-9a-f-]{36}$/)
    expect(screen.getByText('Compare 1/3 and 1/6.')).toBeVisible()
    expect(sent('lesson_get')).toHaveLength(1)
  },
)

test('closing it says nothing', async () => {
  const { sent } = open({})
  await show()
  await show()
  expect(screen.queryByRole('group', { name: /What looks wrong/ })).toBeNull()
  expect(sent('trouble_report')).toEqual([])
})

test('what the page says about an answer is about the answer that was given', async () => {
  const after = at(2, 'independent_correct', question(8, 4))
  const { sent } = open({ submit: [says(after)], trouble: [KEPT, KEPT] })
  await pick(/first strip/)
  await confirm()
  await screen.findByText('Yes, that’s it.')
  await show()
  await say('What the page says about my answer')
  await screen.findByText(/^It is kept/)
  expect(said(sent)).toEqual([[SESSION, 1, 'judged']])
  // The next question starts with a closed panel.
  await userEvent.click(screen.getByRole('button', { name: 'Go on' }))
  expect(screen.queryByText(/^It is kept/)).toBeNull()
  await show()
  await say('What is written')
  await waitFor(() => expect(said(sent)[1]).toEqual([SESSION, 2, 'words']))
})

test('at the end, it is about the last question', async () => {
  const { sent } = open({
    get: [says({ session: at(5, 'independent_correct', null, 'done') })],
    trouble: [KEPT],
  })
  await show()
  await say('Something else')
  await waitFor(() => expect(said(sent)).toEqual([[SESSION, 4, 'other']]))
})

test.each<[string, Reply]>([
  ['the network is cut', cut],
  ['the server is down', says({}, 500)],
  ['the question is gone', says({ code: 'question_changed' }, 409)],
  ['the answer is not one', says({ kept: 'maybe' })],
])('sends the child to an adult when %s', async (_case, reply) => {
  open({ trouble: [reply] })
  await show()
  await say('The drawing')
  const lost = await screen.findByRole('alert')
  expect(lost).toHaveTextContent('We are not sure that it is kept. Show this page to an adult.')
  expect(screen.queryByText(/^It is kept/)).toBeNull()
  // It can be said again.
  expect(panel().getAllByRole('button')).toHaveLength(4)
})

test('one sentence at a time', async () => {
  const { sent } = open({ trouble: [never] })
  await show()
  await say('The drawing')
  await say('What is written')
  expect(panel().getByRole('status')).toHaveTextContent('One moment…')
  expect(sent('trouble_report')).toHaveLength(1)
})

test.each<[string, Reply]>([
  ['before the first lesson', says({ session: null })],
  ['when the lesson cannot be shown', says({}, 500)],
])('%s, the page sends the child to an adult, and no question is named', async (_case, get) => {
  open({ get: [get] })
  expect(
    await screen.findByText('Something looks wrong on this page? Show it to an adult.'),
  ).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Something looks wrong' })).toBeNull()
})

test('one thing at a time, it is still there', async () => {
  open({ view: [says({ letters: 'usual', one_at_a_time: true })], trouble: [KEPT] })
  await screen.findByText('Step 1 of 2')
  await show()
  await say('What is written')
  expect(await screen.findByText(/^It is kept/)).toBeVisible()
  expect(screen.getByText('Step 1 of 2')).toBeVisible()
})

test('in French too', async () => {
  open({ locale: 'fr', trouble: [KEPT] })
  await userEvent.click(await screen.findByRole('button', { name: 'Quelque chose semble faux' }))
  await say('Le dessin')
  expect(await screen.findByText(/^C’est gardé\./)).toBeVisible()
  expect(vi.mocked(fetch)).toHaveBeenCalled()
})
