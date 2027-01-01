import { ask, has, isDay } from '../../../shared/api/ask'

/** The same closed lists as the server: it refuses anything else. */
export const SUBJECTS = ['mathematics', 'reading', 'foreign_language', 'science'] as const
export const CHOICES = {
  pace: ['rebuild', 'steady', 'accelerate'],
  first_help: ['question', 'example', 'picture'],
  minutes: [10, 15, 20, 30],
} as const

export type Subject = (typeof SUBJECTS)[number]
export type Answers = { [Name in keyof typeof CHOICES]: (typeof CHOICES)[Name][number] }
/** What is sent: the answers, their last day if there is one, and whether they wait. */
export type Said = Answers & { until: string | null; paused: boolean }
export type Former = Answers & { replaced_on: string }
/** `counts` is the word of the server: not on pause, and the last day is not over. */
export type Brief = Said & { version: string; counts: boolean; before: Former[] }
export type Briefs = Partial<Record<Subject, Brief>>

const place = (workspaceId: string, profileId: string) =>
  `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/briefs`

/** Null when there is no exact answer of the API: what is unknown must not look empty. */
export async function readBriefs(
  workspaceId: string,
  profileId: string,
  signal: AbortSignal,
): Promise<Briefs | null> {
  const body = await ask(place(workspaceId, profileId), { signal, cache: 'no-store' })
  if (!Array.isArray(body)) return null
  const found: Briefs = {}
  for (const said of body as unknown[]) {
    const subject = SUBJECTS.find((name) => has(said, 'subject') && said.subject === name)
    if (!subject || !isBrief(said)) return null
    found[subject] = said
  }
  return found
}

export async function writeBrief(
  workspaceId: string,
  profileId: string,
  subject: Subject,
  said: Said,
  after: string | null,
  signal: AbortSignal,
): Promise<Brief | 'changed' | 'failed'> {
  try {
    const response = await fetch(`${place(workspaceId, profileId)}/${subject}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...said, after }),
      signal,
    })
    if (response.status === 409) return 'changed'
    const body: unknown = await response.json()
    return response.ok && isBrief(body) ? body : 'failed'
  } catch {
    return 'failed'
  }
}

export async function eraseBrief(
  workspaceId: string,
  profileId: string,
  subject: Subject,
  signal: AbortSignal,
): Promise<boolean> {
  try {
    const address = `${place(workspaceId, profileId)}/${subject}`
    return (await fetch(address, { method: 'DELETE', signal })).ok
  } catch {
    return false
  }
}

const isBrief = (said: unknown): said is Brief =>
  answered(said) &&
  has(said, 'version') &&
  typeof said.version === 'string' &&
  has(said, 'until') &&
  (said.until === null || isDay(said.until)) &&
  has(said, 'paused') &&
  typeof said.paused === 'boolean' &&
  has(said, 'counts') &&
  typeof said.counts === 'boolean' &&
  has(said, 'before') &&
  Array.isArray(said.before) &&
  said.before.every(
    (one: unknown) => answered(one) && has(one, 'replaced_on') && isDay(one.replaced_on),
  )

const answered = (said: unknown) =>
  Object.entries(CHOICES).every(
    ([name, choices]) => has(said, name) && (choices as readonly unknown[]).includes(said[name]),
  )
