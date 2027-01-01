import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'

/** On the start page. The server refuses the lessons that wait to a child anyway. */
export function LessonsDoor({ reader }: { reader: 'adult' | 'learner' | 'nobody' }) {
  const { locale, texts } = useI18n()
  const { door } = texts.lessons
  return (
    <>
      <Answer>{reader === 'learner' ? door.learner : door.adult}</Answer>
      <p className="note">{reader === 'learner' ? door.learnerDetail : door.adultDetail}</p>
      {reader === 'adult' && (
        <a className="button" href={`/lessons?lang=${locale}`}>
          {door.open}
        </a>
      )}
    </>
  )
}
