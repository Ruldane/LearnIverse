import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WORLDS, keeping, type World } from '../model/world'

/** Plain links: the server keeps the place in the lesson, so changing world loses nothing. */
export function Places({ world }: { world: World }) {
  const { locale, texts } = useI18n()
  const { harbour } = texts
  const id = useId()
  return (
    <nav className="places" aria-labelledby={id}>
      <span id={id}>{harbour.where}</span>
      {WORLDS.map((one) => (
        <a
          key={one}
          href={`/learn?lang=${locale}${keeping(one)}`}
          aria-current={one === world ? 'true' : undefined}
        >
          {harbour.worlds[one]}
        </a>
      ))}
    </nav>
  )
}
