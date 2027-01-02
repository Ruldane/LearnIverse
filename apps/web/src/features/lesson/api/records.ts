import { ask, has } from '../../../shared/api/ask'
import { TROUBLES, type What } from './trouble'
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

/** What looked wrong to the child, and the question that they had in front of them. */
export interface SeenTrouble {
  turn: number
  first: number
  second: number
  what: What
}

export interface LessonRecord {
  started_at: string
  state: 'asking' | 'done' | 'to_see_again'
  answers: GivenAnswer[]
  /** Absent from the previous release. */
  troubles?: SeenTrouble[]
}

/** What is remembered of one skill: days and answers, never a level. */
export interface PractisedSkill {
  skill: 'compare_unit_fractions'
  state: 'found_once' | 'still_there' | 'to_see_again'
  days: number
  /** A day of the calendar, without an hour. */
  again_on: string
}

export interface Records {
  lessons: LessonRecord[]
  skills: PractisedSkill[]
}

/** Null when there is no exact answer of the API: what is unknown must not look like "no lesson". */
export async function readRecords(
  workspaceId: string,
  profileId: string,
  signal: AbortSignal,
): Promise<Records | null> {
  const child = `/api/v1/workspaces/${workspaceId}/profiles/${profileId}`
  const [lessons, skills] = await Promise.all(
    ['lessons', 'skills'].map((what) => ask(`${child}/${what}`, { signal, cache: 'no-store' })),
  )
  return isListOf(isRecord, lessons) && isListOf(isSkill, skills) ? { lessons, skills } : null
}

const isListOf = <T>(isOne: (said: unknown) => said is T, said: unknown): said is T[] =>
  Array.isArray(said) && (said as unknown[]).every(isOne)

const isSkill = (said: unknown): said is PractisedSkill =>
  has(said, 'skill') &&
  said.skill === 'compare_unit_fractions' &&
  has(said, 'state') &&
  among(['found_once', 'still_there', 'to_see_again'], said.state) &&
  has(said, 'days') &&
  typeof said.days === 'number' &&
  has(said, 'again_on') &&
  typeof said.again_on === 'string' &&
  !Number.isNaN(Date.parse(said.again_on))

const among = (choices: readonly unknown[], value: unknown) => choices.includes(value)

const isRecord = (said: unknown): said is LessonRecord =>
  has(said, 'started_at') &&
  typeof said.started_at === 'string' &&
  !Number.isNaN(Date.parse(said.started_at)) &&
  has(said, 'state') &&
  among(['asking', 'done', 'to_see_again'], said.state) &&
  has(said, 'answers') &&
  Array.isArray(said.answers) &&
  (said.answers as unknown[]).every(isAnswer) &&
  (!has(said, 'troubles') || isListOf(isTrouble, said.troubles))

const isTrouble = (said: unknown): said is SeenTrouble =>
  ['turn', 'first', 'second'].every((name) => has(said, name) && typeof said[name] === 'number') &&
  has(said, 'what') &&
  among(TROUBLES, said.what)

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
