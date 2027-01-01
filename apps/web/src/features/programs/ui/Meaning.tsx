import { useI18n } from '../../../shared/i18n/I18n'
import type { Grade } from '../api/followed'
import type { Territory } from '../api/programs'
import { cardOf } from './card'

/** What the written answer changes on this page. Our notes are short: silence is never the program's. */
export function Meaning(props: {
  follows: string
  grades: readonly Grade[]
  programs: readonly Territory[]
}) {
  const { follow, relation } = useI18n().texts.programs
  const { means } = follow
  const { follows, grades, programs } = props
  if (follows === 'unknown' || follows === 'not_listed') return <p>{means[follows]}</p>
  const grade = grades.find(({ id }) => id === follows)
  if (!grade) return <p>{means.gone}</p>
  const there = programs.find(({ jurisdiction }) => jurisdiction === grade.jurisdiction)
  const noted = (there?.passages ?? []).flatMap((passage, place) =>
    passage.grade === grade.name ? [{ passage, card: cardOf(grade.jurisdiction, place) }] : [],
  )
  if (!noted.length) return <p>{means.none.replace('{grade}', grade.name)}</p>
  return noted.map(({ passage, card }) => (
    <p key={card}>
      {means.noted.replace('{grade}', grade.name)} <strong>{relation[passage.relation]}</strong>{' '}
      <a href={`#${card}`}>{means.see.replace('{grade}', grade.name)}</a>
    </p>
  ))
}
