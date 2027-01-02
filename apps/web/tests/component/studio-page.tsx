import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { App } from '../../src/app/App'
import type { Locale } from '../../src/shared/i18n/locale'
import { cut, says, type Reply } from './lesson-page'

const line = (name: string) => ({
  text: `Line ${name}.`,
  note: `Note ${name}.`,
  reply: `Reply ${name}.`,
})
const turn = (number: number) => ({
  says: `The puppet says ${number}.`,
  lines: ['A', 'B', 'C'].map((letter) => line(`${number}${letter}`)),
})
export const scene = (id: string, title: string) => ({
  id,
  title,
  plays: `The puppet plays ${id}.`,
  goal: `Your goal: ${id}.`,
  turns: [turn(1), turn(2), turn(3)],
})
export const SCENES = [
  scene('library', 'Ask for a book'),
  scene('class', 'Say that you did not understand'),
  scene('game', 'Ask to join a game'),
]
const VIEW = { letters: 'usual', one_at_a_time: false }

/** Each list is played in order, and its last reply stays. */
export function open(
  replies: { scenes?: Reply[]; microphone?: Reply[]; line?: Reply[]; view?: Reply } = {},
  locale: Locale = 'en',
) {
  history.replaceState(null, '', '/studio')
  const queue = (list: Reply[]) => () => (list.length > 1 ? list.shift() : list[0]) ?? cut
  const next = {
    scenes: queue([...(replies.scenes ?? [says(SCENES)])]),
    microphone: queue([...(replies.microphone ?? [says({ allows: 'nothing' })])]),
    line: queue([...(replies.line ?? [cut])]),
  }
  const calls: { address: string; method: string; body: unknown }[] = []
  const fetch = vi.fn<typeof globalThis.fetch>(async (input, init) => {
    const address = input as string
    calls.push({ address, method: init?.method ?? 'GET', body: init?.body })
    if (address.startsWith('/api/v1/studio/scenes')) return next.scenes()()
    if (address === '/api/v1/microphone') return next.microphone()()
    if (address.startsWith('/api/v1/microphone/line')) return next.line()()
    if (address === '/api/v1/actions/view_get') return (replies.view ?? says(VIEW))()
    return Response.json({}, { status: 404 })
  })
  vi.stubGlobal('fetch', fetch)
  const { container } = render(<App locale={locale} />)
  return {
    calls,
    container,
    /** What was asked about a sound. */
    spoke: () => calls.filter(({ address }) => address.startsWith('/api/v1/microphone/line')),
  }
}

export const button = (name: string) => screen.findByRole('button', { name })
export const touch = async (name: string) => userEvent.click(await button(name))
export const score = () => screen.findByRole('region', { name: 'The conversation' })
/** What is written in each passage. */
export const passages = async () =>
  within(await score())
    .getAllByRole('listitem')
    .map((passage) => passage.textContent)

/** From the list of conversations to the end of the first one. */
export async function playAll(...lines: string[]) {
  await touch('Ask for a book')
  for (const [place, name] of lines.entries()) {
    await touch(`Line ${name}.`)
    await touch(place === lines.length - 1 ? 'To the end' : 'Go on')
  }
}
