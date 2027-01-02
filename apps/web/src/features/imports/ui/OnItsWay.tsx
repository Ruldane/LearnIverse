import { useId, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Import, NotDone } from '../api/web'
import type { useImports } from '../model/useImports'
import { gaveBefore } from '../model/versions'
import { Address } from './Address'

type Reason = keyof ReturnType<typeof useI18n>['texts']['web']['way']['failures']

/** The codes of docs/data/addresses.md that have words of their own. Any other one is a fault of ours. */
const REASONS: Record<string, Reason> = {
  not_an_address: 'not_an_address',
  not_public: 'not_public',
  not_found: 'not_found',
  not_secure: 'not_secure',
  refused_by_site: 'refused_by_site',
  too_many_moves: 'too_many_moves',
  unknown_type: 'not_a_page',
  not_that_type: 'not_a_page',
  web_page: 'web_page',
  no_text: 'no_text',
  too_large: 'too_large',
  too_many_points: 'too_large',
  unreadable: 'unreadable',
  no_room: 'no_room',
  too_slow: 'silent',
  unreachable: 'silent',
  web_not_set_up: 'web_not_set_up',
  web_closed: 'web_closed',
}
/** For the others, the same address would give the same answer. `web_page` is from before ADR 0059. */
const WORTH_IT: readonly Reason[] = [
  'no_room',
  'silent',
  'web_page',
  'web_not_set_up',
  'web_closed',
  'broken',
]

/** In the folder, before the kept pages: the addresses that wait, and those that gave nothing. */
export function OnItsWay(props: ReturnType<typeof useImports> & { left: () => void }) {
  const { way, refused } = useI18n().texts.web
  const { imports, came, ask, forget, left } = props
  const [said, setSaid] = useState<NotDone>()
  const waiting = imports?.filter(({ state }) => state !== 'completed') ?? []
  const gone = async (id: string) => {
    setSaid((await forget(id)) ? undefined : 'lost')
    left()
  }
  const again = async ({ id, address }: Import) => {
    const answer = await ask(address)
    if (answer === 'asked') await gone(id)
    else setSaid(answer)
  }
  return (
    <>
      <div role="status">
        {said && <p className="problem">{refused[said]}</p>}
        {came && <p>{way[came]}</p>}
      </div>
      {imports === null && <p className="problem">{way.unknown}</p>}
      {waiting.length > 0 && (
        <ul className="on-its-way" aria-label={way.title}>
          {waiting.map((one) => (
            <Waiting
              key={one.id}
              one={one}
              kept={gaveBefore(imports ?? [], one.address).length > 0}
              again={() => again(one)}
              forget={() => gone(one.id)}
            />
          ))}
        </ul>
      )}
    </>
  )
}

function Waiting(props: {
  one: Import
  /** Something of this address is in the folder. */
  kept: boolean
  again: () => Promise<void>
  forget: () => Promise<void>
}) {
  const { way } = useI18n().texts.web
  const { one, kept, again, forget } = props
  const [busy, setBusy] = useState(false)
  const id = useId()
  const reason = one.state === 'failed' ? (REASONS[one.failure] ?? 'broken') : undefined
  const button = (does: 'again' | 'forget', act: () => Promise<void>) => (
    <button
      type="button"
      id={id + does}
      aria-labelledby={`${id}${does} ${id}`}
      disabled={busy}
      onClick={() => {
        setBusy(true)
        void act().then(() => setBusy(false))
      }}
    >
      {way[does]}
    </button>
  )
  return (
    <li>
      <p id={id}>
        <Address of={one.address} />
      </p>
      <p>{reason ? way.failures[reason] : one.state === 'running' ? way.running : way.queued}</p>
      {reason && kept && <p>{way.kept}</p>}
      <p className="actions">
        {reason && WORTH_IT.includes(reason) && button('again', again)}
        {button('forget', forget)}
      </p>
    </li>
  )
}
