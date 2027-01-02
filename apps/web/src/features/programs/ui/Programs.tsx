import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Passage, Source, Territory } from '../api/programs'
import { usePrograms } from '../model/usePrograms'
import { cardOf } from './card'
import { ChildProgram, type Family } from './ChildProgram'
import { Closed } from './Closed'

/** One box of cards for each territory, and one card for each grade that a text names. */
export function Programs({ family }: { family?: Family | undefined }) {
  const { locale, texts } = useI18n()
  const { about, home, grades } = texts.programs
  const programs = usePrograms(locale)
  if (!programs) return <Closed why={programs === null ? 'unknown' : 'checking'} />
  return (
    <>
      <p className="about">{about}</p>
      <div className="slip at-home">
        <p>
          <strong>{home.title}</strong>
        </p>
        <p>{home.detail}</p>
      </div>
      {family && <ChildProgram {...family} programs={programs} />}
      <p className="about">{grades}</p>
      {programs.map((one) => (
        <OfATerritory key={one.jurisdiction} territory={one} />
      ))}
    </>
  )
}

function OfATerritory({ territory }: { territory: Territory }) {
  const { programs: texts } = useI18n().texts
  const { jurisdiction, passages, not_read } = territory
  const title = useId()
  const names: Record<string, string> = texts.territories
  return (
    <section className="territory" aria-labelledby={title}>
      <h2 id={title}>{names[jurisdiction] ?? jurisdiction}</h2>
      {passages.map((passage, place) => (
        <Card key={place} id={cardOf(jurisdiction, place)} passage={passage} />
      ))}
      {!passages.length && !not_read.length && <p className="silent">{texts.nothing}</p>}
      {not_read.map((source) => (
        <p key={source.url} className="silent">
          {texts.notRead} <Title of={source} at={source.url} />
        </p>
      ))}
    </section>
  )
}

function Card({ id, passage }: { id: string; passage: Passage }) {
  const { locale, texts } = useI18n()
  const { programs } = texts
  const { grade, language, relation, section, page, says, label, source } = passage
  const title = useId()
  const later = source.since_read
  const since = programs.since[later?.found ?? 'never']
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  return (
    <article id={id} tabIndex={-1} className={`grade-card ${relation}`} aria-labelledby={title}>
      <h3 id={title} lang={language}>
        {grade}
      </h3>
      <p>
        <strong>{programs.relation[relation]}</strong> {says}
      </p>
      <p className="checked">{programs.label[label]}</p>
      <dl>
        <dt>{programs.text}</dt>
        <dd>
          <Title of={source} at={passage.url} />
          <p>{programs.kind[source.kind]}</p>
        </dd>
        <dt>{programs.where}</dt>
        <dd>
          <span lang={language}>{section}</span>
          {page && programs.page.replace('{page}', String(page))}
        </dd>
        <dt>{programs.from}</dt>
        <dd>{source.authority}</dd>
        <dt>{programs.read}</dt>
        <dd>{day.format(new Date(source.read_on))}</dd>
        <dt>{programs.since.title}</dt>
        <dd>{later ? since.replace('{day}', day.format(new Date(later.on))) : since}</dd>
      </dl>
    </article>
  )
}

const Title = ({ of, at }: { of: Source; at: string }) => (
  <a href={at} lang={of.languages[0]}>
    {of.title}
  </a>
)
