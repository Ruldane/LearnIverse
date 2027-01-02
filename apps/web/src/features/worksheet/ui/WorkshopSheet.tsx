import { useI18n } from '../../../shared/i18n/I18n'
import type { Exercise, Worksheet } from '../api/worksheet'
import { Activity, Idea, Who } from './Parts'
import { Fraction, isDrawn, ToDraw } from './Pieces'

/** The gesture: a sentence to finish with the two fractions. A thread goes from one exercise to the next. */
export function WorkshopSheet({ sheet }: { sheet: Worksheet }) {
  const { worksheet: texts, workshop } = useI18n().texts
  return (
    <>
      <Who sheet={sheet} />
      <Idea sheet={sheet} />
      <h2>{texts.exercises}</h2>
      <ol className="thread" aria-label={texts.exercises}>
        {sheet.exercises.map((exercise, place) => (
          <li key={place}>
            <p>{exercise.statement}</p>
            <ToDraw exercise={exercise} />
            <div className="concluded">
              {!isDrawn(exercise) &&
                [exercise.first, exercise.second].map((parts) => (
                  <span className="hung" key={parts}>
                    <Fraction parts={parts} />
                  </span>
                ))}
              <ToFinish how={exercise.how} />
            </div>
            {!isDrawn(exercise) && (
              <div className="proof">
                <span>{workshop.paper.proof}</span>
                <div className="lines" aria-hidden="true" />
              </div>
            )}
          </li>
        ))}
      </ol>
      <Activity sheet={sheet} />
    </>
  )
}

function ToFinish({ how }: Pick<Exercise, 'how'>) {
  const { paper } = useI18n().texts.workshop
  const { before, between, after } = how === 'share' ? paper.shares : paper.strips
  const gap = <span className="blank" role="img" aria-label={paper.gap} />
  return (
    <p className="to-finish">
      {before} {gap} {between} {gap}
      {after}
    </p>
  )
}
