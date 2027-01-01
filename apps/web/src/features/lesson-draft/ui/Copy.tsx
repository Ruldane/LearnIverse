import type { ReactNode } from 'react'

import { Strip } from '../../../design/bench/Strip'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Locale } from '../../../shared/i18n/locale'
import type { Side, Solved, WrittenLesson } from '../api/drafts'
import { withChild } from './words'

interface Props {
  lesson: WrittenLesson
  /** Of the lesson. The notes of the margin follow the page. */
  language: Locale
  child: string
}

/** The copy of a teacher: what the child reads, and next to it, in the margin, what helps to judge it. */
export function Copy({ lesson, language, child }: Props) {
  const { copy } = useI18n().texts.lessons
  const names = usePieces()
  const { objective, explanations, example, parts } = lesson
  return (
    <article className="copy" aria-label={withChild(copy.title, child)}>
      <div className="row heads">
        <h2>{withChild(copy.reads, child)}</h2>
        <p aria-hidden="true">{copy.margin}</p>
      </div>
      <Row note={<p>{copy.objective}</p>}>
        <p className="statement" lang={language}>
          {objective}
        </p>
      </Row>
      {explanations.map(({ text, rests_on, pages }, place) => (
        <Row key={place} note={<Passages {...{ facts: rests_on, pages, language }} />}>
          <p lang={language}>{text}</p>
        </Row>
      ))}
      <Row note={<p>{copy.example}</p>}>
        {(['first', 'second'] as const).map((side) => (
          <div key={side}>
            <strong>{names(example, side)}</strong>
            <Strip parts={example[side]} />
          </div>
        ))}
        <p>{copy.solved.replace('{piece}', names(example, example.longer))}</p>
      </Row>
      <h3>{copy.questions}</h3>
      <p className="few">{withChild(copy.few, child)}</p>
      <ol>
        {parts.flat().map((question, place) => (
          <li key={place}>
            <Row note={<p>{copy.answer.replace('{piece}', names(question, question.longer))}</p>}>
              <p lang={language}>{question.statement}</p>
            </Row>
          </li>
        ))}
      </ol>
    </article>
  )
}

/** One thing that the child reads, and what an adult should know about it. */
function Row({ children, note }: { children: ReactNode; note: ReactNode }) {
  return (
    <div className="row">
      <div>{children}</div>
      <div className="margin-note">{note}</div>
    </div>
  )
}

/** Nobody says in which language a page from school is. */
function Passages(props: { facts: readonly string[]; pages: readonly string[]; language: Locale }) {
  const { copy } = useI18n().texts.lessons
  const { facts, pages, language } = props
  return (
    <>
      <p>{facts.length ? copy.restsOn : copy.noPassage}</p>
      {facts.map((text) => (
        <blockquote key={text} lang={language}>
          {text}
        </blockquote>
      ))}
      {pages.length > 0 && <p>{copy.fromPage}</p>}
      {pages.map((text) => (
        <blockquote key={text}>{text}</blockquote>
      ))}
    </>
  )
}

/** The name of a piece, as on the page of the child. */
function usePieces() {
  const { lesson } = useI18n().texts
  return (question: Solved, side: Side) =>
    lesson[question.scene][side].replace('{parts}', String(question[side]))
}
