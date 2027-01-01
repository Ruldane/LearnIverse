import { useEffect, useRef, type MouseEvent } from 'react'

import { WHOLE, type Cut } from '../model/cut'
import { draw } from '../model/drawing'

const LONGEST_ON_SCREEN = 1600

/** Drawn, never opened by its address: the page asks the browser for no new right. */
export function Picture(props: {
  picture: ImageBitmap
  /** Without a name, something around it says what it is. */
  name?: string
  turns?: number
  cut?: Cut
  touch?: (x: number, y: number) => void
}) {
  const { picture, name, turns = 0, cut = WHOLE, touch } = props
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    if (canvas.current) draw(canvas.current, picture, { turns, cut }, LONGEST_ON_SCREEN)
  }, [picture, turns, cut])
  const point = (event: MouseEvent) => {
    const { left, top, width, height } = event.currentTarget.getBoundingClientRect()
    touch?.(((event.clientX - left) * 100) / width, ((event.clientY - top) * 100) / height)
  }
  const said = name ? ({ role: 'img', 'aria-label': name } as const) : { 'aria-hidden': true }
  return <canvas ref={canvas} {...said} onClick={touch && point} />
}
