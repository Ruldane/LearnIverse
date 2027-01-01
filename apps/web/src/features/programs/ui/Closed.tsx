import { useI18n } from '../../../shared/i18n/I18n'

/** No text: one sentence, and the way back is above. */
export function Closed({ why }: { why: 'checking' | 'signedOut' | 'learner' | 'unknown' }) {
  const { checking, closed } = useI18n().texts.programs
  return (
    <div className="slip" role="status">
      <p>
        <strong>{why === 'checking' ? checking : closed[why]}</strong>
      </p>
      {why !== 'checking' && <p>{why === 'unknown' ? closed.retry : closed.detail}</p>}
    </div>
  )
}
