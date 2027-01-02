import { ask, has } from '../../../shared/api/ask'

/** After that, silence is not a yes. */
const LIMIT_MS = 2_000

/** What an adult says now about the child of this page. Null when nothing certain is known. */
export async function mayTry(leaving: AbortSignal): Promise<boolean | null> {
  const signal = AbortSignal.any([leaving, AbortSignal.timeout(LIMIT_MS)])
  const body = await beforeTheEnd(ask('/api/v1/microphone', { signal, cache: 'no-store' }), signal)
  if (!has(body, 'allows')) return null
  return body.allows === 'trying' ? true : body.allows === 'nothing' ? false : null
}

/** The limit holds whatever the answer does. */
const beforeTheEnd = (answer: Promise<unknown>, signal: AbortSignal) =>
  Promise.race([
    answer,
    new Promise<null>((done) => signal.addEventListener('abort', () => done(null), { once: true })),
  ])
