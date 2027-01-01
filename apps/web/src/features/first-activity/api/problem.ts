import { ask, has } from '../../../shared/api/ask'
import { act } from '../../../shared/api/change'
import type { Locale } from '../../../shared/i18n/locale'

const OBSERVED = ['independent_correct', 'assisted_correct', 'incorrect', 'not_observed'] as const
export type Observed = (typeof OBSERVED)[number]

export interface Plates {
  plates: number
  beside: number
}

export interface Question {
  statement: string
  ask: string
  /** Empty: the answer is a whole number. */
  choices: { id: string; text: string }[]
  /** One part of the question before, after a difficulty with it. */
  smaller: boolean
  help: string | null
  drawing: Plates | null
}

interface Place {
  problem: string
  run: number
  turn: number
  last: Observed | null
}

export type Problem = Place &
  (
    | { state: 'asking'; question: Question; solution: null }
    | { state: 'done'; question: null; solution: null }
    | { state: 'to_see_again'; question: null; solution: string }
  )

/** Where the problem is, or null without an exact answer of the API. `again`: the child does it again. */
export async function readProblem(
  locale: Locale,
  signal: AbortSignal,
  again = false,
): Promise<Problem | null> {
  const body = await ask('/api/v1/actions/problem_get', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(again ? { locale, again } : { locale }),
    signal,
  })
  return isProblem(body) ? body : null
}

/** Null when it is not certain that the answer was judged. */
export async function submitAnswer(
  { problem, run, turn }: Problem,
  answer: number | string,
  locale: Locale,
  limit: () => AbortSignal,
): Promise<Problem | null> {
  const body = await act('problem_submit', { problem, run, turn, answer, locale }, limit)
  return isProblem(body) ? body : null
}

function isProblem(value: unknown): value is Problem {
  if (!has(value, 'problem') || !isText(value.problem)) return false
  if (!has(value, 'run') || !isCount(value.run) || !has(value, 'turn') || !isCount(value.turn))
    return false
  if (!has(value, 'last')) return false
  if (value.last !== null && !OBSERVED.some((word) => word === value.last)) return false
  if (!has(value, 'state') || !has(value, 'question') || !has(value, 'solution')) return false
  if (value.state === 'asking') return isQuestion(value.question) && value.solution === null
  if (value.question !== null) return false
  return value.state === 'done'
    ? value.solution === null
    : value.state === 'to_see_again' && isText(value.solution)
}

const isQuestion = (value: unknown): value is Question =>
  has(value, 'statement') &&
  isText(value.statement) &&
  has(value, 'ask') &&
  isText(value.ask) &&
  has(value, 'choices') &&
  Array.isArray(value.choices) &&
  (value.choices as unknown[]).every(
    (one) => has(one, 'id') && isText(one.id) && has(one, 'text') && isText(one.text),
  ) &&
  has(value, 'smaller') &&
  typeof value.smaller === 'boolean' &&
  has(value, 'help') &&
  (value.help === null || isText(value.help)) &&
  has(value, 'drawing') &&
  (value.drawing === null || canBeDrawn(value.drawing))

const canBeDrawn = (value: unknown): value is Plates =>
  has(value, 'plates') &&
  isCount(value.plates) &&
  has(value, 'beside') &&
  isCount(value.beside) &&
  value.plates <= 12 &&
  value.beside <= 24

const isText = (value: unknown): value is string => typeof value === 'string' && !!value.trim()

const isCount = (value: unknown): value is number =>
  typeof value === 'number' && Number.isInteger(value) && value >= 1
