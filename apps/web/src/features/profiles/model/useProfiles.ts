import { useCallback, useEffect, useState } from 'react'

import { addProfile, readProfiles, type Profile, type Refusal } from '../api/profiles'

const TIMEOUT_MS = 5_000

/** The children of one space: undefined while asking, null when nothing certain is known. */
export function useProfiles(workspaceId: string) {
  const [profiles, setProfiles] = useState<Profile[] | null>()
  const [refusal, setRefusal] = useState<Refusal>()

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readProfiles(workspaceId, signal).then((found) => {
      if (!leaving.signal.aborted) setProfiles(found)
    })
    return () => leaving.abort()
  }, [workspaceId])

  const add = useCallback(
    async (alias: string) => {
      setRefusal(undefined)
      const added = await addProfile(workspaceId, alias, AbortSignal.timeout(TIMEOUT_MS))
      if (typeof added === 'object') {
        setProfiles((before) => [...(before ?? []), added])
        return true
      }
      setRefusal(added)
      // The child may be there although the answer was lost, or added from another device.
      const now =
        added !== 'invalid' && (await readProfiles(workspaceId, AbortSignal.timeout(TIMEOUT_MS)))
      if (now) setProfiles(now)
      return false
    },
    [workspaceId],
  )

  return { profiles, refusal, add }
}
