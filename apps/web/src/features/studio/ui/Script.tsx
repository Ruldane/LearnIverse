import { useI18n } from '../../../shared/i18n/I18n'
import type { Scene } from '../api/scenes'
import type { Speak } from '../model/speak'

interface Props {
  now: { scene: Scene; said: readonly (number | undefined)[]; at: number | null }
  /** Every passage has its line. */
  last: boolean
  speak: Speak
  say: (line: number) => unknown
  goOn: () => unknown
  playAgain: (place: number) => unknown
  restart: () => unknown
}

/** What the child does: choose a line, read what it does, or play again what was difficult. */
export function Script({ now, last, speak, say, goOn, playAgain, restart }: Props) {
  const { studio } = useI18n().texts
  const { scene, said, at } = now
  const turn = at === null ? undefined : scene.turns[at]
  if (at === null || !turn) {
    return (
      <section className="script" aria-label={studio.title}>
        <p>{studio.difficult}</p>
        <button type="button" onClick={restart}>
          {studio.restart}
        </button>
      </section>
    )
  }
  const line = turn.lines[said[at] ?? -1]
  if (line) {
    return (
      <section className="script" aria-label={studio.yourLine}>
        <p className="your-line" data-aloud>
          {line.text}
        </p>
        <p className="remark" data-aloud>
          {line.note}
        </p>
        <div className="ways-on">
          <button type="button" onClick={goOn}>
            {last ? studio.toTheEnd : studio.goOn}
          </button>
          <button type="button" className="quiet" onClick={() => playAgain(at)}>
            {studio.again}
          </button>
        </div>
      </section>
    )
  }
  return (
    <section className="script" aria-labelledby="your-turn">
      <h3 id="your-turn">{studio.yourTurn}</h3>
      <p>{studio.how}</p>
      <ul className="lines-to-say">
        {turn.lines.map(({ text }, place) => (
          <li key={text}>
            <button type="button" onClick={() => say(place)}>
              <span data-aloud>{text}</span>
            </button>
          </li>
        ))}
      </ul>
      {speak({
        passage: { scene: scene.id, turn: at + 1 },
        lines: turn.lines.map(({ text }) => text),
        say,
      })}
    </section>
  )
}
