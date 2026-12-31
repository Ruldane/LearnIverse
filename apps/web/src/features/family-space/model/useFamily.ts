import { useCallback, useEffect, useState } from 'react'

import { openFamily, readAccess, type Access } from '../api/family'

export type FamilyState =
  | { step: 'checking' | 'unknown' | 'none' }
  | { step: 'open'; id: string }
  | { step: 'learner'; alias: string | null }

export interface Family {
  state: FamilyState
  failed: boolean
  open: () => Promise<boolean>
}

const TIMEOUT_MS = 5_000

/** Asks nothing until a person is signed in. */
export function useFamily(signedIn: boolean): Family {
  const [state, setState] = useState<FamilyState>({ step: 'checking' })
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    if (!signedIn) return
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readAccess(signal).then((access) => {
      if (!leaving.signal.aborted) setState(access ? stateOf(access) : { step: 'unknown' })
    })
    return () => leaving.abort()
  }, [signedIn])

  const open = useCallback(async () => {
    setFailed(false)
    const id = await openFamily(AbortSignal.timeout(TIMEOUT_MS))
    if (id) setState({ step: 'open', id })
    setFailed(!id)
    return id !== null
  }, [])

  return { state, failed, open }
}

function stateOf(access: Access): FamilyState {
  if (access.as === 'learner') return { step: 'learner', alias: access.alias }
  return access.familyId ? { step: 'open', id: access.familyId } : { step: 'none' }
}
