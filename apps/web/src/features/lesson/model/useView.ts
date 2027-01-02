import { useCallback, useLayoutEffect, useState } from 'react'

import { chooseView, readView, type View } from '../api/view'
import { useKept } from './useKept'

/** How the child sees the lesson, and hears it. The size is on the whole page: every length of the drawing follows the letters. */
export function useView() {
  const { kept: view, unsure, choose: keep } = useKept(readView, chooseView)
  const [moved, setMoved] = useState(false)
  const letters = view?.letters

  // Before the browser draws: nothing is seen in a size, then in another one.
  useLayoutEffect(() => {
    const { dataset } = document.documentElement
    if (letters) dataset.letters = letters
    return () => {
      delete dataset.letters
    }
  }, [letters])

  const choose = useCallback(
    (next: View) => {
      // Larger letters, or another speed, change nothing in what is to be read.
      if (next.calm !== view?.calm) setMoved(true)
      return keep(next)
    },
    [keep, view?.calm],
  )
  return { view, moved, unsure, choose }
}
