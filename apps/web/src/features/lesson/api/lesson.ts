import { ask, has, isDay } from '../../../shared/api/ask'
import { act } from '../../../shared/api/change'
import { isLocale, type Locale } from '../../../shared/i18n/locale'

export type Side = 'first' | 'second'
export type Choice = Side | 'unsure'

const OBSERVED = ['independent_correct', 'assisted_correct', 'incorrect', 'not_observed'] as const
export type Observed = (typeof OBSERVED)[number]

/** What a child may say about a wrong answer, in the order of the page. */
export const EXPLANATIONS = ['bigger_number', 'guess', 'slip', 'other'] as const
export type Explanation = (typeof EXPLANATIONS)[number]

export interface Question {
  scene: 'strips' | 'pizzas'
  first: number
  second: number
  statement: string
  help: 'none' | 'strips'
  /** The child asked before answering. Otherwise help comes after a difficulty. */
  help_asked: boolean
}

/** The words of a lesson that a model proposed and an adult accepted. The example is solved. */
export interface Presentation {
  by_ai: boolean
  language: Locale
  objective: string
  explanations: string[]
  example: { first: number; second: number; longer: Side }
}

interface Place {
  session_id: string
  turn: number
  last: Observed | null
  /** `waiting`: the child may say how they chose, or say nothing. */
  explanation: 'none' | 'waiting' | Explanation
  /** Null for the lesson that comes with the application. */
  presentation: Presentation | null
  /** At the end: a day of the calendar, without an hour. Null when no day is known. */
  again_on: string | null
  /** Questions found since the start of this lesson, with help or without. */
  found: number
}

export type Lesson = Place &
  ({ state: 'asking'; question: Question } | { state: 'done' | 'to_see_again'; question: null })

/** The lesson, null before the first one, undefined without an exact answer of the API. */
export async function readLesson(
  locale: Locale,
  signal: AbortSignal,
): Promise<Lesson | null | undefined> {
  const body = await ask('/api/v1/actions/lesson_get', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ locale }),
    signal,
  })
  if (!has(body, 'session')) return undefined
  return body.session === null || isLesson(body.session) ? body.session : undefined
}

/** Null when it is not certain that the lesson started. */
export const startLesson = async (locale: Locale, limit: () => AbortSignal) =>
  lessonIn(await act('lesson_start', { lesson: 'unit_fractions', locale }, limit))

/** Null when it is not certain that the answer was judged. */
export const submitAnswer = async (
  { session_id, turn }: Lesson,
  answer: Choice,
  locale: Locale,
  limit: () => AbortSignal,
) => lessonIn(await act('attempt_submit', { session_id, turn, answer, locale }, limit))

/** Null when it is not certain that the help is there. It costs no answer. */
export const requestHelp = async (
  { session_id, turn }: Lesson,
  locale: Locale,
  limit: () => AbortSignal,
) => lessonIn(await act('hint_request', { session_id, turn, locale }, limit))

/** Null when it is not certain that it was kept. */
export const submitExplanation = async (
  { session_id, turn }: Lesson,
  explanation: Explanation,
  locale: Locale,
  limit: () => AbortSignal,
) => lessonIn(await act('explanation_submit', { session_id, turn, explanation, locale }, limit))

const lessonIn = (body: unknown) => (isLesson(body) ? body : null)

function isLesson(value: unknown): value is Lesson {
  if (!has(value, 'session_id') || typeof value.session_id !== 'string') return false
  if (!has(value, 'turn') || typeof value.turn !== 'number') return false
  if (!has(value, 'last') || !(value.last === null || isOneOf(OBSERVED, value.last))) return false
  if (!has(value, 'explanation')) return false
  if (!isOneOf(['none', 'waiting', ...EXPLANATIONS], value.explanation)) return false
  if (!has(value, 'presentation')) return false
  if (value.presentation !== null && !isPresentation(value.presentation)) return false
  if (!has(value, 'again_on') || !(value.again_on === null || isDay(value.again_on))) return false
  if (!has(value, 'found') || !isCount(value.found)) return false
  if (!has(value, 'state') || !has(value, 'question')) return false
  return value.state === 'asking'
    ? isQuestion(value.question)
    : isOneOf(['done', 'to_see_again'], value.state) && value.question === null
}

const isQuestion = (value: unknown): value is Question =>
  has(value, 'scene') &&
  isOneOf(['strips', 'pizzas'], value.scene) &&
  has(value, 'help') &&
  isOneOf(['none', 'strips'], value.help) &&
  has(value, 'help_asked') &&
  typeof value.help_asked === 'boolean' &&
  has(value, 'statement') &&
  typeof value.statement === 'string' &&
  has(value, 'first') &&
  canBeDrawn(value.first) &&
  has(value, 'second') &&
  canBeDrawn(value.second)

const isPresentation = (value: unknown): value is Presentation =>
  has(value, 'by_ai') &&
  typeof value.by_ai === 'boolean' &&
  has(value, 'language') &&
  isLocale(value.language) &&
  has(value, 'objective') &&
  typeof value.objective === 'string' &&
  has(value, 'explanations') &&
  Array.isArray(value.explanations) &&
  value.explanations.length > 0 &&
  (value.explanations as unknown[]).every((text) => typeof text === 'string') &&
  has(value, 'example') &&
  has(value.example, 'first') &&
  canBeDrawn(value.example.first) &&
  has(value.example, 'second') &&
  canBeDrawn(value.example.second) &&
  has(value.example, 'longer') &&
  isOneOf(['first', 'second'], value.example.longer)

const isOneOf = (words: readonly string[], value: unknown) => words.some((word) => word === value)

const isCount = (value: unknown) => Number.isInteger(value) && (value as number) >= 0

const canBeDrawn = (parts: unknown) =>
  typeof parts === 'number' && Number.isInteger(parts) && parts >= 2 && parts <= 12
