import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { at, chose, cuts, open, question, says } from './lesson-page'

const visit = (replies: Parameters<typeof open>[0] = {}) =>
  open({ world: [says({ world: 'workshop' })], ...replies })
const RIGHT = says({ ...at(2, 'independent_correct', question(8, 4)), found: 1 })

const wall = () => screen.findByRole('group', { name: 'Compare 1/3 and 1/6.' })
const piece = async (name: RegExp) => within(await wall()).findByRole('button', { name })
const sentence = () => screen.getByRole('status').textContent
const conclude = () => screen.getByRole('button', { name: 'This is my conclusion' })
const turnAround = { name: 'Turn the sentence around' }
const clues = (page: HTMLElement) => page.querySelectorAll('.clue').length

const EMPTY = 'The piece ? is longer than the piece ?.'
const FIRST_LONGER =
  'The piece 1/3 of the first strip is longer than the piece 1/6 of the second strip.'
const SECOND_LONGER =
  'The piece 1/6 of the second strip is longer than the piece 1/3 of the first strip.'

test('asks the same question, with a sentence that has two gaps', async () => {
  const { page } = visit()
  expect(await piece(/first strip/)).toHaveAttribute('aria-pressed', 'false')
  expect(await piece(/second strip/)).toHaveAttribute('aria-pressed', 'false')
  expect(sentence()).toBe(EMPTY)
  expect(screen.queryByRole('radio')).toBeNull()
  expect(screen.queryByRole('button', turnAround)).toBeNull()
  expect(page.querySelector('.boat-drawing, .desk, .harbour')).toBeNull()
  expect(page.querySelectorAll('.strip')).toHaveLength(2)
  expect(cuts(page)).toBe(0)
  expect(clues(page)).toBe(0)
  expect(screen.getByText('No clue yet. Your trail starts here.')).toBeVisible()
  expect(screen.getByText(/adults of your family can see your answers/)).toBeVisible()
})

test('the whole sentence is the answer, and a piece alone sends nothing', async () => {
  const { sent, page } = visit({ submit: [RIGHT] })
  await userEvent.click(await piece(/second strip/))
  expect(sentence()).toBe('The piece 1/6 of the second strip is longer than the piece ?.')
  expect(await piece(/second strip/)).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getAllByText('In your sentence')).toHaveLength(1)
  expect(screen.queryByRole('alert')).toBeNull()
  await userEvent.click(conclude())
  expect(screen.getByRole('alert')).toHaveTextContent('Put the two pieces in the sentence first.')
  await userEvent.click(await piece(/first strip/))
  expect(screen.queryByRole('alert')).toBeNull()
  expect(sentence()).toBe(SECOND_LONGER)
  expect(sent('attempt_submit')).toEqual([])
  await userEvent.click(conclude())
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(sent('attempt_submit')).toHaveLength(1)
  expect(sent('attempt_submit')[0]).toMatchObject({ turn: 1, answer: 'second' })
  expect(clues(page)).toBe(1)
  expect(screen.getByText('Clues found: 1')).toBeVisible()
})

test('one touch turns the sentence around', async () => {
  const { sent } = visit({ submit: [RIGHT] })
  await userEvent.click(await piece(/second strip/))
  await userEvent.click(screen.getByRole('button', turnAround))
  expect(sentence()).toBe('The piece ? is longer than the piece 1/6 of the second strip.')
  await userEvent.click(await piece(/first strip/))
  expect(sentence()).toBe(FIRST_LONGER)
  await userEvent.click(screen.getByRole('button', turnAround))
  expect(sentence()).toBe(SECOND_LONGER)
  await userEvent.click(screen.getByRole('button', turnAround))
  await userEvent.click(conclude())
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'first' })
})

test('a piece that is taken out leaves its gap, and the next one goes there', async () => {
  visit()
  await userEvent.click(await piece(/first strip/))
  await userEvent.click(await piece(/second strip/))
  await userEvent.click(await piece(/first strip/))
  expect(sentence()).toBe('The piece ? is longer than the piece 1/6 of the second strip.')
  expect(await piece(/first strip/)).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getByRole('button', turnAround)).toBeVisible()
  await userEvent.click(await piece(/first strip/))
  expect(sentence()).toBe(FIRST_LONGER)
  await userEvent.click(await piece(/first strip/))
  await userEvent.click(await piece(/second strip/))
  expect(sentence()).toBe(EMPTY)
  expect(screen.queryByRole('button', turnAround)).toBeNull()
})

test('the keyboard alone is enough, and then goes on from the answer', async () => {
  const { sent } = visit({ submit: [RIGHT] })
  ;(await piece(/first strip/)).focus()
  await userEvent.keyboard('{Enter}{Tab} {Tab}')
  expect(screen.getByRole('button', turnAround)).toHaveFocus()
  await userEvent.keyboard('{Tab}')
  expect(conclude()).toHaveFocus()
  await userEvent.keyboard('{Enter}')
  const said = await screen.findByText('Yes, that’s it.')
  expect(said.parentElement).toHaveFocus()
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'first' })
})

test('with pizzas, the sentence speaks about the size of a share', async () => {
  const { sent, page } = visit({
    get: [says({ session: at(1, null, question(6, 4, 'none', 'pizzas')) })],
    submit: [RIGHT],
  })
  await userEvent.click(await screen.findByRole('button', { name: /Second pizza/ }))
  await userEvent.click(screen.getByRole('button', { name: /First pizza/ }))
  expect(sentence()).toBe(
    'A share is bigger with Second pizza, 4 friends than with First pizza, 6 friends.',
  )
  expect(page.querySelectorAll('.pizza')).toHaveLength(2)
  await userEvent.click(conclude())
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'second' })
})

test('while the answer is on its way, the sentence does not change', async () => {
  const { sent } = visit({ submit: [() => new Promise(() => undefined)] })
  await userEvent.click(await piece(/first strip/))
  await userEvent.click(await piece(/second strip/))
  await userEvent.dblClick(conclude())
  expect(sent('attempt_submit')).toHaveLength(1)
  expect(screen.getByRole('button', { name: 'Checking…' })).toBeVisible()
  await userEvent.click(await piece(/first strip/))
  await userEvent.click(screen.getByRole('button', turnAround))
  expect(sentence()).toBe(FIRST_LONGER)
})

test('"I don’t know" is an answer, and the pieces come back cut, out of the sentence', async () => {
  const { sent, page } = visit({
    submit: [says(at(2, 'not_observed', question(3, 6, 'strips')))],
    teachers: [chose('Pico')],
  })
  await userEvent.click(await piece(/first strip/))
  expect(screen.queryByText(/Pico says where to look/)).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'I don’t know' }))
  expect(await screen.findByText(/^That’s fine/)).toBeVisible()
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'unsure' })
  expect(cuts(page)).toBe(2)
  expect(sentence()).toBe(EMPTY)
  expect(await screen.findByText(/Pico says where to look/)).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Help me first' })).toBeNull()
})

test('help before an answer cuts the pieces, and nothing else', async () => {
  const { sent, page } = visit({
    help: [says(at(1, null, question(3, 6, 'strips', 'strips', true)))],
  })
  await wall()
  expect(screen.getByText(/counts as an answer with help/)).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Help me first' }))
  expect(await screen.findByText(/^Here are the strips/)).toBeVisible()
  expect(cuts(page)).toBe(2)
  expect(sent('attempt_submit')).toEqual([])
})

test('a wrong answer takes no clue away, and the child may say how they chose', async () => {
  const wrong = { ...at(4, 'incorrect', question(3, 6, 'strips'), 'asking', 'waiting'), found: 2 }
  const { page } = visit({
    get: [says({ session: { ...at(3, 'independent_correct', question(3, 6)), found: 2 } })],
    submit: [says(wrong)],
  })
  await userEvent.click(await piece(/second strip/))
  await userEvent.click(await piece(/first strip/))
  expect(clues(page)).toBe(2)
  await userEvent.click(conclude())
  expect(await screen.findByText('Not this one. How did you choose?')).toBeVisible()
  expect(clues(page)).toBe(2)
  expect(cuts(page)).toBe(0)
})

test.each(['done', 'to_see_again'])('at the end (%s), the trail is tied', async (state) => {
  const { page } = visit({
    get: [says({ session: { ...at(9, 'incorrect', null, state), found: 5 } })],
  })
  expect(await screen.findByText('Clues found: 5')).toBeVisible()
  expect(clues(page)).toBe(5)
  expect(page.querySelector('.trail.tied')).toHaveAttribute('aria-hidden', 'true')
  expect(screen.getByRole('button', { name: 'Do it again' })).toBeVisible()
})

test('before a first lesson, the trail is open and has no clue', async () => {
  const { page } = visit({ get: [says({ session: null })] })
  expect(await screen.findByText('No clue yet. Your trail starts here.')).toBeVisible()
  expect(page.querySelector('.trail')).not.toBeNull()
  expect(page.querySelector('.trail.tied')).toBeNull()
})

test('in French, the sentence is a sentence', async () => {
  visit({ locale: 'fr' })
  await userEvent.click(await screen.findByRole('button', { name: /première bande/ }))
  await userEvent.click(screen.getByRole('button', { name: /deuxième bande/ }))
  expect(sentence()).toBe(
    'Le morceau 1/3 de la première bande est plus long que le morceau 1/6 de la deuxième bande.',
  )
  expect(screen.getByRole('button', { name: 'À l’atelier' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
})
