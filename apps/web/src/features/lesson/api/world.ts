import { ask, has } from '../../../shared/api/ask'
import { change } from '../../../shared/api/change'
import { WORLDS, type World } from '../../../shared/world'

/** The mat before a choice, and when nothing certain is known: the lesson is the same there. */
export async function readWorld(signal: AbortSignal): Promise<World> {
  const body = await ask('/api/v1/actions/world_get', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
    signal,
  })
  const kept = has(body, 'world') ? body.world : null
  return WORLDS.find((world) => world === kept) ?? 'mat'
}

export const chooseWorld = (world: World, limit: () => AbortSignal): Promise<boolean> =>
  change('world_choose', { world }, limit)
