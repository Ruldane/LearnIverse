import { render, screen, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'
import { adult } from './pages-from-school'

async function door(signedIn: boolean, me: object = adult) {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address) => {
      if (address === '/api/v1/auth/session') return Response.json({ signed_in: signedIn })
      if (address === '/api/v1/me') return Response.json(me)
      return new Response('', { status: 502 })
    }),
  )
  history.replaceState(null, '', '/')
  render(<App locale="en" />)
  return within(await screen.findByRole('region', { name: 'Do you have a page from school?' }))
}

test('leads an adult to the folders', async () => {
  const link = await (await door(true)).findByRole('link', { name: 'Open the folders' })
  expect(link).toHaveAttribute('href', '/library/import?lang=en')
})

test('tells a child who can do it, without a link', async () => {
  const learner = { ...adult, acting_as: 'learner', profile: { id: 'a', alias: 'Léo' } }
  const shown = await door(true, learner)
  expect(await shown.findByText('An adult keeps it for you.')).toBeVisible()
  expect(shown.queryByRole('link')).toBeNull()
})

test('offers no link to somebody signed out', async () => {
  const shown = await door(false)
  expect(await screen.findByText('Not yet.')).toBeVisible()
  expect(shown.getByText('Keep it for one child.')).toBeVisible()
  expect(shown.queryByRole('link')).toBeNull()
})
