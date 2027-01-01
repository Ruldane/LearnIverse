import { has } from '../../../shared/api/ask'
import { isLocale, type Locale } from '../../../shared/i18n/locale'

export type Side = 'first' | 'second'
export type Decision = 'accepted' | 'refused'

/** For an adult: with the right answer. */
export interface Solved {
  scene: 'strips' | 'pizzas'
  first: number
  second: number
  statement: string
  longer: Side
}

export interface WrittenLesson {
  objective: string
  /** `rests_on`: the facts that were given for this text, `pages`: the pages from school. Those that are still there. */
  explanations: { text: string; rests_on: string[]; pages: string[] }[]
  example: Solved
  parts: Solved[][]
}

interface Asked {
  id: string
  language: Locale
  /** How many pages from school were given for it. */
  pages: number
}

export type Draft = Asked &
  (
    | { state: 'queued' | 'running' }
    | { state: 'failed'; failure: string }
    /** `invented`: no model wrote it. It is our answer for the trials. */
    | { state: 'completed'; decision: Decision | null; invented: boolean; lesson: WrittenLesson }
  )

const LIMIT_MS = 5_000

export const draftOf = (workspaceId: string, profileId: string) =>
  `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/lesson-draft`

/** The last one, 'none' when nobody asked for one, or null when nothing certain is known. */
export async function readDraft(
  address: string,
  leaving?: AbortSignal,
): Promise<Draft | 'none' | null> {
  const said = await send(address, { cache: 'no-store' }, leaving)
  if (!said) return null
  if (said.status === 404 && has(said.body, 'code') && said.body.code === 'no_draft') return 'none'
  return draftIn(said)
}

/** Asked twice, it is the same lesson: a request without an answer leaves again once. */
export async function askDraft(address: string, language: Locale): Promise<Draft | null> {
  const wish = withBody('POST', { language })
  return draftIn(await twice(address, wish))
}

/** Said twice, it is the same decision. 'changed': this lesson no longer waits for it. */
export async function decideDraft(
  address: string,
  id: string,
  decision: Decision,
): Promise<Draft | 'changed' | null> {
  const said = await twice(`${address}/${id}/decision`, withBody('PUT', { decision }))
  return said?.status === 409 ? 'changed' : draftIn(said)
}

interface Said {
  status: number
  body: unknown
}

const withBody = (method: string, body: object): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

async function twice(address: string, options: RequestInit) {
  const said = await send(address, options)
  return said && said.status < 500 ? said : send(address, options)
}

async function send(
  address: string,
  options: RequestInit,
  leaving?: AbortSignal,
): Promise<Said | null> {
  const limits = [AbortSignal.timeout(LIMIT_MS), ...(leaving ? [leaving] : [])]
  try {
    const answer = await fetch(address, { ...options, signal: AbortSignal.any(limits) })
    return { status: answer.status, body: await answer.json() }
  } catch {
    return null
  }
}

const draftIn = (said: Said | null) =>
  said && said.status < 300 && isDraft(said.body) ? said.body : null

const isText = (said: unknown): said is string => typeof said === 'string'
const isOneOf = (words: readonly unknown[], said: unknown) => words.includes(said)
const everyOne = (said: unknown, is: (one: unknown) => boolean) =>
  Array.isArray(said) && (said as unknown[]).every(is)

const isDraft = (said: unknown): said is Draft =>
  has(said, 'id') &&
  isText(said.id) &&
  has(said, 'language') &&
  isLocale(said.language) &&
  has(said, 'pages') &&
  Number.isInteger(said.pages) &&
  has(said, 'state') &&
  (isOneOf(['queued', 'running'], said.state) ||
    (said.state === 'failed' && has(said, 'failure') && isText(said.failure)) ||
    (said.state === 'completed' && isWritten(said)))

const isWritten = (said: unknown) =>
  has(said, 'decision') &&
  isOneOf([null, 'accepted', 'refused'], said.decision) &&
  has(said, 'invented') &&
  typeof said.invented === 'boolean' &&
  has(said, 'lesson') &&
  isLesson(said.lesson)

const isLesson = (said: unknown) =>
  has(said, 'objective') &&
  isText(said.objective) &&
  has(said, 'explanations') &&
  everyOne(said.explanations, isExplanation) &&
  has(said, 'example') &&
  isSolved(said.example) &&
  has(said, 'parts') &&
  everyOne(said.parts, (part) => everyOne(part, isSolved))

const isExplanation = (said: unknown) =>
  has(said, 'text') &&
  isText(said.text) &&
  (['rests_on', 'pages'] as const).every((name) => has(said, name) && everyOne(said[name], isText))

const isSolved = (said: unknown) =>
  has(said, 'scene') &&
  isOneOf(['strips', 'pizzas'], said.scene) &&
  has(said, 'statement') &&
  isText(said.statement) &&
  has(said, 'longer') &&
  isOneOf(['first', 'second'], said.longer) &&
  (['first', 'second'] as const).every((side) => has(said, side) && Number.isInteger(said[side]))
