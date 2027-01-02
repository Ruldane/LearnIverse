import { useCallback } from 'react'

import { Sheet } from '../../../design/paper/Sheet'
import type { Paper } from '../../../design/paper/paper'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Locale } from '../../../shared/i18n/locale'
import { WORLDS, type World } from '../../../shared/world'
import { readWorksheet, SHEET, type Asked } from '../api/worksheet'
import { useDocument } from '../model/useDocument'
import { HarbourSheet } from './HarbourSheet'
import { MatSheet } from './MatSheet'
import { ToPaper } from './ToPaper'
import { Waiting } from './Waiting'
import { WorkshopSheet } from './WorkshopSheet'

const SHEETS = { mat: MatSheet, harbour: HarbourSheet, workshop: WorkshopSheet }

/** What a child receives: nothing on it, and nothing behind it, says which answer is right. */
export function Worksheet({ paper, asked }: { paper: Paper; asked: Asked }) {
  const { worksheet: texts } = useI18n().texts
  const read = useCallback(
    (locale: Locale, signal: AbortSignal) => readWorksheet(asked, locale, signal),
    [asked],
  )
  const sheet = useDocument(read)
  if (!sheet) return <Waiting problem={sheet === null && texts.unknown} />
  const { world } = sheet
  const Drawn = SHEETS[world]
  return (
    <Sheet
      paper={paper}
      wide={world === 'harbour'}
      title={sheet.title}
      tools={
        <>
          <ToPaper address={SHEET} paper={paper} also={`&world=${world}`} />
          <Sheets paper={paper} shown={world} />
        </>
      }
      foot={texts.foot.replace('{version}', String(sheet.version))}
    >
      <Drawn sheet={sheet} />
    </Sheet>
  )
}

/** Plain links. Another sheet changes nothing to where the child works. */
function Sheets({ paper, shown }: { paper: Paper; shown: World }) {
  const { locale, texts } = useI18n()
  return (
    <nav className="papers" aria-label={texts.worksheet.sheets}>
      {WORLDS.map((world) => (
        <a
          key={world}
          href={`?lang=${locale}&paper=${paper}&world=${world}`}
          aria-current={world === shown ? 'true' : undefined}
        >
          {texts.places.worlds[world]}
        </a>
      ))}
    </nav>
  )
}
