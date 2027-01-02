import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { folder, open as openPage, WEB, type Reply } from './pages-from-school'

export const ADDRESS = 'https://school.example/new/paper.pdf'
export const at = '2027-01-02T09:05:00Z'
export const given = (id: string, over: object = {}) => ({
  id,
  address: ADDRESS,
  asked_at: at,
  state: 'queued',
  failure: null,
  document_id: null,
  opened_address: null,
  opened_at: null,
  ...over,
})
export const came = (id: string, of: string, over: object = {}) =>
  given(id, {
    state: 'completed',
    document_id: of,
    opened_address: ADDRESS,
    opened_at: at,
    ...over,
  })
export const failed = (id: string, failure: string) => given(id, { state: 'failed', failure })
export const gives =
  (body: unknown, status = 200): Reply =>
  () =>
    Response.json(body, { status })
export const gone: Reply = () => new Response(null, { status: 204 })

/** A family that is open, unless a test says otherwise. */
export const open = (replies: Record<string, Reply> = {}, locale: 'en' | 'fr' = 'en') =>
  openPage(
    {
      [`GET ${WEB}`]: gives({ opens: 'given', changes: [{ opens: 'given', by_me: true, at }] }),
      ...replies,
    },
    locale,
  )
export const write = async (address = ADDRESS) => {
  const field = await screen.findByLabelText(/^Address/)
  await userEvent.type(field, address)
  return field
}
export const bring = (name = 'Léo') =>
  userEvent.click(screen.getByRole('button', { name: `Bring it for ${name}` }))
export const label = () => within(screen.getByRole('region', { name: 'From the web' }))
export const way = async (name = 'Léo') => {
  await screen.findByRole('region', { name: `Kept for ${name}` })
  return within(await folder(name).findByRole('list', { name: 'On its way' }))
}
export const late = { timeout: 4_000 }
