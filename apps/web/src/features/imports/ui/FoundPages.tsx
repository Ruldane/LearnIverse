import { useI18n } from '../../../shared/i18n/I18n'
import type { FoundPage } from '../api/search'

/** Where a text opens. Both numbers count from 0. */
export interface At {
  page: number
  line: number | undefined
}

/** The pages of one document that hold the words, with the lines that say them. */
export function FoundPages(props: {
  found: readonly FoundPage[]
  /** The element that names the document. */
  of: string
  open: (at: At) => void
}) {
  const { search: words } = useI18n().texts.pages
  return (
    <ol className="found-pages">
      {props.found.map(({ page, lines }) => {
        const id = `${props.of}found${page}`
        return (
          <li key={page}>
            {lines.map(({ line, text }) => (
              <p key={line} dir="auto">
                {text}
              </p>
            ))}
            <button
              type="button"
              id={id}
              aria-labelledby={`${id} ${props.of}`}
              onClick={() => props.open({ page, line: lines[0]?.line })}
            >
              {words.open.replace('{page}', String(page + 1))}
            </button>
          </li>
        )
      })}
    </ol>
  )
}
