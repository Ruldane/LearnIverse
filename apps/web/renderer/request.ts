const CHOICES = {
  page: ['worksheet', 'answers'],
  locale: ['en', 'fr'],
  paper: ['a4', 'letter'],
} as const

export interface PdfRequest {
  page: (typeof CHOICES.page)[number]
  locale: (typeof CHOICES.locale)[number]
  paper: (typeof CHOICES.paper)[number]
  document: object
}

const EXPECTED = [...Object.keys(CHOICES), 'document'].sort().join()

/** Null for anything else than the four expected fields: an address, for example, has no place here. */
export function readRequest(text: string): PdfRequest | null {
  let said: unknown
  try {
    said = JSON.parse(text)
  } catch {
    return null
  }
  if (typeof said !== 'object' || said === null) return null
  const fields = said as Record<string, unknown>
  const known = Object.entries(CHOICES).every(([name, values]) =>
    (values as readonly unknown[]).includes(fields[name]),
  )
  const whole = typeof fields.document === 'object' && fields.document !== null
  return known && whole && Object.keys(fields).sort().join() === EXPECTED
    ? (fields as unknown as PdfRequest)
    : null
}
