import { choosePaper, PAPERS } from '../../design/paper/paper'
import { AnswerKey, Worksheet } from '../../features/worksheet/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'
import { WORLDS } from '../../shared/world'

/** The sheet as it will be on paper. The worksheet and its key have two addresses, never one page. */
export function PrintPage() {
  const { locale, texts } = useI18n()
  const paper = choosePaper(location.search, navigator.languages)
  const taken = new URLSearchParams(location.search).get('world')
  const world = WORLDS.find((one) => one === taken)
  const kept = world ? `&world=${world}` : ''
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
              href={`?lang=${locale}&paper=${name}${kept}`}
              aria-current={name === paper ? 'true' : undefined}
            >
              {label}
            </a>
          ))}
        </nav>
        <LanguageLinks also={`&paper=${paper}${kept}`} />
      </header>
      <main>
        {location.pathname === '/print/answers' ? (
          <AnswerKey paper={paper} />
        ) : (
          <Worksheet paper={paper} asked={world ?? 'chosen'} />
        )}
      </main>
    </div>
  )
}
