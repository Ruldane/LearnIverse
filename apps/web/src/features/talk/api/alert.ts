import { has } from '../../../shared/api/ask'
import { act } from '../../../shared/api/change'

export type Reason = 'hurt' | 'very_bad' | 'something_else'

const TIMEOUT_MS = 8_000

/** True only when the server says that it keeps it: a child must not wait for somebody who was never told. */
export async function raiseAlert(reason: Reason): Promise<boolean> {
  const body = await act('alert_raise', { reason }, () => AbortSignal.timeout(TIMEOUT_MS))
  return has(body, 'kept') && body.kept === true
}
