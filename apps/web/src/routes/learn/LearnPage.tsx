import { Lesson, Places, keeping, worldOf } from '../../features/lesson/public'
import { TalkLink } from '../../features/talk/public'
import { Companion, Tip, useChosenTeacher } from '../../features/teacher/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** One thing to do at a time, in the place that the address names. The place in the lesson is kept by the server. */
export function LearnPage() {
  const { locale, texts } = useI18n()
  const { lesson } = texts
  const teacher = useChosenTeacher(locale)
  const world = worldOf(location.search)
  return (
    <div className={world === 'harbour' ? 'bench harbour' : 'desk bench'}>
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {lesson.back}
        </a>
        <TalkLink />
        <LanguageLinks also={keeping(world)} />
      </header>
      <main>
        <div className="lesson-head">
          <h1>{lesson.title}</h1>
          {teacher && <Companion teacher={teacher} />}
        </div>
        <Lesson world={world} tip={teacher && <Tip teacher={teacher} />} />
      </main>
      <Places world={world} />
      <footer>{lesson.trouble}</footer>
    </div>
  )
}
