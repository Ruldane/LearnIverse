/** True only for the exact answer of the API. A proxy error or another page is a failure. */
export async function readLiveness(signal: AbortSignal): Promise<boolean> {
  try {
    const response = await fetch('/api/health/live', { signal, cache: 'no-store' })
    return response.ok && isLive(await response.json())
  } catch {
    return false
  }
}

const isLive = (body: unknown) =>
  typeof body === 'object' && body !== null && 'status' in body && body.status === 'ok'
