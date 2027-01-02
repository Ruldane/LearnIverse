import { useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Choice, Explanation, Lesson, Question, Side } from '../api/lesson'
import type { World } from '../../../shared/world'
import { Around } from './Around'
import { Asking } from './Asking'
import { Concluding } from './Concluding'
import { Explaining } from './Explaining'
import { Loading } from './Loading'
import { Opening } from './Opening'
import { Reading } from './Reading'

/** Draws how to say an answer. Undefined where nobody can. */
export type Speak = (now: {
  pieces: Pick<Question, Side>
  names: Record<Choice, string>
  sending: boolean
  answer: (choice: Choice) => void
}) => ReactNode

interface Props {
  world: World
  /** One thing at a time. */
  calm: boolean
  at: Lesson & { question: Question }
  follow: boolean
  tip: ReactNode
  speak: Speak | undefined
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
export function Turn(props: Props) {
  const { world, calm, at, follow, tip, speak, sending, after, answer, help, explain } = props
  const { opening } = useI18n().texts.lesson
  // The answer about which the child said nothing. The page asks again after a new visit.
  const [silent, setSilent] = useState<string>()
  // Undefined until the child opens or closes the words of the lesson.
  const [words, setWords] = useState<boolean>()
  // One thing at a time: the question that was read, with the help that it had.
  const [read, setRead] = useState<string>()
  const { session_id, turn, question, presentation } = at
  const here = `${session_id} ${turn}`
  const stage = `${here} ${question.help}`
  const nothingYet = turn === 1 && question.help === 'none'
  const open = words ?? nothingYet
  const turnWords = (next: boolean) => after(() => setWords(next))

  // What is read or said before the pieces.
  const before =
    presentation && open ? (
      <Opening words={presentation} calm={calm} follow={follow} goOn={turnWords(false)} />
    ) : at.explanation === 'waiting' && silent !== here ? (
      <Explaining
        key={here}
        question={question}
        follow={follow}
        explain={(explanation) => after(() => explain(explanation))()}
        sayNothing={after(() => setSilent(here))}
      />
    ) : calm && read !== stage ? (
      <Reading
        key={stage}
        lesson={at}
        follow={follow}
        tip={tip}
        goOn={after(() => setRead(stage))}
      />
    ) : null
  if (before) {
    return (
      <Around world={world} found={at.found}>
        {before}
      </Around>
    )
  }

  const Answering = ANSWERING[world]
  const again = presentation && (
    <button type="button" className="read-again" onClick={turnWords(true)}>
      {opening.again}
    </button>
  )
  const give = (choice: Choice) => after(() => answer(choice))()
  return (
    <>
      <Answering
        key={stage}
        lesson={at}
        follow={follow}
        tip={calm ? null : tip}
        sending={sending}
        answer={give}
        help={after(help)}
        calm={calm}
        more={calm && again}
      />
      {speak && (
        <Aloud
          key={`say ${stage}`}
          speak={speak}
          question={question}
          sending={sending}
          answer={give}
        />
      )}
      {!calm && again}
    </>
  )
}

/** To say the same answers, by the names that are written next to the pieces. */
function Aloud(props: {
  speak: Speak
  question: Question
  sending: boolean
  answer: (choice: Choice) => void
}) {
  const { speak, question, sending, answer } = props
  const { lesson } = useI18n().texts
  const name = (side: Side) =>
    lesson[question.scene][side].replace('{parts}', String(question[side]))
  const names = { first: name('first'), second: name('second'), unsure: lesson.unsure }
  return speak({ pieces: question, names, sending, answer })
}
