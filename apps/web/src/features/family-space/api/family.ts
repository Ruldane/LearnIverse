/** Is a family space open? Null when there is no exact answer of the API. */
export async function readFamily(signal: AbortSignal): Promise<boolean | null> {
  const body = await ask('/api/v1/me', { signal, cache: 'no-store' })
  if (!has(body, 'workspaces') || !Array.isArray(body.workspaces)) return null
  return body.workspaces.some(isFamily)
}

/** True when the space is open. Asking again is harmless: the server never opens two. */
export async function openFamily(signal: AbortSignal): Promise<boolean> {
  return isFamily(await ask('/api/v1/workspaces', { method: 'POST', signal }))
}

async function ask(address: string, options: RequestInit): Promise<unknown> {
  try {
    const response = await fetch(address, options)
    return response.ok ? await response.json() : null
  } catch {
    return null
  }
}

const has = <Key extends string>(value: unknown, key: Key): value is Record<Key, unknown> =>
  typeof value === 'object' && value !== null && key in value

const isFamily = (space: unknown) => has(space, 'kind') && space.kind === 'family'
