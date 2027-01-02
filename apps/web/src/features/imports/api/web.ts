import { ask, has, isDay } from '../../../shared/api/ask'

/** What the family lets leave to the web. */
export type Opens = 'closed' | 'given' | 'searched'

export interface Change {
  by_me: boolean
  at: string
}

/** How the door stands. Who chose is missing when nobody did, or when it is older than what the server tells. */
export interface Door {
  opens: Opens
  /** Who opened or closed the door. */
  last: Change | undefined
  /** Who allowed searches, or stopped them since the door is open. */
  searches: Change | undefined
}

/** An address that an adult gave, and the document that came. `opened_address` is who answered, and when. */
export type Import = {
  id: string
  address: string
  asked_at: string
} & (
  | { state: 'queued' | 'running' }
  | { state: 'failed'; failure: string }
  | { state: 'completed'; document_id: string; opened_address: string; opened_at: string }
)

/** Why nothing was done. `lost` means that nobody knows. */
export type NotDone =
  'not_an_address' | 'web_closed' | 'search_closed' | 'too_many_today' | 'closed' | 'lost'

const REASONS: Record<string, NotDone> = {
  invalid_request: 'not_an_address',
  web_closed: 'web_closed',
  search_closed: 'search_closed',
  too_many_today: 'too_many_today',
  not_signed_in: 'closed',
  adult_only: 'closed',
  no_such_space: 'closed',
  no_such_profile: 'closed',
}
const LIMIT_MS = 5_000
/** As many as the server tells. What came before is not known. */
const MOST_CHANGES = 20

export const doorOf = (workspaceId: string) => `/api/v1/workspaces/${workspaceId}/web`

/** Null when nothing certain is known: a door that may be open is never said to be closed. */
export async function readDoor(door: string, leaving?: AbortSignal): Promise<Door | null> {
  return asDoor(await ask(door, { signal: within(leaving), cache: 'no-store' }))
}

export async function chooseDoor(door: string, opens: Opens): Promise<Door | NotDone> {
  const answer = await send(door, 'PUT', { opens })
  return typeof answer === 'string' ? answer : (asDoor(answer.body) ?? 'lost')
}

/** The newest first. Null when nothing certain is known. */
export async function readImports(folder: string, leaving?: AbortSignal): Promise<Import[] | null> {
  const body = await ask(`${folder}/imports`, { signal: within(leaving), cache: 'no-store' })
  return Array.isArray(body) && (body as unknown[]).every(isImport) ? body : null
}

/** The same address is one import while it waits. */
export async function askImport(folder: string, address: string): Promise<Import | NotDone> {
  const answer = await send(`${folder}/imports`, 'POST', { address })
  if (typeof answer === 'string') return answer
  return isImport(answer.body) ? answer.body : 'lost'
}

/** True when the server answered. A document that came meanwhile stays, with its address. */
export async function forgetImport(folder: string, id: string): Promise<boolean> {
  try {
    const options = { method: 'DELETE', signal: within() }
    return (await fetch(`${folder}/imports/${id}`, options)).status === 204
  } catch {
    return false
  }
}

export async function send(
  address: string,
  method: string,
  wish: object,
  limit = LIMIT_MS,
): Promise<{ body: unknown } | NotDone> {
  try {
    const response = await fetch(address, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(wish),
      signal: within(undefined, limit),
    })
    const body: unknown = await response.json()
    if (response.ok) return { body }
    return (has(body, 'code') && REASONS[String(body.code)]) || 'lost'
  } catch {
    return 'lost'
  }
}

export const within = (leaving?: AbortSignal, limit = LIMIT_MS) =>
  AbortSignal.any([AbortSignal.timeout(limit), ...(leaving ? [leaving] : [])])

const isOpens = (said: unknown): said is Opens =>
  said === 'closed' || said === 'given' || said === 'searched'

const isChange = (said: unknown): said is Change & { opens: Opens } =>
  has(said, 'opens') &&
  isOpens(said.opens) &&
  has(said, 'by_me') &&
  typeof said.by_me === 'boolean' &&
  has(said, 'at') &&
  isDay(said.at)

/** The last change and the door say the same thing, or neither is believed. */
function asDoor(said: unknown): Door | null {
  if (!has(said, 'opens') || !isOpens(said.opens)) return null
  if (!has(said, 'changes') || !Array.isArray(said.changes)) return null
  const { opens } = said
  const changes: unknown[] = said.changes
  if (!changes.every(isChange) || (changes[0]?.opens ?? 'closed') !== opens) return null
  /** How many of the newest changes left this as it is now. The oldest of them is who chose it. */
  const since = (same: (one: Opens) => boolean) => {
    const other = changes.findIndex((one) => same(one.opens) !== same(opens))
    return other < 0 ? changes.length : other
  }
  const turned = since((one) => one === 'closed')
  const searched = since((one) => one === 'searched')
  const known = turned < MOST_CHANGES
  // A door that was opened and never let a search leave: nobody stopped one.
  const chosen = opens === 'searched' || (opens === 'given' && searched < turned)
  return {
    opens,
    last: known ? changes[turned - 1] : undefined,
    searches: chosen && searched < MOST_CHANGES ? changes[searched - 1] : undefined,
  }
}

const isImport = (said: unknown): said is Import =>
  has(said, 'id') &&
  typeof said.id === 'string' &&
  has(said, 'address') &&
  typeof said.address === 'string' &&
  has(said, 'asked_at') &&
  isDay(said.asked_at) &&
  has(said, 'state') &&
  (said.state === 'queued' ||
    said.state === 'running' ||
    (said.state === 'failed' && has(said, 'failure') && typeof said.failure === 'string') ||
    (said.state === 'completed' &&
      has(said, 'document_id') &&
      typeof said.document_id === 'string' &&
      has(said, 'opened_address') &&
      typeof said.opened_address === 'string' &&
      has(said, 'opened_at') &&
      isDay(said.opened_at)))
