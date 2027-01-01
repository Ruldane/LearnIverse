import { useState, type ReactNode } from 'react'

import { Line } from '../../../design/sheet/Line'
import { useI18n } from '../../../shared/i18n/I18n'
import { draftOf } from '../api/drafts'
import { LessonOfOneChild } from './LessonOfOneChild'

interface Child {
  id: string
  alias: string
}

/** For an adult: the lesson of one child at a time. */
export function ChildLesson(props: {
  workspaceId: string
  learners: readonly [Child, ...Child[]]
  /** What comes around the form that asks for a lesson, for the child of this number. */
  asking: (child: string, form: ReactNode) => ReactNode
}) {
  const { lessons: texts } = useI18n().texts
  const { workspaceId, learners, asking } = props
  const [chosen, setChosen] = useState<string>()
  const child = learners.find(({ id }) => id === chosen) ?? learners[0]
  return (
    <>
      <div className="for-whom">
        <Line
          label={texts.child}
          value={child.id}
          choices={learners.map(({ id, alias }) => [id, alias])}
          choose={setChosen}
        />
      </div>
      {/* Another child starts from nothing: no lesson passes from one to the other. */}
      <LessonOfOneChild
        key={child.id}
        address={draftOf(workspaceId, child.id)}
        child={child.alias}
        asking={(form) => asking(child.id, form)}
      />
    </>
  )
}
