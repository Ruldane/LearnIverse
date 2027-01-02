import { useEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Pieces, Understood } from '../api/understand'
import type { Saying } from '../model/sayIt'
import { useHold } from '../model/useHold'
import type { Microphone } from '../model/useMicrophone'
import { useSaying } from '../model/useSaying'
import { Drawing, Level } from './Level'

type Answer = Exclude<Understood, 'nothing'>

interface Props {
  microphone: Microphone
  pieces: Pieces
  /** The name of each answer, as it is written next to its piece. */
  names: Record<Answer, string>
  /** An answer is on its way to the lesson. */
  sending: boolean
  answer: (said: Answer) => void
}

/** To say an answer in the place of touching it. What was understood is read and confirmed before it counts. */
export function SayIt({ microphone, pieces, names, sending, answer }: Props) {
  const { microphone: words, talk } = useI18n().texts
  const texts = words.say
  const { may, open, saying, level, begin, done, refuse } = useSaying(microphone, pieces)
  const { onPointerDown, released, onClick } = useHold(open, begin, done)
  const button = useRef<HTMLButtonElement>(null)
  const hearing = saying === 'hearing'
  const understood =
    saying === 'first' || saying === 'second' || saying === 'unsure' ? saying : null
  if (!may && saying !== 'takenBack') return null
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
      <Told saying={saying} />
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
function Told({ saying }: { saying: Saying | 'again' | undefined }) {
  const { say: texts, child } = useI18n().texts.microphone
  const why = useRef<HTMLParagraphElement>(null)
  useEffect(() => {
    // The button that had the keyboard went away.
    if (saying === 'takenBack' && document.activeElement === document.body) why.current?.focus()
  }, [saying])
  switch (saying) {
    case undefined:
    case 'closed':
    case 'first':
    case 'second':
    case 'unsure':
      return null
    case 'asking':
      return <p role="status">{child.asking}</p>
    case 'hearing':
    case 'understanding':
    case 'again':
      return <p role="status">{texts[saying]}</p>
    case 'nothing':
    case 'silent':
    case 'trouble':
      return <p role="alert">{texts[saying]}</p>
    default:
      return (
        <p role="alert" ref={why} tabIndex={-1}>
          {child.problems[saying]}
        </p>
      )
  }
}
