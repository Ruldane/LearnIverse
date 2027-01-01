import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import { chooseFiles, drawing, file, folder, LEO, mat, MIA, type Reply } from './pages-from-school'
import { field, line, openText, READING, reading, refused, text, wide } from './text-of-page'

beforeEach(() => {
  drawing()
  wide(720)
})

test('shows each line under its own strip of the page', async () => {
  const { sent } = await openText()
  expect(await field(1)).toHaveValue('Exercise 4.')
  expect(await field(2)).toHaveValue('What is 1/8 of 24?')
  const lines = text().getAllByRole('listitem')
  expect(
    within(lines[0] as HTMLElement).getByRole('img', { name: 'Line 1 on the page' }),
  ).toBeVisible()
  expect(lines[0]).not.toHaveTextContent('Hard to read')
  expect(lines[1]).toHaveTextContent('Hard to read')
  expect(text().getByText(/^Photo$/)).toBeVisible()
  expect(text().getByText(/A mistake can look right/)).toBeVisible()
  expect(sent('POST')).toEqual([])
  expect(sent('PUT')).toEqual([])
})

test('cuts the strip around the line, and never out of the page', async () => {
  const strips = vi.spyOn(HTMLCanvasElement.prototype, 'width', 'set')
  const heights = vi.spyOn(HTMLCanvasElement.prototype, 'height', 'set')
  await openText({
    [`GET ${READING}`]: () =>
      Response.json(
        reading({
          pages: [[line('a'), line('b', { left: 0, top: 0, width: 1, height: 0.1 })]],
        }),
      ),
  })
  await text().findByRole('img', { name: 'Line 2 on the page' })
  // 800 by 600: half of the width and two margins, a 25th of the height and two margins.
  expect(strips.mock.calls.slice(-2)).toEqual([[419], [800]])
  expect(heights.mock.calls.slice(-2)).toEqual([[43], [84]])
})

test('folds a strip that is too long for the screen, without losing a letter', async () => {
  wide(200)
  const widths = vi.spyOn(HTMLCanvasElement.prototype, 'width', 'set')
  await openText()
  const strip = await text().findByRole('img', { name: 'Line 2 on the page' })
  // 419 points for 43: forty points high, it needs 388. Two halves, and the edge of each one again in the other.
  expect(strip.querySelectorAll('canvas')).toHaveLength(2)
  const [first, second] = widths.mock.calls.slice(-2).map(([width]) => Number(width))
  expect(first).toBe(second)
  expect((first ?? 0) + (second ?? 0)).toBeGreaterThan(419 + 20)
})

test('asks for the text once, and waits for it', async () => {
  let state = 'none'
  const { sent, replies } = await openText({
    [`GET ${READING}`]: () =>
      state === 'none'
        ? refused(404, 'no_reading')
        : Response.json(reading({ state, pages: null })),
    [`POST ${READING}`]: () => {
      state = 'queued'
      return Response.json(reading({ state, pages: null }), { status: 202 })
    },
  })
  expect(await text().findByText(/^The page is being read/)).toBeVisible()
  expect(text().queryByRole('textbox')).toBeNull()
  state = 'running'
  await vi.waitFor(() => expect(sent(`GET ${READING}`).length).toBeGreaterThan(1), {
    timeout: 3000,
  })
  replies[`GET ${READING}`] = () => Response.json(reading())
  await vi.waitFor(async () => expect(await field(1)).toBeVisible(), { timeout: 4000 })
  expect(text().queryByText(/^The page is being read/)).toBeNull()
  expect(sent('POST')).toHaveLength(1)
  const asked = sent(`GET ${READING}`).length
  await new Promise((resolve) => setTimeout(resolve, 1500))
  expect(sent(`GET ${READING}`)).toHaveLength(asked)
}, 12_000)

test('asks nothing more about a text that is over', async () => {
  const { sent } = await openText()
  await field(1)
  await new Promise((resolve) => setTimeout(resolve, 1500))
  expect(sent(`GET ${READING}`)).toHaveLength(1)
})

test('stops asking when it is closed', async () => {
  const { sent } = await openText({
    [`GET ${READING}`]: () => Response.json(reading({ state: 'running', pages: null })),
  })
  await text().findByText(/^The page is being read/)
  await userEvent.click(text().getByRole('button', { name: 'Close the text' }))
  const asked = sent(`GET ${READING}`).length
  await new Promise((resolve) => setTimeout(resolve, 1500))
  expect(sent(`GET ${READING}`)).toHaveLength(asked)
})

test.each([
  ['locked', /has a password/, false],
  ['too_many_pages', /more than 150 pages/, false],
  ['too_slow', /too long to read/, false],
  ['unreadable', /cannot be opened/, false],
  ['document_gone', /Load the page again/, false],
  ['unavailable', /did not work/, true],
  ['worker_lost', /did not work/, true],
  ['something_new', /did not work/, true],
])('says why there is no text: %s', async (failure, words, again) => {
  const { sent, replies } = await openText({
    [`GET ${READING}`]: () => Response.json(reading({ state: 'failed', failure, pages: null })),
    [`POST ${READING}`]: () => Response.json(reading({ id: 's' }), { status: 202 }),
  })
  expect(await text().findByText(words)).toBeVisible()
  expect(sent('POST')).toEqual([])
  const button = text().queryByRole('button', { name: 'Try again' })
  if (!again) return expect(button).toBeNull()
  replies[`GET ${READING}`] = () => Response.json(reading({ id: 's' }))
  await userEvent.click(button as HTMLElement)
  expect(await field(1)).toBeVisible()
  expect(sent('POST')).toHaveLength(1)
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', () => Promise.reject(new TypeError('net'))],
  ['the document was erased', () => refused(404, 'no_such_profile')],
  ['a line has no place', () => Response.json(reading({ pages: [[line('a', { left: null })]] }))],
  ['a line has no text', () => Response.json(reading({ pages: [[line('a', { text: 1 })]] }))],
  [
    'a correction has no version',
    () => Response.json(reading({ corrections: [{ page: 0, line: 0 }] })),
  ],
  ['it is over without pages', () => Response.json(reading({ pages: null }))],
])('never shows an empty text when %s', async (_case, reply) => {
  const { replies, sent } = await openText({ [`GET ${READING}`]: reply })
  expect(await text().findByText(/^The text cannot be shown now/)).toBeVisible()
  expect(text().queryByText(/Nothing was read/)).toBeNull()
  expect(sent('POST')).toEqual([])
  replies[`GET ${READING}`] = () => Response.json(reading())
  await userEvent.click(text().getByRole('button', { name: 'Try again' }))
  expect(await field(1)).toBeVisible()
  expect(sent('POST')).toEqual([])
})

test('a page without a word says so', async () => {
  await openText({ [`GET ${READING}`]: () => Response.json(reading({ pages: [[]] })) })
  expect(await text().findByText(/^Nothing was read on this page/)).toBeVisible()
})

const PAPER = { page: { kind: 'application/pdf', width: null, height: null } }
const twoPages = () =>
  Response.json(
    reading({
      pages: [[line('First', { how: 'written', score: null })], [line('Second')]],
    }),
  )
const picture = () => new Response('bytes', { headers: { 'content-type': 'image/jpeg' } })

test('a PDF is read page after page, each one under its own picture', async () => {
  let answer: (response: Response) => void = () => undefined
  const { sent } = await openText(
    {
      [`GET ${READING}`]: twoPages,
      [`GET ${READING}/r/pages/0/picture`]: picture,
      [`GET ${READING}/r/pages/1/picture`]: () => new Promise((resolve) => (answer = resolve)),
    },
    PAPER,
  )
  expect(await text().findByText('Page 1 of 2')).toBeVisible()
  expect(await text().findByRole('img', { name: 'Line 1 on the page' })).toBeVisible()
  expect(text().getByText(/^Under each strip of the page/)).toBeVisible()
  // The file itself is only downloaded.
  expect(sent(`GET ${LEO}/a/content`)).toEqual([])
  expect(text().getByRole('button', { name: 'Page before' })).toBeDisabled()
  await userEvent.click(text().getByRole('button', { name: 'Next page' }))
  expect(await field(1)).toHaveValue('Second')
  // The strip of the first page is never above the words of the second one.
  expect(text().queryByRole('img')).toBeNull()
  answer(picture())
  expect(await text().findByRole('img', { name: 'Line 1 on the page' })).toBeVisible()
  expect(text().getByText('Page 2 of 2')).toBeVisible()
  expect(text().getByRole('button', { name: 'Next page' })).toBeDisabled()
})

test.each<[string, Reply, RegExp]>([
  ['was not drawn', () => refused(404, 'no_picture'), /^There is no picture of this page/],
  ['does not come', () => new Response('', { status: 502 }), /^This page cannot be opened now/],
  ['is another thing', () => Response.json({}), /^This page cannot be opened now/],
  ['belongs to nobody', () => refused(404, 'no_such_profile'), /^This page cannot be opened now/],
])('the text of a PDF stays when its picture %s', async (_case, reply, words) => {
  await openText(
    { [`GET ${READING}`]: twoPages, [`GET ${READING}/r/pages/0/picture`]: reply },
    PAPER,
  )
  expect(await field(1)).toHaveValue('First')
  expect(await text().findByText(words)).toBeVisible()
  expect(text().queryByRole('img')).toBeNull()
  expect(text().queryByText(/strip/)).toBeNull()
})

test('the text stays when the picture cannot be opened', async () => {
  await openText({ [`GET ${LEO}/a/content`]: () => new Response('', { status: 502 }) })
  expect(await field(1)).toBeVisible()
  expect(await text().findByText(/^This page cannot be opened now/)).toBeVisible()
  expect(text().queryByRole('img')).toBeNull()
})

test('closes the picture with the text, even one that comes late', async () => {
  const { close } = drawing()
  let answer: (response: Response) => void = () => undefined
  const { replies } = await openText()
  await text().findByRole('img', { name: 'Line 1 on the page' })
  const shut = () => userEvent.click(text().getByRole('button', { name: 'Close the text' }))
  await shut()
  expect(close).toHaveBeenCalledTimes(1)
  replies[`GET ${LEO}/a/content`] = () => new Promise((resolve) => (answer = resolve))
  await userEvent.click(folder().getAllByRole('button', { name: /^Text/ })[0] as HTMLElement)
  await field(1)
  await shut()
  answer(new Response('bytes', { headers: { 'content-type': 'image/jpeg' } }))
  await vi.waitFor(() => expect(close).toHaveBeenCalledTimes(2))
})

test('from one text to another, the keyboard goes to the new one', async () => {
  await openText({ [`GET ${LEO}/b/reading`]: () => Response.json(reading()) })
  await field(1)
  await userEvent.click(folder().getAllByRole('button', { name: /^Text/ })[1] as HTMLElement)
  expect(await field(1)).toBeVisible()
  expect(screen.getByRole('region', { name: 'The text of this page' })).toHaveFocus()
})

test('takes the place of the mat, and the page that waits there stays', async () => {
  await openText()
  await userEvent.click(text().getByRole('button', { name: 'Close the text' }))
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  expect(await mat().findByRole('img')).toBeVisible()
  const [button] = folder().getAllByRole('button', { name: /^Text/ })
  await userEvent.click(button as HTMLElement)
  expect(screen.queryByRole('region', { name: 'The mat' })).toBeNull()
  expect(screen.getByRole('region', { name: 'The text of this page' })).toHaveFocus()
  expect(text().getByText('Pages waiting on the mat: 1.')).toBeVisible()
  await userEvent.click(text().getByRole('button', { name: 'Close the text' }))
  expect(mat().getByRole('img')).toBeVisible()
  expect(button).toHaveFocus()
})

test('closes with the page that is erased, and with the child', async () => {
  const { replies } = await openText({
    [`DELETE ${LEO}/a`]: () => new Response(null, { status: 204 }),
    [`GET ${LEO}/b/reading`]: () => Response.json(reading()),
    [`GET ${LEO}/b/content`]: () =>
      new Response('bytes', { headers: { 'content-type': 'image/jpeg' } }),
  })
  await field(1)
  await userEvent.click(folder().getAllByRole('button', { name: /^Erase/ })[0] as HTMLElement)
  await userEvent.click(folder().getByRole('button', { name: 'Yes, erase it' }))
  await vi.waitFor(() => expect(mat().getByText('Put a page here')).toBeVisible())
  await userEvent.click(folder().getByRole('button', { name: /^Text/ }))
  await field(1)
  replies[`GET ${MIA}`] = () => Response.json([])
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  expect(mat().getByText('Put a page here')).toBeVisible()
  await userEvent.click(screen.getByRole('radio', { name: 'Léo' }))
  expect(mat().getByText('Put a page here')).toBeVisible()
})

test('speaks French', async () => {
  const { text: shown } = await openText({}, { locale: 'fr' })
  expect(await shown.findByRole('textbox', { name: 'Ligne 1' })).toBeVisible()
  expect(shown.getByText(/Une erreur peut avoir l’air juste/)).toBeVisible()
})
