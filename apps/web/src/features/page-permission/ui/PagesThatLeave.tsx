import { useLayoutEffect, useRef, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { permissionsOf, type Permission } from '../api/permissions'
import { usePermissions } from '../model/usePermissions'
import { Recipient } from './Recipient'

interface Props {
  workspaceId: string
  child: string
  /** What sends the request. It comes only once the pages that would leave are on the screen. */
  children: ReactNode
}

/** Before an adult asks for a lesson: every page that leaves with it, whole. */
export function PagesThatLeave({ workspaceId, child, children }: Props) {
  const { locale, texts } = useI18n()
  const { leaving } = texts.permission
  const { known, said, gestures, takeBack, lookAgain } = usePermissions(
    permissionsOf(workspaceId, child),
  )
  const place = useRef<HTMLElement>(null)
  useLayoutEffect(() => {
    if (gestures) place.current?.focus()
  }, [gestures])
  const leaves = known?.pages.filter(({ ended }) => !ended) ?? []
  const stays = known?.pages.filter(({ ended }) => ended) ?? []
  return (
    <>
      <section className="leaving" ref={place} tabIndex={-1} aria-label={leaving.title}>
        <div role="status">
          {known === undefined && <p>{texts.permission.checking}</p>}
          {known === null && <p className="problem">{leaving.unknown}</p>}
          {said && (
            <p className={said === 'takenBack' ? undefined : 'problem'}>
              {texts.permission.said[said]}
            </p>
          )}
        </div>
        {known === null && (
          <button type="button" onClick={lookAgain}>
            {texts.permission.lookAgain}
          </button>
        )}
        {known && !leaves.length && <p>{leaving.none}</p>}
        {known && leaves.length > 0 && (
          <p>
            {leaving.some} {leaving.who} <Recipient name={known.recipient} />
          </p>
        )}
        {known && (
          <ul>
            {[...leaves, ...stays].map((page) => (
              <Page key={page.id} page={page} takeBack={takeBack} />
            ))}
          </ul>
        )}
        {known && (
          <p>
            <a href={`/library/import?lang=${locale}`}>{leaving.choose}</a>
          </p>
        )}
      </section>
      {known && children}
    </>
  )
}

function Page({ page, takeBack }: { page: Permission; takeBack: (id: string) => void }) {
  const { permission: texts } = useI18n().texts
  return (
    <li>
      {page.ended && <p className="problem">{texts.ended[page.ended]}</p>}
      <blockquote id={`words-${page.id}`}>{page.text}</blockquote>
      <button type="button" aria-describedby={`words-${page.id}`} onClick={() => takeBack(page.id)}>
        {page.ended ? texts.leaving.remove : texts.takeBack}
      </button>
    </li>
  )
}
