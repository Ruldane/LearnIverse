import { ask, has } from '../../../shared/api/ask'

/** A line that a program read. Its place goes from 0 to 1 on the page as it is shown. */
export interface Line {
  text: string
  left: number
  top: number
  width: number
  height: number
  /** Out of 100, null when the document held the text. Not a chance of being right. */
  score: number | null
}

/** What an adult wrote instead of a line. Without a text, the line is left out. Both numbers count from 0. */
export interface Correction {
  page: number
  line: number
  text: string | null
  version: string
}

export type Reading = {
  id: string
  corrections: Correction[]
} & (
  | { state: 'queued' | 'running' }
  | { state: 'failed'; failure: string }
  | { state: 'completed'; pages: Line[][] }
)

const LIMIT_MS = 5_000

const readingOf = (folder: string, documentId: string) => `${folder}/${documentId}/reading`

/** The last reading, 'none' when nobody asked for one, or null when nothing certain is known. */
export async function readReading(
  folder: string,
  documentId: string,
  leaving?: AbortSignal,
): Promise<Reading | 'none' | null> {
  try {
    const signal = within(leaving)
    const answer = await fetch(readingOf(folder, documentId), { signal, cache: 'no-store' })
    const body: unknown = await answer.json()
    if (answer.ok) return isReading(body) ? body : null
    return has(body, 'code') && body.code === 'no_reading' ? 'none' : null
  } catch {
    return null
  }
}

/** Asked twice, it is the same reading. After a failure, a new one. */
export async function askReading(
  folder: string,
  documentId: string,
  leaving?: AbortSignal,
): Promise<Reading | null> {
  const body = await ask(readingOf(folder, documentId), {
    method: 'POST',
    signal: within(leaving),
  })
  return isReading(body) ? body : null
}

/** `after` is the version that the person had in front of them. */
export async function correctLine(
  folder: string,
  documentId: string,
  readingId: string,
  { page, line, text, after }: Omit<Correction, 'version'> & { after: string | null },
): Promise<Correction | 'changed' | 'closed' | 'lost'> {
  const address = `${readingOf(folder, documentId)}/${readingId}/lines/${page}/${line}`
  const body = JSON.stringify({ text, after })
  const sent = await send(address, body)
  // The same words sent again are the same correction.
  return sent === 'lost' ? send(address, body) : sent
}

async function send(address: string, body: string) {
  try {
    const answer = await fetch(address, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body,
      signal: within(),
    })
    const said: unknown = await answer.json()
    if (answer.ok) return isCorrection(said) ? said : 'lost'
    if (answer.status === 409) return 'changed'
    return answer.status < 500 ? 'closed' : 'lost'
  } catch {
    return 'lost'
  }
}

const within = (leaving?: AbortSignal) =>
  AbortSignal.any([AbortSignal.timeout(LIMIT_MS), ...(leaving ? [leaving] : [])])

const everyOne = <Item>(said: unknown, is: (one: unknown) => one is Item): said is Item[] =>
  Array.isArray(said) && said.every(is)

const isReading = (said: unknown): said is Reading =>
  has(said, 'id') &&
  typeof said.id === 'string' &&
  has(said, 'corrections') &&
  everyOne(said.corrections, isCorrection) &&
  has(said, 'state') &&
  (said.state === 'queued' ||
    said.state === 'running' ||
    (said.state === 'failed' && has(said, 'failure') && typeof said.failure === 'string') ||
    (said.state === 'completed' && has(said, 'pages') && everyOne(said.pages, isPage)))

const isPage = (said: unknown): said is Line[] => everyOne(said, isLine)

const isLine = (said: unknown): said is Line =>
  has(said, 'text') &&
  typeof said.text === 'string' &&
  has(said, 'score') &&
  (said.score === null || typeof said.score === 'number') &&
  (['left', 'top', 'width', 'height'] as const).every(
    (side) => has(said, side) && typeof said[side] === 'number',
  )

const isCorrection = (said: unknown): said is Correction =>
  has(said, 'page') &&
  typeof said.page === 'number' &&
  has(said, 'line') &&
  typeof said.line === 'number' &&
  has(said, 'text') &&
  (said.text === null || typeof said.text === 'string') &&
  has(said, 'version') &&
  typeof said.version === 'string'
