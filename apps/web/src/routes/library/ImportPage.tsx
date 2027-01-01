import { useSession } from '../../features/account/public'
import { useFamily } from '../../features/family-space/public'
import { Pages } from '../../features/imports/public'
import { PermissionSlip } from '../../features/page-permission/public'
import { useProfiles } from '../../features/profiles/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** The mat where an adult prepares a page, next to the folders of the children. */
export function ImportPage() {
  const { locale, texts } = useI18n()
  return (
    <div className="desk bench library">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <LanguageLinks />
      </header>
      <main>
        <h1>{texts.pages.title}</h1>
        <ForAnAdult />
      </main>
    </div>
  )
}

function ForAnAdult() {
  const session = useSession()
  const { state } = useFamily(session === 'signedIn')
  if (session !== 'signedIn') return <Closed why={session} />
  if (state.step === 'open') return <WithChildren workspaceId={state.id} />
  return <Closed why={state.step === 'none' ? 'noChild' : state.step} />
}

function WithChildren({ workspaceId }: { workspaceId: string }) {
  const { pages } = useI18n().texts
  const { profiles } = useProfiles(workspaceId)
  if (!profiles) return <Closed why={profiles === null ? 'unknown' : 'checking'} />
  const [first, ...others] = profiles
  if (!first) return <Closed why="noChild" />
  return (
    <>
      <p className="about">{pages.about}</p>
      <Pages
        workspaceId={workspaceId}
        learners={[first, ...others]}
        under={(child, seen) => <PermissionSlip {...{ workspaceId, child, seen }} />}
      />
    </>
  )
}

/** No mat and no folder: one sentence, and the way back is above. */
function Closed({ why }: { why: 'checking' | 'signedOut' | 'learner' | 'noChild' | 'unknown' }) {
  const { closed } = useI18n().texts.pages
  return (
    <div className="slip" role="status">
      <p>
        <strong>{closed[why]}</strong>
      </p>
      {why !== 'checking' && <p>{closed.detail}</p>}
    </div>
  )
}
