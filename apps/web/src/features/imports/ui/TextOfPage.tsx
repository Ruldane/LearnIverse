import { useCallback, useEffect, useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Kept } from '../api/documents'
import type { Reading } from '../api/readings'
import type { Drafts } from '../model/useDrafts'
import { useKeptPicture } from '../model/useKeptPicture'
import { useReading } from '../model/useReading'
import { ReadLine } from './ReadLine'

/** A kept page comes back on the mat, cut in strips, with what was read under each of them. */
export function TextOfPage(props: {
  folder: string
  page: Kept
  waiting: number
  drafts: Drafts
  close: () => void
}) {
  const { text: words, folder: kept } = useI18n().texts.pages
  const { folder, page, waiting, drafts, close } = props
  const { reading, again, correct } = useReading(folder, page.id)
  const place = useRef<HTMLElement>(null)
  useEffect(() => place.current?.focus(), [])
  return (
    <section className="text-of-page" ref={place} tabIndex={-1} aria-labelledby="text-of-page">
      <h2 id="text-of-page">{words.title}</h2>
      <p>{kept.kinds[page.kind]}</p>
      <p className="actions">
        <button type="button" onClick={close}>
          {words.close}
        </button>
      </p>
      {waiting > 0 && <p>{words.waiting.replace('{count}', String(waiting))}</p>}
      <p role="status" className={drafts.warned ? 'problem' : undefined}>
        {drafts.warned ? words.notKept : progress(reading, words)}
      </p>
      {reading === null && <Problem text={words.unknown} again={again} />}
      {reading?.state === 'failed' && <Failure code={reading.failure} again={again} />}
      {reading?.state === 'completed' && (
        <Sheets {...{ folder, page, drafts, correct }} reading={reading} />
      )}
    </section>
  )
}

type Words = ReturnType<typeof useI18n>['texts']['pages']['text']

function progress(reading: Reading | null | undefined, words: Words) {
  if (reading === undefined) return words.asking
  return reading?.state === 'queued' || reading?.state === 'running' ? words.reading : null
}

/** A code that is not known here is a breakdown: trying again can help. */
function Failure({ code, again }: { code: string; again: () => void }) {
  const { text: words } = useI18n().texts.pages
  const known = Object.entries(words.failures).find(([name]) => name === code)?.[1]
  return <Problem text={known ?? words.broken} again={known ? undefined : again} />
}

function Problem({ text, again }: { text: string; again?: (() => void) | undefined }) {
  const { text: words } = useI18n().texts.pages
  return (
    <>
      <p className="problem" role="status">
        {text}
      </p>
      {again && (
        <button type="button" onClick={again}>
          {words.again}
        </button>
      )}
    </>
  )
}

/** One page of the document at a time: a booklet can have 150. */
function Sheets(props: {
  folder: string
  page: Kept
  reading: Extract<Reading, { state: 'completed' }>
  drafts: Drafts
  correct: ReturnType<typeof useReading>['correct']
}) {
  const { text: words, folder: kept } = useI18n().texts.pages
  const { folder, page, reading, drafts, correct } = props
  const picture = useKeptPicture(folder, page)
  const [at, setAt] = useState(0)
  const [wide, measure] = useWidth()
  const { pages, corrections } = reading
  const lines = pages[at] ?? []
  const turn = (to: number) => drafts.leave(() => setAt(to))
  return (
    <>
      {page.kind === 'application/pdf' && <p>{words.pdf}</p>}
      {picture === null && page.kind !== 'application/pdf' && (
        <p className="problem">{kept.notOpened}</p>
      )}
      {lines.length > 0 && <p>{words.how}</p>}
      {pages.length > 1 && (
        <nav className="actions" aria-label={words.sheets}>
          <button type="button" disabled={at === 0} onClick={() => turn(at - 1)}>
            {words.before}
          </button>
          <span role="status">
            {words.sheet.replace('{page}', String(at + 1)).replace('{pages}', String(pages.length))}
          </span>
          <button type="button" disabled={at === pages.length - 1} onClick={() => turn(at + 1)}>
            {words.next}
          </button>
        </nav>
      )}
      {lines.length ? (
        <ol ref={measure}>
          {lines.map((line, number) => (
            <ReadLine
              // A text that was read never changes: its number is the name of a line.
              key={`${at}/${number}`}
              name={`${at}/${number}`}
              number={number + 1}
              line={line}
              picture={wide ? picture : undefined}
              wide={wide}
              correction={corrections.find((one) => one.page === at && one.line === number)}
              correct={(text, after) => correct(at, number, text, after)}
              drafts={drafts}
            />
          ))}
        </ol>
      ) : (
        <p>{words.nothing}</p>
      )}
    </>
  )
}

/** Zero before it is known. */
function useWidth() {
  const [wide, setWide] = useState(0)
  const measure = useCallback((place: HTMLElement | null) => {
    if (!place) return
    const watch = new ResizeObserver(([entry]) => entry && setWide(entry.contentRect.width))
    watch.observe(place)
    return () => watch.disconnect()
  }, [])
  return [wide, measure] as const
}
