import { useId, useRef, type FormEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Found } from '../api/search'
import type { ShownPage, useSearch } from '../model/useSearch'

/** What the server takes. See docs/data/documents.md. */
const MOST_LETTERS = 200

/** A few words, and the folder keeps only what holds them, then what is perhaps close. */
export function SearchPages({ said, search, stop, shown }: ReturnType<typeof useSearch>) {
  const { search: words } = useI18n().texts.pages
  const field = useRef<HTMLInputElement>(null)
  const id = useId()
  const go = (event: FormEvent) => {
    event.preventDefault()
    void search(field.current?.value ?? '')
  }
  const all = () => {
    stop()
    if (!field.current) return
    field.current.value = ''
    field.current.focus()
  }
  const wrong = said?.is === 'noWords' || said?.is === 'closed' || said?.is === 'lost'
  return (
    <form role="search" aria-labelledby={`${id}label`} noValidate onSubmit={go}>
      <label id={`${id}label`} htmlFor={id}>
        {words.label}
      </label>
      <p id={`${id}hint`}>{words.hint}</p>
      <p className="asked">
        <input
          ref={field}
          id={id}
          type="search"
          maxLength={MOST_LETTERS}
          autoComplete="off"
          aria-describedby={`${id}hint`}
        />
        <button type="submit">{words.go}</button>
      </p>
      <div role="status" className={wrong ? 'problem' : undefined}>
        {said?.is === 'searching' && <p>{words.searching}</p>}
        {wrong && <p>{words[said.is]}</p>}
        {said?.is === 'answered' && (
          <Answered said={said} pages={shown?.flatMap(({ found }) => found) ?? []} />
        )}
      </div>
      {shown && (
        <button type="button" onClick={all}>
          {words.all}
        </button>
      )}
    </form>
  )
}

/** How many pages, of which kind, and what was not searched. A page that is only close is never "found". */
function Answered({ said, pages }: { said: Found; pages: ShownPage[] }) {
  const { search: words } = useI18n().texts.pages
  const perhaps = pages.filter((page) => page.perhaps).length
  const found = pages.length - perhaps
  const tell = (text: string, count: number) => <p>{text.replace('{count}', String(count))}</p>
  return (
    <>
      {tell(found === 0 ? words.nothing : said.more ? words.more : words.found, found)}
      {perhaps > 0 && tell(words.close, perhaps)}
      {!said.by_meaning && <p>{words.onlyWords}</p>}
      {said.not_yet > 0 && tell(words.notYet, said.not_yet)}
      {said.unread > 0 && tell(words.unread, said.unread)}
    </>
  )
}
