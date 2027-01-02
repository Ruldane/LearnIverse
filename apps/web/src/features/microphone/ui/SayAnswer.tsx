import { useMemo } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { forAnAnswer, type Answer, type Pieces } from '../api/understand'
import { SayIt, type Props } from './SayIt'

type Rest = Pick<Props<Answer>, 'microphone' | 'names' | 'sending' | 'answer'>

/** To say which piece is longer. */
export function SayAnswer({ pieces, ...rest }: Rest & { pieces: Pieces }) {
  const { locale, texts } = useI18n()
  const { first, second } = pieces
  const listening = useMemo(() => forAnAnswer({ first, second }, locale), [first, second, locale])
  return <SayIt {...rest} listening={listening} texts={texts.microphone.say} />
}
