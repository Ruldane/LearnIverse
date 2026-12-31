import { ask, has } from '../../../shared/api/ask'
import { EXPLANATIONS, type Choice, type Explanation, type Observed } from './lesson'

export interface GivenAnswer {
  first: number
  second: number
  /** The strips were there before the answer. */
  helped: boolean
  answer: Choice
  observation: Observed
  explanation: Explanation | null
  by_assistant: boolean
}

export interface LessonRecord {
  started_at: string
  state: 'asking' | 'done' | 'to_see_again'
  answers: GivenAnswer[]
}

/** Null when there is no exact answer of the API: what is unknown must not look like "no lesson". */
export async function readRecords(
  workspaceId: string,
  profileId: string,
  signal: AbortSignal,
): Promise<LessonRecord[] | null> {
  const address = `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/lessons`
  const body = await ask(address, { signal, cache: 'no-store' })
  return Array.isArray(body) && (body as unknown[]).every(isRecord) ? body : null
}

const among = (choices: readonly unknown[], value: unknown) => choices.includes(value)

const isRecord = (said: unknown): said is LessonRecord =>
  has(said, 'started_at') &&
  typeof said.started_at === 'string' &&
  !Number.isNaN(Date.parse(said.started_at)) &&
  has(said, 'state') &&
  among(['asking', 'done', 'to_see_again'], said.state) &&
  has(said, 'answers') &&
  Array.isArray(said.answers) &&
  (said.answers as unknown[]).every(isAnswer)

const isAnswer = (said: unknown): said is GivenAnswer =>
  has(said, 'first') &&
  typeof said.first === 'number' &&
  has(said, 'second') &&
  typeof said.second === 'number' &&
  has(said, 'helped') &&
  typeof said.helped === 'boolean' &&
  has(said, 'answer') &&
  among(['first', 'second', 'unsure'], said.answer) &&
  has(said, 'observation') &&
  among(
    ['independent_correct', 'assisted_correct', 'incorrect', 'not_observed'],
    said.observation,
  ) &&
  has(said, 'explanation') &&
  among([null, ...EXPLANATIONS], said.explanation) &&
  has(said, 'by_assistant') &&
  typeof said.by_assistant === 'boolean'
