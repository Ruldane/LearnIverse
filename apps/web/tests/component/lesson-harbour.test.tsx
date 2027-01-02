import { fireEvent, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { FIRST, at, chose, confirm, cuts, open, pick, question, says } from './lesson-page'

const HARBOUR = '/learn?world=harbour'
const visit = (replies: Parameters<typeof open>[0] = {}) => open({ ...replies, address: HARBOUR })
const RIGHT = says({ ...at(2, 'independent_correct', question(8, 4)), found: 1 })

const quay = () => screen.findByRole('group', { name: 'Compare 1/3 and 1/6.' })
const piece = async (name: RegExp) => within(await quay()).findByRole('button', { name })
const boat = () => screen.getByRole('button', { name: /boat/ })
const parcels = (page: HTMLElement) => page.querySelectorAll('.parcel').length

test('asks the same question, with pieces to take and a boat', async () => {
  const { page } = visit()
  expect(await piece(/1\/3 of the first strip/)).toHaveAttribute('aria-pressed', 'false')
  expect(await piece(/1\/6 of the second strip/)).toHaveAttribute('aria-pressed', 'false')
  expect(boat()).toHaveAccessibleName(/^The boat is still empty\.\s*Put a piece on the boat$/)
  expect(screen.queryByRole('radio')).toBeNull()
  expect(page.querySelectorAll('.strip')).toHaveLength(2)
  expect(cuts(page)).toBe(0)
  expect(screen.getByText(/adults of your family can see your answers/)).toBeVisible()
})

test('taking a piece sends nothing, and putting it on the boat is the answer', async () => {
  const { sent, page } = visit({ submit: [RIGHT] })
  await userEvent.click(await piece(/second strip/))
  expect(boat()).toHaveAccessibleName(/Put on the boat: 1\/6 of the second strip$/)
  await userEvent.click(await piece(/first strip/))
  expect(await piece(/first strip/)).toHaveAttribute('aria-pressed', 'true')
  expect(await piece(/second strip/)).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getAllByText('In your hands')).toHaveLength(1)
  expect(boat()).toHaveAccessibleName(/Put on the boat: 1\/3 of the first strip$/)
  expect(sent('attempt_submit')).toHaveLength(0)
  expect(parcels(page)).toBe(0)
  await userEvent.click(boat())
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(sent('attempt_submit')).toHaveLength(1)
  expect(sent('attempt_submit')[0]).toMatchObject({ turn: 1, answer: 'first' })
  expect(parcels(page)).toBe(1)
  expect(screen.getByText('Pieces on board: 1')).toBeVisible()
})

test('a piece that is taken can be put down', async () => {
  const { sent } = visit()
  await userEvent.click(await piece(/first strip/))
  await userEvent.click(await piece(/first strip/))
  expect(await piece(/first strip/)).toHaveAttribute('aria-pressed', 'false')
  await userEvent.click(boat())
  expect(screen.getByRole('alert')).toHaveTextContent('Take a piece first.')
  expect(sent('attempt_submit')).toHaveLength(0)
  await userEvent.click(await piece(/second strip/))
  expect(screen.queryByRole('alert')).toBeNull()
})

test('the keyboard alone is enough, and then goes on from the answer', async () => {
  const { sent } = visit({ submit: [RIGHT] })
  ;(await piece(/first strip/)).focus()
  await userEvent.keyboard('{Enter}{Tab}{Tab}')
  expect(boat()).toHaveFocus()
  await userEvent.keyboard('{Enter}')
  const said = await screen.findByText('Yes, that’s it.')
  expect(said.parentElement).toHaveFocus()
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'first' })
})

/** The boat is a square of 100, from (200, 200). jsdom gives no place to anything. */
async function pull(name: RegExp, to: [number, number], last = 'pointerUp') {
  const place = new DOMRect(200, 200, 100, 100)
  vi.spyOn(boat(), 'getBoundingClientRect').mockReturnValue(place)
  const taken = await piece(name)
  const on = { pointerId: 1, isPrimary: true, button: 0 }
  fireEvent.pointerDown(taken, { ...on, clientX: 10, clientY: 10 })
  fireEvent.pointerMove(window, { ...on, clientX: to[0], clientY: to[1] })
  expect(taken.style.translate).toBe(`${to[0] - 10}px ${to[1] - 10}px`)
  fireEvent(window, new PointerEvent(last.toLowerCase(), { ...on, clientX: to[0], clientY: to[1] }))
  fireEvent.click(taken, { detail: 1 })
  return taken
}

test('a piece that is pulled to the boat is the answer', async () => {
  const { sent } = visit({ submit: [RIGHT] })
  await quay()
  await pull(/second strip/, [250, 250])
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(sent('attempt_submit')).toHaveLength(1)
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'second' })
})

test.each<[string, [number, number], string]>([
  ['dropped next to the boat', [199, 250], 'pointerUp'],
  ['dropped after the boat', [301, 250], 'pointerUp'],
  ['dropped over the boat', [250, 199], 'pointerUp'],
  ['dropped under the boat', [250, 301], 'pointerUp'],
  ['taken by the page, that scrolls', [250, 250], 'pointerCancel'],
])('a piece that is %s goes back, and nothing is sent', async (_case, to, last) => {
  const { sent } = visit()
  await quay()
  const taken = await pull(/second strip/, to, last)
  expect(taken.style.translate).toBe('')
  expect(taken).toHaveAttribute('aria-pressed', 'false')
  expect(sent('attempt_submit')).toHaveLength(0)
  // The hand is empty: moving it moves nothing.
  fireEvent.pointerMove(window, { pointerId: 1, clientX: 90, clientY: 90 })
  expect(taken.style.translate).toBe('')
  // The keyboard still works after it.
  taken.focus()
  await userEvent.keyboard('{Enter}')
  expect(taken).toHaveAttribute('aria-pressed', 'true')
})

test.each([
  ['a second finger', { isPrimary: false, button: 0 }],
  ['the right button', { isPrimary: true, button: 2 }],
])('%s pulls nothing', async (_case, hand) => {
  visit()
  const taken = await piece(/first strip/)
  fireEvent.pointerDown(taken, { pointerId: 1, ...hand, clientX: 10, clientY: 10 })
  fireEvent.pointerMove(window, { pointerId: 1, ...hand, clientX: 90, clientY: 90 })
  expect(taken.style.translate).toBe('')
})

test('after a pull that no click ended, a touch takes the piece', async () => {
  visit()
  const taken = await piece(/first strip/)
  const on = { pointerId: 1, isPrimary: true, button: 0 }
  fireEvent.pointerDown(taken, { ...on, clientX: 10, clientY: 10 })
  fireEvent.pointerMove(window, { ...on, clientX: 90, clientY: 90 })
  fireEvent.pointerUp(window, { ...on, clientX: 90, clientY: 90 })
  fireEvent.pointerDown(taken, { ...on, clientX: 10, clientY: 10 })
  fireEvent.pointerUp(window, { ...on, clientX: 10, clientY: 10 })
  fireEvent.click(taken, { detail: 1 })
  expect(taken).toHaveAttribute('aria-pressed', 'true')
})

test('a hand that shakes only takes the piece', async () => {
  const { sent } = visit()
  const taken = await piece(/first strip/)
  const on = { pointerId: 1, isPrimary: true, button: 0 }
  fireEvent.pointerDown(taken, { ...on, clientX: 10, clientY: 10 })
  fireEvent.pointerMove(window, { ...on, clientX: 14, clientY: 13 })
  expect(taken.style.translate).toBe('')
  fireEvent.pointerUp(window, { ...on, clientX: 14, clientY: 13 })
  fireEvent.click(taken, { detail: 1 })
  expect(taken).toHaveAttribute('aria-pressed', 'true')
  expect(sent('attempt_submit')).toHaveLength(0)
})

test('pressed twice, the boat takes one answer', async () => {
  const { sent } = visit({ submit: [() => new Promise(() => undefined)] })
  await userEvent.click(await piece(/first strip/))
  await userEvent.dblClick(boat())
  expect(sent('attempt_submit')).toHaveLength(1)
  expect(screen.getByText('Checking…')).toBeVisible()
  await userEvent.click(await piece(/second strip/))
  expect(await piece(/first strip/)).toHaveAttribute('aria-pressed', 'true')
})

test('"I don’t know" is an answer, and the pieces come back cut', async () => {
  const { sent, page } = visit({ submit: [says(at(2, 'not_observed', question(3, 6, 'strips')))] })
  await quay()
  await userEvent.click(screen.getByRole('button', { name: 'I don’t know' }))
  expect(await screen.findByText(/^That’s fine/)).toBeVisible()
  expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'unsure' })
  expect(cuts(page)).toBe(2)
  expect(await piece(/1\/6.*cut into 6 equal parts/)).toHaveAttribute('aria-pressed', 'false')
  expect(screen.queryByRole('button', { name: 'Help me first' })).toBeNull()
})

test('the teacher gives their tip with the strips, and not before', async () => {
  visit({
    teachers: [chose('Pico')],
    help: [says(at(1, null, question(3, 6, 'strips', 'strips', true)))],
  })
  expect(await screen.findByText('You chose Pico.')).toBeVisible()
  await quay()
  expect(screen.queryByText(/Pico says where to look/)).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Help me first' }))
  expect(await screen.findByText(/Pico says where to look/)).toBeVisible()
})

test('help before an answer cuts the pieces, and nothing else', async () => {
  const helped = { ...at(1, null, question(3, 6, 'strips', 'strips', true)), found: 0 }
  const { sent, page } = visit({ help: [says(helped)] })
  await quay()
  expect(screen.getByText(/counts as an answer with help/)).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Help me first' }))
  expect(await screen.findByText(/^Here are the strips/)).toBeVisible()
  expect(cuts(page)).toBe(2)
  expect(sent('attempt_submit')).toHaveLength(0)
})

test('a wrong answer takes nothing off the boat, and the child may say how they chose', async () => {
  const wrong = { ...at(4, 'incorrect', question(3, 6, 'strips'), 'asking', 'waiting'), found: 2 }
  const { page } = visit({
    get: [says({ session: { ...at(3, 'independent_correct', question(3, 6)), found: 2 } })],
    submit: [says(wrong)],
  })
  await userEvent.click(await piece(/second strip/))
  expect(parcels(page)).toBe(2)
  await userEvent.click(boat())
  expect(await screen.findByText('Not this one. How did you choose?')).toBeVisible()
  expect(parcels(page)).toBe(2)
  expect(cuts(page)).toBe(0)
})

test.each(['done', 'to_see_again'])(
  'at the end (%s), the boat leaves with its pieces',
  async (state) => {
    const { page } = visit({
      get: [says({ session: { ...at(9, 'incorrect', null, state), found: 5 } })],
    })
    expect(await screen.findByText('Pieces on board: 5')).toBeVisible()
    expect(parcels(page)).toBe(5)
    expect(page.querySelector('.boat-drawing.leaving')).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Do it again' })).toBeVisible()
  },
)

test('before a first lesson, the boat waits and is empty', async () => {
  const { page } = visit({ get: [says({ session: null })] })
  expect(await screen.findByText('The boat is still empty.')).toBeVisible()
  expect(page.querySelector('.boat-drawing.leaving')).toBeNull()
  expect(screen.getByRole('button', { name: 'Start' })).toBeVisible()
})

test('the child goes from one place to the other, and the language stays', async () => {
  visit()
  const places = await screen.findByRole('navigation', { name: 'Where do you want to work?' })
  const link = (name: string) => within(places).getByRole('link', { name })
  expect(link('At the harbour')).toHaveAttribute('aria-current', 'true')
  expect(link('On the mat')).not.toHaveAttribute('aria-current')
  expect(link('On the mat')).toHaveAttribute('href', '/learn?lang=en')
  expect(link('At the harbour')).toHaveAttribute('href', '/learn?lang=en&world=harbour')
  expect(screen.getByRole('link', { name: 'Français' })).toHaveAttribute(
    'href',
    '?lang=fr&world=harbour',
  )
})

test.each(['/learn', '/learn?world=moon', '/learn?world='])('%s is the mat', async (address) => {
  const { page } = open({ address })
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  expect(page.querySelector('.boat-drawing')).toBeNull()
  expect(screen.getByRole('link', { name: 'On the mat' })).toHaveAttribute('aria-current', 'true')
  expect(screen.getByRole('link', { name: 'Français' })).toHaveAttribute('href', '?lang=fr')
})

test('no boat comes to the mat between two questions', async () => {
  const { page } = open({ submit: [RIGHT] })
  await pick(/first strip/)
  await confirm()
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  expect(page.querySelector('.boat-drawing')).toBeNull()
})

test('the places keep the language of the page', async () => {
  visit({ locale: 'fr' })
  expect(await screen.findByRole('link', { name: 'Sur le tapis' })).toHaveAttribute(
    'href',
    '/learn?lang=fr',
  )
})

test.each([undefined, -1, 2.5, '3'])('a count that is not one (%s) is no answer', async (found) => {
  visit({ get: [says({ session: { ...FIRST, found } })] })
  expect(await screen.findByText('Your lesson cannot be shown.')).toBeVisible()
})
