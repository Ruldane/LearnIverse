import type { ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Scene, Turn } from '../api/scenes'

const LETTERS = ['A', 'B', 'C']

/** Only on paper: one card for each person. The same letter on both says what answers what. */
export function RoleCards({ scene }: { scene: Scene }) {
  const { cards } = useI18n().texts.studio
  return (
    <div className="role-cards" aria-hidden="true">
      <h2>{cards.title.replace('{title}', scene.title)}</h2>
      <p>{cards.how}</p>
      <Card title={cards.puppet} about={`${scene.plays} ${cards.puppetHow}`} scene={scene}>
        {({ says, lines }) => (
          <>
            <p className="first-words">{says}</p>
            <Lettered texts={lines.map(({ reply }) => reply)} />
          </>
        )}
      </Card>
      <Card title={cards.you} about={scene.goal} scene={scene}>
        {({ lines }) => (
          <>
            <Lettered texts={lines.map(({ text }) => text)} />
            <p className="own-words">
              <span>{cards.own}</span>
            </p>
          </>
        )}
      </Card>
    </div>
  )
}

interface CardProps {
  title: string
  about: string
  scene: Scene
  children: (turn: Turn) => ReactNode
}

function Card({ title, about, scene, children }: CardProps) {
  return (
    <article>
      <h3>{title}</h3>
      <p>{about}</p>
      <ol>
        {scene.turns.map((turn) => (
          <li key={turn.says}>{children(turn)}</li>
        ))}
      </ol>
    </article>
  )
}

function Lettered({ texts }: { texts: readonly string[] }) {
  return (
    <ul>
      {texts.map((text, place) => (
        <li key={text}>
          <strong>{LETTERS[place]}</strong> {text}
        </li>
      ))}
    </ul>
  )
}
