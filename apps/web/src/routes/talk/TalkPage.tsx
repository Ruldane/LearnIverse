import { useSession } from '../../features/account/public'
import { useFamily } from '../../features/family-space/public'
import { Numbers, TellTheOwner } from '../../features/talk/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** Who can help a child, now. Everything that matters is written before the server is asked anything. */
export function TalkPage() {
  const { locale, texts } = useI18n()
  const { talk } = texts
  const { state } = useFamily(useSession() === 'signedIn')
  return (
    <div className="desk bench talk">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <LanguageLinks />
      </header>
      <main>
        <h1>{talk.title}</h1>
        <p className="first">{talk.first}</p>
        <Numbers />
        <section className="slip" aria-labelledby="adult">
          <h2 id="adult">{talk.adult}</h2>
          <p>{talk.adultDetail}</p>
        </section>
        {state.step === 'learner' && <TellTheOwner />}
        {(state.step === 'open' || state.step === 'none') && <p>{talk.forAdults}</p>}
      </main>
    </div>
  )
}
