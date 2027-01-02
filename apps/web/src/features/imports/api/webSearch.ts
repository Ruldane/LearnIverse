import { ask, has } from '../../../shared/api/ask'
import { send, within, type NotDone } from './web'

export const KINDS = ['explanation', 'exercises', 'game'] as const
export type Kind = (typeof KINDS)[number]

/** A search that can leave: `words` is exactly what the engine receives. Without a grade, for any class. */
export interface Question {
  id: string
  kind: Kind
  language: string
  grade: string | null
  jurisdiction: string | null
  words: string
}

export interface Questions {
  engine: string
  questions: Question[]
}

/** What an engine says of a page that nobody opened. */
export interface Candidate {
  address: string
  title: string
  extract: string
}

export interface Found {
  engine: string
  words: string
  candidates: Candidate[]
}

/** The engine that looks like one and reaches nobody. */
export const INVENTED = 'fixture'
const SUBJECT = 'compare_unit_fractions'
/** A little more than the server waits for the engine. */
const LIMIT_MS = 15_000

/** Null when nothing certain is known. */
export async function readQuestions(leaving?: AbortSignal): Promise<Questions | null> {
  const said = await ask('/api/v1/web/questions', { signal: within(leaving) })
  if (!has(said, 'engine') || typeof said.engine !== 'string') return null
  if (!has(said, 'questions') || !Array.isArray(said.questions)) return null
  const all: unknown[] = said.questions
  if (!all.every(isQuestion)) return null
  const questions = all.filter(({ skill }) => skill === SUBJECT)
  return questions.length ? { engine: said.engine, questions } : null
}

/** Only the name of a question leaves this page. */
export async function search(door: string, question: string): Promise<Found | NotDone> {
  const answer = await send(`${door}/searches`, 'POST', { question }, LIMIT_MS)
  if (typeof answer === 'string') return answer
  return isFound(answer.body) ? answer.body : 'lost'
}

const words = (said: unknown, ...names: string[]) =>
  names.every((name) => has(said, name) && typeof said[name] === 'string')
const wordsOrNot = (said: unknown, ...names: string[]) =>
  names.every((name) => has(said, name) && (said[name] === null || typeof said[name] === 'string'))

const isQuestion = (said: unknown): said is Question & { skill: string } =>
  words(said, 'id', 'skill', 'language', 'words') &&
  wordsOrNot(said, 'grade', 'jurisdiction') &&
  has(said, 'kind') &&
  KINDS.some((kind) => kind === said.kind)

const isFound = (said: unknown): said is Found =>
  words(said, 'engine', 'words') &&
  has(said, 'candidates') &&
  Array.isArray(said.candidates) &&
  (said.candidates as unknown[]).every((one) => words(one, 'address', 'title', 'extract'))
