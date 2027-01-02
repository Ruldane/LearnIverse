import { ask, has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

/** Something that can be said. None of them is the right one. */
export interface Line {
  text: string
  /** What this line does in a conversation. */
  note: string
  reply: string
}

export interface Turn {
  says: string
  lines: Line[]
}

export interface Scene {
  id: string
  title: string
  plays: string
  goal: string
  turns: Turn[]
}

/** Null when there is no exact answer of the API: conversations that are unknown must not look like none. */
export async function readScenes(language: Locale, signal: AbortSignal): Promise<Scene[] | null> {
  const body = await ask(`/api/v1/studio/scenes?language=${language}`, { signal })
  return someOf(body, isScene) ? body : null
}

const someOf = <One>(value: unknown, is: (one: unknown) => one is One): value is One[] =>
  Array.isArray(value) && value.length > 0 && value.every(is)

const says = (value: unknown, ...words: string[]) =>
  words.every((word) => has(value, word) && typeof value[word] === 'string')

const isScene = (value: unknown): value is Scene =>
  says(value, 'id', 'title', 'plays', 'goal') && has(value, 'turns') && someOf(value.turns, isTurn)

const isTurn = (value: unknown): value is Turn =>
  says(value, 'says') && has(value, 'lines') && someOf(value.lines, isLine)

const isLine = (value: unknown): value is Line => says(value, 'text', 'note', 'reply')
