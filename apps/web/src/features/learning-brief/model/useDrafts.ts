import { useState } from 'react'

import type { Answers, Subject } from '../api/briefs'

export type Draft = { [Name in keyof Answers]?: Answers[Name] | undefined } & {
  until?: string | null
}

/** What was chosen and not sent yet, for each subject. */
export function useDrafts(subject: Subject) {
  const [drafts, setDrafts] = useState<{ [Name in Subject]?: Draft | undefined }>({})
  const draft = drafts[subject]

  const choose = (next: Draft) =>
    setDrafts((all) => ({ ...all, [subject]: { ...all[subject], ...next } }))

  /** What was there when the button was pressed is settled. What was chosen since then stays. */
  const settle = () =>
    setDrafts((all) => {
      const later = Object.entries(all[subject] ?? {}).filter(
        ([name, value]) => value !== draft?.[name as keyof Draft],
      )
      return { ...all, [subject]: later.length ? (Object.fromEntries(later) as Draft) : undefined }
    })

  return { draft, choose, settle }
}
