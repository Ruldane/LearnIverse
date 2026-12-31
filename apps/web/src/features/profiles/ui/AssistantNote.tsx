import { useI18n } from '../../../shared/i18n/I18n'
import { address, CLIENT_ID } from '../api/assistant'
import type { useAssistant } from '../model/useAssistant'

type Props = ReturnType<typeof useAssistant> & { alias: string | undefined }

/** What the assistants of the adult can reach now, and how to connect one. */
export function AssistantNote({ choice, failed, change, alias }: Props) {
  const texts = useI18n().texts.profiles.assistant
  if (choice.step === 'checking') return null
  return (
    <>
      {failed && (
        <p className="problem" role="alert">
          {texts.failed}
        </p>
      )}
      <p className="note" role="status">
        {choice.step === 'unknown' ? (
          texts.unknown
        ) : choice.profileId === null ? (
          texts.nobody
        ) : (
          <>
            {texts.someone} <bdi className="pen">{alias}</bdi>
          </>
        )}
      </p>
      {choice.step === 'unknown' && (
        <button type="button" onClick={() => void change(null)}>
          {texts.close}
        </button>
      )}
      {choice.step === 'known' && choice.profileId !== null && (
        <>
          <dl className="note facts">
            <dt>{texts.address}</dt>
            <dd>{address()}</dd>
            <dt>{texts.client}</dt>
            <dd>{CLIENT_ID}</dd>
          </dl>
          <p className="note">{texts.detail}</p>
        </>
      )}
    </>
  )
}
