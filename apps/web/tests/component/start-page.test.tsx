import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const live = () => Response.json({ status: 'ok' })

function server(...answers: (() => Response | Promise<Response>)[]) {
  const fetch = vi.fn<typeof globalThis.fetch>()
  for (const answer of answers) fetch.mockImplementationOnce(async () => answer())
  vi.stubGlobal('fetch', fetch)
  return fetch
}

test('says that the server cannot be reached when the probe fails', async () => {
  server(() => Promise.reject(new TypeError('network')))
  render(<App locale="en" />)

  expect(await screen.findByText('No, it cannot be reached.')).toBeVisible()
  expect(screen.queryByText('Yes, it answers.')).toBeNull()
})

test.each([
  ['the proxy answers that the server is down', () => new Response('', { status: 502 })],
  ['a page answers in place of the server', () => new Response('<!doctype html>')],
  ['the server answers something unknown', () => Response.json({ status: 'broken' })],
])('is not fooled when %s', async (_case, answer) => {
  server(answer)
  render(<App locale="en" />)

  expect(await screen.findByText('No, it cannot be reached.')).toBeVisible()
})

test('says that the server answers when the probe succeeds', async () => {
  const fetch = server(live)
  render(<App locale="en" />)

  expect(await screen.findByText('Yes, it answers.')).toBeVisible()
  expect(fetch.mock.calls[0]?.[0]).toBe('/api/health/live')
})

test('checks again on demand and announces the new answer', async () => {
  server(() => new Response('', { status: 502 }), live)
  render(<App locale="en" />)
  await screen.findByText('No, it cannot be reached.')

  await userEvent.click(screen.getByRole('button', { name: 'Check again' }))

  expect(await screen.findByText('Yes, it answers.')).toBeVisible()
  expect(screen.getByRole('status')).toHaveTextContent('Yes, it answers.')
})

test('shows the whole page in French and marks the document as French', async () => {
  server(live)
  render(<App locale="fr" />)

  expect(await screen.findByText('Oui, il répond.')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Français' })).toHaveAttribute('aria-current', 'true')
  expect(document.documentElement.lang).toBe('fr')
})

test('promises nothing that does not exist', async () => {
  server(live)
  render(<App locale="en" />)
  await screen.findByText('Yes, it answers.')

  expect(screen.getByText(/nothing to learn here yet/i)).toBeVisible()
  expect(screen.getAllByText('not written yet')).toHaveLength(5)
})
