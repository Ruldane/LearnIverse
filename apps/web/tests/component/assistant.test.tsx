import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SPACE = '019b0000-0000-7000-8000-000000000001'
const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
const CHOICE = '/api/v1/assistant'
const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
const me = {
  id: 'someone',
  acting_as: 'adult',
  workspaces: [{ id: SPACE, kind: 'family', role: 'guardian' }],
  profile: null,
}
const done = () => new Response(null, { status: 204 })
const down = () => new Response('', { status: 502 })
const chosen = (id: string | null) => () => Response.json({ profile_id: id })

type Answer = () => Response | Promise<Response>

function open(answers: { read: Answer; change?: Answer }, locale: 'en' | 'fr' = 'en') {
  const changes: string[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address, init) => {
      const path = String(address)
      if (init?.method === 'PUT' || init?.method === 'DELETE') {
        changes.push(`${init.method} ${path}`)
        return (answers.change ?? done)()
      }
      if (path === CHOICE) return answers.read()
      if (path === PROFILES) return Response.json([leo, mia])
      if (path === '/api/v1/me') return Response.json(me)
      return Response.json({ status: 'ok', signed_in: true })
    }),
  )
  render(<App locale={locale} />)
  const name = locale === 'en' ? 'Who is learning?' : 'Qui apprend\u00a0?'
  return { who: within(screen.getByRole('region', { name })), changes }
}

test('nobody is open at first, and an adult opens one child', async () => {
  const { who, changes } = open({ read: chosen(null) })
  expect(await who.findByText(/cannot read any profile/)).toBeVisible()
  expect(who.queryByText('learniverse-assistant')).toBeNull()

  await userEvent.click(who.getByRole('button', { name: 'Open to my assistants Mia' }))
  expect(changes).toEqual([`PUT ${PROFILES}/${mia.id}/assistant`])
  const address = await who.findByText(`${location.origin}/mcp`)
  const said = who.getAllByRole('status').map(({ textContent }) => textContent)
  expect(said).toContainEqual(expect.stringMatching(/Mia$/))
  expect(address).toBeVisible()
  expect(who.getByText('learniverse-assistant')).toBeVisible()
  expect(who.getByRole('button', { name: 'Stop my assistants Mia' })).toHaveFocus()
  expect(who.getByRole('button', { name: 'Open to my assistants Léo' })).toBeVisible()
})

test('closes the child who was open', async () => {
  const { who, changes } = open({ read: chosen(leo.id) }, 'fr')
  await userEvent.click(await who.findByRole('button', { name: 'Fermer à mes assistants Léo' }))
  expect(changes).toEqual([`DELETE ${CHOICE}`])
  expect(await who.findByText(/ne peuvent lire aucun profil/)).toBeVisible()
})

test('after an unclear answer, says so and shows what the server has', async () => {
  const read = vi
    .fn<Answer>()
    .mockImplementationOnce(chosen(null))
    .mockImplementationOnce(chosen(mia.id))
  const { who } = open({ read, change: down })
  await userEvent.click(await who.findByRole('button', { name: 'Open to my assistants Mia' }))
  expect(await who.findByRole('alert')).toHaveTextContent(/no clear answer/)
  expect(await who.findByRole('button', { name: 'Stop my assistants Mia' })).toBeVisible()
})

test.each<[string, Answer]>([
  ['the server is down', down],
  ['the network is cut', () => Promise.reject(new TypeError('network'))],
  ['the answer is something else', () => Response.json({ profile_id: 3 })],
])('claims nothing about the assistants when %s', async (_case, read) => {
  const { who } = open({ read })
  expect(await who.findByText(/Impossible to say what your assistants/)).toBeVisible()
  expect(who.queryByText(/cannot read any profile/)).toBeNull()
  // Closing stays possible: it is the safe side.
  expect(who.queryByRole('button', { name: /^Open to my assistants/ })).toBeNull()
  expect(who.getByRole('button', { name: 'Stop my assistants' })).toBeVisible()
})
