import { useI18n } from '../../../shared/i18n/I18n'
import type { Change } from '../api/web'

/** Never a name: "you", or another adult of the family. */
export function Who({ words, change }: { words: { me: string; other: string }; change: Change }) {
  const { locale } = useI18n()
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeStyle: 'short' })
  return words[change.by_me ? 'me' : 'other'].replace('{day}', day.format(new Date(change.at)))
}
