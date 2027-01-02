import { useId, type ReactNode } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { LearningBrief } from '../../learning-brief/public'
import { LessonRecords } from '../../lesson/public'
import { Microphones } from '../../microphone/public'
import { entrance, type Profile } from '../api/profiles'
import { useAssistant } from '../model/useAssistant'
import { useProfiles } from '../model/useProfiles'
import { AssistantNote } from './AssistantNote'
import { NewProfile } from './NewProfile'

/** For an adult: the children of the family, and adding one. */
export function FamilyProfiles({ workspaceId }: { workspaceId: string }) {
  const { profiles, refusal, add } = useProfiles(workspaceId)
  const assistant = useAssistant(workspaceId)
  const { profiles: texts } = useI18n().texts
  if (!profiles) {
    const step = profiles === null ? 'unknown' : 'checking'
    return (
      <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
        {texts[step]}
      </Answer>
    )
  }
  const { choice, change } = assistant
  const opened = choice.step === 'known' ? choice.profileId : undefined
  const notOpened = new URLSearchParams(location.search).get('profile') === 'unavailable'
  return (
    <>
      {notOpened && (
        <p className="problem" role="alert">
          {texts.problems.unavailable}
        </p>
      )}
      {profiles.length === 0 ? (
        <Answer>{texts.none}</Answer>
      ) : (
        <>
          <ul className="names" aria-label={texts.list}>
            {profiles.map((profile) => (
              <Entry key={profile.id} workspaceId={workspaceId} profile={profile}>
                {(name) =>
                  opened !== undefined && (
                    <AssistantButton
                      name={name}
                      isOpen={opened === profile.id}
                      change={(open) => void change(open ? profile.id : null)}
                    />
                  )
                }
              </Entry>
            ))}
          </ul>
          <p className="note">{texts.detail}</p>
          <AssistantNote {...assistant} alias={profiles.find(({ id }) => id === opened)?.alias} />
        </>
      )}
      <NewProfile refusal={refusal} add={add} />
      <Microphones workspaceId={workspaceId} learners={profiles} />
      <LearningBrief workspaceId={workspaceId} learners={profiles} />
      <LessonRecords workspaceId={workspaceId} learners={profiles} />
    </>
  )
}

/** A form, not a script: the page starts again and keeps nothing that the adult was reading. */
function Entry(props: {
  workspaceId: string
  profile: Profile
  /** What else can be done, given the id of the written name. */
  children: (name: string) => ReactNode
}) {
  const { workspaceId, profile, children } = props
  const { locale, texts } = useI18n()
  const id = useId()
  return (
    <li>
      <span className="ruled name pen" id={`${id}name`} dir="auto">
        {profile.alias}
      </span>
      <form method="post" action={entrance(workspaceId, profile.id, locale)}>
        <button type="submit" id={`${id}open`} aria-labelledby={`${id}open ${id}name`}>
          {texts.profiles.enter}
        </button>
      </form>
      {children(`${id}name`)}
    </li>
  )
}

function AssistantButton(props: {
  name: string
  isOpen: boolean
  change: (open: boolean) => void
}) {
  const { assistant } = useI18n().texts.profiles
  const { name, isOpen, change } = props
  const id = useId()
  return (
    <button type="button" id={id} aria-labelledby={`${id} ${name}`} onClick={() => change(!isOpen)}>
      {isOpen ? assistant.close : assistant.open}
    </button>
  )
}
