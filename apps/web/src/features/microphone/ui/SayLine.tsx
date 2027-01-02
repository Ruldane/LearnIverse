import { useMemo } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { forALine, LINES, type Passage } from '../api/understand'
import type { Microphone } from '../model/useMicrophone'
import { SayIt } from './SayIt'

interface Props {
  microphone: Microphone
  passage: Passage
  /** The three lines, as they are written. */
  lines: readonly string[]
  say: (place: number) => void
}

/** To say a line of a conversation in the place of touching it. */
export function SayLine({ microphone, passage, lines, say }: Props) {
  const { locale, texts } = useI18n()
  const { scene, turn } = passage
  const listening = useMemo(() => forALine({ scene, turn }, locale), [scene, turn, locale])
  const [first = '', second = '', third = ''] = lines
  return (
    <SayIt
      microphone={microphone}
      listening={listening}
      texts={texts.studio.say}
      names={{ first, second, third }}
      sending={false}
      answer={(line) => say(LINES.indexOf(line))}
    />
  )
}
