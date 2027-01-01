import type { CSSProperties } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { EDGES, moved, touched, type Cut } from '../model/cut'
import { Picture } from './Picture'

/** Four ordinary sliders on the edges of the picture: a pull, the arrows, or one touch on the picture. */
export function Cutting(props: {
  picture: ImageBitmap
  turns: number
  cut: Cut
  change: (cut: Cut) => void
}) {
  const { pages } = useI18n().texts
  const { picture, turns, cut, change } = props
  const places = Object.fromEntries(EDGES.map((edge) => [`--${edge}`, `${cut[edge]}%`]))
  return (
    <div className="cutting" style={places as CSSProperties}>
      <Picture
        picture={picture}
        turns={turns}
        name={pages.picture}
        touch={(x, y) => change(touched(cut, x, y))}
      />
      <span className="stays" aria-hidden="true" />
      {EDGES.map((edge) => (
        <input
          key={edge}
          type="range"
          className={`edge ${edge}`}
          aria-label={pages.edges[edge]}
          aria-valuetext={`${cut[edge]} %`}
          min={0}
          max={100}
          value={cut[edge]}
          onChange={(event) => change(moved(cut, edge, Number(event.target.value)))}
        />
      ))}
    </div>
  )
}
