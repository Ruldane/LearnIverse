import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Kept } from '../api/documents'
import type { Reading } from '../api/readings'
import type { Drafts } from '../model/useDrafts'
import { useKeptPicture } from '../model/useKeptPicture'
import { useReading } from '../model/useReading'
import type { At } from './FoundPages'
import { ReadLine } from './ReadLine'

/** One page as it is on the screen: its words today, with the corrections and without the lines that were left out. */
export interface ShownPage {
  document: string
  reading: string
  page: number
  text: string
}

/** A kept page comes back on the mat, cut in strips, with what was read under each of them. */
export function TextOfPage(props: {
  folder: string
  page: Kept
  /** Where to open it, when words were found there. */
  at: At | undefined
  waiting: number
  drafts: Drafts
  close: () => void
  /** What comes under the words of a page. */
  under: (page: ShownPage) => ReactNode
}) {
  const { text: words, folder: kept } = useI18n().texts.pages
  const { folder, page, at, waiting, drafts, close, under } = props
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
        <Sheets {...{ folder, page, drafts, correct, under }} start={at} reading={reading} />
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

interface Shown {
  folder: string
  page: Kept
  reading: Extract<Reading, { state: 'completed' }>
  drafts: Drafts
  correct: ReturnType<typeof useReading>['correct']
  under: (page: ShownPage) => ReactNode
}

/** One page of the document at a time: a booklet can have 150. */
function Sheets({ start, ...props }: Shown & { start: At | undefined }) {
  const { text: words } = useI18n().texts.pages
  const [at, setAt] = useState(start?.page ?? 0)
  const [turned, setTurned] = useState(false)
  const { length } = props.reading.pages
  const turn = (to: number) =>
    props.drafts.leave(() => {
      setTurned(true)
      setAt(to)
    })
  return (
    <>
      {length > 1 && (
        <nav className="actions" aria-label={words.sheets}>
          <button type="button" disabled={at === 0} onClick={() => turn(at - 1)}>
            {words.before}
          </button>
          <span role="status">
            {words.sheet.replace('{page}', String(at + 1)).replace('{pages}', String(length))}
          </span>
          <button type="button" disabled={at === length - 1} onClick={() => turn(at + 1)}>
            {words.next}
          </button>
        </nav>
      )}
      {/* Another page is another sheet: no strip of this one stays above its words. */}
      <Sheet key={at} {...props} at={at} found={turned ? undefined : start?.line} />
    </>
  )
}

function Sheet(props: Shown & { at: number; found: number | undefined }) {
  const { folder, page, reading, drafts, correct, under, at, found } = props
  const { text: words, folder: kept } = useI18n().texts.pages
  const picture = useKeptPicture(folder, page, { reading: reading.id, at })
  const [wide, measure] = useWidth()
  const lines = reading.pages[at] ?? []
  const text = wordsOf(reading, at)
  return (
    <>
      {picture === 'none' && (
        <p>{page.kind === 'text/plain' ? words.fromTheWeb : words.noPicture}</p>
      )}
      {picture === null && <p className="problem">{kept.notOpened}</p>}
      {lines.length ? (
        <>
          <p>
            {picture && picture !== 'none' && `${words.under} `}
            {words.how}
          </p>
          <ol ref={measure}>
            {lines.map((line, number) => (
              <ReadLine
                // A text that was read never changes: its number is the name of a line.
                key={number}
                name={`${at}/${number}`}
                number={number + 1}
                found={number === found}
                line={line}
                picture={wide && picture !== 'none' ? picture : undefined}
                wide={wide}
                correction={reading.corrections.find(
                  (one) => one.page === at && one.line === number,
                )}
                correct={(text, after) => correct(at, number, text, after)}
                drafts={drafts}
              />
            ))}
          </ol>
        </>
      ) : (
        <p>{words.nothing}</p>
      )}
      {text && under({ document: page.id, reading: reading.id, page: at, text })}
    </>
  )
}

/** The same words as the server has, or it refuses them: a line that was left out is not there. */
function wordsOf({ pages, corrections }: Shown['reading'], at: number) {
  return (pages[at] ?? [])
    .map(({ text }, number) => {
      const fixed = corrections.find(({ page, line }) => page === at && line === number)
      return fixed ? fixed.text : text
    })
    .filter((text) => text !== null)
    .join('\n')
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
