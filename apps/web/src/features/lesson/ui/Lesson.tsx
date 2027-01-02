import { useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Lesson as At } from '../api/lesson'
import type { Speak } from './Turn'
import type { View } from '../api/view'
import type { useLesson } from '../model/useLesson'
import type { World } from '../../../shared/world'
import { Around } from './Around'
import { Seeing } from './Seeing'
import { Slip } from '../../../design/bench/Slip'
import { Turn } from './Turn'

interface Props {
  /** Where the lesson is, and what can be done. */
  now: ReturnType<typeof useLesson>
  /** Undefined until the server said it: the lesson waits, because a place would change under the child. */
  world: World | undefined
  /** How it is seen, and undefined for the same reason. */
  view: View | undefined
  /** The child changed it: what follows is read. */
  moved: boolean
  tip?: ReactNode
  speak?: Speak
}

/** For a child. The server judges: this only draws what it says. The tip is shown with the strips, never before. */
export function Lesson({ now, world, view, moved, tip, speak }: Props) {
  const { lesson: words } = useI18n().texts
  const { place, failed, sending, start, answer, help, explain, goOn } = now
  // On arrival the page is read from its top. After a gesture, what follows it is read.
  const [touched, setTouched] = useState(false)
  const follow = touched || moved
  const after = (gesture: () => unknown) => () => {
    setTouched(true)
    void gesture()
  }
  const { step } = place
  if (!world || !view || step === 'checking' || step === 'unknown') {
    const said = step === 'unknown' ? step : 'checking'
    return (
      <Slip key={said} follow={touched}>
        <p className="statement" role="status">
          {words[said]}
        </p>
        {step === 'unknown' && <p>{words.unknownDetail}</p>}
      </Slip>
    )
  }
  if (step === 'seeing') {
    return (
      <Around world={world} found={place.then.found}>
        <Seeing {...place} goOn={() => goOn(place.then)} />
      </Around>
    )
  }
  const at = step === 'at' ? place.lesson : null
  return (
    <>
      {failed && (
        <p className="problem" role="alert">
          {words.failed}
        </p>
      )}
      {at?.question ? (
        // Another lesson starts from nothing: its words are read before its first question.
        <Turn
          key={at.session_id}
          world={world}
          calm={view.calm}
          at={at}
          follow={follow}
          tip={tip}
          speak={speak}
          sending={sending}
          after={after}
          answer={(choice) => answer(at, choice)}
          help={() => help(at)}
          explain={(explanation) => explain(at, explanation)}
        />
      ) : (
        <Around world={world} found={at?.found ?? 0} over={at !== null}>
          <Slip key={at?.state} follow={follow}>
            <Outside at={at} />
          </Slip>
          <button type="button" onClick={after(start)}>
            {sending ? words.sending : at ? words.again : words.start}
          </button>
        </Around>
      )}
    </>
  )
}

/** Before a lesson, or after its end. */
function Outside({ at }: { at: At | null }) {
  const { locale, texts } = useI18n()
  const { lesson } = texts
  if (!at) return <p className="statement">{lesson.about}</p>
  const end = at.state === 'done' ? 'done' : 'toSeeAgain'
  // The day has no hour: without this, it is the day before in America.
  const day = new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'long', timeZone: 'UTC' })
  return (
    <>
      <p className="statement">{lesson[end]}</p>
      <p>
        {at.again_on
          ? lesson[`${end}From`].replace('{day}', day.format(new Date(at.again_on)))
          : lesson[`${end}Detail`]}
      </p>
    </>
  )
}
