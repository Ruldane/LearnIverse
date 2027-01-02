import { useI18n } from '../../../shared/i18n/I18n'
import type { Alert } from '../api/alerts'

/** One child, in the words of the sentence that they touched. */
export function AlertSlip({
  alert,
  saving = false,
  save,
}: {
  alert: Alert
  saving?: boolean
  save?: () => void
}) {
  const { locale, texts } = useI18n()
  const { alerts: words, talk } = texts
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeStyle: 'short' })
  const who = alert.alias ?? words.erasedChild
  return (
    <li className="slip">
      <h3>{who}</h3>
      {alert.reason === 'written' ? (
        <p>{words.written}</p>
      ) : (
        <blockquote>{talk.reasons[alert.reason]}</blockquote>
      )}
      <dl>
        <dt>{words.when}</dt>
        <dd>
          <time dateTime={alert.raisedAt}>{day.format(new Date(alert.raisedAt))}</time>
        </dd>
        <dt>{words.account}</dt>
        <dd>{alert.account ?? words.erasedAccount}</dd>
      </dl>
      {alert.readAt ? (
        <p>{words.readOn.replace('{day}', day.format(new Date(alert.readAt)))}</p>
      ) : (
        <p>{alert.sent ? words.sent : words.unsent}</p>
      )}
      {save && (
        <button
          type="button"
          aria-disabled={saving}
          aria-label={`${words.mark}${words.colon}${who}`}
          onClick={save}
        >
          {words.mark}
        </button>
      )}
    </li>
  )
}
