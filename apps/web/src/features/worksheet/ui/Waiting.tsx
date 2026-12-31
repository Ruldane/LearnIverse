import { useI18n } from '../../../shared/i18n/I18n'

/** No sheet yet, so nothing to print. */
export function Waiting({ problem }: { problem: false | { says: string; todo: string } }) {
  const { worksheet } = useI18n().texts
  return (
    <div className="slip" key={String(!problem)} role="status">
      <h1>{problem ? problem.says : worksheet.checking}</h1>
      {problem && <p>{problem.todo}</p>}
    </div>
  )
}
