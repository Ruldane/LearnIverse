import { ask, has } from '../../../shared/api/ask'

export interface Profile {
  id: string
  alias: string
}

export type Refusal = 'taken' | 'invalid' | 'failed'

const REFUSALS: Record<string, Refusal> = { alias_taken: 'taken', alias_invalid: 'invalid' }

export const place = (workspaceId: string) => `/api/v1/workspaces/${workspaceId}/profiles`

/** Where a form sends the browser to open this profile. */
export const entrance = (workspaceId: string, profileId: string, locale: string) =>
  `${place(workspaceId)}/${profileId}/enter?lang=${locale}`

/** Null when there is no exact answer of the API: an unknown list must not look empty. */
export async function readProfiles(
  workspaceId: string,
  signal: AbortSignal,
): Promise<Profile[] | null> {
  const body = await ask(place(workspaceId), { signal, cache: 'no-store' })
  return Array.isArray(body) && body.every(isProfile) ? body : null
}

export async function addProfile(
  workspaceId: string,
  alias: string,
  signal: AbortSignal,
): Promise<Profile | Refusal> {
  try {
    const response = await fetch(place(workspaceId), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ alias }),
      signal,
    })
    const body: unknown = await response.json()
    if (response.ok) return isProfile(body) ? body : 'failed'
    return (has(body, 'code') && REFUSALS[String(body.code)]) || 'failed'
  } catch {
    return 'failed'
  }
}

const isProfile = (value: unknown): value is Profile =>
  has(value, 'id') &&
  typeof value.id === 'string' &&
  has(value, 'alias') &&
  typeof value.alias === 'string'
