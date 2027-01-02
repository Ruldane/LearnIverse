import { useI18n } from '../../../shared/i18n/I18n'
import type { Scene, Turn } from '../api/scenes'

interface Props {
  scene: Scene
  said: readonly (number | undefined)[]
  at: number | null
  playAgain: (place: number) => unknown
}

/** The conversation as music is written: the puppet above, the child below, and one passage after the other. */
export function Score({ scene, said, at, playAgain }: Props) {
  const { studio } = useI18n().texts
  return (
    <section className="score" aria-labelledby="score">
      <h2 id="score">{studio.score}</h2>
      <ol>
        {scene.turns.map((turn, place) => (
          <li key={turn.says} aria-current={place === at ? 'step' : undefined}>
            <h3>{studio.passage.replace('{number}', String(place + 1))}</h3>
            <Passage turn={turn} said={said[place]} now={place === at} />
            {at === null && (
              <button type="button" onClick={() => playAgain(place)}>
                {studio.redo.replace('{number}', String(place + 1))}
              </button>
            )}
          </li>
        ))}
      </ol>
    </section>
  )
}

function Passage({ turn, said, now }: { turn: Turn; said: number | undefined; now: boolean }) {
  const { studio } = useI18n().texts
  const line = turn.lines[said ?? -1]
  if (!line && !now) return <p className="later">{studio.later}</p>
  return (
    <>
      <p className="voice">
        <strong>{studio.puppet}</strong> {turn.says}
      </p>
      <p className="voice mine">
        <strong>{studio.you}</strong> {line?.text ?? studio.now}
      </p>
      {line && (
        <>
          <p className="voice">
            <strong>{studio.puppet}</strong> {line.reply}
          </p>
          <p className="remark">{line.note}</p>
        </>
      )}
    </>
  )
}
