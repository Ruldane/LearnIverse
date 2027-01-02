import { Answer } from '../../design/sheet/Answer'
import { Exercise } from '../../design/sheet/Exercise'
import { Account, useSession, type SessionState } from '../../features/account/public'
import { AlertsNote } from '../../features/alerts/public'
import { FamilySpace, useFamily, type FamilyState } from '../../features/family-space/public'
import { FirstActivity } from '../../features/first-activity/public'
import { PagesDoor } from '../../features/imports/public'
import { LessonDoor } from '../../features/lesson/public'
import { LessonsDoor } from '../../features/lesson-draft/public'
import { FamilyProfiles, LearnerProfile } from '../../features/profiles/public'
import { ProgramsDoor } from '../../features/programs/public'
import { ServerStatus } from '../../features/server-status/public'
import { StudioDoor } from '../../features/studio/public'
import { TalkLink } from '../../features/talk/public'
import { Teacher } from '../../features/teacher/public'
import { WorksheetDoor } from '../../features/worksheet/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

export function StartPage() {
  const { locale, texts } = useI18n()
  const session = useSession()
  const family = useFamily(session === 'signedIn')
  const today = new Intl.DateTimeFormat(locale, { dateStyle: 'long' }).format(new Date())
  return (
    <div className="desk">
      <div className="sheet">
        <header>
          <p className="date">
            {texts.date} <span className="pen">{today}</span>
          </p>
          <LanguageLinks />
          <h1 className="ruled">
            <span>{texts.title}</span>
          </h1>
          <p className="intro">{texts.intro}</p>
          <TalkLink />
          {session === 'signedIn' && readerOf(family.state) === 'adult' && <AlertsNote />}
        </header>
        <main>
          <Exercise number={1} question={texts.server.question}>
            <ServerStatus />
          </Exercise>
          <Exercise number={2} question={texts.account.question}>
            <Account state={session} />
          </Exercise>
          <Exercise number={3} question={texts.family.question}>
            {session === 'signedIn' ? (
              <FamilySpace family={family} />
            ) : (
              <SignInFirst state={session} />
            )}
          </Exercise>
          <Exercise number={4} question={texts.profiles.question}>
            {session === 'signedIn' ? (
              <Learners state={family.state} />
            ) : (
              <SignInFirst state={session} />
            )}
          </Exercise>
          <Exercise number={5} question={texts.teacher.question}>
            {session === 'signedIn' && family.state.step === 'learner' ? (
              <Teacher />
            ) : (
              <>
                <Answer>{texts.teacher.adult}</Answer>
                <p className="note">{texts.teacher.adultDetail}</p>
              </>
            )}
          </Exercise>
          <Exercise number={6} question={texts.today.question}>
            {session === 'signedIn' && family.state.step === 'learner' ? (
              <FirstActivity />
            ) : (
              <>
                <Answer>{texts.today.answer}</Answer>
                <p className="note">{texts.today.detail}</p>
              </>
            )}
          </Exercise>
          <Doors reader={session === 'signedIn' ? readerOf(family.state) : 'nobody'} />
          <Exercise number={13} question={texts.next.question}>
            <Blanks />
          </Exercise>
        </main>
      </div>
    </div>
  )
}

/** Each one leads to a page of its own. */
function Doors({ reader }: { reader: ReturnType<typeof readerOf> }) {
  const { texts } = useI18n()
  return (
    <>
      <Exercise number={7} question={texts.lesson.door.question}>
        <LessonDoor learner={reader === 'learner'} />
      </Exercise>
      <Exercise number={8} question={texts.studio.door.question}>
        <StudioDoor learner={reader === 'learner'} />
      </Exercise>
      <Exercise number={9} question={texts.worksheet.door.question}>
        <WorksheetDoor reader={reader} />
      </Exercise>
      <Exercise number={10} question={texts.pages.door.question}>
        <PagesDoor reader={reader} />
      </Exercise>
      <Exercise number={11} question={texts.programs.door.question}>
        <ProgramsDoor reader={reader} />
      </Exercise>
      <Exercise number={12} question={texts.lessons.door.question}>
        <LessonsDoor reader={reader} />
      </Exercise>
    </>
  )
}

function Blanks() {
  const { next } = useI18n().texts
  return (
    <ol className="blanks">
      {Object.entries(next.steps).map(([key, step]) => (
        <li key={key}>
          <span>{step}</span>
          <span className="blank">{next.empty}</span>
        </li>
      ))}
    </ol>
  )
}

const readerOf = ({ step }: FamilyState) =>
  step === 'learner' ? 'learner' : step === 'none' || step === 'open' ? 'adult' : 'nobody'

function SignInFirst({ state }: { state: Exclude<SessionState, 'signedIn'> }) {
  const { family } = useI18n().texts
  return (
    <Answer key={state} tone={state === 'unknown' ? 'wrong' : 'pen'}>
      {family.session[state]}
    </Answer>
  )
}

function Learners({ state }: { state: FamilyState }) {
  const { profiles } = useI18n().texts
  if (state.step === 'open') return <FamilyProfiles workspaceId={state.id} />
  if (state.step === 'learner') return <LearnerProfile alias={state.alias} />
  return (
    <Answer key={state.step} tone={state.step === 'unknown' ? 'wrong' : 'pen'}>
      {state.step === 'none' ? profiles.waiting : profiles[state.step]}
    </Answer>
  )
}
