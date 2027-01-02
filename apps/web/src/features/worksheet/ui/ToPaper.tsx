import { useState } from 'react'

import type { Paper } from '../../../design/paper/paper'
import { save } from '../../../shared/files/save'
import { useI18n } from '../../../shared/i18n/I18n'
import { askPdf } from '../api/pdf'

interface Props {
  address: string
  paper: Paper
  /** What else the address of the file says. */
  also?: string
}

/** Two ways to paper. The first one needs nothing from the server, so it never leaves. */
export function ToPaper({ address, paper, also = '' }: Props) {
  const { locale, texts } = useI18n()
  const { worksheet } = texts
  const [state, setState] = useState<'ready' | 'making' | 'failed'>('ready')
  const download = async () => {
    if (state === 'making') return
    setState('making')
    const file = await askPdf(`${address}/pdf?locale=${locale}&paper=${paper}${also}`)
    if (file) save(file)
    setState(file ? 'ready' : 'failed')
  }
  return (
    <>
      <button type="button" onClick={() => window.print()}>
        {worksheet.print}
      </button>
      <button type="button" aria-disabled={state === 'making'} onClick={() => void download()}>
        {worksheet.pdf.download}
      </button>
      <p role="status">{state !== 'ready' && worksheet.pdf[state]}</p>
    </>
  )
}
