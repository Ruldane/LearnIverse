import type { ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { Besides } from './Besides'
import { HelpFirst } from './HelpFirst'

interface Props {
  cut: boolean
  unsure: () => void
  help: () => void
  calm: boolean
  more: ReactNode
}

/** What a child can do in the place of an answer, where the pieces are not a list of choices. */
export function Otherwise({ cut, unsure, help, calm, more }: Props) {
  const { lesson, places } = useI18n().texts
  return (
    <div className="otherwise">
      <Besides calm={calm}>
        <button type="button" onClick={unsure} data-aloud>
          {lesson.unsure}
        </button>
        {!cut && <HelpFirst help={help} />}
        {more}
      </Besides>
      {!calm && <p>{places.kept}</p>}
    </div>
  )
}
