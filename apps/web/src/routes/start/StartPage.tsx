import { Answer } from '../../design/sheet/Answer'
import { Exercise } from '../../design/sheet/Exercise'
import { Account, useSession } from '../../features/account/public'
import { FamilySpace } from '../../features/family-space/public'
import { ServerStatus } from '../../features/server-status/public'
import { useI18n } from '../../shared/i18n/I18n'
import { LanguageLinks } from '../../shared/i18n/LanguageLinks'

export function StartPage() {
  const { locale, texts } = useI18n()
  const session = useSession()
  const today = new Intl.DateTimeFormat(locale, { dateStyle: 'long' }).format(new Date())
  return (
    <div className="desk">
      <div className="sheet">
        <header>
          <p className="date">
            {texts.date} <span className="pen">{today}</span>
          </p>
          <LanguageLinks />
          <h1 className="ruled">
            <span>{texts.title}</span>
          </h1>
          <p className="intro">{texts.intro}</p>
        </header>
        <main>
          <Exercise number={1} question={texts.server.question}>
            <ServerStatus />
          </Exercise>
          <Exercise number={2} question={texts.account.question}>
            <Account state={session} />
          </Exercise>
          <Exercise number={3} question={texts.family.question}>
            {session === 'signedIn' ? (
              <FamilySpace />
            ) : (
              <Answer key={session} tone={session === 'unknown' ? 'wrong' : 'pen'}>
                {texts.family.session[session]}
              </Answer>
            )}
          </Exercise>
          <Exercise number={4} question={texts.today.question}>
            <Answer>{texts.today.answer}</Answer>
            <p className="note">{texts.today.detail}</p>
          </Exercise>
          <Exercise number={5} question={texts.next.question}>
            <ol className="blanks">
              {Object.entries(texts.next.steps).map(([key, step]) => (
                <li key={key}>
                  <span>{step}</span>
                  <span className="blank">{texts.next.empty}</span>
                </li>
              ))}
            </ol>
          </Exercise>
        </main>
      </div>
    </div>
  )
}
