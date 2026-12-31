import { useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Lesson as At } from '../api/lesson'
import { useLesson } from '../model/useLesson'
import { Asking } from './Asking'
import { Explaining } from './Explaining'
import { Seeing } from './Seeing'
import { Slip } from './Slip'

/** For a child. The server judges: this only draws what it says. The tip is shown with the strips, never before. */
export function Lesson({ tip }: { tip?: ReactNode }) {
  const { locale, texts } = useI18n()
  const { lesson: words } = texts
  const { place, failed, sending, start, answer, help, explain, goOn } = useLesson(locale)
  // On arrival the page is read from its top. After a gesture, what follows it is read.
  const [touched, setTouched] = useState(false)
  // The answer about which the child said nothing. The page asks again after a new visit.
  const [silent, setSilent] = useState<string>()
  const after = (gesture: () => unknown) => () => {
    setTouched(true)
    void gesture()
  }
  const { step } = place
  if (step === 'checking' || step === 'unknown') {
    return (
      <Slip key={step} follow={touched}>
        <p className="statement" role="status">
          {words[step]}
        </p>
        {step === 'unknown' && <p>{words.unknownDetail}</p>}
      </Slip>
    )
  }
  if (step === 'seeing') {
    return <Seeing {...place} goOn={() => goOn(place.then)} />
  }
  const at = step === 'at' ? place.lesson : null
  const turn = `${at?.session_id} ${at?.turn}`
  return (
    <>
      {failed && (
        <p className="problem" role="alert">
          {words.failed}
        </p>
      )}
      {at?.question && at.explanation === 'waiting' && silent !== turn ? (
        <Explaining
          key={turn}
          question={at.question}
          follow={touched}
          explain={(explanation) => after(() => explain(at, explanation))()}
          sayNothing={after(() => setSilent(turn))}
        />
      ) : at?.question ? (
        <Asking
          key={`${turn} ${at.question.help}`}
          lesson={at}
          follow={touched}
          tip={tip}
          sending={sending}
          answer={(choice) => after(() => answer(at, choice))()}
          help={after(() => help(at))}
        />
      ) : (
        <>
          <Slip key={at?.state} follow={touched}>
            <Outside state={at?.state} />
          </Slip>
          <button type="button" onClick={after(start)}>
            {sending ? words.sending : at ? words.again : words.start}
          </button>
        </>
      )}
    </>
  )
}

/** Before a lesson, or after its end. */
function Outside({ state }: { state: At['state'] | undefined }) {
  const { lesson } = useI18n().texts
  if (!state) return <p className="statement">{lesson.about}</p>
  const end = state === 'done' ? 'done' : 'toSeeAgain'
  return (
    <>
      <p className="statement">{lesson[end]}</p>
      <p>{lesson[`${end}Detail`]}</p>
    </>
  )
}
