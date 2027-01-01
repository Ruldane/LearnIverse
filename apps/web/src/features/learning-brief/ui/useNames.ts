import { useI18n } from '../../../shared/i18n/I18n'
import type { Answers } from '../api/briefs'

/** Three answers in the words of the form. */
export function useNames() {
  const { locale, texts } = useI18n()
  const { paces, helps } = texts.brief
  const length = new Intl.NumberFormat(locale, {
    style: 'unit',
    unit: 'minute',
    unitDisplay: 'long',
  })
  return ({ pace, first_help, minutes }: Answers) =>
    [paces[pace], helps[first_help], length.format(minutes)].join(', ')
}
