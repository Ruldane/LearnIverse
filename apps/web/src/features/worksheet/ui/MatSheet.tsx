import { useI18n } from '../../../shared/i18n/I18n'
import type { Worksheet } from '../api/worksheet'
import { Activity, Idea, Who } from './Parts'
import { Fraction, isDrawn, ToDraw } from './Pieces'

/** The gesture: a circle around the bigger fraction. */
export function MatSheet({ sheet }: { sheet: Worksheet }) {
  const { worksheet: texts } = useI18n().texts
  return (
    <>
      <Who sheet={sheet} />
      <Idea sheet={sheet} />
      <h2>{texts.exercises}</h2>
      <ol aria-label={texts.exercises}>
        {sheet.exercises.map((exercise, place) => (
          <li key={place}>
            <p>{exercise.statement}</p>
            <ToDraw exercise={exercise} />
            {!isDrawn(exercise) && (
              <>
                <p className="to-circle">
                  <Fraction parts={exercise.first} />
                  <Fraction parts={exercise.second} />
                </p>
                <div className="lines" aria-hidden="true" />
              </>
            )}
          </li>
        ))}
      </ol>
      <Activity sheet={sheet} />
    </>
  )
}
