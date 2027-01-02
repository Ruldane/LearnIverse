import { useEffect, useId, useRef, useState, type ComponentProps } from 'react'

import { save } from '../../../shared/files/save'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Locale } from '../../../shared/i18n/locale'
import { readPage, type Kept } from '../api/documents'
import { useKeptPicture } from '../model/useKeptPicture'
import type { ShownPage } from '../model/useSearch'
import type { Source } from '../model/versions'
import { ComesFrom } from './ComesFrom'
import { FoundPages, type At } from './FoundPages'
import { Picture } from './Picture'

type Asked = 'nothing' | 'see' | 'download' | 'failed'

/** One line of the folder. The picture is asked for only when somebody wants to see it. */
export function KeptPage(props: {
  folder: string
  page: Kept
  /** When somebody searched: its pages that were found. */
  found: readonly ShownPage[] | undefined
  /** The addresses that gave it. Undefined without one, and when nobody knows. */
  sources: readonly Source[] | undefined
  /** Every document of the child, and how to ask an address again. */
  pages: readonly Kept[]
  look: ComponentProps<typeof ComesFrom>['look']
  /** Its text lies on the mat. */
  open: boolean
  read: (at?: At) => void
  erase: () => Promise<void>
}) {
  const { locale, texts } = useI18n()
  const { folder: words } = texts.pages
  const { folder, page, found, sources, pages, look, open, read, erase } = props
  const [asked, setAsked] = useState<Asked>('nothing')
  const [sure, setSure] = useState(false)
  const id = useId()
  const reader = useRef<HTMLButtonElement>(null)
  const before = useRef(open)
  useEffect(() => {
    // The button that closed the text went away with the keyboard.
    if (before.current && !open && document.activeElement === document.body) reader.current?.focus()
    before.current = open
  }, [open])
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
      {sources && <ComesFrom {...{ folder, page, pages, sources, look }} />}
      {found && <FoundPages found={found} of={id} open={read} />}
      {sure ? (
        <Sure yes={erase} no={() => setSure(false)} />
      ) : (
        <p className="actions">
          {page.kind.startsWith('image/') &&
            (asked === 'see'
              ? button('hide', () => setAsked('nothing'))
              : button('see', () => setAsked('see')))}
          <button
            type="button"
            ref={reader}
            id={`${id}text`}
            aria-labelledby={`${id}text ${id}`}
            aria-expanded={open}
            onClick={() => read()}
          >
            {words.text}
          </button>
          {button('download', () => void download())}
          {button('erase', () => setSure(true))}
        </p>
      )}
      {asked === 'see' && <Seen folder={folder} page={page} />}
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

function Seen({ folder, page }: { folder: string; page: Kept }) {
  const { folder: words } = useI18n().texts.pages
  const picture = useKeptPicture(folder, page)
  if (picture && picture !== 'none') return <Picture picture={picture} name={words.picture} />
  return <p role="status">{picture === null ? words.notOpened : words.opening}</p>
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
