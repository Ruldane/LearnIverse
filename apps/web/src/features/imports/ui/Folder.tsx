import { useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WithName } from '../../../shared/i18n/WithName'
import { erasePage, type Kept } from '../api/documents'
import type { useFolder } from '../model/useFolder'
import type { useImports } from '../model/useImports'
import { useSearch } from '../model/useSearch'
import { besideEachOther, sourcesOf, stillKept } from '../model/versions'
import type { At } from './FoundPages'
import { KeptPage } from './KeptPage'
import { OnItsWay } from './OnItsWay'
import { SearchPages } from './SearchPages'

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
  const imports = pages && web.imports ? stillKept(web.imports, pages) : undefined
  const sources = imports && sourcesOf(imports)
  // What was found is in the order of the search.
  const inOrder = pages && besideEachOther(pages, sources ?? new Map())
  const shown = search.shown ?? inOrder?.map((page) => ({ page, found: undefined }))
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
      <OnItsWay {...web} imports={imports ?? web.imports} left={() => place.current?.focus()} />
      {pages && pages.length > 0 && <SearchPages {...search} />}
      {pages?.length ? (
        <ul>
          {shown?.map(({ page, found }) => (
            <KeptPage
              key={page.id}
              folder={folder}
              page={page}
              found={found}
              sources={sources?.get(page.id)}
              pages={pages}
              look={web.askAgain}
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
