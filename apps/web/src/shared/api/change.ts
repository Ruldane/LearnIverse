/** An answer that never came, or a server that broke: nobody knows if the change was made. */
const LOST = null

type Sent = { made: true; body: unknown } | { made: false }

/**
 * One change asked by a person. When the answer is lost, the same request leaves once more. Its
 * identifier lets the server make the change once. The answer of the server, or null when it is
 * not certain that the change was made.
 */
export async function act(
  action: string,
  wish: Record<string, unknown>,
  limit: () => AbortSignal,
): Promise<unknown> {
  const body = JSON.stringify({ ...wish, request_id: crypto.randomUUID() })
  const sent = (await send(action, body, limit())) ?? (await send(action, body, limit()))
  return sent?.made ? sent.body : null
}

/** True when it is certain that the change was made. */
export const change = async (...wish: Parameters<typeof act>): Promise<boolean> =>
  (await act(...wish)) !== null

async function send(action: string, body: string, signal: AbortSignal): Promise<Sent | null> {
  try {
    const response = await fetch(`/api/v1/actions/${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
      signal,
    })
    if (response.status >= 500) return LOST
    return response.ok ? { made: true, body: await response.json() } : { made: false }
  } catch {
    return LOST
  }
}
