import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const KEY = '/api/v1/worksheets/unit_fractions/answers'
const key = {
  version: 1,
  title: 'Answer key',
  answers: [{ first: 5, second: 3, because: '1/3. Fewer parts.' }],
  activity: '1/4.',
  together: 'Compare together.',
}
const pdf = (headers: Record<string, string> = {}) =>
  new Response('%PDF-1.4', { headers: { 'content-type': 'application/pdf', ...headers } })
const named = {
  'content-disposition': 'attachment; filename="learniverse-answers-1-en-letter.pdf"',
}

const saved = vi.fn()
beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:made')
  URL.revokeObjectURL = vi.fn()
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    saved(this.href, this.download)
  })
})
afterEach(() => {
  saved.mockReset()
  history.replaceState(null, '', '/')
})

async function open(make: () => Response | Promise<Response>) {
  history.replaceState(null, '', '/print/answers?lang=en&paper=letter')
  const fetch = vi.fn<typeof globalThis.fetch>(async (asked) =>
    asked === `${KEY}?locale=en`
      ? Response.json(key)
      : asked === `${KEY}/pdf?locale=en&paper=letter`
        ? make()
        : new Response('', { status: 404 }),
  )
  vi.stubGlobal('fetch', fetch)
  render(<App locale="en" />)
  const files = () => fetch.mock.calls.filter(([asked]) => String(asked).includes('/pdf?'))
  return { button: await screen.findByRole('button', { name: 'Download the PDF' }), files }
}

test('downloads the PDF of what is shown', async () => {
  await userEvent.click((await open(() => pdf(named))).button)
  await vi.waitFor(() =>
    expect(saved).toHaveBeenCalledExactlyOnceWith(
      'blob:made',
      'learniverse-answers-1-en-letter.pdf',
    ),
  )
  expect(screen.queryByText(/cannot be made/)).toBeNull()
})

test('asks once while the PDF is being made', async () => {
  let end: (made: Response) => void = () => {}
  const { button, files } = await open(() => new Promise((resolve) => (end = resolve)))
  await userEvent.click(button)
  expect(await screen.findByText('The PDF is being made…')).toBeVisible()
  await userEvent.click(button)
  expect(files()).toHaveLength(1)
  end(pdf(named))
  await vi.waitFor(() => expect(saved).toHaveBeenCalledOnce())
  expect(screen.queryByText('The PDF is being made…')).toBeNull()
})

test.each<[string, () => Response | Promise<Response>]>([
  ['the renderer is stopped', () => Response.json({ code: 'unavailable' }, { status: 503 })],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
  ['a page answers in place of the file', () => new Response('<!doctype html>')],
])('says that the PDF cannot be made and leaves the printer when %s', async (_case, make) => {
  const { button } = await open(make)
  await userEvent.click(button)
  expect(await screen.findByText(/The PDF cannot be made now/)).toBeVisible()
  expect(saved).not.toHaveBeenCalled()
  expect(screen.getByRole('button', { name: 'Print' })).toBeEnabled()
  expect(button).toBeEnabled()
})
