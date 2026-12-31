import { ask, has } from '../../../shared/api/ask'

/** What this session is: an adult with or without a family space, or one child. */
export type Access =
  { as: 'adult'; familyId: string | null } | { as: 'learner'; alias: string | null }

/** Null when there is no exact answer of the API. */
export async function readAccess(signal: AbortSignal): Promise<Access | null> {
  const body = await ask('/api/v1/me', { signal, cache: 'no-store' })
  if (!has(body, 'acting_as') || !has(body, 'workspaces') || !has(body, 'profile')) return null
  if (body.acting_as === 'learner') {
    const { profile } = body
    const alias = has(profile, 'alias') && typeof profile.alias === 'string' ? profile.alias : null
    return { as: 'learner', alias }
  }
  if (body.acting_as !== 'adult' || !Array.isArray(body.workspaces)) return null
  return { as: 'adult', familyId: body.workspaces.map(familyId).find((id) => id !== null) ?? null }
}

/** Return the identifier of the space. Asking again is harmless: the server never opens two. */
export async function openFamily(signal: AbortSignal): Promise<string | null> {
  return familyId(await ask('/api/v1/workspaces', { method: 'POST', signal }))
}

const familyId = (space: unknown) =>
  has(space, 'kind') && space.kind === 'family' && has(space, 'id') && typeof space.id === 'string'
    ? space.id
    : null
