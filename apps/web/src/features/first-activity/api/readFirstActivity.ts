import { ask, has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

/** What the child has to do, or null when there is no exact answer of the API. */
export async function readFirstActivity(
  locale: Locale,
  signal: AbortSignal,
): Promise<string | null> {
  const body = await ask('/api/v1/actions/first_activity_get', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ locale }),
    signal,
  })
  if (!has(body, 'statement') || typeof body.statement !== 'string') return null
  return body.statement.trim() || null
}
