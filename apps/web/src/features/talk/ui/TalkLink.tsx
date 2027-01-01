import { useI18n } from '../../../shared/i18n/I18n'

/** The same words in the same look on each page of a child. */
export function TalkLink() {
  const { locale, texts } = useI18n()
  return (
    <a className="talk-link" href={`/talk?lang=${locale}`}>
      {texts.talk.title}
    </a>
  )
}
