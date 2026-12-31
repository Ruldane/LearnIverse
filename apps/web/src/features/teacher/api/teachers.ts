import { ask, has } from '../../../shared/api/ask'
import { change } from '../../../shared/api/change'
import type { Locale } from '../../../shared/i18n/locale'

export interface Teacher {
  id: string
  name: string
  about: string
  opening: string
  /** Helps to compare two strips: never shown before them. */
  looking: string
  chosen: boolean
}

/** Null when there is no exact answer of the API: a list that is unknown must not look empty. */
export async function readTeachers(locale: Locale, signal: AbortSignal): Promise<Teacher[] | null> {
  const body = await ask('/api/v1/actions/teacher_list', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ locale }),
    signal,
  })
  if (!has(body, 'teachers') || !Array.isArray(body.teachers)) return null
  const teachers = body.teachers as unknown[]
  return teachers.length > 0 && teachers.every(isTeacher) ? teachers : null
}

export const chooseTeacher = (teacher: string, limit: () => AbortSignal): Promise<boolean> =>
  change('teacher_choose', { teacher }, limit)

const isTeacher = (value: unknown): value is Teacher =>
  (['id', 'name', 'about', 'opening', 'looking'] as const).every(
    (word) => has(value, word) && typeof value[word] === 'string',
  ) &&
  has(value, 'chosen') &&
  typeof value.chosen === 'boolean'
