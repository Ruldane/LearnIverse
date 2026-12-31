import { useRef, useState, type FormEvent } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Subject } from '../api/briefs'
import { useBriefs } from '../model/useBriefs'
import { Choices, type Draft } from './Choices'

export function BriefOfOneChild(props: {
  workspaceId: string
  profileId: string
  subject: Subject
}) {
  const { brief: texts } = useI18n().texts
  const { subject } = props
  const { briefs, problem, write, erase, forget } = useBriefs(props.workspaceId, props.profileId)
  // What was chosen and not sent yet, for each subject.
  const [drafts, setDrafts] = useState<{ [Name in Subject]?: Draft | undefined }>({})
  const save = useRef<HTMLButtonElement>(null)
  if (!briefs) {
    return (
      <Answer key={String(briefs)} tone={briefs === null ? 'wrong' : 'pen'}>
        {briefs === null ? texts.unknown : texts.checking}
      </Answer>
    )
  }
  const draft = drafts[subject]
  const written = briefs[subject]
  const shown: Draft = { ...written, ...draft }

  const keep = (next: Draft | undefined) => setDrafts((before) => ({ ...before, [subject]: next }))
  const choose = (next: Draft) => {
    forget()
    keep({ ...draft, ...next })
  }
  const send = async (event: FormEvent) => {
    event.preventDefault()
    const { pace, first_help, minutes } = shown
    if (!pace || !first_help || !minutes) return
    if (await write(subject, { pace, first_help, minutes })) keep(undefined)
  }
  const remove = async () => {
    if (!(await erase(subject))) return
    keep(undefined)
    // The button that was pressed is gone.
    save.current?.focus()
  }
  return (
    <form onSubmit={(event) => void send(event)}>
      <Choices shown={shown} choose={choose} />
      {problem && (
        <p className="problem" role="alert">
          {texts.problems[problem]}
        </p>
      )}
      <p className="note" role="status">
        {draft ? texts.pending : written ? texts.written : texts.nothing}
      </p>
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
