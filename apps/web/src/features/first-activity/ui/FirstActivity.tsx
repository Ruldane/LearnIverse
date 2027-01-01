import { useState } from 'react'

import { Slip } from '../../../design/bench/Slip'
import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Problem } from '../api/problem'
import { useProblem } from '../model/useProblem'
import { Asking } from './Asking'

/** For a child. The server judges. Why they get this problem is never on the page. */
export function FirstActivity() {
  const { locale, texts } = useI18n()
  const { activity } = texts
  const { problem, failed, sending, answer, again } = useProblem(locale)
  // On arrival the page is read from its top. After a gesture, what follows it is read.
  const [touched, setTouched] = useState(false)
  const after = (gesture: () => unknown) => {
    setTouched(true)
    void gesture()
  }
  if (!problem) {
    const step = problem === null ? 'unknown' : 'checking'
    return (
      <>
        <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
          {activity[step]}
        </Answer>
        {step === 'unknown' && <p className="note">{activity.reload}</p>}
      </>
    )
  }
  const here = `${problem.problem} ${problem.run}.${problem.turn}`
  return (
    <>
      <Answer>{activity.title}</Answer>
      {failed && (
        <p className="problem" role="alert">
          {activity.failed}
        </p>
      )}
      {problem.state === 'asking' ? (
        <Asking
          key={here}
          at={problem}
          follow={touched}
          sending={sending}
          answer={(said) => after(() => answer(problem, said))}
        />
      ) : (
        <>
          <Slip key={here} follow={touched}>
            <End at={problem} />
          </Slip>
          <button type="button" onClick={() => after(again)}>
            {sending ? activity.sending : activity.again}
          </button>
        </>
      )}
    </>
  )
}

/** What the child tells is for somebody near them: nobody here judges an explanation. */
function End({ at }: { at: Problem }) {
  const { activity } = useI18n().texts
  if (at.state === 'done') {
    return (
      <>
        <p className="statement">{activity.done}</p>
        <p>{activity.doneDetail}</p>
      </>
    )
  }
  return (
    <>
      <p>{activity.toSeeAgain}</p>
      <p className="statement">{at.solution}</p>
      <p>{activity.toSeeAgainDetail}</p>
    </>
  )
}
