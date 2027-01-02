import { render, screen, within } from '@testing-library/react'
import { expect, vi } from 'vitest'

import { App } from '../../src/app/App'
import { redrawn, type Work } from '../../src/features/imports/model/drawing'

const SPACE = '019b0000-0000-7000-8000-000000000001'
export const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
export const LEO = `${PROFILES}/${leo.id}/documents`
export const MIA = `${PROFILES}/${mia.id}/documents`
export const WEB = `/api/v1/workspaces/${SPACE}/web`
export const PERMISSIONS = `${PROFILES}/${leo.id}/lesson-pages`
export const OF_MIA = `${PROFILES}/${mia.id}/lesson-pages`

export const adult = {
  id: 'someone',
  acting_as: 'adult',
  workspaces: [{ id: SPACE, kind: 'family', role: 'guardian' }],
  profile: null,
}

export const document = (id: string, over: object = {}) => ({
  id,
  kind: 'image/jpeg',
  size: 2_400_000,
  width: 3000,
  height: 4000,
  added_at: '2027-01-01T09:05:00Z',
  ...over,
})

export type Reply = (options: RequestInit) => Response | Promise<Response>

const START: Record<string, Reply> = {
  'GET /api/v1/auth/session': () => Response.json({ signed_in: true }),
  'GET /api/v1/me': () => Response.json(adult),
  [`GET ${PROFILES}`]: () => Response.json([leo, mia]),
  [`GET ${LEO}`]: () => Response.json([]),
  [`GET ${MIA}`]: () => Response.json([]),
  [`GET ${WEB}`]: () => Response.json({ opens: 'closed', changes: [] }),
  [`GET ${LEO}/imports`]: () => Response.json([]),
  [`GET ${MIA}/imports`]: () => Response.json([]),
  [`GET ${PERMISSIONS}`]: () => Response.json({ recipient: 'fixture', pages: [] }),
}

/** The page, and every request that it made: "POST /api/…". */
export function open(replies: Record<string, Reply> = {}, locale: 'en' | 'fr' = 'en') {
  const asked: { what: string; options: RequestInit }[] = []
  const all = { ...START, ...replies }
  const fetch = vi.fn<typeof globalThis.fetch>(async (address, options = {}) => {
    const what = `${options.method ?? 'GET'} ${String(address)}`
    asked.push({ what, options })
    return all[what]?.(options) ?? new Response('', { status: 502 })
  })
  vi.stubGlobal('fetch', fetch)
  history.replaceState(null, '', `/library/import?lang=${locale}`)
  render(<App locale={locale} />)
  // The addresses of the web are read beside the folder. A test that looks at them names them.
  const sent = (what: string) =>
    asked.filter(
      (one) =>
        one.what.startsWith(what) && one.what.includes('/imports') === what.includes('/imports'),
    )
  return { sent, replies: all }
}

const SIGNS = {
  jpeg: [0xff, 0xd8, 0xff, 0xe0],
  png: [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a],
  pdf: [...'%PDF-1.7'].map((letter) => letter.charCodeAt(0)),
  other: [...'RIFF0000WEBP'].map((letter) => letter.charCodeAt(0)),
}

export function file(sign: keyof typeof SIGNS, name = 'page', type = 'image/jpeg', size = 64) {
  const content = new Uint8Array(size)
  content.set(SIGNS[sign])
  return new File([content], name, { type })
}

/** jsdom draws nothing. The real drawing is tested in a browser. Here: what was asked, and its size. */
export function drawing({
  width = 800,
  height = 600,
  opens = true,
  draws = true,
  works = true,
  writes = (kind: string) => kind,
  until = Promise.resolve(),
} = {}) {
  const drawn: { width: number; height: number; kind: string; behind: unknown }[] = []
  const close = vi.fn()
  const terminate = vi.fn()
  vi.stubGlobal(
    'createImageBitmap',
    vi.fn(async () => {
      if (!opens) throw new DOMException('no picture', 'InvalidStateError')
      return { width, height, close }
    }),
  )
  const pen = () => {
    const said: Record<string, unknown> = {}
    const fillRect = () => (said.behind = said.fillStyle)
    return new Proxy(said, {
      get: (_, name) =>
        name === 'behind' ? said.behind : name === 'fillRect' ? fillRect : () => undefined,
    })
  }
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(pen() as never)
  vi.stubGlobal(
    'OffscreenCanvas',
    class {
      width = 1
      height = 1
      pen = pen()
      getContext = () => this.pen
      convertToBlob = async ({ type }: { type: string }) => {
        await until
        if (!draws) throw new DOMException('no memory', 'EncodingError')
        drawn.push({ width: this.width, height: this.height, kind: type, behind: this.pen.behind })
        return new Blob(['drawn'], { type: writes(type) })
      }
    },
  )
  // jsdom has no worker. The same work, one turn later.
  vi.stubGlobal(
    'Worker',
    class {
      onmessage: (event: { data: unknown }) => void = () => undefined
      onerror: () => void = () => undefined
      postMessage = (work: Work) =>
        void redrawn(work).then((data) => (works ? this.onmessage({ data }) : this.onerror()))
      terminate = terminate
    },
  )
  return { drawn, close, terminate }
}

export const mat = () => within(screen.getByRole('region', { name: 'The mat' }))
/** The nickname is an element of its own, so the sentence is read whole. */
export const matSays = (words: string | RegExp) =>
  vi.waitFor(() => expect(mat().getAllByRole('status')[0]).toHaveTextContent(words))
export const folder = (name = 'Léo') =>
  within(screen.getByRole('region', { name: `Kept for ${name}` }))
export const chooseFiles = () => screen.findByLabelText<HTMLInputElement>('Choose files')
export const keep = (name = 'Léo') => screen.findByRole('button', { name: `Keep it for ${name}` })
