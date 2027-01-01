import { useSession } from '../../features/account/public'
import { useFamily } from '../../features/family-space/public'
import { Closed, Programs } from '../../features/programs/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** Where official school texts ask for what the lesson teaches, for an adult. */
export function ProgramsPage() {
  const { locale, texts } = useI18n()
  return (
    <div className="desk bench programs">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <LanguageLinks />
      </header>
      <main>
        <h1>{texts.programs.title}</h1>
        <ForAnAdult />
      </main>
    </div>
  )
}

function ForAnAdult() {
  const session = useSession()
  const { state } = useFamily(session === 'signedIn')
  if (session !== 'signedIn') return <Closed why={session} />
  // A family space is not needed to read a public text.
  if (state.step === 'open' || state.step === 'none') return <Programs />
  return <Closed why={state.step} />
}
