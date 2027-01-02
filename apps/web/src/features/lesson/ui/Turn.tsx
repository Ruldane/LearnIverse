import { useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Choice, Explanation, Lesson, Question } from '../api/lesson'
import type { World } from '../../../shared/world'
import { Around } from './Around'
import { Asking } from './Asking'
import { Concluding } from './Concluding'
import { Explaining } from './Explaining'
import { Loading } from './Loading'
import { Opening } from './Opening'

interface Props {
  world: World
  at: Lesson & { question: Question }
  follow: boolean
  tip: ReactNode
  sending: boolean
  /** Does the gesture, then lets the keyboard follow it. */
  after: (gesture: () => unknown) => () => void
  answer: (choice: Choice) => unknown
  help: () => unknown
  explain: (explanation: Explanation) => unknown
}

/** The gesture of each place. All of them answer the same thing. */
const ANSWERING = { mat: Asking, harbour: Loading, workshop: Concluding }

/** One question: the words of the lesson before the first one, then the answer, and what the child says about it. */
export function Turn({ world, at, follow, tip, sending, after, answer, help, explain }: Props) {
  const { opening } = useI18n().texts.lesson
  // The answer about which the child said nothing. The page asks again after a new visit.
  const [silent, setSilent] = useState<string>()
  // Undefined until the child opens or closes the words of the lesson.
  const [words, setWords] = useState<boolean>()
  const { session_id, turn, question, presentation } = at
  const here = `${session_id} ${turn}`
  const nothingYet = turn === 1 && question.help === 'none'
  const open = words ?? nothingYet
  const turnWords = (next: boolean) => after(() => setWords(next))

  if (presentation && open) {
    return (
      <Around world={world} found={at.found}>
        <Opening words={presentation} follow={follow} goOn={turnWords(false)} />
      </Around>
    )
  }
  if (at.explanation === 'waiting' && silent !== here) {
    return (
      <Around world={world} found={at.found}>
        <Explaining
          key={here}
          question={question}
          follow={follow}
          explain={(explanation) => after(() => explain(explanation))()}
          sayNothing={after(() => setSilent(here))}
        />
      </Around>
    )
  }
  const Answering = ANSWERING[world]
  return (
    <>
      <Answering
        key={`${here} ${question.help}`}
        lesson={at}
        follow={follow}
        tip={tip}
        sending={sending}
        answer={(choice) => after(() => answer(choice))()}
        help={after(help)}
      />
      {presentation && (
        <button type="button" className="read-again" onClick={turnWords(true)}>
          {opening.again}
        </button>
      )}
    </>
  )
}
