import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { useMyToday } from '../model/useMyToday'

/** For a child: what is used today, what it looks at, and whom to ask. Never what an adult wrote. */
export function MyToday() {
  const { locale, texts } = useI18n()
  const { used } = texts.lesson
  const today = useMyToday()
  const title = useId()
  // The day has no hour: without this, it is the day before in America.
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  return (
    <div className="before" role="group" aria-labelledby={title}>
      <h3 id={title}>{used.title}</h3>
      {today ? (
        <>
          <p>{today.waiting ? used.waiting : used.lessons[today.lesson]}</p>
          {today.again_on && (
            <p>{used.again.replace('{day}', day.format(new Date(today.again_on)))}</p>
          )}
        </>
      ) : (
        <p>{today === null ? used.unknown : used.checking}</p>
      )}
      <p className="note">{used.detail}</p>
    </div>
  )
}
