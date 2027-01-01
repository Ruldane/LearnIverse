import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { document as kept, LEO, open, type Reply } from './pages-from-school'

export const READING = `${LEO}/a/reading`

export const line = (text: string, over: object = {}) => ({
  text,
  left: 0.1,
  top: 0.2,
  width: 0.5,
  height: 0.04,
  how: 'recognised',
  score: 91,
  ...over,
})

export const reading = (over: object = {}) => ({
  id: 'r',
  asked_at: '2027-01-01T09:05:00Z',
  state: 'completed',
  failure: null,
  pages: [[line('Exercise 4.'), line('What is 1/8 of 24?', { score: 38 })]],
  corrections: [],
  ...over,
})

export const correction = (text: string | null, version: string, over: object = {}) => ({
  page: 0,
  line: 1,
  text,
  version,
  ...over,
})

export const PUT = `PUT ${READING}/r/lines/0/1`
export const refused = (status: number, code: string) => Response.json({ code }, { status })

/** jsdom has no width. The list of the lines is as wide as this, in points. */
export const wide = (width: number) =>
  vi.stubGlobal(
    'ResizeObserver',
    class {
      tell: (entries: object[]) => void
      constructor(tell: (entries: object[]) => void) {
        this.tell = tell
      }
      observe = () => this.tell([{ contentRect: { width } }])
      disconnect = () => undefined
    },
  )

/** The body of a correction. */
export const body = ({ body: sent }: RequestInit) =>
  JSON.parse(String(sent)) as { text: string | null; after: string | null }

/** The folder of Léo holds one photo, and its text is opened. */
export async function openText(
  replies: Record<string, Reply> = {},
  { page = {}, locale = 'en' }: { page?: object; locale?: 'en' | 'fr' } = {},
) {
  const opened = open(
    {
      [`GET ${LEO}`]: () => Response.json([kept('a', page), kept('b')]),
      [`GET ${LEO}/a/content`]: () =>
        new Response('bytes', { headers: { 'content-type': 'image/jpeg' } }),
      [`GET ${READING}`]: () => Response.json(reading()),
      ...replies,
    },
    locale,
  )
  const name = locale === 'en' ? /^Text/ : /^Texte/
  const [button] = await screen.findAllByRole('button', { name })
  await userEvent.click(button as HTMLElement)
  return { ...opened, text: text(locale) }
}

export const text = (locale: 'en' | 'fr' = 'en') =>
  within(
    screen.getByRole('region', {
      name: locale === 'en' ? 'The text of this page' : 'Le texte de cette page',
    }),
  )
export const field = (number: number) =>
  text().findByRole<HTMLTextAreaElement>('textbox', { name: `Line ${number}` })
export const rewrite = async (number: number, words: string) => {
  await userEvent.clear(await field(number))
  if (words) await userEvent.type(await field(number), words)
}
