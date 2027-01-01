import { ask, has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'
import type { Observed } from './lesson'

export interface ProblemReply {
  statement: string
  ask: string
  /** Null: the child did not know. */
  said: string | null
  helped: boolean
  observation: Observed
  by_assistant: boolean
}

export interface ProblemRecord {
  started_at: string
  state: 'asking' | 'done' | 'to_see_again'
  answers: ProblemReply[]
}

/** Null when there is no exact answer of the API: what is unknown must not look like "no answer". */
export async function readProblemRecords(
  workspaceId: string,
  profileId: string,
  locale: Locale,
  signal: AbortSignal,
): Promise<ProblemRecord[] | null> {
  const address = `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/problems?locale=${locale}`
  const body = await ask(address, { signal, cache: 'no-store' })
  return Array.isArray(body) && (body as unknown[]).every(isRun) ? (body as ProblemRecord[]) : null
}

const STATES = ['asking', 'done', 'to_see_again']
const OBSERVED = ['independent_correct', 'assisted_correct', 'incorrect', 'not_observed']

const isRun = (said: unknown) =>
  has(said, 'started_at') &&
  typeof said.started_at === 'string' &&
  !Number.isNaN(Date.parse(said.started_at)) &&
  has(said, 'state') &&
  STATES.includes(said.state as string) &&
  has(said, 'answers') &&
  Array.isArray(said.answers) &&
  (said.answers as unknown[]).every(isReply)

const isReply = (said: unknown) =>
  has(said, 'statement') &&
  typeof said.statement === 'string' &&
  has(said, 'ask') &&
  typeof said.ask === 'string' &&
  has(said, 'said') &&
  (said.said === null || typeof said.said === 'string') &&
  has(said, 'helped') &&
  typeof said.helped === 'boolean' &&
  has(said, 'observation') &&
  OBSERVED.includes(said.observation as string) &&
  has(said, 'by_assistant') &&
  typeof said.by_assistant === 'boolean'
