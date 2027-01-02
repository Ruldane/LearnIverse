import { useI18n } from '../../../shared/i18n/I18n'
import type { Worksheet } from '../api/worksheet'
import { Strips } from './Pieces'

/** Who works, and what for. */
export function Who({ sheet: { goal } }: { sheet: Worksheet }) {
  const { worksheet: texts } = useI18n().texts
  return (
    <>
      <p className="by-hand">
        <span>{texts.name}</span>
        <span>{texts.date}</span>
      </p>
      <p>{goal}</p>
    </>
  )
}

/** Solved, in the same words on the sheet of each place. */
export function Idea({ sheet: { idea, example } }: { sheet: Worksheet }) {
  const { worksheet: texts } = useI18n().texts
  return (
    <section className="solved">
      <h2>{texts.idea}</h2>
      <p>{idea}</p>
      <Strips pair={example} drawn="solved" />
      <p>{example.statement}</p>
    </section>
  )
}

export function Activity({ sheet: { activity } }: { sheet: Worksheet }) {
  const { worksheet: texts } = useI18n().texts
  return (
    <section>
      <h2>{texts.activity}</h2>
      <p>{activity}</p>
    </section>
  )
}
