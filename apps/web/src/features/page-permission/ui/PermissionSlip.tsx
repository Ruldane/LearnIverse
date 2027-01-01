import { useLayoutEffect, useId, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { permissionsOf, type PageSeen, type Permission, type Permissions } from '../api/permissions'
import { usePermissions } from '../model/usePermissions'
import { Recipient } from './Recipient'

interface Props {
  workspaceId: string
  child: string
  seen: PageSeen
}

/** Under the text of a page: may these words leave? It is no until an adult says yes, and they can take it back. */
export function PermissionSlip({ workspaceId, child, seen }: Props) {
  const { permission: texts } = useI18n().texts
  const { known, said, gestures, ...acts } = usePermissions(permissionsOf(workspaceId, child))
  const title = useId()
  const place = useRef<HTMLElement>(null)
  // The button that was pressed is gone: the keyboard continues on what changed.
  useLayoutEffect(() => {
    if (gestures) place.current?.focus()
  }, [gestures])
  return (
    <section className="permission" ref={place} tabIndex={-1} aria-labelledby={title}>
      <h3 id={title}>{texts.title}</h3>
      <div role="status">
        {known === undefined && <p>{texts.checking}</p>}
        {known === null && <p className="problem">{texts.unknown}</p>}
        {said && <p className={said === 'takenBack' ? undefined : 'problem'}>{texts.said[said]}</p>}
      </div>
      {known === null && (
        <button type="button" onClick={acts.lookAgain}>
          {texts.lookAgain}
        </button>
      )}
      {known && <Answer {...{ known, seen }} {...acts} />}
    </section>
  )
}

interface Shown {
  known: Permissions
  seen: PageSeen
  agree: (seen: PageSeen, recipient: string) => void
  takeBack: (id: string) => void
}

function Answer({ known, seen, agree, takeBack }: Shown) {
  const { permission: texts } = useI18n().texts
  const given = known.pages.find(
    ({ reading_id, page }) => reading_id === seen.reading && page === seen.page,
  )
  const ended = given && endOf(given, seen)
  if (given && !ended) return <Given given={given} recipient={known.recipient} {...{ takeBack }} />
  return (
    <>
      {ended && <p className="problem">{texts.ended[ended]}</p>}
      <dl>
        <dt>{texts.who}</dt>
        <dd>
          <Recipient name={known.recipient} />
        </dd>
        <dt>{texts.why}</dt>
        <dd>{texts.reason}</dd>
        <dt>{texts.what}</dt>
        <dd>
          <blockquote>{seen.text}</blockquote>
        </dd>
      </dl>
      <p>
        <strong>{texts.names}</strong> {texts.final}
      </p>
      <button type="button" className="first" onClick={() => agree(seen, known.recipient)}>
        {texts.yes}
      </button>
    </>
  )
}

function Given(props: { given: Permission; recipient: string; takeBack: (id: string) => void }) {
  const { locale, texts } = useI18n()
  const { given, recipient, takeBack } = props
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long' })
  return (
    <>
      <p>
        <strong>
          {texts.permission.given.replace('{day}', day.format(new Date(given.agreed_at)))}
        </strong>{' '}
        {texts.permission.next}
      </p>
      <p>
        {texts.permission.who} <Recipient name={recipient} />
      </p>
      <button type="button" onClick={() => takeBack(given.id)}>
        {texts.permission.takeBack}
      </button>
    </>
  )
}

/** A line can have been corrected on this screen since the server was asked. */
const endOf = (given: Permission, seen: PageSeen) =>
  given.text === seen.text ? given.ended : 'changed'
