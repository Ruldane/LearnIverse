import { useEffect, useId, useRef, useState } from 'react'

import { save } from '../../../shared/files/save'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Locale } from '../../../shared/i18n/locale'
import { readPage, type Kept } from '../api/documents'
import { opened } from '../model/picture'
import { Picture } from './Picture'

type Asked = 'nothing' | 'see' | 'download' | 'failed'

/** One line of the folder. The picture is asked for only when somebody wants to see it. */
export function KeptPage(props: { folder: string; page: Kept; erase: () => Promise<void> }) {
  const { locale, texts } = useI18n()
  const { folder: words } = texts.pages
  const { folder, page, erase } = props
  const [asked, setAsked] = useState<Asked>('nothing')
  const [sure, setSure] = useState(false)
  const id = useId()
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeStyle: 'short' })
  const download = async () => {
    setAsked('download')
    const file = await readPage(folder, page)
    if (file) save(file)
    setAsked(file ? 'nothing' : 'failed')
  }
  const button = (does: 'see' | 'hide' | 'download' | 'erase', act: () => void) => (
    <button type="button" id={id + does} aria-labelledby={`${id}${does} ${id}`} onClick={act}>
      {words[does]}
    </button>
  )
  return (
    <li>
      <p id={id}>
        <strong>{words.kinds[page.kind]}</strong>, {day.format(new Date(page.added_at))},{' '}
        {weight(page.size, locale)}
      </p>
      {sure ? (
        <Sure yes={erase} no={() => setSure(false)} />
      ) : (
        <p className="actions">
          {page.kind !== 'application/pdf' &&
            (asked === 'see'
              ? button('hide', () => setAsked('nothing'))
              : button('see', () => setAsked('see')))}
          {button('download', () => void download())}
          {button('erase', () => setSure(true))}
        </p>
      )}
      {asked === 'see' && <Seen folder={folder} page={page} failed={() => setAsked('failed')} />}
      <p role="status">
        {asked === 'download' && words.opening}
        {asked === 'failed' && words.notOpened}
      </p>
    </li>
  )
}

/** The answer that changes nothing has the keyboard. */
function Sure({ yes, no }: { yes: () => Promise<void>; no: () => void }) {
  const { folder: words } = useI18n().texts.pages
  const [erasing, setErasing] = useState(false)
  const safe = useRef<HTMLButtonElement>(null)
  useEffect(() => safe.current?.focus(), [])
  const go = async () => {
    setErasing(true)
    await yes()
    no()
  }
  return (
    <div className="sure">
      <p>{words.sure}</p>
      <p className="actions">
        <button type="button" ref={safe} disabled={erasing} onClick={no}>
          {words.no}
        </button>
        <button type="button" disabled={erasing} onClick={() => void go()}>
          {words.yes}
        </button>
      </p>
    </div>
  )
}

function Seen(props: { folder: string; page: Kept; failed: () => void }) {
  const { folder: words } = useI18n().texts.pages
  const { folder, page } = props
  const [picture, setPicture] = useState<ImageBitmap>()
  const failed = useRef(props.failed)
  useEffect(() => {
    const leaving = new AbortController()
    let found: ImageBitmap | null = null
    void readPage(folder, page, leaving.signal)
      .then((file) => file && opened(file.content))
      .then((open) => {
        found = open
        if (leaving.signal.aborted) open?.close()
        else if (open) setPicture(open)
        else failed.current()
      })
    return () => {
      leaving.abort()
      found?.close()
    }
  }, [folder, page])
  return picture ? <Picture picture={picture} name={words.picture} /> : <p>{words.opening}</p>
}

/** As people read it on their telephone: 2.4 MB, 300 KB, and never 0. */
function weight(bytes: number, locale: Locale) {
  const [unit, size] =
    bytes >= 1_000_000 ? (['megabyte', 1_000_000] as const) : (['kilobyte', 1_000] as const)
  return new Intl.NumberFormat(locale, {
    style: 'unit',
    unit,
    unitDisplay: 'short',
    maximumFractionDigits: unit === 'megabyte' ? 1 : 0,
  }).format(Math.max(1, bytes / size))
}
