import { useI18n } from '../../../shared/i18n/I18n'
import { LETTERS, type View } from '../api/view'

interface Props {
  view: View
  unsure: boolean
  choose: (view: View) => unknown
}

/** At the top, where a child who cannot read the page finds it: three letters that grow say what they do. */
export function HowToSee({ view, unsure, choose }: Props) {
  const texts = useI18n().texts.view
  return (
    <section className="how-to-see" aria-label={texts.title}>
      {LETTERS.map((letters) => (
        <button
          key={letters}
          type="button"
          className={`letters ${letters}`}
          aria-label={texts.letters[letters]}
          aria-pressed={view.letters === letters}
          onClick={() => choose({ ...view, letters })}
        >
          <span aria-hidden="true">A</span>
        </button>
      ))}
      <button
        type="button"
        aria-pressed={view.calm}
        onClick={() => choose({ ...view, calm: !view.calm })}
      >
        {texts.calm}
      </button>
      {unsure && <p role="alert">{texts.unsure}</p>}
    </section>
  )
}
