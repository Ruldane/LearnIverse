import { has } from '../../../shared/api/ask'
import { act } from '../../../shared/api/change'

export const TROUBLES = ['words', 'drawing', 'judged', 'other'] as const
export type What = (typeof TROUBLES)[number]

/** One question of one lesson. */
export interface Asked {
  session: string
  turn: number
}

const TIMEOUT_MS = 5_000

/** True only when the server says that it keeps it. */
export async function reportTrouble({ session, turn }: Asked, what: What): Promise<boolean> {
  const wish = { session_id: session, turn, what }
  const body = await act('trouble_report', wish, () => AbortSignal.timeout(TIMEOUT_MS))
  return has(body, 'kept') && body.kept === true
}
