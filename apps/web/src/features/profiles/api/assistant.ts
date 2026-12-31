import { ask, has } from '../../../shared/api/ask'
import { place } from './profiles'

const CHOICE = '/api/v1/assistant'

/** What the application of the adult must be told, see docs/mcp/connect.md. */
export const CLIENT_ID = 'learniverse-assistant'
export const address = () => `${location.origin}/mcp`

/** The child that assistants can act for, null for nobody, undefined when there is no exact answer. */
export async function readChoice(signal: AbortSignal): Promise<string | null | undefined> {
  const body = await ask(CHOICE, { signal, cache: 'no-store' })
  if (!has(body, 'profile_id')) return undefined
  const { profile_id: id } = body
  return id === null || typeof id === 'string' ? id : undefined
}

export async function choose(
  workspaceId: string,
  profileId: string | null,
  signal: AbortSignal,
): Promise<boolean> {
  try {
    const response =
      profileId === null
        ? await fetch(CHOICE, { method: 'DELETE', signal })
        : await fetch(`${place(workspaceId)}/${profileId}/assistant`, { method: 'PUT', signal })
    return response.ok
  } catch {
    return false
  }
}
