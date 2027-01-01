import { useSession } from '../../features/account/public'
import { Alerts, ForTheOwner } from '../../features/alerts/public'
import { useFamily } from '../../features/family-space/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** What children said, for the person who runs the application. */
export function AlertsPage() {
  const { locale, texts } = useI18n()
  return (
    <div className="desk bench alerts">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <LanguageLinks />
      </header>
      <main>
        <h1>{texts.alerts.title}</h1>
        <ForAnAdult />
      </main>
    </div>
  )
}

/** In the session of a child, the page does not even ask. */
function ForAnAdult() {
  const { alerts } = useI18n().texts
  const session = useSession()
  const { state } = useFamily(session === 'signedIn')
  if (session === 'signedOut' || state.step === 'learner') return <ForTheOwner />
  if (state.step === 'open' || state.step === 'none') return <Alerts />
  return (
    <p className="slip" role="status">
      {session === 'unknown' || state.step === 'unknown' ? alerts.unknown : alerts.checking}
    </p>
  )
}
