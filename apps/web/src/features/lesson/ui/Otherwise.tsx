import { useI18n } from '../../../shared/i18n/I18n'

interface Props {
  cut: boolean
  unsure: () => void
  help: () => void
}

/** What a child can do in the place of an answer, where the pieces are not a list of choices. */
export function Otherwise({ cut, unsure, help }: Props) {
  const { lesson, places } = useI18n().texts
  return (
    <div className="otherwise">
      <button type="button" onClick={unsure}>
        {lesson.unsure}
      </button>
      {!cut && (
        <div className="help-first">
          <button type="button" onClick={help}>
            {lesson.helpFirst}
          </button>
          <span>{lesson.helpFirstDetail}</span>
        </div>
      )}
      <p>{places.kept}</p>
    </div>
  )
}
