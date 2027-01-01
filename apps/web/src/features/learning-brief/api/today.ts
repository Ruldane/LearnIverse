import { ask, has, isDay } from '../../../shared/api/ask'
import { CHOICES, type Answers } from './briefs'

const PROBLEMS = ['biscuits', 'chocolate', 'flour'] as const
const LESSONS = ['strips', 'pizzas', 'accepted'] as const
const REASONS = ['said', 'found_again', 'stopped', 'usual', 'accepted'] as const

/** Another answer for the adult, its facts since the day they wrote, and what it would give. */
export interface Proposal {
  pace: Answers['pace']
  because: 'found_again' | 'stopped'
  days: number
  since: string
  problem: (typeof PROBLEMS)[number]
  lesson: (typeof LESSONS)[number]
}

export interface UsedToday {
  problem: (typeof PROBLEMS)[number]
  lesson: (typeof LESSONS)[number]
  /** What decided for the lesson. */
  because: (typeof REASONS)[number]
  /** What counts today of what is written. The problem follows it alone. */
  pace: Answers['pace'] | null
  waiting: boolean
  proposal: Proposal | null
}

/** Null when there is no exact answer of the API. */
export async function readToday(
  workspaceId: string,
  profileId: string,
  signal: AbortSignal,
): Promise<UsedToday | null> {
  const address = `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/today`
  const body = await ask(address, { signal, cache: 'no-store' })
  return isUsed(body) ? body : null
}

const among = (choices: readonly unknown[], value: unknown) => choices.includes(value)

const gives = (said: unknown) =>
  has(said, 'problem') &&
  among(PROBLEMS, said.problem) &&
  has(said, 'lesson') &&
  among(LESSONS, said.lesson)

const isProposal = (said: unknown) =>
  gives(said) &&
  has(said, 'pace') &&
  among(CHOICES.pace, said.pace) &&
  has(said, 'because') &&
  among(['found_again', 'stopped'], said.because) &&
  has(said, 'days') &&
  Number.isInteger(said.days) &&
  has(said, 'since') &&
  isDay(said.since)

const isUsed = (said: unknown): said is UsedToday =>
  gives(said) &&
  has(said, 'because') &&
  among(REASONS, said.because) &&
  has(said, 'pace') &&
  among([null, ...CHOICES.pace], said.pace) &&
  has(said, 'waiting') &&
  typeof said.waiting === 'boolean' &&
  has(said, 'proposal') &&
  (said.proposal === null || isProposal(said.proposal))
