import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { readProblem } from '../model/problem'
import type { SessionState } from '../model/useSession'

/** A link and a form, not a script: the browser itself goes to the sign-in service and back. */
export function Account({ state }: { state: SessionState }) {
  const { locale, texts } = useI18n()
  const { account } = texts
  const problem = readProblem(location.search)
  return (
    <>
      {problem && (
        <p className="problem" role="alert">
          {account.problems[problem]}
        </p>
      )}
      <Answer key={state} tone={state === 'unknown' ? 'wrong' : 'pen'}>
        {account[state]}
      </Answer>
      {state === 'signedOut' && (
        <a className="button" href={`/api/v1/auth/login?lang=${locale}`}>
          {account.signIn}
        </a>
      )}
      {state === 'signedIn' && (
        <form method="post" action={`/api/v1/auth/logout?lang=${locale}`}>
          <button type="submit">{account.signOut}</button>
        </form>
      )}
    </>
  )
}
