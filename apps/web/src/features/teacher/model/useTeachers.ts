import { useCallback, useEffect, useRef, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { chooseTeacher, readTeachers, type Teacher } from '../api/teachers'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

/** Undefined while asking, null when nothing certain is known. */
export function useTeachers(locale: Locale) {
  const [teachers, setTeachers] = useState<Teacher[] | null>()
  const [failed, setFailed] = useState(false)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readTeachers(locale, AbortSignal.any([leaving.signal, soon()])).then((found) => {
      if (!leaving.signal.aborted) setTeachers(found)
    })
    return () => leaving.abort()
  }, [locale])

  const choose = useCallback(
    async (id: string) => {
      if (busy.current) return
      busy.current = true
      setFailed(false)
      const kept = await chooseTeacher(id, soon)
      // The choice may be kept although both answers were lost, so the server says who is chosen.
      setTeachers(await readTeachers(locale, soon()))
      setFailed(!kept)
      busy.current = false
    },
    [locale],
  )

  return { teachers, failed, choose }
}

/** Undefined before a choice, and when nobody knows: what a child does goes on without a teacher. */
export const useChosenTeacher = (locale: Locale) =>
  useTeachers(locale).teachers?.find((teacher) => teacher.chosen)
