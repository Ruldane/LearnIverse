import { useI18n } from '../../../shared/i18n/I18n'

/** How far one is, when one thing is shown at a time. */
export function Step({ step, steps }: { step: number; steps: number }) {
  const { view } = useI18n().texts
  return (
    <p className="step">
      {view.step.replace('{step}', String(step)).replace('{steps}', String(steps))}
    </p>
  )
}
