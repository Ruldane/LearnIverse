import { useRef, useState, type FormEvent } from 'react'

import { Line } from '../../../design/sheet/Line'
import { useI18n } from '../../../shared/i18n/I18n'
import { WITHOUT_GRADE } from '../api/followed'
import type { Territory } from '../api/programs'
import { useFollowed } from '../model/useFollowed'
import { Meaning } from './Meaning'

export function ProgramOfOneChild(props: {
  workspaceId: string
  profileId: string
  programs: readonly Territory[]
}) {
  const { locale, texts: all } = useI18n()
  const { follow: texts, territories } = all.programs
  const { known, problem, write, erase, forget } = useFollowed(props.workspaceId, props.profileId)
  // What was chosen and not sent yet.
  const [draft, setDraft] = useState<string>()
  const save = useRef<HTMLButtonElement>(null)
  if (!known) return <p role="status">{known === null ? texts.unreadable : texts.checking}</p>

  const { grades, written } = known
  const names: Record<string, string> = territories
  const choices = [
    ...WITHOUT_GRADE.map((answer) => [answer, texts[answer]] as const),
    ...grades.map(({ id, jurisdiction, name }) => {
      const place = names[jurisdiction] ?? jurisdiction
      return [id, texts.grade.replace('{territory}', place).replace('{grade}', name)] as const
    }),
  ]
  // A grade that left the list cannot be shown as chosen.
  const shown = choices.find(([id]) => id === (draft ?? written?.follows))?.[0] ?? ''

  const send = async (event: FormEvent) => {
    event.preventDefault()
    if (shown && (await write(shown))) setDraft(undefined)
  }
  const remove = async () => {
    if (!(await erase())) return
    setDraft(undefined)
    // The button that was pressed is gone.
    save.current?.focus()
  }
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  return (
    <form onSubmit={(event) => void send(event)}>
      <Line
        label={texts.program}
        value={shown}
        empty={texts.choose}
        choices={choices}
        choose={(next) => {
          forget()
          setDraft(next)
        }}
      />
      {problem && (
        <p className="problem" role="alert">
          {texts.problems[problem]}
        </p>
      )}
      <p className="note" role="status">
        {draft !== undefined
          ? texts.pending
          : written
            ? texts.written.replace('{day}', day.format(new Date(written.said_on)))
            : texts.nothing}
      </p>
      {written && draft === undefined && (
        <Meaning follows={written.follows} grades={grades} programs={props.programs} />
      )}
      <div className="actions">
        <button type="submit" ref={save}>
          {texts.save}
        </button>
        {written && (
          <button type="button" onClick={() => void remove()}>
            {texts.erase}
          </button>
        )}
      </div>
    </form>
  )
}
