import { useRef, useState, type PointerEvent, type RefObject } from 'react'

import type { Side } from '../api/lesson'

/** In pixels. A hand that shakes on a piece does not pull it. */
const SHAKE = 8

interface Pull {
  side: Side
  x: number
  y: number
}

/** A piece that is pulled with a mouse, a pen or a finger. It lands on `target`, or nothing happened. */
export function useCarry(target: RefObject<HTMLElement | null>, land: (side: Side) => void) {
  const [pull, setPull] = useState<Pull>()
  const hand = useRef<AbortController>(undefined)
  // The click that a browser sends at the end of a pull is not a touch on the piece.
  const pulled = useRef(false)

  const grab = (side: Side) => (start: PointerEvent) => {
    pulled.current = false
    if (start.button !== 0 || !start.isPrimary) return
    hand.current?.abort()
    const { signal } = (hand.current = new AbortController())
    const open = () => {
      hand.current?.abort()
      setPull(undefined)
    }
    const move = ({ clientX, clientY }: MouseEvent) => {
      const [x, y] = [clientX - start.clientX, clientY - start.clientY]
      if (!pulled.current && Math.hypot(x, y) < SHAKE) return
      pulled.current = true
      setPull({ side, x, y })
    }
    const drop = (end: MouseEvent) => {
      open()
      if (pulled.current && target.current && isOn(target.current, end)) land(side)
    }
    addEventListener('pointermove', move, { signal })
    addEventListener('pointerup', drop, { signal })
    addEventListener('pointercancel', open, { signal })
  }
  return { pull, grab, wasPulled: () => pulled.current }
}

function isOn(target: HTMLElement, { clientX, clientY }: MouseEvent) {
  const { left, right, top, bottom } = target.getBoundingClientRect()
  return clientX >= left && clientX <= right && clientY >= top && clientY <= bottom
}
