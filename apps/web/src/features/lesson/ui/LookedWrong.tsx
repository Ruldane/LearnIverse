import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { SeenTrouble } from '../api/records'

/** For an adult, inside the lesson where it happened: which question, and what. */
export function LookedWrong({ troubles }: { troubles: readonly SeenTrouble[] }) {
  const { records, trouble } = useI18n().texts
  const title = useId()
  const pieces = ({ first, second }: SeenTrouble) =>
    records.pieces.replace('{first}', String(first)).replace('{second}', String(second))
  return (
    <>
      <p id={title} className="note">
        {trouble.read.title}
      </p>
      <ul aria-labelledby={title}>
        {troubles.map((one) => (
          <li key={`${one.turn} ${one.what}`}>
            {trouble.read.line
              .replace('{pieces}', pieces(one))
              .replace('{what}', trouble.read.what[one.what])}
          </li>
        ))}
      </ul>
      <p className="note">{trouble.read.detail}</p>
    </>
  )
}
