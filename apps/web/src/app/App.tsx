import { useEffect, useState } from 'react'

import { LearnPage } from '../routes/learn/LearnPage'
import { StartPage } from '../routes/start/StartPage'
import { I18nProvider } from '../shared/i18n/I18n'
import type { Locale } from '../shared/i18n/locale'

export function App({ locale }: { locale: Locale }) {
  const Page = location.pathname === '/learn' ? LearnPage : StartPage
  return (
    <I18nProvider locale={locale}>
      <Page key={useRestorations()} />
    </I18nProvider>
  )
}

/**
 * "Back" can bring a page out of the memory of the browser as it was: the one of the adult, in front of a child.
 * A new key forgets everything it held, then asks the server who is there.
 */
function useRestorations() {
  const [times, setTimes] = useState(0)
  useEffect(() => {
    const restored = (event: PageTransitionEvent) => {
      if (event.persisted) setTimes((before) => before + 1)
    }
    addEventListener('pageshow', restored)
    return () => removeEventListener('pageshow', restored)
  }, [])
  return times
}
