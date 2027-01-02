import type { ReactNode } from 'react'

import { PaperBoat } from '../../../design/paper/PaperBoat'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Exercise, Worksheet } from '../api/worksheet'
import { Activity, Idea, Who } from './Parts'
import { Fraction, isDrawn, ToDraw } from './Pieces'

/** What stands on the first page, under the idea. */
const FIRST = 2

/** The gesture: the bigger fraction is written on a parcel. The land and the sea are side by side, on each page. */
export function HarbourSheet({ sheet }: { sheet: Worksheet }) {
  const { worksheet: texts } = useI18n().texts
  const { exercises } = sheet
  return (
    <>
      <Who sheet={sheet} />
      <Pier boat={<Boat from={1} parcels={exercises.slice(0, FIRST).length} />}>
        <Idea sheet={sheet} />
        <h2>{texts.exercises}</h2>
        <OnTheQuay exercises={exercises.slice(0, FIRST)} />
      </Pier>
      <Pier
        boat={
          <>
            <Boat from={FIRST + 1} parcels={exercises.length - FIRST} />
            <Activity sheet={sheet} />
          </>
        }
      >
        <OnTheQuay exercises={exercises.slice(FIRST)} start={FIRST + 1} />
      </Pier>
    </>
  )
}

const Pier = ({ boat, children }: { boat: ReactNode; children: ReactNode }) => (
  <div className="pier">
    <div>{children}</div>
    <div className="at-sea">{boat}</div>
  </div>
)

function Boat({ from, parcels }: { from: number; parcels: number }) {
  const { harbour } = useI18n().texts
  const numbers = Array.from({ length: parcels }, (_, place) => from + place)
  return (
    <PaperBoat numbers={numbers} says={harbour.paper.replace('{numbers}', numbers.join(', '))} />
  )
}

function OnTheQuay({ exercises, start }: { exercises: Exercise[]; start?: number }) {
  const { worksheet: texts } = useI18n().texts
  return (
    <ol aria-label={texts.exercises} start={start}>
      {exercises.map((exercise, place) => (
        <li key={place}>
          <p>{exercise.statement}</p>
          <ToDraw exercise={exercise} />
          {!isDrawn(exercise) && (
            <div className="to-load">
              <Fraction parts={exercise.first} />
              <Fraction parts={exercise.second} />
              <div className="lines" aria-hidden="true" />
            </div>
          )}
        </li>
      ))}
    </ol>
  )
}
