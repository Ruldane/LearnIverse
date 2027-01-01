import { act, createEvent, fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import {
  chooseFiles,
  document as kept,
  drawing,
  file,
  folder,
  keep,
  LEO,
  matSays,
  open,
} from './pages-from-school'

const MB = 1_000_000
const accept = { [`POST ${LEO}`]: () => Response.json(kept('new'), { status: 201 }) }
const typeOf = (options: RequestInit | undefined) =>
  new Headers(options?.headers).get('content-type')

beforeEach(() => {
  drawing()
})

test('a page goes from the mat to the folder of one child, as it is', async () => {
  const { sent } = open(accept)
  const page = file('jpeg', 'leo-martin-page-4.jpg')
  await userEvent.upload(await chooseFiles(), page)
  expect(await screen.findByRole('img', { name: 'The page on the mat' })).toBeVisible()
  expect(screen.getByRole('region', { name: 'The mat' })).toHaveFocus()
  await userEvent.click(await keep())
  await matSays('It is kept for Léo.')
  const [post, ...others] = sent('POST')
  expect(others).toEqual([])
  expect(post?.what).toBe(`POST ${LEO}`)
  expect(post?.options.body).toBe(page)
  expect(JSON.stringify(post)).not.toContain('martin')
  expect(typeOf(post?.options)).toBe('image/jpeg')
  expect(folder().getAllByRole('listitem')).toHaveLength(1)
  expect(await chooseFiles()).toBeInTheDocument()
})

test('the first bytes say the type, not the name', async () => {
  const { sent } = open(accept)
  await userEvent.upload(await chooseFiles(), file('png', 'screen.jpg', 'image/jpeg'))
  await userEvent.click(await keep())
  await matSays(/^It is kept/)
  expect(typeOf(sent('POST')[0]?.options)).toBe('image/png')
})

test.each([
  ['a type that only the browser opens', file('other', 'a.webp', 'image/webp'), {}],
  ['a picture that is too heavy', file('jpeg', 'a', 'image/jpeg', 15 * MB + 1), {}],
  ['too many points', file('jpeg'), { width: 9000, height: 8000 }],
])('%s becomes a smaller JPEG', async (_case, page, size) => {
  const { drawn } = drawing(size)
  const { sent } = open(accept)
  await userEvent.upload(await chooseFiles(), page, { applyAccept: false })
  await userEvent.click(await keep())
  await matSays(/^It is kept/)
  expect(drawn).toHaveLength(1)
  expect(Math.max(drawn[0]?.width ?? 0, drawn[0]?.height ?? 0)).toBeLessThanOrEqual(4000)
  expect(sent('POST')[0]?.options.body).toMatchObject({ type: 'image/jpeg', size: 5 })
  expect(typeOf(sent('POST')[0]?.options)).toBe('image/jpeg')
})

test('a picture that is turned and cut is sent without what was cut', async () => {
  const { drawn } = drawing({ width: 800, height: 600 })
  open(accept)
  await userEvent.upload(await chooseFiles(), file('png'))
  const left = await screen.findByRole('slider', { name: 'Left edge' })
  fireEvent.change(left, { target: { value: '25' } })
  fireEvent.change(screen.getByRole('slider', { name: 'Bottom edge' }), { target: { value: '50' } })
  await userEvent.click(screen.getByRole('button', { name: 'Turn' }))
  // A quarter to the right: what was on the left is at the top now.
  expect(screen.getByRole('slider', { name: 'Top edge' })).toHaveValue('25')
  expect(screen.getByRole('slider', { name: 'Left edge' })).toHaveValue('50')
  await userEvent.click(await keep())
  await matSays(/^It is kept/)
  expect(drawn).toEqual([{ width: 300, height: 600, kind: 'image/png' }])
})

test('a page put aside leaves nothing: not open, and no old sentence', async () => {
  const { close } = drawing()
  open({ [`POST ${LEO}`]: () => Response.json({ code: 'no_room' }, { status: 409 }) })
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await userEvent.click(await keep())
  await matSays(/^The family has no room left/)
  expect(close).not.toHaveBeenCalled()
  await userEvent.click(screen.getByRole('button', { name: 'Put it aside' }))
  expect(await chooseFiles()).toBeInTheDocument()
  expect(close).toHaveBeenCalledOnce()
  expect(screen.queryByText(/no room left/)).toBeNull()
})

test('a telephone is asked for a JPEG, so it gives one', async () => {
  open()
  expect(await screen.findByLabelText('Take a photo')).toHaveAttribute('accept', 'image/jpeg')
  expect(await chooseFiles()).toHaveAttribute('accept', 'image/jpeg,image/png,application/pdf')
})

test.each([
  ['is never given', { works: false }],
  ['comes as another type', { writes: () => 'image/png' }],
])('a new picture that %s is said, and nothing leaves', async (_case, how) => {
  const { terminate } = drawing(how)
  const { sent } = open(accept)
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await userEvent.click(await screen.findByRole('button', { name: 'Turn' }))
  await userEvent.click(await keep())
  await matSays(/^This page cannot be changed here/)
  expect(sent('POST')).toEqual([])
  expect(terminate).toHaveBeenCalledOnce()
})

test('what a JPEG cannot leave empty becomes white, and a PNG stays as it is', async () => {
  const { drawn } = drawing()
  open(accept)
  for (const sign of ['other', 'png'] as const) {
    await userEvent.upload(await chooseFiles(), file(sign), { applyAccept: false })
    await userEvent.click(await screen.findByRole('button', { name: 'Turn' }))
    await userEvent.click(await keep())
    await chooseFiles()
  }
  expect(drawn).toMatchObject([
    { kind: 'image/jpeg', behind: 'white' },
    { kind: 'image/png', behind: undefined },
  ])
})

test('the sentence of the page before does not speak of a new page', async () => {
  open(accept)
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await userEvent.click(await keep())
  await matSays('It is kept for Léo.')
  await userEvent.upload(await chooseFiles(), file('pdf'))
  await keep()
  expect(screen.queryByText(/^It is kept for/)).toBeNull()
})

test('a picture that cannot be drawn again is said, and can still leave as it is', async () => {
  drawing({ draws: false })
  const { sent } = open(accept)
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  const turn = await screen.findByRole('button', { name: 'Turn' })
  await userEvent.click(turn)
  await userEvent.click(await keep())
  expect(await screen.findByText(/^This page cannot be changed here/)).toBeVisible()
  expect(sent('POST')).toEqual([])
  for (let quarter = 0; quarter < 3; quarter += 1) await userEvent.click(turn)
  await userEvent.click(await keep())
  await matSays(/^It is kept/)
})

test('two edges never cross, and the whole page comes back', async () => {
  open()
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  const left = await screen.findByRole('slider', { name: 'Left edge' })
  fireEvent.change(screen.getByRole('slider', { name: 'Right edge' }), { target: { value: '40' } })
  fireEvent.change(left, { target: { value: '95' } })
  expect(left).toHaveValue('30')
  await userEvent.click(screen.getByRole('button', { name: 'Whole page' }))
  expect(left).toHaveValue('0')
  expect(screen.getByRole('slider', { name: 'Right edge' })).toHaveValue('100')
})

test('one touch moves the nearest edge', async () => {
  open()
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  const picture = await screen.findByRole('img', { name: 'The page on the mat' })
  picture.getBoundingClientRect = () => new DOMRect(100, 100, 400, 200)
  fireEvent.click(picture, { clientX: 460, clientY: 200 })
  expect(screen.getByRole('slider', { name: 'Right edge' })).toHaveValue('90')
  fireEvent.click(picture, { clientX: 300, clientY: 110 })
  expect(screen.getByRole('slider', { name: 'Top edge' })).toHaveValue('5')
  expect(screen.getByRole('slider', { name: 'Left edge' })).toHaveValue('0')
})

test('a PDF is kept as it is, without tools', async () => {
  const { sent } = open(accept)
  const pdf = file('pdf', 'a.pdf', 'application/pdf')
  await userEvent.upload(await chooseFiles(), pdf)
  expect(await screen.findByText(/^This is a PDF/)).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Turn' })).toBeNull()
  await userEvent.click(await keep())
  await matSays(/^It is kept/)
  expect(sent('POST')[0]?.options.body).toBe(pdf)
})

test.each([
  ['what nobody can open', file('other'), /is not a picture or a PDF/],
  ['a damaged picture', file('jpeg'), /is not a picture or a PDF/],
  ['a PDF above 50 MB', file('pdf', 'a', '', 50 * MB + 1), /^This file is too large/],
])('%s is said before anything leaves', async (_case, page, words) => {
  drawing({ opens: false })
  const { sent } = open(accept)
  await userEvent.upload(await chooseFiles(), page, { applyAccept: false })
  expect(await screen.findByText(words)).toBeVisible()
  expect(screen.queryByRole('button', { name: /^Keep it/ })).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Put it aside' }))
  expect(await chooseFiles()).toBeInTheDocument()
  expect(sent('POST')).toEqual([])
})

test('several pages are prepared one after the other', async () => {
  const { sent } = open(accept)
  const pages = [file('jpeg', 'one'), file('png', 'two'), file('jpeg', 'three')]
  await userEvent.upload(await chooseFiles(), pages)
  expect(await screen.findByText('Pages waiting after this one: 2.')).toBeVisible()
  await userEvent.click(await keep())
  expect(await screen.findByText('Pages waiting after this one: 1.')).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Put it aside' }))
  await vi.waitFor(() => expect(screen.queryByText(/waiting/)).toBeNull())
  await userEvent.click(await keep())
  await chooseFiles()
  expect(sent('POST').map(({ options }) => options.body)).toEqual([pages[0], pages[2]])
})

test.each(['paste', 'drop'] as const)('a %s anywhere puts the page on the mat', async (gesture) => {
  open()
  await chooseFiles()
  // The page listens once its effects have run.
  await act(async () => undefined)
  const carried = { files: [file('png')], types: ['Files'] }
  const event =
    gesture === 'paste'
      ? createEvent.paste(window.document.body, { clipboardData: carried })
      : createEvent.drop(window.document.body, { dataTransfer: carried })
  act(() => void window.document.body.dispatchEvent(event))
  // Without this, the browser leaves the application and opens the file.
  expect(event.defaultPrevented).toBe(true)
  expect(await keep()).toBeEnabled()
})
