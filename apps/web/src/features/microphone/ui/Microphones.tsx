import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WithName } from '../../../shared/i18n/WithName'
import type { Allows, Choice } from '../api/choices'
import { useChoices } from '../model/useChoices'

interface Child {
  id: string
  alias: string
}

/** For an adult: one line for each child, with what is true now and what can be done. */
export function Microphones(props: { workspaceId: string; learners: readonly Child[] }) {
  const { adult: texts } = useI18n().texts.microphone
  const { workspaceId, learners } = props
  const { choices, said, busy, change } = useChoices(workspaceId, learners.length)
  const title = useId()
  if (!learners.length) return null
  return (
    <section className="microphones" aria-labelledby={title}>
      <h3 id={title}>{texts.title}</h3>
      <p className="note">{texts.detail}</p>
      <p className="note">{texts.detailAnswering}</p>
      <div role="status">{said && <p className="problem">{texts.refused[said]}</p>}</div>
      {choices && (
        <ul>
          {learners.map(({ id, alias }) => {
            const choice = choices.get(id)
            return (
              choice && (
                <Line
                  key={id}
                  alias={alias}
                  choice={choice}
                  busy={busy}
                  change={(allows) => void change(id, allows)}
                />
              )
            )
          })}
        </ul>
      )}
      {choices === undefined && <p>{texts.checking}</p>}
      {choices !== undefined && !learners.every(({ id }) => choices?.has(id)) && (
        <p className="problem">{texts.unknown}</p>
      )}
    </section>
  )
}

function Line(props: {
  alias: string
  choice: Choice
  busy: boolean
  change: (allows: Allows) => void
}) {
  const { locale, texts } = useI18n()
  const { adult: words } = texts.microphone
  const { alias, choice, busy, change } = props
  const { allows, last } = choice
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeStyle: 'short' })
  // The first one opens or closes. The second one says for what.
  const wishes: Allows[] = [
    allows === 'nothing' ? 'trying' : 'nothing',
    allows === 'answering' ? 'trying' : 'answering',
  ]
  const toDo = { ...words.wishes, trying: words[allows === 'nothing' ? 'open' : 'less'] }
  return (
    <li>
      <p>
        <bdi className="pen">{alias}</bdi>
        <strong>{words[allows]}</strong>
        {last &&
          ` ${words.who[allows][last.by_me ? 'me' : 'other'].replace('{day}', day.format(new Date(last.at)))}`}
      </p>
      {wishes.map((wish, place) => (
        // The same place keeps the keyboard, whatever it says next.
        <button key={place} type="button" aria-disabled={busy} onClick={() => change(wish)}>
          <WithName text={toDo[wish]} name={alias} />
        </button>
      ))}
    </li>
  )
}
