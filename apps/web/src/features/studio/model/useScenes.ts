import { useEffect, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { readScenes, type Scene } from '../api/scenes'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when nobody can tell. */
export function useScenes(locale: Locale) {
  const [scenes, setScenes] = useState<Scene[] | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const limit = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readScenes(locale, limit).then((found) => {
      if (!leaving.signal.aborted) setScenes(found)
    })
    return () => leaving.abort()
  }, [locale])
  return scenes
}
