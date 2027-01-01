import { useMemo, type CSSProperties } from 'react'

import type { Line } from '../api/readings'
import { around, folded } from '../model/cut'
import { Picture } from './Picture'

/** In points: smaller, 1/6 and 1/8 look the same. */
const LEAST_HIGH = 40

/** One line of the page, cut out with some paper around it, and folded when the screen is narrow. */
export function Strip(props: { picture: ImageBitmap; line: Line; name: string; wide: number }) {
  const { picture, line, name, wide } = props
  const pieces = useMemo(() => {
    const { width, height } = picture
    const cut = around(line, width, height)
    const high = (cut.bottom - cut.top) * height
    const long = (cut.right - cut.left) * width
    const needs = Math.max(1, Math.ceil(((long / high) * LEAST_HIGH) / wide))
    return folded(cut, needs, high / width / 2).map((piece) => ({
      piece,
      shape: ((piece.right - piece.left) * width) / high,
    }))
  }, [picture, line, wide])
  return (
    <div className="cut-line" role="img" aria-label={name}>
      {pieces.map(({ piece, shape }, at) => (
        <span key={at} style={{ '--shape': shape } as CSSProperties}>
          <Picture picture={picture} cut={piece} />
        </span>
      ))}
    </div>
  )
}
