import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { useFirstActivity } from '../model/useFirstActivity'

/** For a child. Why they get this problem is never on the page. */
export function FirstActivity() {
  const { locale, texts } = useI18n()
  const { activity } = texts
  const statement = useFirstActivity(locale)
  if (!statement) {
    const step = statement === null ? 'unknown' : 'checking'
    return (
      <>
        <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
          {activity[step]}
        </Answer>
        {step === 'unknown' && <p className="note">{activity.again}</p>}
      </>
    )
  }
  return (
    <>
      <Answer>{activity.title}</Answer>
      <p className="statement">{statement}</p>
      <p className="note">{activity.detail}</p>
    </>
  )
}
