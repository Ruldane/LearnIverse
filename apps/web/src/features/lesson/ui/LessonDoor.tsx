import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { MyToday } from './MyToday'

/** On the start page: the way in for a child, an explanation for an adult. */
export function LessonDoor({ learner }: { learner: boolean }) {
  const { locale, texts } = useI18n()
  const { door } = texts.lesson
  if (!learner) {
    return (
      <>
        <Answer>{door.adult}</Answer>
        <p className="note">{door.adultDetail}</p>
      </>
    )
  }
  return (
    <>
      <Answer>{door.learner}</Answer>
      <p className="note">{door.learnerDetail}</p>
      <a className="button" href={`/learn?lang=${locale}`}>
        {door.open}
      </a>
      <MyToday />
    </>
  )
}
