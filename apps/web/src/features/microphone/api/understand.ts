import { has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

/** What can be understood, and for how long one speaks. Never the words: our own page does not know them either. */
export interface Listening<Answer extends string> {
  seconds: number
  /** `takenBack`: an adult said no meanwhile. */
  understand: (
    recorded: Blob,
    leaving: AbortSignal,
  ) => Promise<{ heard: Answer } | 'nothing' | 'takenBack' | 'trouble'>
}

/** The two pieces that can be said, each by the number of parts of its whole. */
export interface Pieces {
  first: number
  second: number
}
export const ANSWERS = ['first', 'second', 'unsure'] as const
export type Answer = (typeof ANSWERS)[number]

/** One of the three lines that can be said in a passage of a conversation. */
export interface Passage {
  scene: string
  turn: number
}
export const LINES = ['first', 'second', 'third'] as const
export type Line = (typeof LINES)[number]

const LIMIT_MS = 10_000
/** What the server reads: one channel of whole numbers of two bytes, the small one first. */
const RATE = 16_000
const LOUDEST = 32_767

export const forAnAnswer = ({ first, second }: Pieces, language: Locale): Listening<Answer> =>
  listening(ANSWERS, 6, 'answer', { language, first: String(first), second: String(second) })

export const forALine = ({ scene, turn }: Passage, language: Locale): Listening<Line> =>
  listening(LINES, 10, 'line', { language, scene, turn: String(turn) })

/** Sends a sound to the computer of Learniverse. */
function listening<Answer extends string>(
  answers: readonly Answer[],
  seconds: number,
  what: string,
  asked: Record<string, string>,
): Listening<Answer> {
  const address = `/api/v1/microphone/${what}?${new URLSearchParams(asked).toString()}`
  return {
    seconds,
    async understand(recorded, leaving) {
      try {
        const answer = await fetch(address, {
          method: 'POST',
          headers: { 'Content-Type': 'application/octet-stream' },
          // One second more, for what a browser adds.
          body: await plain(recorded, seconds + 1),
          signal: AbortSignal.any([leaving, AbortSignal.timeout(LIMIT_MS)]),
        })
        const body: unknown = await answer.json()
        if (!answer.ok)
          return has(body, 'code') && body.code === 'microphone_closed' ? 'takenBack' : 'trouble'
        if (!has(body, 'heard')) return 'trouble'
        const heard = answers.find((one) => one === body.heard)
        return heard ? { heard } : body.heard === 'nothing' ? 'nothing' : 'trouble'
      } catch {
        return 'trouble'
      }
    },
  }
}

/** The browser opens what it recorded itself, so that no program of the server opens a file made elsewhere. */
async function plain(recorded: Blob, seconds: number): Promise<ArrayBuffer> {
  const reader = new OfflineAudioContext(1, 1, RATE)
  const heard = (await reader.decodeAudioData(await recorded.arrayBuffer())).getChannelData(0)
  const sound = new DataView(new ArrayBuffer(Math.min(heard.length, RATE * seconds) * 2))
  for (let place = 0; place < sound.byteLength / 2; place++) {
    const strength = Math.max(-1, Math.min(1, heard[place] ?? 0))
    sound.setInt16(place * 2, Math.round(strength * LOUDEST), true)
  }
  return sound.buffer
}
