import { useEffect, useState } from 'react'

import { AlertsPage } from '../routes/alerts/AlertsPage'
import { LearnPage } from '../routes/learn/LearnPage'
import { LessonsPage } from '../routes/lessons/LessonsPage'
import { ImportPage } from '../routes/library/ImportPage'
import { PrintPage } from '../routes/print/PrintPage'
import { ProgramsPage } from '../routes/programs/ProgramsPage'
import { StartPage } from '../routes/start/StartPage'
import { StudioPage } from '../routes/studio/StudioPage'
import { TalkPage } from '../routes/talk/TalkPage'
import { I18nProvider } from '../shared/i18n/I18n'
import type { Locale } from '../shared/i18n/locale'

const PAGES: Record<string, typeof StartPage> = {
  '/alerts': AlertsPage,
  '/learn': LearnPage,
  '/lessons': LessonsPage,
  '/library/import': ImportPage,
  '/print': PrintPage,
  '/print/answers': PrintPage,
  '/programs': ProgramsPage,
  '/studio': StudioPage,
  '/talk': TalkPage,
}

export function App({ locale }: { locale: Locale }) {
  const Page = PAGES[location.pathname] ?? StartPage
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
