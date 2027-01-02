import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SHEET = '/api/v1/worksheets/unit_fractions'
const sheet = {
  version: 1,
  title: 'Which piece is bigger?',
  goal: 'I can compare.',
  idea: 'More parts, smaller parts.',
  example: { first: 3, second: 4, statement: '1/3 is bigger than 1/4.' },
  exercises: [
    { how: 'colour', first: 5, second: 3, statement: 'Colour.' },
    { how: 'colour', first: 6, second: 9, statement: 'Colour again.' },
    { how: 'cut', first: 2, second: 4, statement: 'Cut the strips.' },
    { how: 'think', first: 7, second: 5, statement: 'No drawing.' },
    { how: 'share', first: 3, second: 2, statement: 'Friends share pizzas.' },
  ],
  activity: 'Fold a strip.',
}

/** The server answers with the sheet of `world`, whatever was asked. */
async function open(world: string | undefined, address = '/print?lang=en&paper=a4') {
  history.replaceState(null, '', address)
  const fetch = vi.fn<typeof globalThis.fetch>(async (asked) =>
    String(asked).startsWith(`${SHEET}?`)
      ? Response.json({ ...sheet, world })
      : new Response('', { status: 503 }),
  )
  vi.stubGlobal('fetch', fetch)
  const { container } = render(<App locale={address.includes('lang=fr') ? 'fr' : 'en'} />)
  const asked = () => fetch.mock.calls.map(([one]) => String(one))
  return { page: container, asked }
}
afterEach(() => history.replaceState(null, '', '/'))

const title = () => screen.findByRole('heading', { name: sheet.title, level: 1 })
const sheets = () => within(screen.getByRole('navigation', { name: 'One sheet for each place' }))
const exercises = (page: HTMLElement) => [...page.querySelectorAll('.printed ol > li')]

test('at the harbour, each fraction has its parcel on a boat', async () => {
  const { page } = await open('harbour')
  await title()
  expect(page.querySelector('.printed')).toHaveClass('a4', 'wide')
  const boats = screen.getAllByRole('img', { name: /^A boat to load/ })
  expect(boats.map((one) => one.getAttribute('aria-label'))).toEqual([
    'A boat to load. Empty parcels: 1, 2.',
    'A boat to load. Empty parcels: 3, 4, 5.',
  ])
  expect(boats.map((one) => one.textContent)).toEqual(['12', '345'])
  // The numbers go on from one page to the next, as those of the parcels.
  const lists = screen.getAllByRole('list', { name: 'Exercises' })
  expect(lists.map((one) => one.getAttribute('start'))).toEqual([null, '3'])
  expect(exercises(page).map((one) => one.querySelectorAll('.strip').length)).toEqual([
    2, 2, 2, 0, 0,
  ])
  expect(exercises(page).map((one) => one.querySelectorAll('.lines').length)).toEqual([
    0, 0, 0, 1, 1,
  ])
  expect(page.querySelector('.to-circle, .to-finish')).toBeNull()
})

test('in the workshop, each exercise has a sentence to finish', async () => {
  const { page } = await open('workshop')
  await title()
  expect(page.querySelector('.printed')).not.toHaveClass('wide')
  expect(page.querySelector('.printed ol')).toHaveClass('thread')
  const sentences = exercises(page).map((one) => one.querySelector('.to-finish')?.textContent)
  const longer = 'The piece  is longer than the piece .'
  expect(sentences).toEqual([
    longer,
    longer,
    longer,
    longer,
    'The share  is bigger than the share .',
  ])
  expect(screen.getAllByRole('img', { name: 'a gap to fill' })).toHaveLength(10)
  expect(exercises(page).map((one) => one.querySelectorAll('.hung').length)).toEqual([
    0, 0, 0, 2, 2,
  ])
  expect(screen.getAllByText('My proof:')).toHaveLength(2)
  expect(page.querySelector('.to-circle, .paper-boat')).toBeNull()
})

test('on the mat, nothing of the two others', async () => {
  const { page } = await open('mat')
  await title()
  expect(page.querySelectorAll('.to-circle')).toHaveLength(2)
  expect(page.querySelector('.wide, .paper-boat, .thread, .to-finish')).toBeNull()
})

test.each(['mat', 'harbour', 'workshop'])('nothing is solved in advance (%s)', async (world) => {
  const { page } = await open(world)
  await title()
  expect(page.querySelectorAll('.printed li .taken')).toHaveLength(0)
  expect(exercises(page).map((one) => one.querySelectorAll('.cut').length)).toEqual([
    6, 13, 0, 0, 0,
  ])
  expect(screen.getByText(sheet.activity)).toBeVisible()
  expect(screen.getByText(/No teacher has reviewed it/)).toBeVisible()
})

test('the sheet of the child comes first, and the two others are one touch away', async () => {
  const { asked } = await open('harbour', '/print?lang=en&paper=letter')
  await title()
  expect(asked()).toEqual([`${SHEET}?locale=en&world=chosen`])
  expect(sheets().getByRole('link', { current: true })).toHaveTextContent('At the harbour')
  expect(
    sheets()
      .getAllByRole('link')
      .map((one) => [one.textContent, one.getAttribute('href')]),
  ).toEqual([
    ['On the mat', '?lang=en&paper=letter&world=mat'],
    ['At the harbour', '?lang=en&paper=letter&world=harbour'],
    ['In the workshop', '?lang=en&paper=letter&world=workshop'],
  ])
})

test('a sheet that was taken stays with another paper and another language', async () => {
  const { asked } = await open('workshop', '/print?lang=en&paper=a4&world=workshop')
  await title()
  expect(asked()).toEqual([`${SHEET}?locale=en&world=workshop`])
  const href = (name: string) => screen.getByRole('link', { name }).getAttribute('href')
  expect(href('Letter')).toBe('?lang=en&paper=letter&world=workshop')
  expect(href('Français')).toBe('?lang=fr&paper=a4&world=workshop')
})

test('a place that does not exist is not asked', async () => {
  const { asked } = await open('mat', '/print?lang=en&world=moon')
  await title()
  expect(asked()).toEqual([`${SHEET}?locale=en&world=chosen`])
  expect(screen.getByRole('link', { name: 'Français' }).getAttribute('href')).not.toContain('moon')
})

test('the PDF is the one of the sheet that is shown', async () => {
  const { asked } = await open('harbour')
  await userEvent.click(await screen.findByRole('button', { name: 'Download the PDF' }))
  expect(asked()[1]).toBe(`${SHEET}/pdf?locale=en&paper=a4&world=harbour`)
})

test('the previous server knows one sheet: it is the one of the mat', async () => {
  const { page } = await open(undefined)
  await title()
  expect(page.querySelectorAll('.to-circle')).toHaveLength(2)
  expect(sheets().getByRole('link', { current: true })).toHaveTextContent('On the mat')
})

test('a sheet that this page cannot draw is not printed', async () => {
  await open('moon')
  expect(await screen.findByText('The worksheet cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Print' })).toBeNull()
})

test('in French, the sentence and the boat speak French', async () => {
  const first = await open('workshop', '/print?lang=fr&paper=a4')
  await title()
  expect(first.page.querySelector('.to-finish')).toHaveTextContent(
    /^Le morceau est plus long que le morceau \.$/,
  )
  expect(screen.getAllByText(/^Ma preuve\s:$/)).toHaveLength(2)
})
