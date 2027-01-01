import { useI18n } from '../../../shared/i18n/I18n'
import { CHOICES } from '../api/briefs'
import type { Draft } from '../model/useDrafts'
import { DayLine } from '../../../design/sheet/DayLine'
import { Line } from '../../../design/sheet/Line'

/** The three answers about one subject, and how long they are used. */
export function Choices({ shown, choose }: { shown: Draft; choose: (next: Draft) => void }) {
  const { locale, texts: all } = useI18n()
  const { brief: texts } = all
  const length = new Intl.NumberFormat(locale, {
    style: 'unit',
    unit: 'minute',
    unitDisplay: 'long',
  })
  return (
    <>
      <Line
        label={texts.pace}
        value={shown.pace ?? ''}
        empty={texts.choose}
        choices={CHOICES.pace.map((name) => [name, texts.paces[name]])}
        choose={(name) => choose({ pace: CHOICES.pace.find((one) => one === name) })}
      />
      <Line
        label={texts.help}
        value={shown.first_help ?? ''}
        empty={texts.choose}
        choices={CHOICES.first_help.map((name) => [name, texts.helps[name]])}
        choose={(name) => choose({ first_help: CHOICES.first_help.find((one) => one === name) })}
      />
      <Line
        label={texts.minutes}
        value={String(shown.minutes ?? '')}
        empty={texts.choose}
        choices={CHOICES.minutes.map((count) => [String(count), length.format(count)])}
        choose={(name) => choose({ minutes: CHOICES.minutes.find((one) => String(one) === name) })}
      />
      <DayLine
        label={texts.until}
        value={shown.until ?? ''}
        choose={(day) => choose({ until: day || null })}
      />
    </>
  )
}
