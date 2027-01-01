import { useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { erasePage, type Kept } from '../api/documents'
import type { useFolder } from '../model/useFolder'
import { KeptPage } from './KeptPage'
import { WithName } from './words'

/** What is kept for one child. Another child is another component: nothing passes between them. */
export function Folder(props: {
  folder: string
  name: string
  known: ReturnType<typeof useFolder>
  /** The page whose text lies on the mat. */
  open: string | undefined
  read: (id: string) => void
}) {
  const { folder: texts } = useI18n().texts.pages
  const { folder, name, known, open, read } = props
  const { pages, again, change } = known
  const [said, setSaid] = useState<'erased' | 'notErased'>()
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
      {pages?.length ? (
        <ul>
          {pages.map((page) => (
            <KeptPage
              key={page.id}
              folder={folder}
              page={page}
              open={page.id === open}
              read={() => read(page.id)}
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
