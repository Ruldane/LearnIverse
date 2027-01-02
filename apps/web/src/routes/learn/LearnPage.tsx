import { useRef } from 'react'

import {
  askedAt,
  HowToSee,
  Lesson,
  Places,
  Trouble,
  useLesson,
  useView,
  useWorld,
} from '../../features/lesson/public'
import { SayAnswer, TryMicrophone, useMicrophone } from '../../features/microphone/public'
import { AskQuestion } from '../../features/question/public'
import { TalkLink } from '../../features/talk/public'
import { Companion, Tip, useChosenTeacher } from '../../features/teacher/public'
import { Listen } from '../../features/voice/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

const SPACE = { mat: 'desk bench', harbour: 'bench harbour', workshop: 'bench workshop' }

/** One thing to do at a time, where the child chose to work. Before it is known, no place is drawn. */
export function LearnPage() {
  const { locale, texts } = useI18n()
  const { lesson } = texts
  const teacher = useChosenTeacher(locale)
  const { world, moved, unsure, choose } = useWorld()
  const seen = useView()
  const now = useLesson(locale)
  const microphone = useMicrophone()
  const calm = seen.view?.calm
  const written = useRef<HTMLElement>(null)
  return (
    <div className={`${world ? SPACE[world] : 'bench'}${calm ? ' calm' : ''}`}>
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {lesson.back}
        </a>
        {/* Whatever a child puts away, somebody to talk to is never far. */}
        <TalkLink />
        {!calm && <LanguageLinks />}
      </header>
      <div className="tools">
        {seen.view && <HowToSee {...seen} view={seen.view} />}
        {/* "Checking…" is not worth a voice, and the lesson that comes next would cut it. */}
        {world && seen.view && now.place.step !== 'checking' && (
          <Listen
            page={written}
            speed={seen.view.speed}
            hushed={microphone.open}
            chooseSpeed={(speed) => seen.view && seen.choose({ ...seen.view, speed })}
          />
        )}
        <TryMicrophone microphone={microphone} />
      </div>
      <main ref={written}>
        <div className="lesson-head">
          <h1>{lesson.title}</h1>
          {teacher && <Companion teacher={teacher} />}
        </div>
        <Lesson
          now={now}
          world={world}
          view={seen.view}
          moved={moved || seen.moved}
          tip={teacher && <Tip teacher={teacher} />}
          speak={(now) => <SayAnswer microphone={microphone} {...now} />}
        />
      </main>
      {world && !calm && <Places world={world} unsure={unsure} choose={choose} />}
      <footer>
        <AskQuestion />
        <Trouble at={askedAt(now.place)} talk={<TalkLink />} />
      </footer>
    </div>
  )
}
