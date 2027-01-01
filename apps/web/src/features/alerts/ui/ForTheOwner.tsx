import { useI18n } from '../../../shared/i18n/I18n'

/** Nothing here says if an alert exists. Becoming the owner takes the computer, not this page. */
export function ForTheOwner({ account }: { account?: string }) {
  const { alerts } = useI18n().texts
  return (
    <div className="slip" role="status">
      <p>
        <strong>{alerts.forTheOwner}</strong>
      </p>
      {account ? (
        <details>
          <summary>{alerts.isMe}</summary>
          <p>{alerts.command}</p>
          <pre>
            <code>{`docker compose run --rm migrate python -m learniverse.entrypoints.owner ${account}`}</code>
          </pre>
        </details>
      ) : (
        <p>{alerts.signIn}</p>
      )}
    </div>
  )
}
