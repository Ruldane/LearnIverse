import { has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

/** Which answer was said. Never the words: our own page does not know them either. */
export type Understood = 'first' | 'second' | 'unsure' | 'nothing'

/** The two pieces that can be said, each by the number of parts of its whole. */
export interface Pieces {
  first: number
  second: number
}

const UNDERSTOOD: readonly unknown[] = ['first', 'second', 'unsure', 'nothing']
const isUnderstood = (said: unknown): said is Understood => UNDERSTOOD.includes(said)

const LIMIT_MS = 10_000
/** What the server reads: one channel of whole numbers of two bytes, the small one first. */
const RATE = 16_000
const LOUDEST = 32_767
const MOST = RATE * 7

/** Send a sound to the computer of Learniverse. `takenBack`: an adult said no meanwhile. */
export async function understand(
  recorded: Blob,
  { first, second }: Pieces,
  language: Locale,
  leaving: AbortSignal,
): Promise<Understood | 'takenBack' | 'trouble'> {
  const asked = new URLSearchParams({ language, first: String(first), second: String(second) })
  try {
    const answer = await fetch(`/api/v1/microphone/answer?${asked.toString()}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/octet-stream' },
      body: await plain(recorded),
      signal: AbortSignal.any([leaving, AbortSignal.timeout(LIMIT_MS)]),
    })
    const body: unknown = await answer.json()
    if (answer.ok) return has(body, 'heard') && isUnderstood(body.heard) ? body.heard : 'trouble'
    return has(body, 'code') && body.code === 'microphone_closed' ? 'takenBack' : 'trouble'
  } catch {
    return 'trouble'
  }
}

/** The browser opens what it recorded itself, so that no program of the server opens a file made elsewhere. */
async function plain(recorded: Blob): Promise<ArrayBuffer> {
  const reader = new OfflineAudioContext(1, 1, RATE)
  const heard = (await reader.decodeAudioData(await recorded.arrayBuffer())).getChannelData(0)
  const sound = new DataView(new ArrayBuffer(Math.min(heard.length, MOST) * 2))
  for (let place = 0; place < sound.byteLength / 2; place++) {
    const strength = Math.max(-1, Math.min(1, heard[place] ?? 0))
    sound.setInt16(place * 2, Math.round(strength * LOUDEST), true)
  }
  return sound.buffer
}
