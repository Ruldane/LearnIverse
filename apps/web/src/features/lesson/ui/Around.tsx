import type { ReactNode } from 'react'

import type { World } from '../../../shared/world'
import { OnBoard } from './OnBoard'
import { Trail } from './Trail'

interface Props {
  world: World
  found: number
  /** The lesson is over. */
  over?: boolean
  children: ReactNode
}

/** What a place puts around the moments that are the same everywhere. */
export function Around({ world, found, over = false, children }: Props) {
  if (world === 'mat') return <>{children}</>
  if (world === 'workshop') {
    return (
      <div className="board">
        <Trail found={found} tied={over} />
        <div className="finds">{children}</div>
      </div>
    )
  }
  return (
    <div className="dock">
      <div className="land">{children}</div>
      <div className="sea">
        <OnBoard found={found} leaving={over} />
      </div>
    </div>
  )
}
