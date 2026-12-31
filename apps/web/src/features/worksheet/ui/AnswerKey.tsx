import { Sheet } from '../../../design/paper/Sheet'
import type { Paper } from '../../../design/paper/paper'
import { useI18n } from '../../../shared/i18n/I18n'
import { KEY, readAnswerKey } from '../api/worksheet'
import { useDocument } from '../model/useDocument'
import { ToPaper } from './ToPaper'
import { Waiting } from './Waiting'

/** For an adult. The server decides: this page only shows what it received. */
export function AnswerKey({ paper }: { paper: Paper }) {
  const { worksheet: texts } = useI18n().texts
  const key = useDocument(readAnswerKey)
  if (!key) return <Waiting problem={key === null && texts.keyUnknown} />
  return (
    <Sheet
      paper={paper}
      title={key.title}
      tools={<ToPaper address={KEY} paper={paper} />}
      foot={texts.foot.replace('{version}', String(key.version))}
    >
      <ol aria-label={texts.answers}>
        {key.answers.map((one, place) => (
          <li key={place}>
            {texts.between
              .replace('{first}', String(one.first))
              .replace('{second}', String(one.second))}{' '}
            <strong>{one.because}</strong>
          </li>
        ))}
      </ol>
      <section>
        <h2>{texts.activity}</h2>
        <p>
          <strong>{key.activity}</strong>
        </p>
      </section>
      <section>
        <h2>{texts.together}</h2>
        <p>{key.together}</p>
      </section>
    </Sheet>
  )
}
