import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const live = () => Response.json({ status: 'ok' })
const down = () => new Response('', { status: 502 })

/** The probe gets the answers in order. Nobody is signed in. */
function server(...probe: (() => Response | Promise<Response>)[]) {
  const fetch = vi.fn<typeof globalThis.fetch>(async (address) => {
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: false })
    return (address === '/api/health/live' && probe.shift()?.()) || down()
  })
  vi.stubGlobal('fetch', fetch)
}

test('says that the server cannot be reached when the probe fails', async () => {
  server(() => Promise.reject(new TypeError('network')))
  render(<App locale="en" />)

  expect(await screen.findByText('No, it cannot be reached.')).toBeVisible()
  expect(screen.queryByText('Yes, it answers.')).toBeNull()
})

test.each([
  ['the proxy answers that the server is down', down],
  ['a page answers in place of the server', () => new Response('<!doctype html>')],
  ['the server answers something unknown', () => Response.json({ status: 'broken' })],
])('is not fooled when %s', async (_case, answer) => {
  server(answer)
  render(<App locale="en" />)

  expect(await screen.findByText('No, it cannot be reached.')).toBeVisible()
})

test('says that the server answers when the probe succeeds', async () => {
  server(live)
  render(<App locale="en" />)

  expect(await screen.findByText('Yes, it answers.')).toBeVisible()
})

test('checks again on demand and announces the new answer', async () => {
  server(down, live)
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

  expect(screen.getByText(/first maths problem/i)).toBeVisible()
  expect(screen.getByText('A lesson waits in each profile.')).toBeVisible()
  expect(screen.getByText('One worksheet on fractions, and its answer key apart.')).toBeVisible()
  expect(screen.queryByRole('link', { name: 'Open the worksheet' })).toBeNull()
  expect(screen.getAllByText('not written yet')).toHaveLength(1)
})
