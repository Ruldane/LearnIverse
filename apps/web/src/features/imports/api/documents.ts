import { ask, has } from '../../../shared/api/ask'

const KINDS = ['image/jpeg', 'image/png', 'application/pdf'] as const
/** What a person can send. */
export type Kind = (typeof KINDS)[number]
/** The words of a web page come from an address only. */
const KEPT = [...KINDS, 'text/plain'] as const
export type KeptKind = (typeof KEPT)[number]

export interface Kept {
  id: string
  kind: KeptKind
  /** In bytes. */
  size: number
  added_at: string
}

/** Why a page is not kept. `lost` means that nobody knows. */
export type Refusal =
  'not_a_page' | 'too_large' | 'unreadable' | 'no_room' | 'busy' | 'closed' | 'lost'

const REFUSALS: Record<string, Refusal> = {
  too_large: 'too_large',
  too_many_points: 'too_large',
  not_that_type: 'unreadable',
  unreadable: 'unreadable',
  no_room: 'no_room',
  unavailable: 'busy',
  not_signed_in: 'closed',
  adult_only: 'closed',
  no_such_profile: 'closed',
}

const READING_MS = 5_000
/** The server stops a file after five minutes. */
const SENDING_MS = 310_000
const ENDINGS: Record<KeptKind, string> = {
  'image/jpeg': 'jpg',
  'image/png': 'png',
  'application/pdf': 'pdf',
  'text/plain': 'txt',
}

export const folderOf = (workspaceId: string, profileId: string) =>
  `/api/v1/workspaces/${workspaceId}/profiles/${profileId}/documents`

/** Null when there is no exact answer of the API: a folder that is unknown must not look empty. */
export async function readFolder(folder: string, leaving?: AbortSignal): Promise<Kept[] | null> {
  const body = await ask(folder, { signal: within(READING_MS, leaving), cache: 'no-store' })
  return Array.isArray(body) && (body as unknown[]).every(isKept) ? body : null
}

/** The body is the page itself. Its name stays here: it often says who the child is. */
export async function sendPage(
  folder: string,
  page: { content: Blob; kind: Kind },
  stop: AbortSignal,
): Promise<Kept | Refusal> {
  try {
    const response = await fetch(folder, {
      method: 'POST',
      headers: { 'Content-Type': page.kind },
      body: page.content,
      signal: within(SENDING_MS, stop),
    })
    const body: unknown = await response.json()
    if (response.ok) return isKept(body) ? body : 'lost'
    return (has(body, 'code') && REFUSALS[String(body.code)]) || 'lost'
  } catch {
    return 'lost'
  }
}

/** Null when this page did not come whole. */
export async function readPage(
  folder: string,
  { id, kind }: Kept,
  leaving?: AbortSignal,
): Promise<{ content: Blob; name: string } | null> {
  const content = await readFile(`${folder}/${id}/content`, kind, leaving)
  return content instanceof Blob ? { content, name: `learniverse-${id}.${ENDINGS[kind]}` } : null
}

/** A page of a PDF, drawn by the server. 'none' when it is certain that there is no picture of it. */
export async function readDrawn(
  folder: string,
  { id }: Kept,
  reading: string,
  at: number,
  leaving: AbortSignal,
): Promise<Blob | 'none' | null> {
  const address = `${folder}/${id}/reading/${reading}/pages/${at}/picture`
  const found = await readFile(address, 'image/jpeg', leaving)
  return found === 'no_picture' ? 'none' : found instanceof Blob ? found : null
}

/** The whole file, or the code of the refusal. Null when nobody knows. */
async function readFile(address: string, kind: KeptKind, leaving?: AbortSignal) {
  try {
    const response = await fetch(address, {
      signal: within(SENDING_MS, leaving),
      cache: 'no-store',
    })
    const [type] = (response.headers.get('content-type') ?? '').split(';')
    if (response.ok) return type === kind ? await response.blob() : null
    const said: unknown = await response.json()
    return has(said, 'code') ? String(said.code) : null
  } catch {
    return null
  }
}

/** True when it is certain that the page is gone. */
export async function erasePage(folder: string, { id }: Kept): Promise<boolean> {
  try {
    const signal = AbortSignal.timeout(READING_MS)
    return (await fetch(`${folder}/${id}`, { method: 'DELETE', signal })).status === 204
  } catch {
    return false
  }
}

const within = (limit: number, other?: AbortSignal) =>
  AbortSignal.any([AbortSignal.timeout(limit), ...(other ? [other] : [])])

const isKept = (said: unknown): said is Kept =>
  has(said, 'id') &&
  typeof said.id === 'string' &&
  has(said, 'kind') &&
  (KEPT as readonly unknown[]).includes(said.kind) &&
  has(said, 'size') &&
  typeof said.size === 'number' &&
  has(said, 'added_at') &&
  typeof said.added_at === 'string' &&
  !Number.isNaN(Date.parse(said.added_at))
