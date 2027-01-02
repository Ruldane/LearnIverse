import { useI18n } from '../../../shared/i18n/I18n'
import type { Teacher } from '../api/teachers'
import { Drawing } from './Drawing'

/** The teacher of a child, next to what they do. "You chose", because a drawing is not somebody who is there. */
export function Companion({ teacher }: { teacher: Teacher }) {
  const { texts } = useI18n()
  return (
    <p className="companion">
      <Drawing of={teacher.id} />
      <span>{texts.teacher.withYou.replace('{name}', teacher.name)}</span>
    </p>
  )
}

/** Helps to compare, so it goes with the strips and never before them. */
export function Tip({ teacher }: { teacher: Teacher }) {
  const { texts } = useI18n()
  return (
    <p className="tip" data-aloud>
      <strong>{texts.teacher.tip.replace('{name}', teacher.name)}</strong> {teacher.looking}
    </p>
  )
}
