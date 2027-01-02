import { Boat } from '../../../design/harbour/Boat'
import { useI18n } from '../../../shared/i18n/I18n'

/** The mark of progress at the harbour: what was found, and never what was not. */
export function OnBoard({ found, leaving = false }: { found: number; leaving?: boolean }) {
  const { harbour } = useI18n().texts
  return (
    <>
      <Boat parcels={found} leaving={leaving} />
      <span className="on-board">
        {found ? harbour.onBoard.replace('{found}', String(found)) : harbour.empty}
      </span>
    </>
  )
}
