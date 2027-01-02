import { ask, has } from '../../../shared/api/ask'

const REASONS = ['hurt', 'very_bad', 'something_else', 'written'] as const
export type Reason = (typeof REASONS)[number]

/** Null once the child, or the account of the adult, was erased. */
export interface Alert {
  id: string
  raisedAt: string
  reason: Reason
  alias: string | null
  account: string | null
  sent: boolean
  readAt: string | null
}

export type Book = { owner: true; alerts: Alert[] } | { owner: false; account: string }

/** Null when there is no exact answer: an alert that this page cannot read must not look like none. */
export async function readBook(signal: AbortSignal): Promise<Book | null> {
  const body = await ask('/api/v1/alerts', { signal, cache: 'no-store' })
  if (!has(body, 'owner') || !has(body, 'account') || !has(body, 'alerts')) return null
  if (body.owner !== true)
    return typeof body.account === 'string' ? { owner: false, account: body.account } : null
  if (!Array.isArray(body.alerts)) return null
  const alerts = body.alerts.map(alertOf).filter((alert) => alert !== null)
  return alerts.length === body.alerts.length ? { owner: true, alerts } : null
}

/** False unless the server says that it was made. */
export async function markRead(id: string, signal: AbortSignal): Promise<boolean> {
  try {
    return (await fetch(`/api/v1/alerts/${id}/read`, { method: 'POST', signal })).ok
  } catch {
    return false
  }
}

function alertOf(value: unknown): Alert | null {
  if (!has(value, 'id') || typeof value.id !== 'string') return null
  if (!has(value, 'raised_at') || typeof value.raised_at !== 'string') return null
  const reason = REASONS.find((known) => has(value, 'reason') && value.reason === known)
  if (!reason || !has(value, 'read_at')) return null
  return {
    id: value.id,
    raisedAt: value.raised_at,
    reason,
    alias: textOf(value, 'alias'),
    account: textOf(value, 'account'),
    sent: textOf(value, 'sent_at') !== null,
    readAt: textOf(value, 'read_at'),
  }
}

const textOf = (value: unknown, key: string) =>
  has(value, key) && typeof value[key] === 'string' ? value[key] : null
