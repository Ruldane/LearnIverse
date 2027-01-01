import { useRef, type FormEvent } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Brief, Said, Subject } from '../api/briefs'
import { useBriefs } from '../model/useBriefs'
import { useDrafts, type Draft } from '../model/useDrafts'
import { Before } from './Before'
import { Choices } from './Choices'
import { UsedToday } from './UsedToday'

type Place = { workspaceId: string; profileId: string; subject: Subject }

export function BriefOfOneChild({ workspaceId, profileId, subject }: Place) {
  const { brief: texts } = useI18n().texts
  const { briefs, problem, writing, ...acts } = useBriefs(workspaceId, profileId)
  const { draft, choose, settle } = useDrafts(subject)
  const { save, thenSave } = useThenSave(settle)
  if (!briefs) return <NotRead key={String(briefs)} unknown={briefs === null} />
  const written = briefs[subject]
  const shown: Draft = { ...written, ...draft }

  const send = async (event: FormEvent) => {
    event.preventDefault()
    const { pace, first_help, minutes } = shown
    if (!pace || !first_help || !minutes) return
    const { until = null, paused = false } = { ...shown, paused: written?.paused }
    if (await acts.write(subject, { pace, first_help, minutes, until, paused })) settle()
  }
  // What is being chosen stays there: only what is written waits, or is used again.
  const pause = (brief: Brief) =>
    acts.write(subject, { ...answersOf(brief), paused: !brief.paused })
  const maths = briefs.mathematics
  // The same answers again say that the adult keeps them: the server dates them anew.
  const decide = (pace: Brief['pace']) => {
    if (!maths) return
    const act = acts.write('mathematics', { ...answersOf(maths), pace })
    void thenSave(act, subject === 'mathematics' && pace !== maths.pace)
  }
  return (
    <>
      <form onSubmit={(event) => void send(event)}>
        <Choices
          shown={shown}
          choose={(next) => {
            acts.forget()
            choose(next)
          }}
        />
        {problem && (
          <p className="problem" role="alert">
            {texts.problems[problem]}
          </p>
        )}
        <p className="note" role="status">
          {writing ? texts.writing : draft ? texts.pending : <State written={written} />}
        </p>
        <div className="actions">
          <button type="submit" ref={save} aria-disabled={writing}>
            {texts.save}
          </button>
          {written && (
            <Changes
              written={written}
              writing={writing}
              pause={() => void pause(written)}
              remove={() => void thenSave(acts.erase(subject))}
            />
          )}
        </div>
        <Before
          list={written?.before ?? []}
          writing={writing}
          putBack={(answers) =>
            void thenSave(acts.write(subject, { ...answers, until: null, paused: false }))
          }
        />
      </form>
      {/* Asked again after each change of what counts in maths. */}
      <UsedToday
        key={maths?.version}
        workspaceId={workspaceId}
        profileId={profileId}
        writing={writing}
        decide={decide}
      />
    </>
  )
}

/** What is sent again when only one answer changes. */
const answersOf = ({ pace, first_help, minutes, until, paused }: Brief): Said => ({
  pace,
  first_help,
  minutes,
  until,
  paused,
})

/** The button that was pressed goes away. Somebody who went elsewhere is left there. */
function useThenSave(settle: () => void) {
  const save = useRef<HTMLButtonElement>(null)
  const thenSave = async (act: Promise<boolean>, settled = true) => {
    const pressed = document.activeElement
    if (!(await act)) return
    if (settled) settle()
    if ([pressed, document.body].includes(document.activeElement)) save.current?.focus()
  }
  return { save, thenSave }
}

function NotRead({ unknown }: { unknown: boolean }) {
  const { brief: texts } = useI18n().texts
  return (
    <Answer tone={unknown ? 'wrong' : 'pen'}>{unknown ? texts.unknown : texts.checking}</Answer>
  )
}

/** What can be done with what is written. */
function Changes(props: {
  written: Brief
  writing: boolean
  pause: () => void
  remove: () => void
}) {
  const { brief: texts } = useI18n().texts
  const { paused, counts } = props.written
  return (
    <>
      {(counts || paused) && (
        <button type="button" aria-disabled={props.writing} onClick={props.pause}>
          {paused ? texts.resume : texts.pause}
        </button>
      )}
      <button type="button" aria-disabled={props.writing} onClick={props.remove}>
        {texts.erase}
      </button>
    </>
  )
}

/** Whether what is written is used today. */
function State({ written }: { written: Brief | undefined }) {
  const { locale, texts } = useI18n()
  const { brief: words } = texts
  if (!written) return words.nothing
  if (written.paused) return words.onPause
  if (!written.until) return words.written
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  const said = written.counts ? words.writtenUntil : words.over
  return said.replace('{day}', day.format(new Date(written.until)))
}
