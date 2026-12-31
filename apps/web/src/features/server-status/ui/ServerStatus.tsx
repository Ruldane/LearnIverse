import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { useServerStatus } from '../model/useServerStatus'

export function ServerStatus() {
  const { state, checkAgain } = useServerStatus()
  const { server } = useI18n().texts
  return (
    <>
      <div role="status">
        <Answer key={state} tone={state === 'unreachable' ? 'wrong' : 'pen'}>
          {server[state]}
        </Answer>
        {state === 'unreachable' && <p className="note">{server.help}</p>}
      </div>
      <button type="button" onClick={checkAgain}>
        {server.retry}
      </button>
    </>
  )
}
