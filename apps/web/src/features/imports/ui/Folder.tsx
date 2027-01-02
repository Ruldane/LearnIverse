import { useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { erasePage, type Kept } from '../api/documents'
import type { useFolder } from '../model/useFolder'
import type { useImports } from '../model/useImports'
import { useSearch } from '../model/useSearch'
import type { At } from './FoundPages'
import { KeptPage } from './KeptPage'
import { OnItsWay } from './OnItsWay'
import { SearchPages } from './SearchPages'
import { WithName } from './words'

/** What is kept for one child. Another child is another component: nothing passes between them. */
export function Folder(props: {
  folder: string
  name: string
  known: ReturnType<typeof useFolder>
  web: ReturnType<typeof useImports>
  /** The page whose text lies on the mat. */
  open: string | undefined
  /** With a place, when the text opens where the words were found. */
  read: (id: string, at?: At) => void
}) {
  const { folder: texts } = useI18n().texts.pages
  const { folder, name, known, web, open, read } = props
  const { pages, again, change } = known
  const [said, setSaid] = useState<'erased' | 'notErased'>()
  const search = useSearch(folder, known)
  const shown = search.shown ?? pages?.map((page) => ({ page, found: undefined }))
  const place = useRef<HTMLElement>(null)
  const erase = async (page: Kept) => {
    const erased = await erasePage(folder, page)
    if (erased) change((before) => before.filter(({ id }) => id !== page.id))
    else await again()
    setSaid(erased ? 'erased' : 'notErased')
    place.current?.focus()
  }
  return (
    <section className="folder" ref={place} tabIndex={-1} aria-labelledby="kept">
      <h2 id="kept">
        <WithName text={texts.title} name={name} />
      </h2>
      <p role="status">{said && texts[said]}</p>
      <OnItsWay {...web} left={() => place.current?.focus()} />
      {pages && pages.length > 0 && <SearchPages {...search} />}
      {pages?.length ? (
        <ul>
          {shown?.map(({ page, found }) => (
            <KeptPage
              key={page.id}
              folder={folder}
              page={page}
              found={found}
              imports={web.imports?.flatMap((one) =>
                one.state === 'completed' && one.document_id === page.id ? [one] : [],
              )}
              open={page.id === open}
              read={(at) => read(page.id, at)}
              erase={() => erase(page)}
            />
          ))}
        </ul>
      ) : pages === null ? (
        <p className="problem">
          <strong>{texts.unknown}</strong> {texts.unknownDetail}
        </p>
      ) : (
        <p>{pages ? texts.none : texts.checking}</p>
      )}
    </section>
  )
}
