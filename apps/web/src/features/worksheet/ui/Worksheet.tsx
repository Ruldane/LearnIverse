import { Strip } from '../../../design/bench/Strip'
import { Sheet } from '../../../design/paper/Sheet'
import type { Paper } from '../../../design/paper/paper'
import { useI18n } from '../../../shared/i18n/I18n'
import { readWorksheet, SHEET, type Exercise, type Pair } from '../api/worksheet'
import { useDocument } from '../model/useDocument'
import { ToPaper } from './ToPaper'
import { Waiting } from './Waiting'

/** What a child receives: nothing on it, and nothing behind it, says which answer is right. */
export function Worksheet({ paper }: { paper: Paper }) {
  const { worksheet: texts } = useI18n().texts
  const sheet = useDocument(readWorksheet)
  if (!sheet) return <Waiting problem={sheet === null && texts.unknown} />
  const { example } = sheet
  return (
    <Sheet
      paper={paper}
      title={sheet.title}
      tools={<ToPaper address={SHEET} paper={paper} />}
      foot={texts.foot.replace('{version}', String(sheet.version))}
    >
      <p className="by-hand">
        <span>{texts.name}</span>
        <span>{texts.date}</span>
      </p>
      <p>{sheet.goal}</p>
      <section className="solved">
        <h2>{texts.idea}</h2>
        <p>{sheet.idea}</p>
        <Strips pair={example} drawn="solved" />
        <p>{example.statement}</p>
      </section>
      <h2>{texts.exercises}</h2>
      <ol aria-label={texts.exercises}>
        {sheet.exercises.map((exercise, place) => (
          <li key={place}>
            <OnPaper exercise={exercise} />
          </li>
        ))}
      </ol>
      <section>
        <h2>{texts.activity}</h2>
        <p>{sheet.activity}</p>
      </section>
    </Sheet>
  )
}

function OnPaper({ exercise }: { exercise: Exercise }) {
  const { how, statement } = exercise
  return (
    <>
      <p>{statement}</p>
      {how === 'colour' || how === 'cut' ? (
        <Strips pair={exercise} drawn={how === 'colour' ? 'cut' : 'whole'} />
      ) : (
        <>
          <p className="to-circle">
            <Fraction parts={exercise.first} />
            <Fraction parts={exercise.second} />
          </p>
          <div className="lines" aria-hidden="true" />
        </>
      )}
    </>
  )
}

/** One under the other, from the same edge: the eye compares lengths only that way. */
function Strips({ pair, drawn }: { pair: Pair; drawn: 'solved' | 'cut' | 'whole' }) {
  return [pair.first, pair.second].map((parts) => (
    <div className="labelled" key={parts}>
      <Fraction parts={parts} />
      {drawn === 'whole' ? <Strip /> : <Strip parts={parts} blank={drawn === 'cut'} />}
    </div>
  ))
}

const Fraction = ({ parts }: { parts: number }) => <strong className="fraction">1/{parts}</strong>
