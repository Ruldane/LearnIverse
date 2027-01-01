import { useSession } from '../../features/account/public'
import { useFamily } from '../../features/family-space/public'
import { ChildLesson } from '../../features/lesson-draft/public'
import { PagesThatLeave } from '../../features/page-permission/public'
import { useProfiles } from '../../features/profiles/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** Where an adult asks for a lesson, reads it and decides, before the child does it. */
export function LessonsPage() {
  const { locale, texts } = useI18n()
  return (
    <div className="desk bench lessons">
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <LanguageLinks />
      </header>
      <main>
        <h1>{texts.lessons.title}</h1>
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
  const { lessons } = useI18n().texts
  const { profiles } = useProfiles(workspaceId)
  if (!profiles) return <Closed why={profiles === null ? 'unknown' : 'checking'} />
  const [first, ...others] = profiles
  if (!first) return <Closed why="noChild" />
  return (
    <>
      <p className="about">{lessons.about}</p>
      <ChildLesson
        workspaceId={workspaceId}
        learners={[first, ...others]}
        asking={(child, form) => (
          <PagesThatLeave {...{ workspaceId, child }}>{form}</PagesThatLeave>
        )}
      />
    </>
  )
}

/** No lesson: one sentence, and the way back is above. */
function Closed({ why }: { why: 'checking' | 'signedOut' | 'learner' | 'noChild' | 'unknown' }) {
  const { closed } = useI18n().texts.lessons
  return (
    <div className="slip" role="status">
      <p>
        <strong>{closed[why]}</strong>
      </p>
      {why !== 'checking' && <p>{closed.detail}</p>}
    </div>
  )
}
