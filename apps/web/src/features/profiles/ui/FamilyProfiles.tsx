import { useId } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { entrance, type Profile } from '../api/profiles'
import { useProfiles } from '../model/useProfiles'
import { NewProfile } from './NewProfile'

/** For an adult: the children of the family, and adding one. */
export function FamilyProfiles({ workspaceId }: { workspaceId: string }) {
  const { profiles, refusal, add } = useProfiles(workspaceId)
  const { profiles: texts } = useI18n().texts
  if (!profiles) {
    const step = profiles === null ? 'unknown' : 'checking'
    return (
      <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
        {texts[step]}
      </Answer>
    )
  }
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
              <Entry key={profile.id} workspaceId={workspaceId} profile={profile} />
            ))}
          </ul>
          <p className="note">{texts.detail}</p>
        </>
      )}
      <NewProfile refusal={refusal} add={add} />
    </>
  )
}

/** A form, not a script: the page starts again and keeps nothing that the adult was reading. */
function Entry({ workspaceId, profile }: { workspaceId: string; profile: Profile }) {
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
    </li>
  )
}
