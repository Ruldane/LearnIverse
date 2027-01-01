import { useId, useRef, type KeyboardEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Line } from '../api/readings'
import { useLine } from '../model/useLine'
import { Strip } from './Strip'

/** Under this score, the program itself doubts. Above, it can still be wrong. */
const DOUBTFUL = 60
/** What the server takes. See docs/data/documents.md. */
const MOST_LETTERS = 5_000

/** A strip of the page and, under it, what was read. The two fractions to compare are one above the other. */
export function ReadLine(
  props: Parameters<typeof useLine>[0] & {
    number: number
    line: Line
    picture: ImageBitmap | null | undefined
    /** Of the list, in points. */
    wide: number
  },
) {
  const { text: words } = useI18n().texts.pages
  const { number, line, picture, wide, correction } = props
  const { said, words: shown, out, corrected, ...acts } = useLine(props)
  const field = useRef<HTMLTextAreaElement>(null)
  const id = useId()
  const label = words.line.replace('{number}', String(number))
  const enter = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key !== 'Enter' || event.nativeEvent.isComposing) return
    event.preventDefault()
    const all = [...(event.currentTarget.closest('ol')?.querySelectorAll('textarea') ?? [])]
    const next = all[all.indexOf(event.currentTarget) + 1]
    if (next) next.focus()
    else event.currentTarget.blur()
  }
  const button = (name: 'putBack' | 'again' | 'mine' | 'theirs', act: () => void) => (
    <button
      type="button"
      id={`${id}${name}`}
      aria-labelledby={`${id}${name} ${id}`}
      // The line keeps the keyboard until the click: leaving it would send it a first time.
      onMouseDown={(event) => event.preventDefault()}
      onClick={act}
    >
      {words[name]}
    </button>
  )
  const wrong = said === 'lost' || said === 'closed' || said === 'changed'
  const take = () => {
    acts.theirs()
    field.current?.focus()
  }
  return (
    <li className={out ? 'out' : corrected ? 'corrected' : undefined}>
      {picture && (
        <Strip
          picture={picture}
          line={line}
          wide={wide}
          name={words.strip.replace('{number}', String(number))}
        />
      )}
      <textarea
        ref={field}
        rows={1}
        aria-label={label}
        id={id}
        value={shown}
        maxLength={MOST_LETTERS}
        readOnly={said === 'sending'}
        spellCheck={false}
        onChange={(event) => acts.write(event.target.value)}
        onBlur={acts.left}
        onKeyDown={enter}
      />
      {line.score !== null && line.score < DOUBTFUL && !corrected && <p>{words.doubtful}</p>}
      <div className="state">
        <div role="status" className={wrong ? 'problem' : undefined}>
          {said && <p>{said === 'changed' ? words.changed : words.said[said]}</p>}
          {said === 'changed' && <p className="theirs">{correction?.text ?? words.theyLeftOut}</p>}
        </div>
        {said !== 'changed' && corrected && <span>{out ? words.out : words.corrected}</span>}
        {wrong && said !== 'changed' && button('again', acts.mine)}
        {said === 'changed' && button('mine', acts.mine)}
        {said === 'changed' && button('theirs', take)}
        {said !== 'changed' && corrected && button('putBack', acts.putBack)}
      </div>
    </li>
  )
}
