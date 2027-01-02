import { Clues } from '../../../design/workshop/Clues'
import { useI18n } from '../../../shared/i18n/I18n'

/** The mark of progress of the workshop: what was found, and never what was not. */
export function Trail({ found, tied = false }: { found: number; tied?: boolean }) {
  const { workshop } = useI18n().texts
  return (
    <div className="trail-side">
      <Clues found={found} tied={tied} />
      <p>{found ? workshop.clues.replace('{found}', String(found)) : workshop.none}</p>
    </div>
  )
}
