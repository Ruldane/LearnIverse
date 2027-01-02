import { has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

export type Told =
  | { kind: 'danger'; told: boolean }
  | { kind: 'answer'; text: string; sad: boolean }
  | { kind: 'no_answer'; sad: boolean }
  | { kind: 'not_a_child' }
  | { kind: 'lost' }

// The server gives itself three seconds to read, and three to tell somebody.
const TIMEOUT_MS = 10_000
const LOST: Told = { kind: 'lost' }

/** Sent once: nothing leaves again without the child. What is not understood is never an answer. */
export async function askQuestion(text: string, language: Locale): Promise<Told> {
  try {
    const response = await fetch('/api/v1/question', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ language, text }),
      cache: 'no-store',
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
    const body: unknown = await response.json()
    if (response.ok) return toldOf(body)
    return has(body, 'code') && body.code === 'no_active_profile' ? { kind: 'not_a_child' } : LOST
  } catch {
    return LOST
  }
}

function toldOf(body: unknown): Told {
  if (!has(body, 'kind')) return LOST
  // Help is shown even when the rest cannot be read, and nobody is promised.
  if (body.kind === 'danger')
    return { kind: 'danger', told: has(body, 'told') && body.told === true }
  if (!has(body, 'sad') || typeof body.sad !== 'boolean') return LOST
  if (body.kind === 'no_answer') return { kind: 'no_answer', sad: body.sad }
  return body.kind === 'answer' && has(body, 'text') && typeof body.text === 'string'
    ? { kind: 'answer', text: body.text, sad: body.sad }
    : LOST
}
