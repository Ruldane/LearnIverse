import { Lesson } from '../../features/lesson/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** One thing to do at a time, on the mat itself. The place in the lesson is kept by the server. */
export function LearnPage() {
  const { locale, texts } = useI18n()
  const { lesson } = texts
  return (
    <div className="desk bench">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {lesson.back}
        </a>
        <LanguageLinks />
      </header>
      <main>
        <h1>{lesson.title}</h1>
        <Lesson />
      </main>
      <footer>{lesson.trouble}</footer>
    </div>
  )
}
