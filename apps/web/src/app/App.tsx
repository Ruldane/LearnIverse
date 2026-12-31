import { StartPage } from '../routes/start/StartPage'
import { I18nProvider } from '../shared/i18n/I18n'
import type { Locale } from '../shared/i18n/locale'

export function App({ locale }: { locale: Locale }) {
  return (
    <I18nProvider locale={locale}>
      <StartPage />
    </I18nProvider>
  )
}
