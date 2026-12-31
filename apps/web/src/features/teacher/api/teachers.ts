import { ask, has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

export interface Teacher {
  id: string
  name: string
  about: string
  opening: string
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

export async function chooseTeacher(teacher: string, signal: AbortSignal): Promise<boolean> {
  try {
    const response = await fetch('/api/v1/teacher', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ teacher }),
      signal,
    })
    return response.ok
  } catch {
    return false
  }
}

const isTeacher = (value: unknown): value is Teacher =>
  (['id', 'name', 'about', 'opening'] as const).every(
    (word) => has(value, word) && typeof value[word] === 'string',
  ) &&
  has(value, 'chosen') &&
  typeof value.chosen === 'boolean'
