import type { Kind } from '../api/documents'
import type { Cut } from './cut'

/** The longest side of a picture that was changed: small letters of a whole A4 page stay sharp. */
const LONGEST = 4000
const QUALITY = 0.92

/** How the adult wants the picture: quarters to the right, then the cut. */
export interface Wish {
  turns: number
  cut: Cut
}

export function draw(
  canvas: HTMLCanvasElement | OffscreenCanvas,
  picture: ImageBitmap,
  { turns, cut }: Wish,
  longest: number,
  behind?: string,
) {
  const { width, height } = picture
  const [across, down] = turns % 2 ? [height, width] : [width, height]
  const wide = (across * (cut.right - cut.left)) / 100
  const high = (down * (cut.bottom - cut.top)) / 100
  const scale = Math.min(1, longest / Math.max(wide, high))
  canvas.width = Math.max(1, Math.round(wide * scale))
  canvas.height = Math.max(1, Math.round(high * scale))
  const pen = canvas.getContext('2d') as CanvasRenderingContext2D | null
  if (!pen) return
  if (behind) {
    pen.fillStyle = behind
    pen.fillRect(0, 0, canvas.width, canvas.height)
  }
  pen.imageSmoothingQuality = 'high'
  pen.scale(scale, scale)
  pen.translate(across / 2 - (across * cut.left) / 100, down / 2 - (down * cut.top) / 100)
  pen.rotate((turns * Math.PI) / 2)
  pen.drawImage(picture, -width / 2, -height / 2)
}

export interface Work {
  picture: ImageBitmap
  wish: Wish
  kind: Kind
}

/** A new picture. Null when this browser cannot make it, for example without enough memory. */
export async function redrawn({ picture, wish, kind }: Work): Promise<Blob | null> {
  try {
    const canvas = new OffscreenCanvas(1, 1)
    draw(canvas, picture, wish, LONGEST, kind === 'image/jpeg' ? 'white' : undefined)
    const made = await canvas.convertToBlob({ type: kind, quality: QUALITY })
    // A browser that cannot write this type gives another one.
    return made.type === kind ? made : null
  } catch {
    return null
  }
}
