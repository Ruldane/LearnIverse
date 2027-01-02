import { useId, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Kept } from '../api/documents'
import type { NotDone } from '../api/web'
import { samePlace, type Source } from '../model/versions'
import { Address } from './Address'
import { Changes } from './Changes'

interface Around {
  folder: string
  page: Kept
  /** Every document of the child, to find the other version. */
  pages: readonly Kept[]
  /** Asks the same address again. */
  look: (address: string) => Promise<'asked' | NotDone>
}

/** Where a kept page comes from, and what became of it there. */
export function ComesFrom({ sources, ...around }: Around & { sources: readonly Source[] }) {
  return sources.map((source) => <From key={source.address} source={source} {...around} />)
}

function From({ source, folder, page, pages, look }: Around & { source: Source }) {
  const { locale, texts } = useI18n()
  const { versions: words, from, movedTo } = texts.web
  const { address, first, last, newer, older } = source
  const id = useId()
  const format = new Intl.DateTimeFormat(locale, { dateStyle: 'long' })
  const dated = (sentence: string, day: string) =>
    sentence.replace('{day}', format.format(new Date(day)))
  const before = pages.find((one) => one.id === older)
  return (
    <div className="from">
      <p>
        {dated(from, first.asked_at)}{' '}
        <span id={id}>
          <Address of={address} />
        </span>
      </p>
      {!samePlace(address, last.opened_address) && (
        <p>
          {movedTo} <Address of={last.opened_address} />
        </p>
      )}
      {!newer && last.id !== first.id && <p>{dated(words.still, last.opened_at)}</p>}
      {before && <p>{words.newer}</p>}
      {before && <Changes folder={folder} before={before} after={page} of={id} />}
      {newer ? (
        <p>{dated(words.older, newer.opened_at)}</p>
      ) : (
        <LookAgain source={source} of={id} look={look} />
      )}
    </div>
  )
}

/** It keeps the keyboard: what the site answers is said in the folder, and beside this button. */
function LookAgain({ source, of, look }: { source: Source; of: string; look: Around['look'] }) {
  const { versions: words, refused } = useI18n().texts.web
  const [said, setSaid] = useState<NotDone>()
  const id = useId()
  const go = async () => {
    setSaid(undefined)
    const answer = await look(source.address)
    setSaid(answer === 'asked' ? undefined : answer)
  }
  return (
    <>
      <p className="actions">
        <button type="button" id={id} aria-labelledby={`${id} ${of}`} onClick={() => void go()}>
          {words.look}
        </button>
      </p>
      <p role="status">{said ? refused[said] : source.waits && words.asking}</p>
    </>
  )
}
