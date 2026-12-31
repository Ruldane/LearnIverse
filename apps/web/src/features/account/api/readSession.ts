/** Null when there is no exact answer of the API: a failure must not look like being signed out. */
export async function readSession(signal: AbortSignal): Promise<boolean | null> {
  try {
    const response = await fetch('/api/v1/auth/session', { signal, cache: 'no-store' })
    return response.ok ? signedIn(await response.json()) : null
  } catch {
    return null
  }
}

const signedIn = (body: unknown) =>
  typeof body === 'object' &&
  body !== null &&
  'signed_in' in body &&
  typeof body.signed_in === 'boolean'
    ? body.signed_in
    : null
