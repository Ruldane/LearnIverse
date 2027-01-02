import { useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WithName } from '../../../shared/i18n/WithName'
import type { NotDone, Opens } from '../api/web'
import type { useDoor } from '../model/useDoor'
import { Who } from './Who'

/** An envelope on the mat: how the door of the family stands, and when it is open, where to write an address. */
export function FromTheWeb(props: ReturnType<typeof useDoor> & { children: ReactNode }) {
  const { web } = useI18n().texts
  const { door, said, busy, choose, children } = props
  const id = useId()
  const place = useRef<HTMLElement>(null)
  const before = useRef(door?.opens)
  useEffect(() => {
    // What had the keyboard went away. Nothing takes it when the page has just come.
    if (before.current && door && document.activeElement === document.body)
      place.current?.querySelector<HTMLElement>(next(before.current, door.opens))?.focus()
    before.current = door?.opens
  }, [door])
  return (
    <section className="envelope" ref={place} aria-labelledby={id}>
      <h2 id={id}>{web.title}</h2>
      <div role="status">{said && <p className="problem">{web.refused[said]}</p>}</div>
      {!door && <p>{door === null ? web.unknown : web.checking}</p>}
      {door?.opens === 'closed' && (
        <>
          <p>
            <strong>{web.closed}</strong>{' '}
            {door.last && <Who words={web.who.closed} change={door.last} />}
          </p>
          <p>{web.closedDetail}</p>
          <button type="button" disabled={busy} onClick={() => void choose('given')}>
            {web.open}
          </button>
        </>
      )}
      {door && door.opens !== 'closed' && (
        <>
          <p>
            <strong>{web.opened}</strong>{' '}
            {door.last && <Who words={web.who.opened} change={door.last} />}
          </p>
          {children}
          <button type="button" disabled={busy} onClick={() => void choose('closed')}>
            {web.close}
          </button>
        </>
      )}
    </section>
  )
}

/** What takes the keyboard when the door turned from one state to another. */
function next(before: Opens, now: Opens) {
  if (now === 'closed') return 'button'
  if (before === 'closed') return 'input'
  return now === 'searched' ? '.web-search' : '.web-search button'
}

/** One address for one child. What is written stays until the server took it. */
export function GiveAddress(props: {
  name: string
  /** Of which folder the last sentence speaks. */
  folder: string
  ask: (address: string) => Promise<'asked' | NotDone>
}) {
  const { web } = useI18n().texts
  const { name, folder, ask } = props
  const [said, setSaid] = useState<{ of: string; is: 'asking' | 'asked' | NotDone }>()
  const field = useRef<HTMLInputElement>(null)
  const id = useId()
  const go = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const input = field.current
    if (!input) return
    const address = input.value
    setSaid({ of: folder, is: 'asking' })
    const answer = await ask(address)
    setSaid({ of: folder, is: answer })
    if (answer !== 'asked') return
    if (input.value === address) input.value = ''
    // The button was asleep and lost the keyboard. A person who went on to something else keeps it.
    if (document.activeElement === document.body || form.contains(document.activeElement))
      input.focus()
  }
  // When the door was closed meanwhile, the envelope says it: this form goes.
  const now = said?.of === folder && said.is !== 'web_closed' ? said.is : undefined
  return (
    <form noValidate onSubmit={(event) => void go(event)}>
      <label htmlFor={id}>{web.address}</label>
      <p id={`${id}hint`}>{web.hint}</p>
      <p className="asked">
        <input
          ref={field}
          id={id}
          type="text"
          inputMode="url"
          dir="ltr"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          aria-describedby={`${id}hint`}
        />
        {/* Asleep, it also stops the key Enter. */}
        <button type="submit" disabled={said?.is === 'asking'}>
          <WithName text={web.bring} name={name} />
        </button>
      </p>
      <div role="status">
        {now === 'asked' && (
          <p>
            <WithName text={web.asked} name={name} />
          </p>
        )}
        {now && now !== 'asked' && now !== 'asking' && (
          <p className="problem">{web.refused[now]}</p>
        )}
      </div>
    </form>
  )
}
