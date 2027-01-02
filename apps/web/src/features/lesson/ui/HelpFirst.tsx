import { useI18n } from '../../../shared/i18n/I18n'

/** Its price is written next to it, before the touch. */
export function HelpFirst({ help }: { help: () => void }) {
  const { lesson } = useI18n().texts
  return (
    <div className="help-first">
      <button type="button" onClick={help}>
        {lesson.helpFirst}
      </button>
      <span>{lesson.helpFirstDetail}</span>
    </div>
  )
}
