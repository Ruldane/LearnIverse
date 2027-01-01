import { useEffect, useRef, type MouseEvent } from 'react'

import { WHOLE } from '../model/cut'
import { draw } from '../model/drawing'

const LONGEST_ON_SCREEN = 1600

/** Drawn, never opened by its address: the page asks the browser for no new right. */
export function Picture(props: {
  picture: ImageBitmap
  name: string
  turns?: number
  touch?: (x: number, y: number) => void
}) {
  const { picture, name, turns = 0, touch } = props
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    if (canvas.current) draw(canvas.current, picture, { turns, cut: WHOLE }, LONGEST_ON_SCREEN)
  }, [picture, turns])
  const point = (event: MouseEvent) => {
    const { left, top, width, height } = event.currentTarget.getBoundingClientRect()
    touch?.(((event.clientX - left) * 100) / width, ((event.clientY - top) * 100) / height)
  }
  return <canvas ref={canvas} role="img" aria-label={name} onClick={touch && point} />
}
