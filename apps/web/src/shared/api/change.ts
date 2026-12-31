/** An answer that never came, or a server that broke: nobody knows if the change was made. */
const LOST = null

/**
 * One change asked by a person. When the answer is lost, the same request leaves once more. Its
 * identifier lets the server make the change once. True when it is certain that it was made.
 */
export async function change(
  action: string,
  wish: Record<string, unknown>,
  limit: () => AbortSignal,
): Promise<boolean> {
  const body = JSON.stringify({ ...wish, request_id: crypto.randomUUID() })
  return (await send(action, body, limit())) ?? (await send(action, body, limit())) ?? false
}

async function send(action: string, body: string, signal: AbortSignal): Promise<boolean | null> {
  try {
    const response = await fetch(`/api/v1/actions/${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
      signal,
    })
    return response.status >= 500 ? LOST : response.ok
  } catch {
    return LOST
  }
}
