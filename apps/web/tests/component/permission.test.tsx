import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'

import { drawing, PERMISSIONS, type Reply } from './pages-from-school'
import { permission, permissions } from './permission-page'
import {
  correction,
  line,
  openText,
  PUT,
  READING,
  reading,
  refused,
  rewrite,
  wide,
} from './text-of-page'

const GET = `GET ${PERMISSIONS}`
const POST = `POST ${PERMISSIONS}`
const DELETE = `DELETE ${PERMISSIONS}/yes`
const WORDS = 'Exercise 4.\nWhat is 1/8 of 24?'
const json =
  (body: unknown): Reply =>
  () =>
    Response.json(body)
const slip = async () =>
  within(await screen.findByRole('region', { name: 'Permission slip for this page' }))
const yes = async () => (await slip()).findByRole('button', { name: 'Yes, this page may leave' })
const quoted = async () =>
  (await slip()).getByText((_, element) => element?.tagName === 'BLOCKQUOTE').textContent

beforeEach(() => {
  drawing()
  wide(720)
})

test('a page does not leave, and the slip says what would leave and to whom', async () => {
  const { sent } = await openText({ [GET]: json(permissions()) })
  expect(await yes()).toBeVisible()
  expect(await quoted()).toBe(WORDS)
  expect((await slip()).getByText(/^Anthropic, the company/)).toBeVisible()
  expect((await slip()).getByText('Look for names.')).toBeVisible()
  expect(sent('POST')).toEqual([])
})

test('the yes sends what is on the screen, and can be taken back', async () => {
  const { sent } = await openText({
    [GET]: json(permissions()),
    [POST]: json(permissions(permission())),
    [DELETE]: json(permissions()),
  })
  await userEvent.click(await yes())
  expect(await (await slip()).findByText('An adult said yes on January 1, 2027.')).toBeVisible()
  expect(JSON.parse(String(sent('POST')[0]?.options.body))).toEqual({
    document_id: 'a',
    reading_id: 'r',
    page: 0,
    text: WORDS,
    recipient: 'anthropic',
  })
  const place = screen.getByRole('region', { name: 'Permission slip for this page' })
  expect(place).toHaveFocus()
  await userEvent.click((await slip()).getByRole('button', { name: 'Take it back' }))
  expect(await (await slip()).findByText(/^Taken back\./)).toBeVisible()
  expect(await yes()).toBeVisible()
  expect(place).toHaveFocus()
})

test('a correction on the screen ends the yes at once, and the new words are shown', async () => {
  await openText({
    [GET]: json(permissions(permission())),
    [PUT]: json(correction('What is 1/6 of 24?', 'v1')),
  })
  await (await slip()).findByText(/^An adult said yes/)
  await rewrite(2, 'What is 1/6 of 24?{Enter}')
  expect(await (await slip()).findByText(/^This text was corrected after the yes/)).toBeVisible()
  expect(await quoted()).toBe('Exercise 4.\nWhat is 1/6 of 24?')
  expect(await yes()).toBeVisible()
})

test('a line that is left out does not leave', async () => {
  const body = reading({ corrections: [correction(null, 'v1', { line: 0 })] })
  await openText({ [GET]: json(permissions()), [`GET ${READING}`]: json(body) })
  await yes()
  expect(await quoted()).toBe('What is 1/8 of 24?')
})

test('a yes for somebody else is no longer a yes', async () => {
  await openText({ [GET]: json(permissions(permission({ ended: 'recipient' }))) })
  expect(await (await slip()).findByText(/^The yes was for somebody else/)).toBeVisible()
  expect(await yes()).toBeVisible()
})

test('a yes for another page or another reading is not for this one', async () => {
  const others = [permission({ page: 1 }), permission({ id: 'b', reading_id: 'other' })]
  await openText({ [GET]: json(permissions(...others)) })
  expect(await yes()).toBeVisible()
})

test.each([
  ['page_changed', 409, /^This is no longer the same page/],
  ['no_such_page', 404, /^This is no longer the same page/],
  ['no_room', 409, /^There is no room/],
  ['invalid_request', 422, /^There was no clear answer/],
])('a refusal says what to do: %s', async (code, status, words) => {
  await openText({ [GET]: json(permissions()), [POST]: () => refused(status, code) })
  await userEvent.click(await yes())
  expect(await (await slip()).findByText(words)).toBeVisible()
  expect(await yes()).toBeVisible()
})

test('a request without an answer leaves again once, and no more', async () => {
  const { sent } = await openText({
    [GET]: json(permissions()),
    [POST]: () => Promise.reject(new TypeError('network')),
  })
  await userEvent.click(await yes())
  expect(await (await slip()).findByText(/^There was no clear answer/)).toBeVisible()
  expect(sent('POST')).toHaveLength(2)
})

test('two clicks are one yes', async () => {
  let answer: (said: Response) => void = () => undefined
  const later = new Promise<Response>((resolve) => (answer = resolve))
  const { sent } = await openText({ [GET]: json(permissions()), [POST]: () => later })
  await userEvent.dblClick(await yes())
  expect(sent('POST')).toHaveLength(1)
  answer(Response.json(permissions(permission())))
  expect(await (await slip()).findByText(/^An adult said yes/)).toBeVisible()
})

test.each([
  {},
  { recipient: 'anthropic' },
  permissions({ id: 'yes' }),
  permissions(permission({ ended: 'x' })),
])('nothing certain is never a no nor a yes: %j', async (said) => {
  const lists: unknown[] = [said, permissions()]
  await openText({ [GET]: () => Response.json(lists.length > 1 ? lists.shift() : lists[0]) })
  expect(await (await slip()).findByText(/^We cannot tell/)).toBeVisible()
  expect((await slip()).queryByRole('button', { name: /^Yes/ })).toBeNull()
  await userEvent.click((await slip()).getByRole('button', { name: 'Look again' }))
  expect(await yes()).toBeVisible()
})

test('what was said about a page is not said about the next one', async () => {
  const pages = [[line('One.')], [line('Two.')]]
  await openText({
    [GET]: json(permissions(permission({ text: 'One.' }))),
    [DELETE]: json(permissions()),
    [`GET ${READING}`]: json(reading({ pages })),
  })
  await userEvent.click(await (await slip()).findByRole('button', { name: 'Take it back' }))
  expect(await (await slip()).findByText(/^Taken back/)).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Next page' }))
  expect(await yes()).toBeVisible()
  expect((await slip()).queryByText(/^Taken back/)).toBeNull()
})

test('each page of a document has its own slip, and a page without a word has none', async () => {
  const pages = [[line('One.')], [line('Two.')], []]
  await openText({
    [GET]: json(permissions(permission({ text: 'One.' }))),
    [`GET ${READING}`]: json(reading({ pages })),
  })
  expect(await (await slip()).findByText(/^An adult said yes/)).toBeVisible()
  const next = screen.getByRole('button', { name: 'Next page' })
  await userEvent.click(next)
  expect(await yes()).toBeVisible()
  expect(await quoted()).toBe('Two.')
  await userEvent.click(next)
  await waitFor(() => expect(screen.queryByRole('region', { name: /^Permission slip/ })).toBeNull())
})

test('the invented answer is told, and a name that is not known is shown as it is', async () => {
  const names = ['fixture', 'constructor']
  const { text } = await openText({
    [GET]: () => Response.json({ recipient: names.shift(), pages: [] }),
  })
  expect(await text.findByText(/^nobody\. Here an invented answer/)).toBeVisible()
  await userEvent.click(text.getByRole('button', { name: 'Close the text' }))
  await userEvent.click(screen.getAllByRole('button', { name: /^Text/ })[0] as HTMLElement)
  expect(await (await slip()).findByText('constructor')).toBeVisible()
})

test('the slip is in French too', async () => {
  const { text } = await openText({ [GET]: json(permissions(permission())) }, { locale: 'fr' })
  expect(await text.findByText('Un adulte a dit oui le 1 janvier 2027.')).toBeVisible()
  expect(text.getByRole('button', { name: 'Retirer mon accord' })).toBeVisible()
})
