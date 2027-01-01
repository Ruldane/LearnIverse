import { useI18n } from '../../../shared/i18n/I18n'

const ACCEPTED = 'image/jpeg,image/png,application/pdf'

/** The place of a sheet. A telephone gives a JPEG when a JPEG is what is accepted. */
export function EmptyMat({ arrive }: { arrive: (files: File[]) => void }) {
  const { pages } = useI18n().texts
  const taken = (input: HTMLInputElement) => {
    const files = [...(input.files ?? [])]
    if (files.length) arrive(files)
  }
  return (
    <div className="place">
      <p className="place-name">{pages.empty}</p>
      <p>{pages.ways}</p>
      <p className="actions">
        <label className="button">
          {pages.choose}
          <input type="file" accept={ACCEPTED} multiple onChange={(event) => taken(event.target)} />
        </label>
        <label className="button camera">
          {pages.camera}
          <input
            type="file"
            accept="image/jpeg"
            capture="environment"
            onChange={(event) => taken(event.target)}
          />
        </label>
      </p>
      <p>{pages.accepts}</p>
    </div>
  )
}
