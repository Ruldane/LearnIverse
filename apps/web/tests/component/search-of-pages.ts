import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, vi } from 'vitest'

import { document as kept, folder, LEO, open, type Reply } from './pages-from-school'

export const SEARCH = `POST ${LEO}/search`
export const PDF = { kind: 'application/pdf', width: null, height: null }

/** A page as the server tells it: its number, then its lines. */
export const page = (document_id: string, at: number, ...lines: [number, string][]) => ({
  document_id,
  page: at,
  lines: lines.map(([number, words]) => ({ line: number, text: words })),
})
export const answer = (found: object[] = [], over: object = {}) =>
  Response.json({
    found,
    more: false,
    unread: 0,
    perhaps: [],
    by_meaning: true,
    not_yet: 0,
    ...over,
  })
export const BOTH = [page('b', 2, [1, 'Une part de tarte.']), page('a', 0, [0, 'Deux parts.'])]

/** The folder of Leo with three documents, and its field. */
export async function openFolder(replies: Record<string, Reply> = {}, locale: 'en' | 'fr' = 'en') {
  const opened = open(
    { [`GET ${LEO}`]: () => Response.json([kept('a'), kept('b', PDF), kept('c')]), ...replies },
    locale,
  )
  const name = locale === 'en' ? 'Find a page' : 'Retrouver une page'
  const asked = await screen.findByRole<HTMLInputElement>('searchbox', { name })
  const search = async (words: string) => {
    await userEvent.clear(asked)
    await userEvent.type(asked, `${words}{Enter}`)
  }
  return { ...opened, asked, search }
}

export const says = (words: string | RegExp) =>
  vi.waitFor(() => expect(screen.getByRole('search')).toHaveTextContent(words))
export const documents = () =>
  folder()
    .getAllByRole('button', { name: /^Download/ })
    .map((button) => button.closest('li') as HTMLElement)
