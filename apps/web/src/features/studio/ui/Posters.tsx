import { useId, useLayoutEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Scene } from '../api/scenes'
import { Puppet } from './Puppet'

interface Props {
  scenes: readonly Scene[]
  /** The child comes back from a conversation: the keyboard comes with them. */
  follow: boolean
  choose: (scene: Scene) => unknown
}

/** At the door of the theatre: one poster for each conversation. */
export function Posters({ scenes, follow, choose }: Props) {
  const { studio } = useI18n().texts
  const title = useRef<HTMLHeadingElement>(null)
  useLayoutEffect(() => {
    if (follow) title.current?.focus()
  }, [follow])
  return (
    <section>
      <h2 ref={title} tabIndex={-1} data-aloud>
        {studio.choose}
      </h2>
      <p data-aloud>{studio.rules}</p>
      <ul className="posters">
        {scenes.map((scene) => (
          <Poster key={scene.id} scene={scene} choose={() => choose(scene)} />
        ))}
      </ul>
    </section>
  )
}

function Poster({ scene, choose }: { scene: Scene; choose: () => void }) {
  const about = useId()
  return (
    <li className="poster">
      <Puppet of={scene.id} />
      <button type="button" aria-describedby={about} onClick={choose}>
        <span data-aloud>{scene.title}</span>
      </button>
      <p id={about}>
        {scene.goal} {scene.plays}
      </p>
    </li>
  )
}
