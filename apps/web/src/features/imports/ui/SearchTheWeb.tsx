import { Fragment, useId, useState, type FormEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { WithName } from '../../../shared/i18n/WithName'
import type { Door, NotDone } from '../api/web'
import { INVENTED, KINDS, type Found, type Kind, type Question } from '../api/webSearch'
import type { useDoor } from '../model/useDoor'
import { useWebSearch } from '../model/useWebSearch'
import { Address } from './Address'
import { Who } from './Who'

interface Bringing {
  name: string
  /** Of which folder the last sentence speaks. */
  folder: string
  ask: (address: string) => Promise<'asked' | NotDone>
}

/** In an open envelope: a second choice of the family, then a search that nobody has to write. */
export function SearchTheWeb(
  props: Bringing & {
    door: Door
    address: string
    busy: boolean
    choose: ReturnType<typeof useDoor>['choose']
    look: ReturnType<typeof useDoor>['look']
  },
) {
  const { search } = useI18n().texts.web
  const { door, address, busy, choose, look, ...bringing } = props
  const id = useId()
  const allowed = door.opens === 'searched'
  const who = door.searches && (
    <Who words={search.who[allowed ? 'allowed' : 'stopped']} change={door.searches} />
  )
  return (
    <div className="web-search" role="group" tabIndex={-1} aria-labelledby={id}>
      <h3 id={id}>{search.title}</h3>
      {/* With keys, these are two buttons, and not one that changes under the finger. */}
      {allowed ? (
        <Fragment key="allowed">
          <p>
            <strong>{search.allowed}</strong> {who}
          </p>
          <Asking address={address} look={look} {...bringing} />
          <button type="button" disabled={busy} onClick={() => void choose('given')}>
            {search.stop}
          </button>
        </Fragment>
      ) : (
        <Fragment key="closed">
          <p>
            <strong>{search.closed}</strong> {who}
          </p>
          <p>{search.closedDetail}</p>
          <button type="button" disabled={busy} onClick={() => void choose('searched')}>
            {search.allow}
          </button>
        </Fragment>
      )}
    </div>
  )
}

function Asking(props: Bringing & { address: string; look: (why: NotDone) => Promise<void> }) {
  const { locale, texts } = useI18n()
  const { search } = texts.web
  const { address, look, ...bringing } = props
  const { known, found, busy, find } = useWebSearch(address)
  const [kind, setKind] = useState<Kind>('explanation')
  const [of, setOf] = useState<string>()
  if (!known) return <p role="status">{known === null ? search.unknown : texts.web.checking}</p>
  const ofKind = known.questions.filter((one) => one.kind === kind)
  // The same class for another kind of page. At first any class, in the language that is read here.
  const chosen =
    ofKind.find((one) => classOf(one) === of) ??
    ofKind.find((one) => !one.grade && one.language === locale) ??
    ofKind[0]
  const [before, after] = search.words.split('{words}')
  const go = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (chosen && (await find(chosen.id)) === 'search_closed') await look('search_closed')
  }
  return (
    <>
      <form onSubmit={(event) => void go(event)}>
        <fieldset>
          <legend>{search.kind}</legend>
          {KINDS.map((one) => (
            <label key={one}>
              <input
                type="radio"
                name="kind-of-page"
                checked={one === kind}
                onChange={() => setKind(one)}
              />
              {search.kinds[one]}
            </label>
          ))}
        </fieldset>
        <Classes questions={ofKind} chosen={chosen && classOf(chosen)} choose={setOf} />
        <p>
          {before}
          <strong className="words" lang={chosen?.language}>
            {chosen?.words}
          </strong>
          {after}
        </p>
        <p>
          {known.engine === INVENTED
            ? search.invented
            : search.learns.replace('{engine}', known.engine)}
        </p>
        {/* Never asleep: the keyboard stays on it, and a second press does nothing. */}
        <button type="submit" aria-disabled={busy}>
          {search.go}
        </button>
      </form>
      <div role="status">
        {busy && <p>{search.busy}</p>}
        {typeof found === 'string' && <p className="problem">{search.refused[reasonOf(found)]}</p>}
        {typeof found === 'object' && <HowMany found={found} />}
      </div>
      {typeof found === 'object' && found.candidates.length > 0 && (
        <Candidates found={found} {...bringing} />
      )}
    </>
  )
}

const classOf = ({ id, kind }: Question) => id.split(`.${kind}.`)[1]

const reasonOf = (found: NotDone) =>
  found === 'too_many_today' || found === 'closed' ? found : 'lost'

function Classes(props: {
  questions: Question[]
  chosen: string | undefined
  choose: (of: string) => void
}) {
  const { web, programs } = useI18n().texts
  const { questions, chosen, choose } = props
  const id = useId()
  const places = [...new Set(questions.flatMap(({ jurisdiction }) => jurisdiction ?? []))]
  const names: Record<string, string> = programs.territories
  const languages: Record<string, string> = web.search.any
  return (
    <p>
      <label htmlFor={id}>{web.search.class}</label>
      <select id={id} value={chosen} onChange={(event) => choose(event.target.value)}>
        {questions
          .filter(({ grade }) => !grade)
          .map((one) => (
            <option key={one.id} value={classOf(one)}>
              {languages[one.language] ?? one.language}
            </option>
          ))}
        {places.map((place) => (
          <optgroup key={place} label={names[place] ?? place}>
            {questions
              .filter(({ jurisdiction }) => jurisdiction === place)
              .map((one) => (
                <option key={one.id} value={classOf(one)} lang={one.language}>
                  {one.grade}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
    </p>
  )
}

function HowMany({ found: { engine, words, candidates } }: { found: Found }) {
  const { search } = useI18n().texts.web
  const count = candidates.length
  const sentence = count === 0 ? search.none : count === 1 ? search.one : search.many
  return (
    <p>
      {sentence.replace('{count}', String(count)).replace('{words}', words)}{' '}
      {count > 0 && (engine === INVENTED ? search.notReal : search.toCheck)}
    </p>
  )
}

/** Slips of paper, in the order of the engine. What a stranger wrote is never a link. */
function Candidates({ found, name, folder, ask }: Bringing & { found: Found }) {
  const { web } = useI18n().texts
  const [said, setSaid] = useState<{
    of: string
    about: string
    is: 'asking' | 'asked' | NotDone
  }>()
  const id = useId()
  const now = said?.of === folder ? said : undefined
  const bring = async (about: string) => {
    if (now?.is === 'asking') return
    setSaid({ of: folder, about, is: 'asking' })
    setSaid({ of: folder, about, is: await ask(about) })
  }
  return (
    <ul className="candidates" aria-label={web.search.list}>
      {found.candidates.map(({ address, title, extract }, place) => (
        <li key={address}>
          <p id={`${id}${place}`}>
            <bdi>{title}</bdi>
          </p>
          <p>
            <Address of={address} />
          </p>
          {extract && (
            <p>
              <bdi>{extract}</bdi>
            </p>
          )}
          <button
            type="button"
            id={`${id}bring${place}`}
            aria-labelledby={`${id}bring${place} ${id}${place}`}
            onClick={() => void bring(address)}
          >
            <WithName text={web.bring} name={name} />
          </button>
          <div role="status">
            {now?.about === address && now.is === 'asked' && (
              <p>
                <WithName text={web.asked} name={name} />
              </p>
            )}
            {now?.about === address && now.is !== 'asked' && now.is !== 'asking' && (
              <p className="problem">{web.refused[now.is]}</p>
            )}
          </div>
        </li>
      ))}
    </ul>
  )
}
