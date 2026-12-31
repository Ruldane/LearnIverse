import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { useTeachers } from '../model/useTeachers'
import { Drawing } from './Drawing'

/** For a child. The three teachers stay in place, so that changing is the same gesture as choosing. */
export function Teacher() {
  const { locale, texts } = useI18n()
  const { teacher } = texts
  const { teachers, failed, choose } = useTeachers(locale)
  if (!teachers) {
    const step = teachers === null ? 'unknown' : 'checking'
    return (
      <>
        <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
          {teacher[step]}
        </Answer>
        {step === 'unknown' && <p className="note">{teacher.again}</p>}
      </>
    )
  }
  const chosen = teachers.find((one) => one.chosen)
  return (
    <>
      <Answer key={chosen?.id}>
        {chosen ? teacher.chosen.replace('{name}', chosen.name) : teacher.choose}
      </Answer>
      <div className="teachers">
        {teachers.map(({ id, name, about }) => (
          <button
            key={id}
            type="button"
            className="teacher"
            aria-pressed={id === chosen?.id}
            onClick={() => void choose(id)}
          >
            <Drawing of={id} />
            <strong>{name}</strong>
            <span>{about}</span>
          </button>
        ))}
      </div>
      {/* Under the finger that chose, and right above the problem. */}
      <div role="status">
        {failed && <p className="problem">{teacher.failed}</p>}
        {chosen && <p className="statement">{chosen.opening}</p>}
      </div>
      <p className="note">{teacher.detail}</p>
    </>
  )
}
