import { useRef } from 'react'

import { HowToSee, Trouble, useView } from '../../features/lesson/public'
import { SayLine, TryMicrophone, useMicrophone } from '../../features/microphone/public'
import { Studio, useScenes } from '../../features/studio/public'
import { TalkLink } from '../../features/talk/public'
import { Listen } from '../../features/voice/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

/** To rehearse a conversation, with the voice or without it. */
export function StudioPage() {
  const { locale, texts } = useI18n()
  const seen = useView()
  const scenes = useScenes(locale)
  const microphone = useMicrophone()
  const calm = seen.view?.calm ?? false
  const written = useRef<HTMLElement>(null)
  return (
    <div className={`bench studio${calm ? ' calm' : ''}`}>
      <header>
        <a className="leave" href={`/?lang=${locale}`}>
          {texts.lesson.back}
        </a>
        <TalkLink />
        {!calm && <LanguageLinks />}
      </header>
      <div className="tools">
        {seen.view && <HowToSee {...seen} view={seen.view} />}
        {seen.view && scenes && (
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
        <h1>{texts.studio.title}</h1>
        <Studio
          scenes={scenes}
          calm={calm}
          speak={(now) => <SayLine microphone={microphone} {...now} />}
        />
      </main>
      <footer>
        {/* Nothing of a rehearsal is kept, so a report could not say where. */}
        <Trouble at={null} talk={null} />
      </footer>
    </div>
  )
}
