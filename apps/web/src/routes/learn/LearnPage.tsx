import { Lesson } from '../../features/lesson/public'
import { TalkLink } from '../../features/talk/public'
import { Companion, Tip, useChosenTeacher } from '../../features/teacher/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** One thing to do at a time, on the mat itself. The place in the lesson is kept by the server. */
export function LearnPage() {
  const { locale, texts } = useI18n()
  const { lesson } = texts
  const teacher = useChosenTeacher(locale)
  return (
    <div className="desk bench">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {lesson.back}
        </a>
        <TalkLink />
        <LanguageLinks />
      </header>
      <main>
        <div className="lesson-head">
          <h1>{lesson.title}</h1>
          {teacher && <Companion teacher={teacher} />}
        </div>
        <Lesson tip={teacher && <Tip teacher={teacher} />} />
      </main>
      <footer>{lesson.trouble}</footer>
    </div>
  )
}
