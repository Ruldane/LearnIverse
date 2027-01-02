import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { cut, open, says, type Reply } from './lesson-page'

const ANSWER = says({ kind: 'answer', text: 'The bottom number says it.', sad: false })
const DANGER = says({ kind: 'danger', told: true })
const never: Reply = () => new Promise(() => undefined)

const field = () =>
  screen.getByRole('textbox', { name: 'What do you want to know about this lesson?' })
const send = () => userEvent.click(screen.getByRole('button', { name: 'Send my question' }))
const status = () => within(field().closest('form') as HTMLFormElement).getByRole('status')
async function write(text: string) {
  await userEvent.click(await screen.findByRole('button', { name: 'Ask a question' }))
  await userEvent.type(field(), text)
}

test('what happens to the words is read before the first one', async () => {
  const { asked } = open({ question: [ANSWER] })
  const door = await screen.findByRole('button', { name: 'Ask a question' })
  expect(door).toHaveAttribute('aria-expanded', 'false')
  expect(screen.queryByRole('textbox')).toBeNull()
  await userEvent.click(door)
  expect(field()).toHaveAccessibleDescription(/It does not keep what you write/)
  expect(field()).toHaveAccessibleDescription(/does not show it to your family/)
  expect(field()).toHaveAttribute('maxlength', '200')
  expect(field()).toHaveAttribute('spellcheck', 'false')
  expect(asked()).toEqual([])
})

test('a usual question has its answer, and the lesson does not move', async () => {
  const { asked, sent } = open({ question: [ANSWER] })
  await write('  what is the bottom number ')
  await send()
  expect(await screen.findByText('The bottom number says it.')).toBeVisible()
  expect(status()).toHaveTextContent('The bottom number says it.')
  expect(asked()).toEqual([{ language: 'en', text: 'what is the bottom number' }])
  expect(field()).toHaveValue('')
  expect(within(status()).queryByRole('link')).toBeNull()
  expect(sent('lesson_get')).toHaveLength(1)
})

test('a question that is not known is said so', async () => {
  open({ question: [says({ kind: 'no_answer', sad: false })] })
  await write('who won')
  await send()
  expect(await screen.findByText(/does not know that one/)).toBeVisible()
  expect(within(status()).queryByRole('link')).toBeNull()
})

test.each([
  ['with an answer', says({ kind: 'answer', text: 'Here.', sad: true })],
  ['without one', says({ kind: 'no_answer', sad: true })],
])('a sad child finds the way to somebody %s', async (_case, reply) => {
  open({ question: [reply] })
  await write('i am sad')
  await send()
  expect(await within(status()).findByRole('link', { name: 'Talk to someone' })).toBeVisible()
  expect(screen.queryByText(/It is not your fault/)).toBeNull()
})

test('a danger shows the numbers, and the words leave the screen', async () => {
  open({ question: [DANGER] })
  await write('he hits me')
  await send()
  expect(await screen.findByText(/It is not your fault/)).toHaveFocus()
  expect(screen.getAllByRole('link', { name: '911' })[0]).toHaveAttribute('href', 'tel:911')
  expect(screen.getByText(/is told that you need help/)).toBeVisible()
  expect(screen.queryByRole('textbox')).toBeNull()

  await userEvent.click(screen.getByRole('button', { name: 'Hide this' }))
  const door = screen.getByRole('button', { name: 'Ask a question' })
  expect(door).toHaveFocus()
  expect(door).toHaveAttribute('aria-expanded', 'false')
  expect(screen.queryByText(/It is not your fault/)).toBeNull()
  await userEvent.click(door)
  expect(field()).toHaveValue('')
})

test.each([
  ['nobody could be told', { kind: 'danger', told: false }],
  ['it is not said', { kind: 'danger' }],
])('no promise is made when %s', async (_case, body) => {
  open({ question: [says(body)] })
  await write('he hits me')
  await send()
  expect(await screen.findByText(/We could not tell the person in charge/)).toBeVisible()
  expect(screen.queryByText(/is told that you need help/)).toBeNull()
  expect(screen.getAllByRole('link', { name: '911' })[0]).toBeVisible()
})

test.each<[string, Reply]>([
  ['the network is cut', cut],
  ['the server is busy', says({ code: 'unavailable' }, 503)],
  ['the server is broken', () => new Response('', { status: 500 })],
  ['the answer is not one', says({ kind: 'answer', sad: false })],
  ['nobody knows if the child is sad', says({ kind: 'no_answer' })],
])('when %s, the question stays and so does the way to somebody', async (_case, reply) => {
  const { asked } = open({ question: [reply, ANSWER] })
  await write('he hits me')
  await send()
  expect(await screen.findByText(/It did not go through/)).toBeVisible()
  expect(within(status()).getByRole('link', { name: 'Talk to someone' })).toBeVisible()
  expect(field()).toHaveValue('he hits me')
  await send()
  expect(await screen.findByText('The bottom number says it.')).toBeVisible()
  expect(screen.queryByText(/It did not go through/)).toBeNull()
  expect(asked()).toHaveLength(2)
})

test('one question at a time, and none without a word', async () => {
  const { asked } = open({ question: [never] })
  await write('   ')
  await send()
  expect(status()).toHaveTextContent('Write your question first.')
  expect(field()).toHaveFocus()
  expect(asked()).toEqual([])
  await userEvent.type(field(), 'why')
  await send()
  await send()
  expect(status()).toHaveTextContent('One moment…')
  expect(asked()).toHaveLength(1)
})

test('an adult reads that only a child can ask', async () => {
  open({
    get: [says({ code: 'no_active_profile' }, 409)],
    question: [says({ code: 'no_active_profile' }, 409)],
  })
  await write('why')
  await send()
  expect(await screen.findByText(/Only a child who opened their sheet/)).toBeVisible()
})

test('in French, with the language of the page', async () => {
  const { asked } = open({ locale: 'fr', question: [DANGER] })
  await userEvent.click(await screen.findByRole('button', { name: 'Poser une question' }))
  await userEvent.type(screen.getByRole('textbox'), 'il me frappe')
  await userEvent.click(screen.getByRole('button', { name: 'Envoyer ma question' }))
  expect(await screen.findByText(/Ce n’est pas ta faute/)).toHaveFocus()
  expect(asked()).toEqual([{ language: 'fr', text: 'il me frappe' }])
})
