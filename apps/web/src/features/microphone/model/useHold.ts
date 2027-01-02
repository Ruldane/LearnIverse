import { useRef, type MouseEvent, type PointerEvent } from 'react'

/** Shorter than that, it was a touch: another one ends. */
const A_HOLD_MS = 400

/** A button that is held, or touched twice. Not every hand can hold, and a key does not. */
export function useHold(open: boolean, begin: () => void, end: () => void) {
  const since = useRef<number>(undefined)
  // The browser makes a click after each touch. Alone, it comes from a key or from a screen reader.
  const touched = useRef(false)
  const turn = () => (open ? end() : begin())
  const release = () => {
    const held = since.current !== undefined && performance.now() - since.current >= A_HOLD_MS
    since.current = undefined
    return held
  }
  return {
    onPointerDown: ({ button, currentTarget, pointerId }: PointerEvent) => {
      if (button) return
      // A finger slides while its child speaks: the button still knows when it lets go.
      currentTarget.setPointerCapture(pointerId)
      touched.current = true
      since.current = open ? undefined : performance.now()
      turn()
    },
    /** `speaking` is false while the browser asks: who let go to answer it has not spoken yet. */
    released: (speaking: boolean) => {
      if (release() && speaking) end()
    },
    onClick: ({ detail }: MouseEvent) => {
      // A key counts no touch. A finger that slid away may have made no click, and the key is not its own.
      if (!touched.current || !detail) turn()
      touched.current = false
    },
  }
}
