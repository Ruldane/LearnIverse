import { Strip } from '../../../design/bench/Strip'
import type { Exercise, Pair } from '../api/worksheet'

/** One under the other, from the same edge: the eye compares lengths only that way. */
export function Strips({ pair, drawn }: { pair: Pair; drawn: 'solved' | 'cut' | 'whole' }) {
  return [pair.first, pair.second].map((parts) => (
    <div className="labelled" key={parts}>
      <Fraction parts={parts} />
      {drawn === 'whole' ? <Strip /> : <Strip parts={parts} blank={drawn === 'cut'} />}
    </div>
  ))
}

export const Fraction = ({ parts }: { parts: number }) => (
  <strong className="fraction">1/{parts}</strong>
)

/** The strips to work on, or nothing when the exercise has no drawing. */
export const ToDraw = ({ exercise }: { exercise: Exercise }) =>
  isDrawn(exercise) && (
    <Strips pair={exercise} drawn={exercise.how === 'colour' ? 'cut' : 'whole'} />
  )

export const isDrawn = ({ how }: Exercise) => how === 'colour' || how === 'cut'
