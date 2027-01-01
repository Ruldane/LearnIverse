import type { Kind } from '../api/documents'
import { isWhole, WHOLE } from './cut'
import type { Wish, Work } from './drawing'

/** What the server takes. See docs/data/documents.md. */
const LARGEST: Record<Kind, number> = {
  'image/jpeg': 15_000_000,
  'image/png': 15_000_000,
  'application/pdf': 50_000_000,
}
const MOST_POINTS = 64_000_000

const SIGNS: readonly (readonly [Kind, readonly number[]])[] = [
  ['image/jpeg', [0xff, 0xd8, 0xff]],
  ['image/png', [0x89, 0x50, 0x4e, 0x47]],
  ['application/pdf', [0x25, 0x50, 0x44, 0x46, 0x2d]],
]

/** From the first bytes: a name and its type are only what somebody wrote. */
export async function kindOf(file: Blob): Promise<Kind | null> {
  const first = new Uint8Array(await file.slice(0, 8).arrayBuffer())
  return SIGNS.find(([, sign]) => sign.every((byte, at) => first[at] === byte))?.[0] ?? null
}

export const fits = (file: Blob, kind: Kind) => file.size <= LARGEST[kind]

/** The right way up, as the telephone noted it. Null when this browser cannot open it. */
export async function opened(file: Blob): Promise<ImageBitmap | null> {
  try {
    return await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    return null
  }
}

/** What leaves: the file as it came, or a new picture when it was changed or the server would refuse it. */
export async function prepared(
  file: Blob,
  kind: Kind | null,
  picture: ImageBitmap | null,
  wish: Wish = { turns: 0, cut: WHOLE },
): Promise<{ content: Blob; kind: Kind } | null> {
  const same = wish.turns === 0 && isWhole(wish.cut)
  const light = !picture || picture.width * picture.height <= MOST_POINTS
  if (kind && same && light && fits(file, kind)) return { content: file, kind }
  if (!picture) return null
  // Letters on a screen stay clean as PNG, unless that is too heavy.
  const content = kind === 'image/png' ? await drawn(picture, wish, kind) : null
  if (content && fits(content, 'image/png')) return { content, kind: 'image/png' }
  const smaller = await drawn(picture, wish, 'image/jpeg')
  return smaller && { content: smaller, kind: 'image/jpeg' }
}

/**
 * Made next to the page, in a worker. In the page itself, the browser waits for a quiet moment to write a picture:
 * 7 seconds were seen. Null when this browser cannot do it.
 */
async function drawn(picture: ImageBitmap, wish: Wish, kind: Kind): Promise<Blob | null> {
  const worker = new Worker(new URL('./drawing.worker.ts', import.meta.url), { type: 'module' })
  try {
    return await new Promise<Blob | null>((done) => {
      worker.onmessage = ({ data }: MessageEvent<Blob | null>) => done(data)
      worker.onerror = () => done(null)
      worker.postMessage({ picture, wish, kind } satisfies Work)
    })
  } catch {
    return null
  } finally {
    worker.terminate()
  }
}
