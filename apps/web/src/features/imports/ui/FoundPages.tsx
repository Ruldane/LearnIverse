import { useI18n } from '../../../shared/i18n/I18n'
import type { ShownPage } from '../model/useSearch'

/** Where a text opens. Both numbers count from 0. */
export interface At {
  page: number
  line: number | undefined
}

/** The pages of one document that were found, with the lines that say why. */
export function FoundPages(props: {
  found: readonly ShownPage[]
  /** The element that names the document. */
  of: string
  open: (at: At) => void
}) {
  const { search: words } = useI18n().texts.pages
  return (
    <ol className="found-pages">
      {props.found.map(({ page, lines, perhaps }) => {
        const id = `${props.of}${perhaps ? 'perhaps' : 'found'}${page}`
        return (
          <li key={id} className={perhaps ? 'perhaps' : undefined}>
            {perhaps && <p id={`${id}why`}>{words.perhaps}</p>}
            {lines.map(({ line, text }) => (
              <p key={line} dir="auto">
                {text}
              </p>
            ))}
            <button
              type="button"
              id={id}
              aria-labelledby={`${id} ${perhaps ? `${id}why ` : ''}${props.of}`}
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
