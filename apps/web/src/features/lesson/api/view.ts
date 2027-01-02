import { ask, has } from '../../../shared/api/ask'
import { change } from '../../../shared/api/change'

export const LETTERS = ['usual', 'large', 'largest'] as const

export const SPEEDS = ['slow', 'usual', 'quick'] as const

export interface View {
  letters: (typeof LETTERS)[number]
  /** A question is read first, then answered. */
  calm: boolean
  /** How fast the lesson is read aloud. */
  speed: (typeof SPEEDS)[number]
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
  const speed = (has(body, 'speed') && SPEEDS.find((one) => one === body.speed)) || 'usual'
  return letters && typeof calm === 'boolean'
    ? { letters, calm, speed }
    : { letters: 'usual', calm: false, speed }
}

export const chooseView = (
  { letters, calm, speed }: View,
  limit: () => AbortSignal,
): Promise<boolean> => change('view_choose', { letters, one_at_a_time: calm, speed }, limit)
