import { useLayoutEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Scene } from '../api/scenes'
import type { Speak } from '../model/speak'
import { useRehearsal } from '../model/useRehearsal'
import { Posters } from './Posters'
import { Puppet } from './Puppet'
import { RoleCards } from './RoleCards'
import { Score } from './Score'
import { Script } from './Script'

interface Props {
  /** Undefined while asking, null when nobody can tell. */
  scenes: readonly Scene[] | null | undefined
  /** One thing at a time. */
  calm: boolean
  speak: Speak
}

/** A stage, and under it the conversation as it is written. Nothing here leaves the page. */
export function Studio({ scenes, calm, speak }: Props) {
  const { studio } = useI18n().texts
  const rehearsal = useRehearsal()
  const { now, moves } = rehearsal
  if (!scenes) return <p role="status">{scenes === null ? studio.unknown : studio.checking}</p>
  if (!now) return <Posters scenes={scenes} follow={moves > 0} choose={rehearsal.choose} />
  const { scene, said, at } = now
  return (
    <>
      <section className="stage" aria-labelledby="scene">
        <h2 id="scene">{scene.title}</h2>
        <p>{scene.goal}</p>
        <div className="booth" data-curtain={at === null ? 'down' : 'up'}>
          {at !== null && <Puppet of={scene.id} />}
          <Bubble moves={moves} who={at === null ? null : studio.puppet}>
            {heardOnStage(now) ?? studio.end}
          </Bubble>
        </div>
      </section>
      <Script {...rehearsal} now={now} speak={speak} />
      {(!calm || at === null) && (
        <Score scene={scene} said={said} at={at} playAgain={rehearsal.playAgain} />
      )}
      <div className="wings">
        <button type="button" onClick={rehearsal.leave}>
          {studio.another}
        </button>
        <button type="button" onClick={() => window.print()}>
          {studio.print}
        </button>
      </div>
      <RoleCards scene={scene} />
    </>
  )
}

/** What the puppet says now: its sentence, then its answer to the line of the child. */
function heardOnStage({ scene, said, at }: NonNullable<ReturnType<typeof useRehearsal>['now']>) {
  const turn = at === null ? undefined : scene.turns[at]
  const line = at === null ? undefined : said[at]
  return line === undefined ? turn?.says : turn?.lines[line]?.reply
}

/** The button that was touched is gone: the keyboard goes to what is said next. */
function Bubble(props: { moves: number; who: string | null; children: string }) {
  const { moves, who, children } = props
  const words = useRef<HTMLParagraphElement>(null)
  useLayoutEffect(() => words.current?.focus(), [moves])
  return (
    <div className="says">
      {who && <strong>{who}</strong>}
      <p className="bubble" ref={words} tabIndex={-1} data-aloud>
        {children}
      </p>
    </div>
  )
}
