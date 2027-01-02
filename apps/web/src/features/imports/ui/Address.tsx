import { useI18n } from '../../../shared/i18n/I18n'
import type { Import } from '../api/web'

export type Completed = Extract<Import, { state: 'completed' }>

/** The name of the site is what a person checks first. Never a link: a stranger may have written the rest. */
export function Address({ of }: { of: string }) {
  const [, before = '', site = of, after = ''] = /^(https?:\/\/)([^/?#]+)(.*)$/i.exec(of) ?? []
  return (
    <bdi className="address" dir="ltr">
      {before}
      <strong>{site}</strong>
      {after}
    </bdi>
  )
}

/** Where a kept page comes from. The same file can come from two addresses. */
export function ComesFrom({ imports }: { imports: readonly Completed[] }) {
  const { locale, texts } = useI18n()
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long' })
  return imports.map(({ id, address, opened_address: opened, asked_at: asked }) => (
    <div key={id} className="from">
      <p>
        {texts.web.from.replace('{day}', day.format(new Date(asked)))} <Address of={address} />
      </p>
      {moved(address, opened) && (
        <p>
          {texts.web.movedTo} <Address of={opened} />
        </p>
      )}
    </div>
  ))
}

/** The browser writes both the same way: capitals in the name of a site, or a last stroke, are not another place. */
const moved = (given: string, opened: string) => URL.parse(given)?.href !== URL.parse(opened)?.href
