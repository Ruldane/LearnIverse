import { useId, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { SUBJECTS, type Subject } from '../api/briefs'
import { BriefOfOneChild } from './BriefOfOneChild'
import { Line } from '../../../design/sheet/Line'

interface Child {
  id: string
  alias: string
}

/** For an adult: a sentence to complete, for one child and one subject at a time. */
export function LearningBrief(props: { workspaceId: string; learners: readonly Child[] }) {
  const { brief: texts } = useI18n().texts
  const { workspaceId, learners } = props
  const [chosen, setChosen] = useState<string>()
  const [subject, setSubject] = useState<Subject>('mathematics')
  const title = useId()
  const child = learners.find(({ id }) => id === chosen) ?? learners[0]
  if (!child) return null
  return (
    <section className="brief" aria-labelledby={title}>
      <h3 id={title}>{texts.title}</h3>
      <Line
        label={texts.child}
        value={child.id}
        choices={learners.map(({ id, alias }) => [id, alias])}
        choose={setChosen}
      />
      <Line
        label={texts.subject}
        value={subject}
        choices={SUBJECTS.map((name) => [name, texts.subjects[name]])}
        choose={(name) => setSubject(name as Subject)}
      />
      {/* Another child starts from nothing: no answer passes from one to the other. */}
      <BriefOfOneChild
        key={child.id}
        workspaceId={workspaceId}
        profileId={child.id}
        subject={subject}
      />
      <p className="note">{texts.detail}</p>
    </section>
  )
}
