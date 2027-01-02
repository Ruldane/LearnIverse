import { Children, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'

/** What a child can do in the place of an answer. One thing at a time: behind one button, until they ask for it. */
export function Besides({ calm, children }: { calm: boolean; children: ReactNode }) {
  const { view } = useI18n().texts
  if (!calm) return <>{children}</>
  if (Children.toArray(children).length === 0) return null
  return (
    <details className="besides">
      <summary>{view.other}</summary>
      {children}
    </details>
  )
}
