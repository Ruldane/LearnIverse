import { ask, has } from '../../../shared/api/ask'

/** Answers that are not a grade. The server refuses anything else than these and its own list. */
export const WITHOUT_GRADE = ['unknown', 'not_listed'] as const

export interface Grade {
  id: string
  jurisdiction: string
  /** Of `name`, that is written as its school system writes it. */
  language: string
  name: string
}

export interface Followed {
  follows: string
  said_on: string
  version: string
}

const ofChild = (workspaceId: string, profileId: string) =>
  `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/programs`

/** Null when there is no exact answer of the API, like `readFollowed`. */
export async function readGrades(signal: AbortSignal): Promise<Grade[] | null> {
  const body = await ask('/api/v1/grades', { signal, cache: 'no-store' })
  return Array.isArray(body) && (body as unknown[]).every(isGrade) ? (body as Grade[]) : null
}

/** Undefined when nobody answered: a doubt must not look like that. */
export async function readFollowed(
  workspaceId: string,
  profileId: string,
  signal: AbortSignal,
): Promise<Followed | null | undefined> {
  const body = await ask(ofChild(workspaceId, profileId), { signal, cache: 'no-store' })
  if (!Array.isArray(body) || !(body as unknown[]).every(isFollowed)) return null
  return (body as (Followed & { subject: string })[]).find((one) => one.subject === 'mathematics')
}

export async function writeFollowed(
  workspaceId: string,
  profileId: string,
  follows: string,
  after: string | null,
  signal: AbortSignal,
): Promise<Followed | 'changed' | 'failed'> {
  try {
    const response = await fetch(`${ofChild(workspaceId, profileId)}/mathematics`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ follows, after }),
      signal,
    })
    if (response.status === 409) return 'changed'
    const body: unknown = await response.json()
    return response.ok && isFollowed(body) ? body : 'failed'
  } catch {
    return 'failed'
  }
}

export async function eraseFollowed(workspaceId: string, profileId: string, signal: AbortSignal) {
  try {
    const address = `${ofChild(workspaceId, profileId)}/mathematics`
    return (await fetch(address, { method: 'DELETE', signal })).ok
  } catch {
    return false
  }
}

const areTexts = (said: unknown, ...keys: string[]) =>
  keys.every((key) => has(said, key) && typeof said[key] === 'string')

const isGrade = (said: unknown): said is Grade =>
  areTexts(said, 'id', 'jurisdiction', 'language', 'name')

const isFollowed = (said: unknown): said is Followed =>
  areTexts(said, 'subject', 'follows', 'version', 'said_on') &&
  !Number.isNaN(Date.parse((said as Followed).said_on))
