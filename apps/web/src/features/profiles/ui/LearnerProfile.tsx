import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'

/** For a child. Null means that the server no longer shows this profile. */
export function LearnerProfile({ alias }: { alias: string | null }) {
  const { locale, texts } = useI18n()
  const { profiles } = texts
  return (
    <>
      <Answer tone={alias === null ? 'wrong' : 'pen'}>{alias ?? profiles.gone}</Answer>
      {alias !== null && <p className="note">{profiles.learnerDetail}</p>}
      <a className="button" href={`/api/v1/auth/login?lang=${locale}`}>
        {profiles.leave}
      </a>
      <p className="note">{profiles.leaveDetail}</p>
    </>
  )
}
