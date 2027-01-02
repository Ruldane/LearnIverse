import { useCallback, useEffect, useRef, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import {
  readLesson,
  requestHelp,
  startLesson,
  submitAnswer,
  submitExplanation,
  type Choice,
  type Explanation,
  type Lesson,
  type Observed,
  type Question,
} from '../api/lesson'
import type { Asked } from '../api/trouble'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

export type Place =
  | { step: 'checking' | 'unknown' | 'none' }
  | { step: 'at'; lesson: Lesson }
  /** The question that was just answered stays, until the child goes on to `then`. */
  | { step: 'seeing'; question: Question; last: Observed; then: Lesson }

/** The question that the child has in front of them. Null without a lesson, when no question can be named. */
export function askedAt(place: Place): Asked | null {
  if (place.step === 'seeing') return asked(place.then, place.then.turn - 1)
  if (place.step !== 'at') return null
  const { lesson } = place
  // At the end, no answer is expected: it is about the last one.
  return asked(lesson, lesson.question ? lesson.turn : lesson.turn - 1)
}

const asked = ({ session_id }: Lesson, turn: number): Asked | null =>
  turn > 0 ? { session: session_id, turn } : null

const placeOf = (lesson: Lesson | null | undefined): Place =>
  lesson ? { step: 'at', lesson } : { step: lesson === null ? 'none' : 'unknown' }

/** After a difficulty the same question comes back with help: there is nothing to see before it. */
function placeAfter(question: Question, lesson: Lesson): Place {
  if (!lesson.last || lesson.question?.help === 'strips') return { step: 'at', lesson }
  return { step: 'seeing', question, last: lesson.last, then: lesson }
}

export function useLesson(locale: Locale) {
  const [place, setPlace] = useState<Place>({ step: 'checking' })
  const [failed, setFailed] = useState(false)
  const [sending, setSending] = useState(false)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readLesson(locale, AbortSignal.any([leaving.signal, soon()])).then((found) => {
      if (!leaving.signal.aborted) setPlace(placeOf(found))
    })
    return () => leaving.abort()
  }, [locale])

  /** One request at a time. Without a clear answer, the server says where the lesson is. */
  const send = useCallback(
    async (request: () => Promise<Lesson | null>, arrive: (lesson: Lesson) => Place) => {
      if (busy.current) return
      busy.current = true
      setSending(true)
      setFailed(false)
      const lesson = await request()
      setPlace(lesson ? arrive(lesson) : placeOf(await readLesson(locale, soon())))
      setFailed(!lesson)
      setSending(false)
      busy.current = false
    },
    [locale],
  )

  const start = () => send(() => startLesson(locale, soon), placeOf)
  const answer = (lesson: Lesson & { question: Question }, choice: Choice) =>
    send(
      () => submitAnswer(lesson, choice, locale, soon),
      (after) => placeAfter(lesson.question, after),
    )
  const help = (lesson: Lesson) => send(() => requestHelp(lesson, locale, soon), placeOf)
  const explain = (lesson: Lesson, explanation: Explanation) =>
    send(() => submitExplanation(lesson, explanation, locale, soon), placeOf)
  const goOn = (then: Lesson) => setPlace(placeOf(then))

  return { place, failed, sending, start, answer, help, explain, goOn }
}
