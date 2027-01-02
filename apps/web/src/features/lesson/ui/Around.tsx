import type { ReactNode } from 'react'

import type { World } from '../model/world'
import { OnBoard } from './OnBoard'

interface Props {
  world: World
  found: number
  leaving?: boolean
  children: ReactNode
}

/** What a place puts around the moments that are the same everywhere. */
export function Around({ world, found, leaving = false, children }: Props) {
  if (world === 'mat') return <>{children}</>
  return (
    <div className="dock">
      <div className="land">{children}</div>
      <div className="sea">
        <OnBoard found={found} leaving={leaving} />
      </div>
    </div>
  )
}
