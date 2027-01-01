import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { App } from '../../src/app/App'
import { adult, OF_MIA, PERMISSIONS, PROFILES, type Reply } from './pages-from-school'

const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
export const LEO = `${PROFILES}/${leo.id}/lesson-draft`
export const MIA = `${PROFILES}/${mia.id}/lesson-draft`
export const ID = '019b0000-0000-7000-8000-0000000000d1'
export const DECISION = `PUT ${LEO}/${ID}/decision`

const solved = (first: number, second: number, scene = 'strips') => ({
  scene,
  first,
  second,
  statement: `Comparer 1/${first} et 1/${second}.`,
  longer: first < second ? 'first' : 'second',
})
export const LESSON = {
  objective: 'Dire quelle part est la plus grande.',
  explanations: [
    {
      text: 'Plus de parts, des parts plus petites.',
      rests_on: ['Le fait que nous avons écrit.'],
      pages: [],
    },
    { text: 'Regarde une seule part.', rests_on: [], pages: [] },
  ],
  example: solved(5, 11),
  parts: [[solved(3, 6), solved(8, 4)], [solved(6, 2, 'pizzas')]],
}
export const draft = (over: object = {}) => ({
  id: ID,
  language: 'fr',
  asked_at: '2027-01-01T09:05:00Z',
  state: 'completed',
  failure: null,
  decision: null,
  invented: false,
  pages: 0,
  lesson: LESSON,
  ...over,
})
export const waiting = (state = 'queued') => draft({ state, invented: null, lesson: null })
export const failed = (failure: string) =>
  draft({ state: 'failed', failure, invented: null, lesson: null })

export const says =
  (body: unknown, status = 200): Reply =>
  () =>
    Response.json(body, { status })
export const NO_PAGE = { recipient: 'fixture', pages: [] }
export const none = says({ code: 'no_draft' }, 404)
export const cut: Reply = () => Promise.reject(new TypeError('network'))

/** Each list is played in order, and its last reply stays. */
export function open(
  replies: Record<string, Reply[]>,
  over: { me?: object; children?: object[] } = {},
) {
  const lists: Record<string, Reply[]> = {
    'GET /api/v1/auth/session': [says({ signed_in: true })],
    'GET /api/v1/me': [says(over.me ?? adult)],
    [`GET ${PROFILES}`]: [says(over.children ?? [leo, mia])],
    [`GET ${LEO}`]: [none],
    [`GET ${MIA}`]: [none],
    [`GET ${PERMISSIONS}`]: [says(NO_PAGE)],
    [`GET ${OF_MIA}`]: [says(NO_PAGE)],
    ...replies,
  }
  const asked: { what: string; body: unknown }[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address, options = {}) => {
      const what = `${options.method ?? 'GET'} ${String(address)}`
      asked.push({ what, body: options.body ? JSON.parse(options.body as string) : null })
      const list = lists[what]
      const reply = list && list.length > 1 ? list.shift() : list?.[0]
      return reply ? reply(options) : new Response('', { status: 502 })
    }),
  )
  history.replaceState(null, '', '/lessons')
  render(<App locale="en" />)
  return {
    sent: (what: string) => asked.filter((one) => one.what === what).map(({ body }) => body),
  }
}

export const press = async (name: string | RegExp) =>
  userEvent.click(await screen.findByRole('button', { name }))
export const copy = async () => within(await screen.findByRole('article'))
