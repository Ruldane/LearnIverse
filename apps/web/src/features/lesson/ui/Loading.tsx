import { useId, useRef, useState, type FormEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Side } from '../api/lesson'
import { useCarry } from '../model/useCarry'
import { Asked } from './Asked'
import type { Props } from './Asking'
import { OnBoard } from './OnBoard'
import { Piece, Words } from './Pieces'

/** At the harbour. A piece is taken, then put on the boat: with one touch only, nothing is answered. */
export function Loading({ lesson, follow, tip, sending, answer, help }: Props) {
  const { question, found } = lesson
  const { lesson: texts, harbour } = useI18n().texts
  const [taken, setTaken] = useState<Side>()
  const [forgotten, setForgotten] = useState(false)
  const boat = useRef<HTMLButtonElement>(null)
  const statement = useId()
  const { pull, grab, wasPulled } = useCarry(boat, answer)
  const cut = question.help === 'strips'
  const nameOf = (side: Side) =>
    texts[question.scene][side].replace('{parts}', String(question[side]))

  const put = (event: FormEvent) => {
    event.preventDefault()
    setForgotten(!taken)
    if (taken) answer(taken)
  }
  return (
    <form className="dock" onSubmit={put}>
      <div className="land">
        <Asked lesson={lesson} follow={follow} id={statement} />
        {cut && tip}
        <div className="quay" role="group" aria-labelledby={statement}>
          {(['first', 'second'] as const).map((side) => (
            <button
              type="button"
              className="cargo"
              key={side}
              aria-pressed={taken === side}
              style={pull?.side === side ? { translate: `${pull.x}px ${pull.y}px` } : undefined}
              onPointerDown={grab(side)}
              onClick={({ detail }) => {
                // A key has no detail: it is never the end of a pull.
                if (!sending && !(detail && wasPulled()))
                  setTaken(taken === side ? undefined : side)
              }}
            >
              <Words question={question} side={side} cut={cut} />
              {taken === side && <em>{harbour.taken}</em>}
              <Piece question={question} side={side} cut={cut} />
            </button>
          ))}
        </div>
        {forgotten && !taken && (
          <p className="problem" role="alert">
            {harbour.takeFirst}
          </p>
        )}
      </div>
      <button type="submit" className="sea" ref={boat} aria-disabled={sending}>
        <OnBoard found={found} />
        <strong className="sign">
          {sending
            ? texts.sending
            : taken
              ? harbour.putThis.replace('{piece}', nameOf(taken))
              : harbour.put}
        </strong>
      </button>
      <Ashore cut={cut} unsure={() => answer('unsure')} help={help} />
    </form>
  )
}

/** What is not a piece: it stays on the land. */
function Ashore({ cut, unsure, help }: { cut: boolean; unsure: () => void; help: () => void }) {
  const { lesson: texts, harbour } = useI18n().texts
  return (
    <div className="ashore">
      <button type="button" onClick={unsure}>
        {texts.unsure}
      </button>
      {!cut && (
        <div className="help-first">
          <button type="button" onClick={help}>
            {texts.helpFirst}
          </button>
          <span>{texts.helpFirstDetail}</span>
        </div>
      )}
      <p>{harbour.kept}</p>
    </div>
  )
}
