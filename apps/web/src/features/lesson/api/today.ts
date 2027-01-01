import { ask, has, isDay } from '../../../shared/api/ask'

const LESSONS = ['strips', 'pizzas', 'accepted'] as const

/** What the next lesson starts with. The server never says why. */
export interface MyToday {
  lesson: (typeof LESSONS)[number]
  waiting: boolean
  /** A day of the calendar, without an hour. */
  again_on: string | null
}

/** Null when there is no exact answer of the API. */
export async function readMyToday(signal: AbortSignal): Promise<MyToday | null> {
  const body = await ask('/api/v1/actions/today_get', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
    signal,
  })
  return isMine(body) ? body : null
}

const isMine = (said: unknown): said is MyToday =>
  has(said, 'lesson') &&
  (LESSONS as readonly unknown[]).includes(said.lesson) &&
  has(said, 'waiting') &&
  typeof said.waiting === 'boolean' &&
  has(said, 'again_on') &&
  (said.again_on === null || isDay(said.again_on))
