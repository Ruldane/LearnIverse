import { ask, has, isDay } from '../../../shared/api/ask'

/** What an adult allows a child. Trying: the sound stays in the page. Answering: it also goes to be understood. */
export type Allows = 'nothing' | 'trying' | 'answering'

export interface Choice {
  allows: Allows
  /** Who said it last. Missing when nobody said anything. */
  last: { by_me: boolean; at: string } | null
}

/** Why nothing was done. `lost` means that nobody knows. */
export type NotDone = 'closed' | 'lost'

const LIMIT_MS = 5_000
const CLOSED = ['not_signed_in', 'adult_only', 'no_such_profile']

const space = (workspaceId: string) => `/api/v1/workspaces/${workspaceId}`

/** For each child. Null when nothing certain is known: an open microphone is never said to be closed. */
export async function readChoices(
  workspaceId: string,
  leaving: AbortSignal,
): Promise<Map<string, Choice> | null> {
  const signal = AbortSignal.any([leaving, AbortSignal.timeout(LIMIT_MS)])
  const body = await ask(`${space(workspaceId)}/microphones`, { signal, cache: 'no-store' })
  if (!Array.isArray(body)) return null
  const all: unknown[] = body
  return all.every(isChoice) ? new Map(all.map((one) => [one.profile_id, one])) : null
}

export async function choose(
  workspaceId: string,
  profileId: string,
  allows: Allows,
): Promise<Choice | NotDone> {
  try {
    const answer = await fetch(`${space(workspaceId)}/profiles/${profileId}/microphone`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ allows }),
      signal: AbortSignal.timeout(LIMIT_MS),
    })
    const body: unknown = await answer.json()
    if (answer.ok) return isChoice(body) ? body : 'lost'
    return has(body, 'code') && CLOSED.includes(String(body.code)) ? 'closed' : 'lost'
  } catch {
    return 'lost'
  }
}

const ALLOWED: readonly unknown[] = ['nothing', 'trying', 'answering']
export const isAllowed = (said: unknown): said is Allows => ALLOWED.includes(said)

const isChoice = (said: unknown): said is Choice & { profile_id: string } =>
  has(said, 'profile_id') &&
  typeof said.profile_id === 'string' &&
  has(said, 'allows') &&
  isAllowed(said.allows) &&
  has(said, 'last') &&
  (said.last === null ||
    (has(said.last, 'by_me') &&
      typeof said.last.by_me === 'boolean' &&
      has(said.last, 'at') &&
      isDay(said.last.at)))
