import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WORLDS, type World } from '../model/world'

interface Props {
  world: World
  unsure: boolean
  choose: (world: World) => unknown
}

/** The server keeps the place in the lesson, so changing world loses nothing. */
export function Places({ world, unsure, choose }: Props) {
  const { harbour } = useI18n().texts
  const id = useId()
  return (
    <nav className="places" aria-labelledby={id}>
      <span id={id}>{harbour.where}</span>
      {WORLDS.map((one) => (
        <button key={one} type="button" aria-pressed={one === world} onClick={() => choose(one)}>
          {harbour.worlds[one]}
        </button>
      ))}
      {unsure && <p role="alert">{harbour.unsure}</p>}
    </nav>
  )
}
