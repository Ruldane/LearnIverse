import { useI18n } from '../../../shared/i18n/I18n'
import type { Presentation } from '../api/lesson'
import { Piece, Words } from './Pieces'
import { Slip } from '../../../design/bench/Slip'

interface Props {
  words: Presentation
  follow: boolean
  goOn: () => void
}

/** The words of an accepted lesson, and an example that is solved. Nothing is asked here. */
export function Opening({ words, follow, goOn }: Props) {
  const texts = useI18n().texts.lesson
  const { by_ai, language, objective, explanations, example } = words
  const shown = { scene: 'strips', ...example } as const
  const piece = texts.strips[example.longer].replace('{parts}', String(example[example.longer]))
  return (
    <>
      <Slip follow={follow}>
        <p className="statement" lang={language}>
          {objective}
        </p>
        {explanations.map((text, place) => (
          <p key={place} lang={language}>
            {text}
          </p>
        ))}
        {by_ai && <p className="note">{texts.opening.byAi}</p>}
        <p className="note">{texts.opening.from}</p>
      </Slip>
      <section className="pieces strips" aria-label={texts.opening.example}>
        {(['first', 'second'] as const).map((side) => (
          <div className="seen" key={side}>
            <Words question={shown} side={side} cut />
            <Piece question={shown} side={side} cut />
          </div>
        ))}
        <p className="seen">{texts.opening.solved.replace('{piece}', piece)}</p>
      </section>
      <button type="button" onClick={goOn}>
        {texts.opening.goOn}
      </button>
    </>
  )
}
