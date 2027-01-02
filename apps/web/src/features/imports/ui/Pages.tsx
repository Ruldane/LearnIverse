import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WithName } from '../../../shared/i18n/WithName'
import { folderOf } from '../api/documents'
import { doorOf } from '../api/web'
import { useArrivals } from '../model/useArrivals'
import { useDoor } from '../model/useDoor'
import { useDrafts } from '../model/useDrafts'
import { useFolder } from '../model/useFolder'
import { useImports } from '../model/useImports'
import { useSending, type Make, type Said } from '../model/useSending'
import { EmptyMat } from './EmptyMat'
import { Folder } from './Folder'
import type { At } from './FoundPages'
import { FromTheWeb, GiveAddress } from './FromTheWeb'
import { OnTheMat } from './OnTheMat'
import { SearchTheWeb } from './SearchTheWeb'
import { TextOfPage, type ShownPage } from './TextOfPage'

interface Child {
  id: string
  alias: string
}

/** For an adult: one mat, and one folder for each child. */
export function Pages(props: {
  workspaceId: string
  learners: readonly [Child, ...Child[]]
  /** What comes under the words of a page of this child. */
  under: (child: string, page: ShownPage) => ReactNode
}) {
  const { workspaceId, learners, under } = props
  const [chosen, setChosen] = useState<string>()
  const child = learners.find(({ id }) => id === chosen) ?? learners[0]
  const folder = folderOf(workspaceId, child.id)
  const known = useFolder(folder)
  const sending = useSending(folder, known)
  const web = useImports(folder, known)
  const { pile, arrive, next } = usePile()
  const { say } = sending
  const drafts = useDrafts()
  const [read, setRead] = useState<{ id: string; at: At | undefined; time: number }>()
  const open = known.pages?.find(({ id }) => id === read?.id)
  // Each time is a new one: the same place asked again brings the person back to it.
  const readAt = (id: string, at?: At) =>
    drafts.leave(() => setRead((before) => ({ id, at, time: (before?.time ?? 0) + 1 })))
  const choose = (id: string) =>
    drafts.leave(() => {
      say(undefined)
      setRead(undefined)
      setChosen(id)
    })
  const keep = async (make: Make) => {
    if (await sending.send(make)) next()
  }
  const aside = () => {
    say(undefined)
    next()
  }
  return (
    <div className="desk-of-pages">
      {open && (
        <TextOfPage
          key={read?.time}
          at={read?.at}
          folder={folder}
          page={open}
          waiting={pile.length}
          drafts={drafts}
          under={(page) => under(child.id, page)}
          close={() => drafts.leave(() => setRead(undefined))}
        />
      )}
      <Mat
        hidden={Boolean(open)}
        {...sending}
        name={child.alias}
        pile={pile}
        arrive={arrive}
        keep={(make) => void keep(make)}
        aside={aside}
        envelope={<Envelope {...{ workspaceId, folder, name: child.alias, ask: web.ask }} />}
      />
      <div className="folders">
        <Tabs learners={learners} chosen={child.id} choose={choose} still={sending.busy} />
        <Folder
          key={child.id}
          folder={folder}
          name={child.alias}
          known={known}
          web={web}
          open={open?.id}
          read={(id, at) => (at || id !== open?.id) && readAt(id, at)}
        />
      </div>
    </div>
  )
}

/** The third way to bring a page: an address, when the door of the family is open. */
function Envelope(props: {
  workspaceId: string
  folder: string
  name: string
  ask: ReturnType<typeof useImports>['ask']
}) {
  const { workspaceId, ask, ...child } = props
  const address = doorOf(workspaceId)
  const { door, said, busy, choose, look } = useDoor(address)
  const give = async (given: string) => {
    const answer = await ask(given)
    if (answer === 'web_closed') await look('web_closed')
    return answer
  }
  return (
    <FromTheWeb {...{ door, said, busy, choose, look }}>
      <GiveAddress {...child} ask={give} />
      {door && <SearchTheWeb {...{ door, address, busy, choose, look }} {...child} ask={give} />}
    </FromTheWeb>
  )
}

/** The pages that arrived, the first one on the mat. */
function usePile() {
  const [pile, setPile] = useState<readonly { id: string; file: File }[]>([])
  const arrive = useCallback(
    (files: File[]) =>
      setPile((before) => [...before, ...files.map((file) => ({ id: crypto.randomUUID(), file }))]),
    [],
  )
  const next = () => setPile((before) => before.slice(1))
  useArrivals(arrive)
  return { pile, arrive, next }
}

function Mat(props: {
  hidden: boolean
  name: string
  pile: ReturnType<typeof usePile>['pile']
  arrive: (files: File[]) => void
  busy: boolean
  said: Said | undefined
  say: (words: undefined) => void
  keep: (make: Make) => void
  stop: () => void
  aside: () => void
  envelope: ReactNode
}) {
  const { pages } = useI18n().texts
  const { hidden, name, pile, arrive, busy, said, say, keep, stop, aside, envelope } = props
  const place = useRef<HTMLElement>(null)
  const page = pile[0]
  // What had the keyboard leaves with the page before.
  const before = useRef(page?.id)
  useEffect(() => {
    if (before.current !== page?.id) place.current?.focus()
    // On an empty mat, the last sentence spoke of a page that left.
    if (!before.current && page?.id) say(undefined)
    before.current = page?.id
  }, [page?.id, say])
  const good = said === 'kept' || said === 'already'
  const bad = said && !good && said !== 'preparing' && said !== 'sending'
  return (
    <section className="mat" hidden={hidden} ref={place} tabIndex={-1} aria-label={pages.mat}>
      <p role="status" className={bad ? 'problem' : undefined}>
        {(said === 'preparing' || said === 'sending') && pages[said]}
        {good && <WithName text={pages[said]} name={name} />}
        {bad && pages.problems[said]}
      </p>
      {page ? (
        <OnTheMat key={page.id} {...{ file: page.file, name, busy, keep, stop, aside }} />
      ) : (
        <EmptyMat arrive={arrive} />
      )}
      {/* Hidden, not gone: what was written there stays. */}
      <div hidden={Boolean(page)}>{envelope}</div>
      {pile.length > 1 && <p>{pages.waiting.replace('{count}', String(pile.length - 1))}</p>}
    </section>
  )
}

/** The tabs of the folders: ordinary radio buttons. While a page leaves, its child stays the same. */
function Tabs(props: {
  learners: readonly Child[]
  chosen: string
  choose: (id: string) => void
  still: boolean
}) {
  const { pages } = useI18n().texts
  return (
    <fieldset className="tabs" disabled={props.still}>
      <legend>{pages.child}</legend>
      {props.learners.map(({ id, alias }) => (
        <label key={id}>
          <input
            type="radio"
            name="child"
            checked={id === props.chosen}
            onChange={() => props.choose(id)}
          />
          <bdi>{alias}</bdi>
        </label>
      ))}
    </fieldset>
  )
}
