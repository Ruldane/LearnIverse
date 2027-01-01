import { fireEvent, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import { drawing, LEO, mat, type Reply } from './pages-from-school'
import {
  body,
  correction,
  field,
  line,
  openText,
  PUT,
  READING,
  reading,
  refused,
  rewrite,
  text,
  wide,
} from './text-of-page'

beforeEach(() => {
  drawing()
  wide(720)
})

const row = (number: number) => within(text().getAllByRole('listitem')[number - 1] as HTMLElement)
const kept: Reply = (options) => Response.json(correction(body(options).text, 'v1'))
const never = () => new Promise<Response>(() => undefined)

test('Enter keeps a line and goes to the next one', async () => {
  const { sent } = await openText({
    [PUT.replace('/0/1', '/0/0')]: (options) =>
      Response.json(correction(body(options).text, 'v1', { line: 0 })),
  })
  await rewrite(1, 'Exercise 5.{Enter}')
  expect(await field(2)).toHaveFocus()
  expect(await row(1).findByText('Kept.')).toBeVisible()
  expect(await field(1)).toHaveValue('Exercise 5.')
  expect(row(1).getByText('Corrected.')).toBeVisible()
  expect(sent('PUT').map(({ options }) => body(options))).toEqual([
    { text: 'Exercise 5.', after: null },
  ])
})

test('Enter never makes a second line, and the one that ends an accent keeps nothing', async () => {
  const { sent } = await openText()
  const first = await field(1)
  first.focus()
  expect(fireEvent.keyDown(first, { key: 'Enter', isComposing: true })).toBe(true)
  expect(first).toHaveFocus()
  expect(fireEvent.keyDown(first, { key: 'Enter' })).toBe(false)
  expect(await field(2)).toHaveFocus()
  expect(sent('PUT')).toEqual([])
})

test('two corrected lines both stay', async () => {
  await openText({
    [PUT]: kept,
    [PUT.replace('/0/1', '/0/0')]: (options) =>
      Response.json(correction(body(options).text, 'v1', { line: 0 })),
  })
  await rewrite(1, 'Exercise 5.{Enter}')
  await row(1).findByText('Kept.')
  await rewrite(2, 'What is 1/6?{Enter}')
  await row(2).findByText('Kept.')
  expect(await field(1)).toHaveValue('Exercise 5.')
  expect(await field(2)).toHaveValue('What is 1/6?')
})

test('a line that did not change is not sent', async () => {
  const { sent } = await openText()
  await userEvent.click(await field(1))
  await userEvent.type(await field(2), 'x{Backspace} {Enter}')
  await userEvent.tab()
  expect(sent('PUT')).toEqual([])
  expect(await field(2)).toHaveValue('What is 1/8 of 24?')
})

test('shows what the server kept, and sends the version after it', async () => {
  let version = 0
  const { sent } = await openText({
    [PUT]: (options) =>
      Response.json(
        correction(body(options).text?.replace(/ +/g, ' ') ?? null, `v${(version += 1)}`),
      ),
  })
  await rewrite(2, 'What  is 1/6?{Enter}')
  await vi.waitFor(async () => expect(await field(2)).toHaveValue('What is 1/6?'))
  await rewrite(2, 'What is 1/3?{Enter}')
  await vi.waitFor(() => expect(sent('PUT')).toHaveLength(2))
  expect(body(sent('PUT')[1]?.options ?? {})).toEqual({ text: 'What is 1/3?', after: 'v1' })
})

test('an empty line is left out, then put back', async () => {
  const { sent } = await openText({ [PUT]: kept })
  await rewrite(2, '')
  await userEvent.tab()
  expect(await row(2).findByText('This line is left out.')).toBeVisible()
  await userEvent.click(row(2).getByRole('button', { name: /^Put back/ }))
  await vi.waitFor(async () => expect(await field(2)).toHaveValue('What is 1/8 of 24?'))
  expect(row(2).queryByText('This line is left out.')).toBeNull()
  expect(row(2).queryByText('Corrected.')).toBeNull()
  expect(row(2).queryByRole('button')).toBeNull()
  expect(sent('PUT').map(({ options }) => body(options))).toEqual([
    { text: null, after: null },
    { text: 'What is 1/8 of 24?', after: 'v1' },
  ])
})

test('putting back forgets what is being typed, and sends nothing else', async () => {
  const { sent } = await openText({
    [PUT]: kept,
    [`GET ${READING}`]: () =>
      Response.json(reading({ corrections: [correction('What is 1/6?', 'v0')] })),
  })
  expect(await field(2)).toHaveValue('What is 1/6?')
  await userEvent.type(await field(2), ' hm')
  await userEvent.click(row(2).getByRole('button', { name: /^Put back/ }))
  await vi.waitFor(async () => expect(await field(2)).toHaveValue('What is 1/8 of 24?'))
  expect(sent('PUT').map(({ options }) => body(options))).toEqual([
    { text: 'What is 1/8 of 24?', after: 'v0' },
  ])
})

const TOGETHER: Record<string, Reply> = { [PUT]: () => refused(409, 'line_changed') }
async function conflict(theirs: string | null = 'What is 1/6 of 24?') {
  const opened = await openText(TOGETHER)
  await rewrite(2, 'What is 1/3 of 24?')
  opened.replies[`GET ${READING}`] = () =>
    Response.json(reading({ corrections: [correction(theirs, 'v7')] }))
  await userEvent.tab()
  expect(await row(2).findByText(/^Another adult changed this line/)).toBeVisible()
  return opened
}

test('the second adult sees both texts, and nothing leaves before a choice', async () => {
  const { sent } = await conflict()
  expect(row(2).getByText('What is 1/6 of 24?')).toBeVisible()
  expect(await field(2)).toHaveValue('What is 1/3 of 24?')
  await userEvent.type(await field(2), '!{Enter}')
  await userEvent.click(await field(1))
  expect(sent('PUT')).toHaveLength(1)
  expect(row(2).getByText(/^Another adult changed this line/)).toBeVisible()
})

test('the second adult keeps theirs, knowing what it replaces', async () => {
  const { sent, replies } = await conflict()
  replies[PUT] = kept
  await userEvent.click(row(2).getByRole('button', { name: /^Keep mine/ }))
  expect(await row(2).findByText('Kept.')).toBeVisible()
  expect(body(sent('PUT')[1]?.options ?? {})).toEqual({ text: 'What is 1/3 of 24?', after: 'v7' })
  expect(row(2).queryByText(/^Another adult/)).toBeNull()
})

test('the second adult takes the line of the first one', async () => {
  const { sent } = await conflict()
  await userEvent.click(row(2).getByRole('button', { name: /^Take the other/ }))
  expect(await field(2)).toHaveValue('What is 1/6 of 24?')
  expect(await field(2)).toHaveFocus()
  expect(row(2).queryByText(/^Another adult/)).toBeNull()
  expect(sent('PUT')).toHaveLength(1)
})

test('a line that the other one left out is said in words', async () => {
  await conflict(null)
  expect(row(2).getByText('The other adult left this line out.')).toBeVisible()
})

test.each<[string, Reply, RegExp]>([
  ['the server is down', () => new Response('', { status: 502 }), /^There was no clear answer/],
  ['the network is cut', () => Promise.reject(new TypeError('net')), /^There was no clear answer/],
  ['another thing answers', () => Response.json({ ok: true }), /^There was no clear answer/],
  ['the person is signed out', () => refused(401, 'not_signed_in'), /^This line cannot be kept/],
  ['the page was erased', () => refused(404, 'no_such_line'), /^This line cannot be kept/],
])('what was written stays when %s', async (_case, reply, words) => {
  const { replies } = await openText({ [PUT]: reply })
  await rewrite(2, 'What is 1/6?{Enter}')
  expect(await row(2).findByText(words)).toBeVisible()
  expect(row(2).queryByText('Kept.')).toBeNull()
  expect(await field(2)).toHaveValue('What is 1/6?')
  replies[PUT] = kept
  await userEvent.click(row(2).getByRole('button', { name: /^Try again/ }))
  expect(await row(2).findByText('Kept.')).toBeVisible()
})

test('a change whose answer was lost is sent once more by itself', async () => {
  let times = 0
  const { sent } = await openText({
    [PUT]: (options) => ((times += 1) === 1 ? Promise.reject(new TypeError('net')) : kept(options)),
  })
  await rewrite(2, 'What is 1/6?{Enter}')
  expect(await row(2).findByText('Kept.')).toBeVisible()
  const [first, second] = sent('PUT').map(({ options }) => options.body)
  expect(second).toBe(first)
})

test('a conflict without the line of the other one is not guessed', async () => {
  const { replies } = await openText(TOGETHER)
  replies[`GET ${READING}`] = () => new Response('', { status: 502 })
  await rewrite(2, 'What is 1/6?{Enter}')
  expect(await row(2).findByText(/^There was no clear answer/)).toBeVisible()
  expect(row(2).queryByText(/^Another adult/)).toBeNull()
})

test('closing waits for the line that is leaving', async () => {
  let answer: (response: Response) => void = () => undefined
  await openText({ [PUT]: () => new Promise((resolve) => (answer = resolve)) })
  await rewrite(2, 'What is 1/6?')
  await userEvent.click(text().getByRole('button', { name: 'Close the text' }))
  expect(await field(2)).toHaveAttribute('readonly')
  answer(Response.json(correction('What is 1/6?', 'v1')))
  await vi.waitFor(() => expect(mat().getByText('Put a page here')).toBeVisible())
})

test.each(['Close the text', 'Mia', 'Text'])(
  'a line that is not kept is not lost by "%s"',
  async (way) => {
    await openText({
      [PUT]: () => refused(401, 'not_signed_in'),
      [`GET ${LEO}/b/reading`]: never,
    })
    const leave = () =>
      userEvent.click(
        way === 'Mia'
          ? screen.getByRole('radio', { name: way })
          : (screen.getAllByRole('button', { name: new RegExp(`^${way}`) }).at(-1) as HTMLElement),
      )
    await rewrite(2, 'What is 1/6?')
    await leave()
    expect(await text().findByText(/^A line is not kept yet/)).toBeVisible()
    expect(await field(2)).toHaveValue('What is 1/6?')
    // The warning was about other words.
    await rewrite(2, 'What is 1/3?')
    await leave()
    expect(await text().findByText(/^A line is not kept yet/)).toBeVisible()
    await leave()
    await vi.waitFor(() => expect(screen.queryByDisplayValue('What is 1/3?')).toBeNull())
  },
)

test('the browser asks before it leaves a line that is not kept', async () => {
  const { replies } = await openText({ [PUT]: () => refused(401, 'not_signed_in') })
  const leaves = () => dispatchEvent(new Event('beforeunload', { cancelable: true }))
  expect(leaves()).toBe(true)
  await rewrite(2, 'What is 1/6?{Enter}')
  await row(2).findByText(/^This line cannot be kept/)
  expect(leaves()).toBe(false)
  replies[PUT] = kept
  await userEvent.click(row(2).getByRole('button', { name: /^Try again/ }))
  await row(2).findByText('Kept.')
  expect(leaves()).toBe(true)
})

test('another page does not open over a line that is not kept', async () => {
  const pages = [reading().pages[0], [line('Second page'), line('Its end')]]
  await openText({
    [`GET ${READING}`]: () =>
      Response.json(reading({ pages, corrections: [correction('The end', 'v3', { page: 1 })] })),
    [PUT]: () => refused(401, 'not_signed_in'),
  })
  // What was corrected on the second page is not on the first one.
  expect(await field(2)).toHaveValue('What is 1/8 of 24?')
  await rewrite(2, 'What is 1/6?')
  const turn = () => userEvent.click(text().getByRole('button', { name: 'Next page' }))
  await turn()
  expect(await text().findByText(/^A line is not kept yet/)).toBeVisible()
  expect(text().getByText('Page 1 of 2')).toBeVisible()
  await turn()
  expect(await field(2)).toHaveValue('The end')
})
