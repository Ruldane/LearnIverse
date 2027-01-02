import { screen } from '@testing-library/react'
import { expect } from 'vitest'

import { came, gives, late, open as openPage } from './given-addresses'
import { document as kept, folder, LEO, type Reply } from './pages-from-school'

export const open = async (replies: Record<string, Reply>, locale: 'en' | 'fr' = 'en') => {
  const opened = openPage(replies, locale)
  await screen.findByRole('region', { name: locale === 'en' ? 'Kept for Léo' : 'Gardé pour Léo' })
  return opened
}
export const words = (id: string, over: object = {}) => kept(id, { kind: 'text/plain', ...over })
export const on = (day: number) => {
  const said = `2027-01-0${day}T09:05:00Z`
  return { asked_at: said, opened_at: said }
}
export const holds = (text: string): Reply => {
  return () => new Response(text, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } })
}
export const items = async (count: number) => {
  await expect.poll(() => folder().queryAllByRole('listitem').length, late).toBe(count)
  return folder().getAllByRole('listitem') as [HTMLElement, ...HTMLElement[]]
}
export const LOOK = /^See if it has changed/
/** Two versions of one page: b came after a. */
export const TWO = {
  [`GET ${LEO}`]: gives([words('b'), words('a')]),
  [`GET ${LEO}/imports`]: gives([came('2', 'b', on(5)), came('1', 'a', on(2))]),
  [`GET ${LEO}/a/content`]: holds('The cake\n3/4 is left.\nThe end'),
  [`GET ${LEO}/b/content`]: holds('The cake\n3/5 is left.\nA new line\nThe end'),
}
