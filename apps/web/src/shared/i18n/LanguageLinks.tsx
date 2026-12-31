import { useI18n } from './I18n'
import { LOCALES } from './locale'

/** Plain links: the language stays in the address, and nothing is stored on the device. `also` is what stays. */
export function LanguageLinks({ also = '' }: { also?: string }) {
  const { locale, texts } = useI18n()
  return (
    <nav className="languages" aria-label={texts.language}>
      {Object.entries(LOCALES).map(([code, name]) => (
        <a
          key={code}
          href={`?lang=${code}${also}`}
          lang={code}
          hrefLang={code}
          aria-current={code === locale ? 'true' : undefined}
        >
          {name}
        </a>
      ))}
    </nav>
  )
}
