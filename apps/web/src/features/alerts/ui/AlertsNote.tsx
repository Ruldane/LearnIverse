import { useI18n } from '../../../shared/i18n/I18n'
import { useAlerts } from '../model/useAlerts'

/** On the start page, for the owner only, and only when something waits. */
export function AlertsNote() {
  const { locale, texts } = useI18n()
  const { state } = useAlerts()
  const waiting = state.step === 'open' ? state.alerts.filter((alert) => !alert.readAt).length : 0
  if (waiting === 0) return null
  return (
    <a className="alerts-note" href={`/alerts?lang=${locale}`}>
      {texts.alerts.note.replace('{count}', String(waiting))}
    </a>
  )
}
