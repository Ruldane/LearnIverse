import { useCallback, useState } from 'react'

import type { World } from '../../../shared/world'
import { chooseWorld, readWorld } from '../api/world'
import { useKept } from './useKept'

/** Where the child works. */
export function useWorld() {
  const { kept: world, unsure, choose: keep } = useKept(readWorld, chooseWorld)
  const [moved, setMoved] = useState(false)
  const choose = useCallback(
    (next: World) => {
      setMoved(true)
      return keep(next)
    },
    [keep],
  )
  return { world, moved, unsure, choose }
}
