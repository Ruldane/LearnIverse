import { useEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Listening } from '../api/understand'
import type { Moment } from '../model/sayIt'
import { useHold } from '../model/useHold'
import type { Microphone } from '../model/useMicrophone'
import { useSaying } from '../model/useSaying'
import { Drawing, Level } from './Level'

export interface Props<Answer extends string> {
  microphone: Microphone
  listening: Listening<Answer>
  /** What is asked, and what is told. */
  texts: ReturnType<typeof useI18n>['texts']['microphone']['say']
  /** Each answer, as it is written on the page. */
  names: Record<Answer, string>
  /** An answer is on its way. */
  sending: boolean
  answer: (said: Answer) => void
}

/** To say something in the place of touching it. What was understood is read and confirmed before it counts. */
export function SayIt<Answer extends string>(props: Props<Answer>) {
  const { microphone, listening, texts, names, sending, answer } = props
  const { talk } = useI18n().texts
  const { may, open, moment, understood, level, begin, done, refuse } = useSaying(
    microphone,
    listening,
  )
  const { onPointerDown, released, onClick } = useHold(open, begin, done)
  const button = useRef<HTMLButtonElement>(null)
  const hearing = moment === 'hearing'
  if (!may && moment !== 'takenBack') return null
  return (
    <section className="say-it" aria-label={texts.title}>
      {may && (
        <>
          <button
            type="button"
            className="say"
            ref={button}
            onPointerDown={onPointerDown}
            onPointerUp={() => released(hearing)}
            onPointerCancel={() => released(hearing)}
            onClick={onClick}
            onContextMenu={(event) => event.preventDefault()}
          >
            <Drawing open={open} />
            {open ? texts.done : texts.say}
          </button>
          <p>{texts.how}</p>
        </>
      )}
      {open && (
        <div className="hearing">
          <Level level={hearing ? level : 0} />
        </div>
      )}
      <Told moment={moment} texts={texts} />
      {understood && (
        <div className="understood">
          <p className="statement" role="status">
            {texts.heard} <strong>{names[understood]}</strong>
          </p>
          <button type="button" aria-disabled={sending} onClick={() => answer(understood)}>
            {texts.yes}
          </button>
          <button
            type="button"
            onClick={() => {
              refuse()
              button.current?.focus()
            }}
          >
            {texts.no}
          </button>
        </div>
      )}
      {may && <p className="note">{texts.only.replace('{talk}', talk.title)}</p>}
    </section>
  )
}

/** What happens, or why nothing did. */
function Told(props: { moment: Moment | 'again' | undefined; texts: Props<string>['texts'] }) {
  const { moment, texts } = props
  const { child } = useI18n().texts.microphone
  const why = useRef<HTMLParagraphElement>(null)
  useEffect(() => {
    // The button that had the keyboard went away.
    if (moment === 'takenBack' && document.activeElement === document.body) why.current?.focus()
  }, [moment])
  switch (moment) {
    case undefined:
    case 'closed':
      return null
    case 'asking':
      return <p role="status">{child.asking}</p>
    case 'hearing':
    case 'understanding':
    case 'again':
      return <p role="status">{texts[moment]}</p>
    case 'nothing':
    case 'silent':
    case 'trouble':
      return <p role="alert">{texts[moment]}</p>
    default:
      return (
        <p role="alert" ref={why} tabIndex={-1}>
          {child.problems[moment]}
        </p>
      )
  }
}
