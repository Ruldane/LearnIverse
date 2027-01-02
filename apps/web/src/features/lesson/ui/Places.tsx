import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WORLDS, type World } from '../../../shared/world'

interface Props {
  world: World
  unsure: boolean
  choose: (world: World) => unknown
}

/** The server keeps the place in the lesson, so changing world loses nothing. */
export function Places({ world, unsure, choose }: Props) {
  const { places } = useI18n().texts
  const id = useId()
  return (
    <nav className="places" aria-labelledby={id}>
      <span id={id}>{places.where}</span>
      {WORLDS.map((one) => (
        <button key={one} type="button" aria-pressed={one === world} onClick={() => choose(one)}>
          {places.worlds[one]}
        </button>
      ))}
      {unsure && <p role="alert">{places.unsure}</p>}
    </nav>
  )
}
