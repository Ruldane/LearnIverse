import { useState, type FormEvent } from 'react'

import { Line } from '../../../design/sheet/Line'
import { useI18n } from '../../../shared/i18n/I18n'
import { isLocale, LOCALES, type Locale } from '../../../shared/i18n/locale'

/** Each language has its name in its own words. */
export function Asking({ label, ask }: { label: string; ask: (language: Locale) => void }) {
  const { locale, texts } = useI18n()
  const [language, setLanguage] = useState(locale)
  const send = (event: FormEvent) => {
    event.preventDefault()
    ask(language)
  }
  return (
    <form onSubmit={send}>
      <Line
        label={texts.lessons.ask.language}
        value={language}
        choices={Object.entries(LOCALES)}
        choose={(next) => {
          if (isLocale(next)) setLanguage(next)
        }}
      />
      <button type="submit">{label}</button>
      <p className="note">{texts.lessons.ask.detail}</p>
    </form>
  )
}
