import { useI18n } from '../../../shared/i18n/I18n'

/** Who receives the pages, in words. A name that is not known here is shown as it is. */
export function Recipient({ name }: { name: string }) {
  const { recipients } = useI18n().texts.permission
  return <>{Object.entries(recipients).find(([known]) => known === name)?.[1] ?? name}</>
}
