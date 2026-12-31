import { choosePaper, PAPERS } from '../../design/paper/paper'
import { AnswerKey, Worksheet } from '../../features/worksheet/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** The sheet as it will be on paper. The worksheet and its key have two addresses, never one page. */
export function PrintPage() {
  const { locale, texts } = useI18n()
  const paper = choosePaper(location.search, navigator.languages)
  return (
    <div className="desk bench printing">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <nav className="papers" aria-label={texts.worksheet.paper}>
          {Object.entries(PAPERS).map(([name, label]) => (
            <a
              key={name}
              href={`?lang=${locale}&paper=${name}`}
              aria-current={name === paper ? 'true' : undefined}
            >
              {label}
            </a>
          ))}
        </nav>
        <LanguageLinks also={`&paper=${paper}`} />
      </header>
      <main>
        {location.pathname === '/print/answers' ? (
          <AnswerKey paper={paper} />
        ) : (
          <Worksheet paper={paper} />
        )}
      </main>
    </div>
  )
}
