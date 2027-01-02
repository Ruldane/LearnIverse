import { ask, has } from '../../../shared/api/ask'
import { change } from '../../../shared/api/change'

export const LETTERS = ['usual', 'large', 'largest'] as const

export interface View {
  letters: (typeof LETTERS)[number]
  /** A question is read first, then answered. */
  calm: boolean
}

/** As usual before a choice, and when nothing certain is known. */
export async function readView(signal: AbortSignal): Promise<View> {
  const body = await ask('/api/v1/actions/view_get', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
    signal,
  })
  const letters = has(body, 'letters') && LETTERS.find((size) => size === body.letters)
  const calm = has(body, 'one_at_a_time') ? body.one_at_a_time : null
  return letters && typeof calm === 'boolean'
    ? { letters, calm }
    : { letters: 'usual', calm: false }
}

export const chooseView = ({ letters, calm }: View, limit: () => AbortSignal): Promise<boolean> =>
  change('view_choose', { letters, one_at_a_time: calm }, limit)
