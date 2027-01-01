import { has } from '../../../shared/api/ask'

/** A page of a document, with the lines to show. Both numbers count from 0. */
export interface FoundPage {
  document_id: string
  page: number
  lines: { line: number; text: string }[]
}

export interface Found {
  /** They hold every word. The best first. */
  found: FoundPage[]
  more: boolean
  /** Documents without a text: nobody searched them. */
  unread: number
  /** Close by their meaning, without every word. The closest first, and maybe none is useful. */
  perhaps: FoundPage[]
  /** Without it, only the words were searched. */
  by_meaning: boolean
  /** Pages whose meaning nobody has read yet. */
  not_yet: number
}

export type NotFound = 'noWords' | 'closed' | 'lost'

const LIMIT_MS = 20_000

/** The words travel in the body: an address stays in the history of the browser and in logs. */
export async function findPages(
  folder: string,
  words: string,
  leaving: AbortSignal,
): Promise<Found | NotFound> {
  try {
    const answer = await fetch(`${folder}/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ words }),
      signal: AbortSignal.any([AbortSignal.timeout(LIMIT_MS), leaving]),
    })
    const said: unknown = await answer.json()
    if (answer.ok) return isFound(said) ? said : 'lost'
    if (answer.status === 422) return 'noWords'
    return answer.status < 500 ? 'closed' : 'lost'
  } catch {
    return 'lost'
  }
}

const isFound = (said: unknown): said is Found =>
  has(said, 'more') &&
  typeof said.more === 'boolean' &&
  has(said, 'unread') &&
  typeof said.unread === 'number' &&
  has(said, 'by_meaning') &&
  typeof said.by_meaning === 'boolean' &&
  has(said, 'not_yet') &&
  typeof said.not_yet === 'number' &&
  has(said, 'found') &&
  arePages(said.found) &&
  has(said, 'perhaps') &&
  arePages(said.perhaps)

const arePages = (said: unknown) => Array.isArray(said) && (said as unknown[]).every(isPage)

const isPage = (said: unknown): said is FoundPage =>
  has(said, 'document_id') &&
  typeof said.document_id === 'string' &&
  has(said, 'page') &&
  typeof said.page === 'number' &&
  has(said, 'lines') &&
  Array.isArray(said.lines) &&
  (said.lines as unknown[]).every(
    (one) =>
      has(one, 'line') &&
      typeof one.line === 'number' &&
      has(one, 'text') &&
      typeof one.text === 'string',
  )
