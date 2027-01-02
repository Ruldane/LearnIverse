import { useId, useRef, useState, type SyntheticEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { TalkLink } from '../../talk/public'
import { askQuestion, type Told } from '../api/question'
import { InDanger } from './InDanger'

const MOST_LETTERS = 200

/** One note at a time, and no conversation. What happens to the words is said before the first one. */
export function AskQuestion() {
  const { question } = useI18n().texts
  const [open, setOpen] = useState(false)
  const [danger, setDanger] = useState<{ told: boolean }>()
  const door = useRef<HTMLButtonElement>(null)

  function hide() {
    setDanger(undefined)
    setOpen(false)
    door.current?.focus()
  }

  return (
    <div className="question">
      <button
        ref={door}
        type="button"
        aria-expanded={open || danger !== undefined}
        onClick={() => (danger ? hide() : setOpen(!open))}
      >
        {question.title}
      </button>
      {danger ? (
        <InDanger told={danger.told} hide={hide} />
      ) : (
        open && <Note inDanger={(told) => setDanger({ told })} />
      )}
    </div>
  )
}

type Step = Told | { kind: 'writing' | 'nothing' | 'sending' }

function Note({ inDanger }: { inDanger: (told: boolean) => void }) {
  const { locale, texts } = useI18n()
  const { question } = texts
  const [written, setWritten] = useState('')
  const [step, setStep] = useState<Step>({ kind: 'writing' })
  const id = useId()
  const field = useRef<HTMLTextAreaElement>(null)

  async function send(event: SyntheticEvent) {
    event.preventDefault()
    if (step.kind === 'sending') return
    if (!written.trim()) {
      setStep({ kind: 'nothing' })
      field.current?.focus()
      return
    }
    setStep({ kind: 'sending' })
    const told = await askQuestion(written.trim(), locale)
    if (told.kind === 'danger') {
      inDanger(told.told)
      return
    }
    setStep(told)
    // When it did not go through, nothing is written twice.
    if (told.kind === 'answer' || told.kind === 'no_answer') setWritten('')
  }

  return (
    <form className="slip" noValidate onSubmit={(event) => void send(event)}>
      <label htmlFor={id}>{question.label}</label>
      <p id={`${id}kept`}>{question.kept}</p>
      <textarea
        ref={field}
        id={id}
        rows={3}
        maxLength={MOST_LETTERS}
        value={written}
        readOnly={step.kind === 'sending'}
        onChange={(event) => setWritten(event.target.value)}
        aria-describedby={`${id}kept`}
        autoComplete="off"
        // Some browsers send what is written to a service of theirs to correct it.
        spellCheck={false}
      />
      <button type="submit" aria-disabled={step.kind === 'sending'}>
        {question.send}
      </button>
      <div role="status">
        <Answer step={step} />
      </div>
    </form>
  )
}

function Answer({ step }: { step: Step }) {
  const { question } = useI18n().texts
  if (step.kind === 'writing' || step.kind === 'danger') return null
  const sad = step.kind === 'lost' || ('sad' in step && step.sad)
  return (
    <>
      <p className="answer">{step.kind === 'answer' ? step.text : question[step.kind]}</p>
      {sad && (
        <p>
          {question.sad} <TalkLink />
        </p>
      )}
    </>
  )
}
