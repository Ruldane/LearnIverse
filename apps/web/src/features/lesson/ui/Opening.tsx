import { useState, type ReactNode } from 'react'

import { Slip } from '../../../design/bench/Slip'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Presentation } from '../api/lesson'
import { Piece, Words } from './Pieces'
import { Step } from './Step'

interface Props {
  words: Presentation
  /** One thing at a time. */
  calm: boolean
  follow: boolean
  goOn: () => void
}

/** The words of an accepted lesson, and an example that is solved. Nothing is asked here. */
export function Opening({ words, calm, follow, goOn }: Props) {
  const { view } = useI18n().texts
  const [read, setRead] = useState(0)
  const { language, explanations } = words
  const goal = <Goal key="goal" words={words} />
  const ideas = explanations.map((text, place) => (
    <p key={place} lang={language}>
      {text}
    </p>
  ))
  if (!calm) {
    return (
      <>
        <Slip follow={follow}>
          {goal}
          {ideas}
          <WhereFrom words={words} />
        </Slip>
        <Example words={words} goOn={goOn} />
      </>
    )
  }
  const steps: ReactNode[] = [[goal, <WhereFrom key="from" words={words} />], ...ideas]
  const step = <Step step={read + 1} steps={steps.length + 1} />
  return (
    <>
      <Slip key={read} follow={follow || read > 0}>
        {step}
        {steps[read]}
      </Slip>
      {read < steps.length ? (
        <button type="button" onClick={() => setRead(read + 1)}>
          {view.goOn}
        </button>
      ) : (
        <Example words={words} goOn={goOn} />
      )}
    </>
  )
}

const Goal = ({ words: { objective, language } }: Pick<Props, 'words'>) => (
  <p className="statement" lang={language}>
    {objective}
  </p>
)

function WhereFrom({ words: { by_ai } }: Pick<Props, 'words'>) {
  const { opening } = useI18n().texts.lesson
  return (
    <>
      {by_ai && <p className="note">{opening.byAi}</p>}
      <p className="note">{opening.from}</p>
    </>
  )
}

function Example({ words: { example }, goOn }: Pick<Props, 'words' | 'goOn'>) {
  const texts = useI18n().texts.lesson
  const shown = { scene: 'strips', ...example } as const
  const piece = texts.strips[example.longer].replace('{parts}', String(example[example.longer]))
  return (
    <>
      <section className="pieces strips" aria-label={texts.opening.example}>
        {(['first', 'second'] as const).map((side) => (
          <div className="seen" key={side}>
            <Words question={shown} side={side} cut />
            <Piece question={shown} side={side} cut />
          </div>
        ))}
        <p className="seen" data-aloud>
          {texts.opening.solved.replace('{piece}', piece)}
        </p>
      </section>
      <button type="button" onClick={goOn}>
        {texts.opening.goOn}
      </button>
    </>
  )
}
