import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { at, cut, open, pick, question, says, type Reply } from './lesson-page'

const kept = (world: unknown) => says({ world })
const never: Reply = () => new Promise(() => undefined)
const nav = () => screen.findByRole('navigation', { name: 'Where do you want to work?' })
const go = async (name: string) => within(await nav()).findByRole('button', { name })
const boat = (page: HTMLElement) => page.querySelector('.boat-drawing')
const wishes = (sent: (action: string) => Record<string, unknown>[]) =>
  sent('world_choose').map(({ world }) => world)

test('the lesson opens where the child chose to work', async () => {
  const { page, sent } = open({ world: [kept('harbour')] })
  expect(await screen.findByText('The boat is still empty.')).toBeVisible()
  expect(boat(page)).not.toBeNull()
  expect(page.querySelector('.harbour')).not.toBeNull()
  expect(page.querySelector('.desk')).toBeNull()
  // The page is read from its top.
  expect(document.body).toHaveFocus()
  expect(screen.queryByRole('radio')).toBeNull()
  expect(await go('At the harbour')).toHaveAttribute('aria-pressed', 'true')
  expect(await go('On the mat')).toHaveAttribute('aria-pressed', 'false')
  expect(sent('world_get')).toEqual([{}])
  expect(sent('world_choose')).toEqual([])
})

test.each<[string, Reply]>([
  ['before any choice', kept(null)],
  ['with a place that this page does not know', kept('moon')],
  ['with an answer that is not one', says({})],
  ['when the server is broken', says({}, 500)],
  ['when the network is cut', cut],
])('%s, the lesson is on the mat', async (_case, world) => {
  const { page } = open({ world: [world] })
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  expect(boat(page)).toBeNull()
  expect(await go('On the mat')).toHaveAttribute('aria-pressed', 'true')
})

test('no place is drawn before the answer', async () => {
  const { page, sent } = open({ world: [never] })
  expect(await screen.findByRole('status')).toHaveTextContent('Checking…')
  await vi.waitFor(() => expect(sent('lesson_get')).toHaveLength(1))
  await new Promise((done) => setTimeout(done, 50))
  expect(screen.queryByRole('radiogroup')).toBeNull()
  expect(boat(page)).toBeNull()
  expect(screen.queryByRole('navigation', { name: 'Where do you want to work?' })).toBeNull()
  expect(page.querySelector('.desk, .harbour')).toBeNull()
})

test('a lesson that cannot be shown says so, even without a place', async () => {
  open({ world: [never], get: [says({}, 500)] })
  expect(await screen.findByText('Your lesson cannot be shown.')).toBeVisible()
})

test('the place changes at once, the question stays, and the keyboard goes to it', async () => {
  const { page, sent } = open({ choose: [never] })
  await pick(/first strip/)
  await userEvent.click(await go('At the harbour'))
  expect(boat(page)).not.toBeNull()
  const asked = screen.getByText('Compare 1/3 and 1/6.', { selector: '.statement' })
  expect(asked.closest('.slip')).toHaveFocus()
  expect(await go('At the harbour')).toHaveAttribute('aria-pressed', 'true')
  expect(wishes(sent)).toEqual(['harbour'])
  expect(sent('world_choose')[0]?.request_id).toMatch(/^[0-9a-f-]{36}$/)
  expect(sent('lesson_get')).toHaveLength(1)
  expect(sent('attempt_submit')).toEqual([])
  await userEvent.click(await go('On the mat'))
  expect(boat(page)).toBeNull()
  expect(screen.getByRole('radio', { name: /first strip/ })).not.toBeChecked()
})

test('before a first lesson too, the keyboard goes to what is said', async () => {
  const { page } = open({ get: [says({ session: null })] })
  await userEvent.click(await go('At the harbour'))
  expect(page.querySelector('.harbour .slip')).toHaveFocus()
  expect(screen.getByRole('button', { name: 'Start' })).toBeVisible()
})

test('what the child reads between two questions stays when the place changes', async () => {
  open({ submit: [says({ ...at(2, 'independent_correct', question(8, 4)), found: 1 })] })
  await pick(/first strip/)
  await userEvent.click(screen.getByRole('button', { name: 'This is my answer' }))
  expect(await screen.findByText('Yes, that’s it.')).toBeVisible()
  await userEvent.click(await go('At the harbour'))
  expect(screen.getByText('Yes, that’s it.')).toBeVisible()
  expect(screen.getByText('Pieces on board: 1')).toBeVisible()
})

test('after quick changes, the last place is the one that is kept', async () => {
  let answer: (said: Response) => void = () => undefined
  const slow: Reply = () => new Promise((done) => (answer = done))
  const { sent } = open({ choose: [slow, kept('mat')] })
  await userEvent.click(await go('At the harbour'))
  await userEvent.click(await go('On the mat'))
  await userEvent.click(await go('At the harbour'))
  await userEvent.click(await go('On the mat'))
  // One at a time: two requests on their way could arrive in the other order.
  expect(wishes(sent)).toEqual(['harbour'])
  answer(Response.json({ world: 'harbour' }))
  await vi.waitFor(() => expect(wishes(sent)).toEqual(['harbour', 'mat']))
})

test('the page says when nobody knows if the place is kept, and the child can try again', async () => {
  const { page, sent } = open({ choose: [cut, cut, kept('harbour')] })
  await userEvent.click(await go('At the harbour'))
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'We are not sure that this place is kept',
  )
  expect(boat(page)).not.toBeNull()
  // The same wish twice: the server makes it once.
  const [first, second] = sent('world_choose')
  expect(second).toEqual(first)
  await userEvent.click(await go('At the harbour'))
  await vi.waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
  expect(sent('world_choose')).toHaveLength(3)
})

test('a place that was not kept is asked again when the next one is', async () => {
  const { sent } = open({ choose: [says({ code: 'no_active_profile' }, 409), kept('mat')] })
  await userEvent.click(await go('At the harbour'))
  expect(await screen.findByRole('alert')).toBeVisible()
  await userEvent.click(await go('On the mat'))
  await vi.waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
  expect(wishes(sent)).toEqual(['harbour', 'mat'])
})

test('the buttons speak the language of the page', async () => {
  open({ locale: 'fr', world: [kept('harbour')] })
  const places = await screen.findByRole('navigation', { name: /^Où veux-tu travailler/ })
  expect(within(places).getByRole('button', { name: 'Sur le tapis' })).toBeVisible()
  expect(screen.getByRole('link', { name: 'English' })).toHaveAttribute('href', '?lang=en')
})
