/** The renderer gives up before. A person does not wait longer than this. */
const TIMEOUT_MS = 20_000

export interface PdfFile {
  content: Blob
  name: string
}

/** Null when no whole file came. The server chooses its name. */
export async function askPdf(address: string): Promise<PdfFile | null> {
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

/** Gives the file to the browser, which puts it where this person keeps their downloads. */
export function save({ content, name }: PdfFile) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(content)
  link.download = name
  link.click()
  // Later: the browser may still be reading it.
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000)
}
