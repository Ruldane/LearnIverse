import type { NamedFile } from '../../../shared/files/save'

/** The renderer gives up before. A person does not wait longer than this. */
const TIMEOUT_MS = 20_000

/** Null when no whole file came. The server chooses its name. */
export async function askPdf(address: string): Promise<NamedFile | null> {
  try {
    const response = await fetch(address, {
      cache: 'no-store',
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
    const isPdf = response.headers.get('content-type') === 'application/pdf'
    if (!response.ok || !isPdf) return null
    const named = /filename="([\w-]+\.pdf)"/.exec(response.headers.get('content-disposition') ?? '')
    return { content: await response.blob(), name: named?.[1] ?? 'learniverse.pdf' }
  } catch {
    return null
  }
}
