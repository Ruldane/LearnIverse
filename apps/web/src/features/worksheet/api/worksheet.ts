import { ask, has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'
import { WORLDS, type World } from '../../../shared/world'

export interface Pair {
  first: number
  second: number
}

export interface Exercise extends Pair {
  how: 'colour' | 'cut' | 'think' | 'share'
  statement: string
}

/** `chosen`: the sheet of the place where the child of the session works. */
export type Asked = World | 'chosen'

export interface Worksheet {
  world: World
  version: number
  title: string
  goal: string
  idea: string
  example: Pair & { statement: string }
  exercises: Exercise[]
  activity: string
}

export interface AnswerKey {
  version: number
  title: string
  answers: (Pair & { because: string })[]
  activity: string
  together: string
}

export const SHEET = '/api/v1/worksheets/unit_fractions'
export const KEY = `${SHEET}/answers`
const once = (signal: AbortSignal) => ({ signal, cache: 'no-store' }) as const

/** Null when there is no exact answer of the API: half a worksheet is never printed. */
export async function readWorksheet(asked: Asked, locale: Locale, signal: AbortSignal) {
  const body = await ask(`${SHEET}?locale=${locale}&world=${asked}`, once(signal))
  if (!isWorksheet(body)) return null
  // The previous server has one sheet only, and does not say which one.
  return { ...body, world: body.world ?? 'mat' } satisfies Worksheet
}

/** Another request with another right: a child never receives it. */
export async function readAnswerKey(locale: Locale, signal: AbortSignal) {
  const body = await ask(`${KEY}?locale=${locale}`, once(signal))
  return isAnswerKey(body) ? body : null
}

const written = (said: unknown, ...names: string[]) =>
  names.every((name) => has(said, name) && typeof said[name] === 'string' && said[name] !== '')

const isPair = (said: unknown): said is Pair =>
  has(said, 'first') &&
  has(said, 'second') &&
  Number.isInteger(said.first) &&
  Number.isInteger(said.second)

const filled = (said: unknown): said is unknown[] => Array.isArray(said) && said.length > 0

const isWorksheet = (said: unknown): said is Omit<Worksheet, 'world'> & { world?: World } =>
  (!has(said, 'world') || WORLDS.some((world) => world === said.world)) &&
  written(said, 'title', 'goal', 'idea', 'activity') &&
  has(said, 'version') &&
  Number.isInteger(said.version) &&
  has(said, 'example') &&
  isPair(said.example) &&
  written(said.example, 'statement') &&
  has(said, 'exercises') &&
  filled(said.exercises) &&
  said.exercises.every(
    (one) =>
      isPair(one) &&
      written(one, 'statement') &&
      has(one, 'how') &&
      ['colour', 'cut', 'think', 'share'].includes(one.how as string),
  )

const isAnswerKey = (said: unknown): said is AnswerKey =>
  written(said, 'title', 'activity', 'together') &&
  has(said, 'version') &&
  Number.isInteger(said.version) &&
  has(said, 'answers') &&
  filled(said.answers) &&
  said.answers.every((one) => isPair(one) && written(one, 'because'))
