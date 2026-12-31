import { useId, useRef, useState, type FormEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Refusal } from '../api/profiles'

export function NewProfile(props: {
  refusal: Refusal | undefined
  add: (alias: string) => Promise<boolean>
}) {
  const { profiles: texts } = useI18n().texts
  const [alias, setAlias] = useState('')
  const sending = useRef(false)
  const field = useRef<HTMLInputElement>(null)
  const id = useId()

  const send = async (event: FormEvent) => {
    event.preventDefault()
    if (sending.current) return
    sending.current = true
    if (await props.add(alias)) setAlias('')
    sending.current = false
    // Ready for the next child, or for a correction.
    field.current?.focus()
  }
  return (
    <form className="new-name" onSubmit={(event) => void send(event)}>
      <label htmlFor={id}>{texts.alias}</label>
      <input
        ref={field}
        id={id}
        value={alias}
        onChange={(event) => setAlias(event.target.value)}
        aria-describedby={`${id}hint`}
        autoComplete="off"
        dir="auto"
        maxLength={30}
        required
      />
      <p className="note" id={`${id}hint`}>
        {texts.hint}
      </p>
      {props.refusal && (
        <p className="problem" role="alert">
          {texts.problems[props.refusal]}
        </p>
      )}
      <button type="submit">{texts.add}</button>
    </form>
  )
}
