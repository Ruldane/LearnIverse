import {
  askedAt,
  HowToSee,
  Lesson,
  Places,
  Trouble,
  useLesson,
  useView,
  useWorld,
} from '../../features/lesson/public'
import { TalkLink } from '../../features/talk/public'
import { Companion, Tip, useChosenTeacher } from '../../features/teacher/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

const SPACE = { mat: 'desk bench', harbour: 'bench harbour', workshop: 'bench workshop' }

/** One thing to do at a time, where the child chose to work. Before it is known, no place is drawn. */
export function LearnPage() {
  const { locale, texts } = useI18n()
  const { lesson } = texts
  const teacher = useChosenTeacher(locale)
  const { world, moved, unsure, choose } = useWorld()
  const seen = useView()
  const now = useLesson(locale)
  const calm = seen.view?.calm
  return (
    <div className={`${world ? SPACE[world] : 'bench'}${calm ? ' calm' : ''}`}>
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {lesson.back}
        </a>
        {/* Whatever a child puts away, somebody to talk to is never far. */}
        <TalkLink />
        {!calm && <LanguageLinks />}
      </header>
      {seen.view && <HowToSee {...seen} view={seen.view} />}
      <main>
        <div className="lesson-head">
          <h1>{lesson.title}</h1>
          {teacher && <Companion teacher={teacher} />}
        </div>
        <Lesson
          now={now}
          world={world}
          view={seen.view}
          moved={moved || seen.moved}
          tip={teacher && <Tip teacher={teacher} />}
        />
      </main>
      {world && !calm && <Places world={world} unsure={unsure} choose={choose} />}
      <footer>
        <Trouble at={askedAt(now.place)} talk={<TalkLink />} />
      </footer>
    </div>
  )
}
