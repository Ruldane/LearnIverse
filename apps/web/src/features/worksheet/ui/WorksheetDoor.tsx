import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'

/** On the start page. The key is offered to an adult only, and the server refuses it to a child anyway. */
export function WorksheetDoor({ reader }: { reader: 'adult' | 'learner' | 'nobody' }) {
  const { locale, texts } = useI18n()
  const { door } = texts.worksheet
  return (
    <>
      <Answer>{reader === 'learner' ? door.learner : door.adult}</Answer>
      <p className="note">{reader === 'learner' ? door.learnerDetail : door.adultDetail}</p>
      {reader !== 'nobody' && (
        <p className="actions">
          <a className="button" href={`/print?lang=${locale}`}>
            {door.open}
          </a>
          {reader === 'adult' && (
            <a className="button" href={`/print/answers?lang=${locale}`}>
              {door.openKey}
            </a>
          )}
        </p>
      )}
    </>
  )
}
