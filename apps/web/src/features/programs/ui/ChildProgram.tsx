import { useId, useState } from 'react'

import { Line } from '../../../design/sheet/Line'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Territory } from '../api/programs'
import { ProgramOfOneChild } from './ProgramOfOneChild'

interface Child {
  id: string
  alias: string
}

export interface Family {
  workspaceId: string
  learners: readonly Child[]
}

/** A sentence to complete, for one child at a time. Nobody has to answer. */
export function ChildProgram(props: Family & { programs: readonly Territory[] }) {
  const { follow: texts } = useI18n().texts.programs
  const { workspaceId, learners, programs } = props
  const [chosen, setChosen] = useState<string>()
  const title = useId()
  const child = learners.find(({ id }) => id === chosen) ?? learners[0]
  if (!child) return null
  return (
    <section className="slip followed" aria-labelledby={title}>
      <h2 id={title}>{texts.title}</h2>
      <Line
        label={texts.child}
        value={child.id}
        choices={learners.map(({ id, alias }) => [id, alias])}
        choose={setChosen}
      />
      {/* Another child starts from nothing: no answer passes from one to the other. */}
      <ProgramOfOneChild
        key={child.id}
        workspaceId={workspaceId}
        profileId={child.id}
        programs={programs}
      />
      <p className="note">{texts.detail}</p>
    </section>
  )
}
