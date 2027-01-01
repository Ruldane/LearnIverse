import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { App } from '../../src/app/App'

const SPACE = '019b0000-0000-7000-8000-000000000001'
export const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
export const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
export const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
export const LEO = `${PROFILES}/${leo.id}/briefs`
export const MIA = `${PROFILES}/${mia.id}/briefs`
const me = {
  id: 'someone',
  acting_as: 'adult',
  workspaces: [{ id: SPACE, kind: 'family', role: 'guardian' }],
  profile: null,
}
export const challenge = {
  subject: 'mathematics',
  version: '019b0000-0000-7000-8000-0000000000f1',
  pace: 'accelerate',
  first_help: 'question',
  minutes: 15,
  until: null as string | null,
  paused: false,
  counts: true,
  before: [] as unknown[],
}
export const repair = {
  ...challenge,
  version: '019b0000-0000-7000-8000-0000000000f2',
  pace: 'rebuild',
  minutes: 10,
}

type Answer = () => Response | Promise<Response>
export const said = (...briefs: unknown[]) => Response.json(briefs)

/** Each address answers the given responses in order, then the last one again. */
export function open(
  answers: Record<string, Answer[]>,
  { profiles = [leo, mia], locale = 'en' as 'en' | 'fr' } = {},
) {
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, init) => {
    if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
    if (address === '/api/v1/me') return Response.json(me)
    if (address === PROFILES) return Response.json(profiles)
    if (address === '/api/v1/assistant') return Response.json({ profile_id: null })
    const left = answers[`${init?.method ?? 'GET'} ${address as string}`]
    const next = left && left.length > 1 ? left.shift() : left?.[0]
    if (next) return next()
    return Response.json({ status: 'ok' })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App locale={locale} />)
  return (method: string) =>
    fetch.mock.calls
      .filter(([, init]) => init?.method === method)
      .map(([address, init]) => [
        address,
        init?.body ? (JSON.parse(init.body as string) as unknown) : null,
      ])
}

export const form = async (name = 'How should a lesson start?') =>
  within(await screen.findByRole('region', { name }))
export type Form = Awaited<ReturnType<typeof form>>
export const pick = (inside: Form, label: string, option: string) =>
  userEvent.selectOptions(inside.getByRole('combobox', { name: label }), option)
