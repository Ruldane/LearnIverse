import { useI18n } from '../../../shared/i18n/I18n'
import { addressOf, countryOf, NUMBERS, type Country } from '../model/numbers'

/** In the page itself: they ask nobody, so they are there when nothing answers. */
export function Numbers() {
  const { locale, texts } = useI18n()
  const { talk } = texts
  const here = countryOf(navigator.languages, locale)
  const others = (Object.keys(NUMBERS) as Country[]).filter((country) => country !== here)
  return (
    <section className="slip" aria-labelledby="numbers">
      <h2 id="numbers">{talk.call}</h2>
      <OfCountry country={here} />
      <details>
        <summary>{talk.elsewhere}</summary>
        {others.map((country) => (
          <OfCountry key={country} country={country} />
        ))}
        <p>{talk.nowhere}</p>
      </details>
    </section>
  )
}

function OfCountry({ country }: { country: Country }) {
  const { talk } = useI18n().texts
  return (
    <>
      <h3>{talk.countries[country]}</h3>
      <ul className="numbers">
        {NUMBERS[country].map((one) => (
          <li key={one.number}>
            <a href={addressOf(one)}>{one.number}</a>
            <span>{talk.numbers[one.say]}</span>
          </li>
        ))}
      </ul>
    </>
  )
}
