import { ask, has, isDay } from '../../../shared/api/ask'

/** What the family lets leave to the web. */
export type Opens = 'closed' | 'given'

/** How the door stands, and who changed it last. Without it, nobody ever chose. */
export interface Door {
  opens: Opens
  last: { by_me: boolean; at: string } | undefined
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
export type NotDone = 'not_an_address' | 'web_closed' | 'too_many_today' | 'closed' | 'lost'

const REASONS: Record<string, NotDone> = {
  invalid_request: 'not_an_address',
  web_closed: 'web_closed',
  too_many_today: 'too_many_today',
  not_signed_in: 'closed',
  adult_only: 'closed',
  no_such_space: 'closed',
  no_such_profile: 'closed',
}
const LIMIT_MS = 5_000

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

async function send(
  address: string,
  method: string,
  wish: object,
): Promise<{ body: unknown } | NotDone> {
  try {
    const response = await fetch(address, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(wish),
      signal: within(),
    })
    const body: unknown = await response.json()
    if (response.ok) return { body }
    return (has(body, 'code') && REASONS[String(body.code)]) || 'lost'
  } catch {
    return 'lost'
  }
}

const within = (leaving?: AbortSignal) =>
  AbortSignal.any([AbortSignal.timeout(LIMIT_MS), ...(leaving ? [leaving] : [])])

const isOpens = (said: unknown): said is Opens => said === 'closed' || said === 'given'

const isChange = (said: unknown): said is { opens: Opens; by_me: boolean; at: string } =>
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
  const last: unknown = said.changes[0]
  if (last === undefined) return said.opens === 'closed' ? { opens: 'closed', last } : null
  return isChange(last) && last.opens === said.opens ? { opens: said.opens, last } : null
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
