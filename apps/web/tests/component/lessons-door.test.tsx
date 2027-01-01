import { render, screen, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'
import { adult } from './pages-from-school'

async function door(me: object = adult) {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address) => {
      if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
      if (address === '/api/v1/me') return Response.json(me)
      return new Response('', { status: 502 })
    }),
  )
  history.replaceState(null, '', '/')
  render(<App locale="en" />)
  return within(
    await screen.findByRole('region', { name: 'Would you like a lesson for your child?' }),
  )
}

test('leads an adult to the lessons', async () => {
  const link = await (await door()).findByRole('link', { name: 'Open the lessons' })
  expect(link).toHaveAttribute('href', '/lessons?lang=en')
})

test('tells a child who does it, without a link, and that no AI judges them', async () => {
  const shown = await door({ ...adult, acting_as: 'learner', profile: { id: 'a', alias: 'Léo' } })
  expect(await shown.findByText('An adult reads it before you.')).toBeVisible()
  expect(shown.queryByRole('link')).toBeNull()
  expect(screen.getByText(/No AI judges you/)).toBeVisible()
  expect(screen.queryByText(/No AI is used/)).toBeNull()
})
