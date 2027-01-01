import { useLayoutEffect, useRef, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Draft } from '../api/drafts'
import { useDraft } from '../model/useDraft'
import { Asking } from './Asking'
import { Copy } from './Copy'
import { Deciding } from './Deciding'
import { withChild } from './words'

interface Props {
  address: string
  child: string
  /** Puts what leaves with a request before what sends it. */
  asking: (form: ReactNode) => ReactNode
}

/** One sentence says where the lesson is. Then one thing to do, or the lesson to read. */
export function LessonOfOneChild({ address, child, asking }: Props) {
  const { lessons: texts } = useI18n().texts
  const { draft, problem, gestures, ask, decide, lookAgain } = useDraft(address)
  const place = useRef<HTMLDivElement>(null)
  // The button that was pressed may be gone: the keyboard continues on what changed.
  useLayoutEffect(() => {
    if (gestures) place.current?.focus()
  }, [gestures])

  const written = draft && draft !== 'none' && draft.state === 'completed' ? draft : null
  const shown = written && written.decision !== 'refused' ? written : null
  return (
    <>
      <div className="slip where" ref={place} tabIndex={-1}>
        {problem && (
          <p className="problem" role="alert">
            {texts.problems[problem]}
          </p>
        )}
        <p role="status">
          <strong>{withChild(whereIs(draft, texts.where), child)}</strong>
        </p>
        {draft === null && (
          <button type="button" onClick={lookAgain}>
            {texts.lookAgain}
          </button>
        )}
        {shown && <p>{shown.invented ? texts.by.nobody : texts.by.model}</p>}
        {shown && shown.pages > 0 && (
          <p>
            {shown.pages === 1
              ? texts.by.onePage
              : texts.by.pages.replace('{count}', String(shown.pages))}
          </p>
        )}
        {shown && <p>{texts.checked}</p>}
        {canAsk(draft) &&
          asking(
            <Asking
              label={written ? texts.ask.another : texts.ask.one}
              ask={(one) => void ask(one)}
            />,
          )}
      </div>
      {shown && (
        <>
          <Copy lesson={shown.lesson} language={shown.language} child={child} />
          <Deciding
            accepted={shown.decision === 'accepted'}
            child={child}
            decide={(decision) => void decide(shown.id, decision)}
          />
        </>
      )}
    </>
  )
}

type Known = Draft | 'none' | null | undefined
type Where = ReturnType<typeof useI18n>['texts']['lessons']['where']

const canAsk = (draft: Known) =>
  draft === 'none' ||
  draft?.state === 'failed' ||
  (draft?.state === 'completed' && draft.decision === 'refused')

function whereIs(draft: Known, where: Where) {
  if (draft === undefined) return where.checking
  if (draft === null) return where.unknown
  if (draft === 'none') return where.none
  if (draft.state === 'failed') return where.failed[reasonOf(draft.failure)]
  return draft.state === 'completed' ? where[draft.decision ?? 'undecided'] : where.writing
}

/** What helps is different. For the rest, asking again is the only thing to do. */
function reasonOf(failure: string) {
  if (failure === 'unavailable') return 'away'
  if (failure === 'page_taken_back') return 'takenBack'
  return failure.endsWith('budget_spent') ? 'spent' : 'other'
}
