import { useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WithName } from '../../../shared/i18n/WithName'
import { isWhole, turned, WHOLE } from '../model/cut'
import type { Wish } from '../model/drawing'
import { prepared } from '../model/picture'
import { usePage } from '../model/usePage'
import type { Make } from '../model/useSending'
import { Cutting } from './Cutting'

/** One page: seen, turned, cut, then kept for the child whose name is on the button. */
export function OnTheMat(props: {
  file: File
  name: string
  busy: boolean
  keep: (make: Make) => void
  stop: () => void
  aside: () => void
}) {
  const { pages } = useI18n().texts
  const { file, name, busy, keep, stop, aside } = props
  const page = usePage(file)
  const [wish, setWish] = useState<Wish>({ turns: 0, cut: WHOLE })
  if (!('picture' in page)) {
    if (page.step === 'opening') return <p>{pages.opening}</p>
    return (
      <>
        <p className="problem">{pages.problems[page.step]}</p>
        <Aside aside={aside} />
      </>
    )
  }
  const make: Make = () => prepared(file, page.kind, page.picture, wish)
  return (
    <>
      {page.step === 'pdf' ? (
        <p className="sheet-of-pdf">{pages.pdf}</p>
      ) : (
        <fieldset className="tools-of-page" disabled={busy}>
          <Cutting picture={page.picture} {...wish} change={(cut) => setWish({ ...wish, cut })} />
          <p>{pages.cut}</p>
          <p className="actions">
            <button
              type="button"
              onClick={() => setWish({ turns: (wish.turns + 1) % 4, cut: turned(wish.cut) })}
            >
              {pages.turn}
            </button>
            <button
              type="button"
              disabled={isWhole(wish.cut)}
              onClick={() => setWish({ ...wish, cut: WHOLE })}
            >
              {pages.whole}
            </button>
          </p>
        </fieldset>
      )}
      {busy ? (
        <button type="button" onClick={stop}>
          {pages.stop}
        </button>
      ) : (
        <p className="actions">
          <button type="button" className="first" onClick={() => keep(make)}>
            <WithName text={pages.keep} name={name} />
          </button>
          <Aside aside={aside} />
        </p>
      )}
    </>
  )
}

function Aside({ aside }: { aside: () => void }) {
  const { pages } = useI18n().texts
  return (
    <button type="button" onClick={aside}>
      {pages.aside}
    </button>
  )
}
