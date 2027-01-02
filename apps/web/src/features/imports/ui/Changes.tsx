import { useId, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Kept } from '../api/documents'
import { useCompared } from '../model/useCompared'

/** More than that is another page: both can be opened. */
const SHOWN = 15

/** Between two versions of a web page. Two files have no lines here. */
export function Changes(props: { folder: string; before: Kept; after: Kept; of: string }) {
  const { versions: words } = useI18n().texts.web
  const { before, after, of } = props
  const [open, setOpen] = useState(false)
  const id = useId()
  if (before.kind !== 'text/plain' || after.kind !== 'text/plain') return <p>{words.openBoth}</p>
  return (
    <>
      <p className="actions">
        <button
          type="button"
          id={id}
          aria-labelledby={`${id} ${of}`}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {words.compare}
        </button>
      </p>
      {open && <Lines {...props} />}
    </>
  )
}

function Lines({ folder, before, after }: { folder: string; before: Kept; after: Kept }) {
  const { versions: words } = useI18n().texts.web
  const found = useCompared(folder, before, after)
  if (!found) return <p role="status">{found === null ? words.lost : words.comparing}</p>
  if (!found.came.length && !found.went.length) return <p>{words.moved}</p>
  return (
    <div className="changes">
      {(['came', 'went'] as const).map((which) => (
        <Some key={which} which={which} lines={found[which]} />
      ))}
    </div>
  )
}

function Some({ which, lines }: { which: 'came' | 'went'; lines: string[] }) {
  const { versions: words } = useI18n().texts.web
  const id = useId()
  if (!lines.length) return null
  const more = lines.length - SHOWN
  return (
    <div>
      <p id={id}>
        <strong>{words[which]}</strong>
      </p>
      <ul className={which} aria-labelledby={id}>
        {lines.slice(0, SHOWN).map((line, at) => (
          <li key={at} dir="auto">
            {line}
          </li>
        ))}
      </ul>
      {more > 0 && <p>{words.more.replace('{count}', String(more))}</p>}
    </div>
  )
}
