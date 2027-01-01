import { has } from '../../../shared/api/ask'

/** A page as an adult has it on the screen. `text` is all that would leave. */
export interface PageSeen {
  document: string
  reading: string
  page: number
  text: string
}

/** An adult said yes to these words. `ended`: they no longer leave, and why. */
export interface Permission {
  id: string
  reading_id: string
  page: number
  text: string
  agreed_at: string
  ended: 'changed' | 'recipient' | null
}

export interface Permissions {
  /** The name of who would receive the pages today. */
  recipient: string
  pages: Permission[]
}

export type Refusal = 'changed' | 'full' | 'failed'

const LIMIT_MS = 5_000
const REFUSALS: Record<string, Refusal> = {
  page_changed: 'changed',
  no_such_page: 'changed',
  no_room: 'full',
}

export const permissionsOf = (workspaceId: string, profileId: string) =>
  `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/lesson-pages`

/** Null when nothing certain is known. */
export async function readPermissions(address: string, leaving?: AbortSignal) {
  const said = await send(address, { cache: 'no-store' }, leaving)
  return typeof said === 'object' ? said : null
}

/** Said twice, it is the same yes: a request without an answer leaves again once. */
export const agree = (address: string, seen: PageSeen, recipient: string) =>
  twice(address, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      document_id: seen.document,
      reading_id: seen.reading,
      page: seen.page,
      text: seen.text,
      recipient,
    }),
  })

export const takeBack = (address: string, id: string) =>
  twice(`${address}/${id}`, { method: 'DELETE' })

async function twice(address: string, options: RequestInit) {
  const said = await send(address, options)
  return said === 'failed' ? send(address, options) : said
}

async function send(
  address: string,
  options: RequestInit,
  leaving?: AbortSignal,
): Promise<Permissions | Refusal> {
  const limits = [AbortSignal.timeout(LIMIT_MS), ...(leaving ? [leaving] : [])]
  try {
    const answer = await fetch(address, { ...options, signal: AbortSignal.any(limits) })
    const body: unknown = await answer.json()
    if (answer.ok) return isPermissions(body) ? body : 'failed'
    return (has(body, 'code') && REFUSALS[String(body.code)]) || 'failed'
  } catch {
    return 'failed'
  }
}

const isPermissions = (said: unknown): said is Permissions =>
  has(said, 'recipient') &&
  typeof said.recipient === 'string' &&
  has(said, 'pages') &&
  Array.isArray(said.pages) &&
  said.pages.every(isPermission)

const isPermission = (said: unknown): said is Permission =>
  (['id', 'reading_id', 'text', 'agreed_at'] as const).every(
    (name) => has(said, name) && typeof said[name] === 'string',
  ) &&
  has(said, 'page') &&
  typeof said.page === 'number' &&
  has(said, 'ended') &&
  [null, 'changed', 'recipient'].includes(said.ended as string | null)
