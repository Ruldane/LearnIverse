import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { App } from '../../src/app/App'

export type Last = 'independent_correct' | 'assisted_correct' | 'incorrect' | 'not_observed' | null

export const SESSION = '019b0000-0000-7000-8000-00000000000b'
export const question = (
  first: number,
  second: number,
  help = 'none',
  scene = 'strips',
  help_asked = false,
) => ({
  scene,
  first,
  second,
  statement: `Compare 1/${first} and 1/${second}.`,
  help,
  help_asked,
})
export const at = (
  turn: number,
  last: Last,
  asked: ReturnType<typeof question> | null,
  state?: string,
  explanation = 'none',
  presentation: object | null = null,
) => ({
  session_id: SESSION,
  lesson: 'unit_fractions',
  turn,
  state: state ?? 'asking',
  last,
  question: asked,
  explanation,
  presentation,
  again_on: null as string | null,
  found: 0,
})
export const FIRST = at(1, null, question(3, 6))

export type Reply = () => Response | Promise<Response>
export const says =
  (body: unknown, status = 200): Reply =>
  () =>
    Response.json(body, { status })
/** The three teachers, and the one that the child chose. */
export const chose = (chosen: string | null) =>
  says({
    teachers: ['Bo', 'Lina', 'Pico'].map((name) => ({
      id: name.toLowerCase(),
      name,
      about: `${name} is a thing.`,
      opening: `${name} says how to start.`,
      looking: `${name} says where to look.`,
      chosen: name === chosen,
    })),
  })
export const cut: Reply = () => Promise.reject(new TypeError('network'))

/** What our own voice gives. */
export const sound: Reply = () => new Response(new Blob(['RIFF'], { type: 'audio/wav' }))

const SPOKEN = '/api/v1/microphone/answer'

/** Each list is played in order, and its last reply stays. */
export function open(replies: {
  get?: Reply[]
  start?: Reply[]
  submit?: Reply[]
  help?: Reply[]
  explain?: Reply[]
  teachers?: Reply[]
  world?: Reply[]
  choose?: Reply[]
  view?: Reply[]
  keepView?: Reply[]
  trouble?: Reply[]
  speech?: Reply[]
  microphone?: Reply[]
  spoken?: Reply[]
  question?: Reply[]
  address?: string
  locale?: 'en' | 'fr'
}) {
  window.history.replaceState(null, '', replies.address ?? '/learn')
  const lists: Record<string, Reply[]> = {
    '/api/v1/actions/lesson_get': replies.get ?? [says({ session: FIRST })],
    '/api/v1/actions/lesson_start': replies.start ?? [],
    '/api/v1/actions/attempt_submit': replies.submit ?? [],
    '/api/v1/actions/hint_request': replies.help ?? [],
    '/api/v1/actions/explanation_submit': replies.explain ?? [],
    '/api/v1/actions/world_get': replies.world ?? [says({ world: null })],
    '/api/v1/actions/world_choose': replies.choose ?? [says({ world: 'mat' })],
    '/api/v1/actions/view_get': replies.view ?? [says({ letters: 'usual', one_at_a_time: false })],
    '/api/v1/actions/view_choose': replies.keepView ?? [],
    '/api/v1/actions/trouble_report': replies.trouble ?? [],
    '/api/v1/speech': replies.speech ?? [sound],
    [SPOKEN]: replies.spoken ?? [],
    '/api/v1/question': replies.question ?? [],
    '/api/v1/microphone': replies.microphone ?? [says({ allows: 'nothing' })],
    '/api/v1/actions/teacher_list': replies.teachers ?? [chose(null)],
  }
  const fetch = vi.fn<typeof globalThis.fetch>(async (address) => {
    const list = lists[(address as string).split('?')[0] ?? '']
    const reply = list && list.length > 1 ? list.shift() : list?.[0]
    return reply ? reply() : new Response('', { status: 500 })
  })
  vi.stubGlobal('fetch', fetch)
  const page = render(<App locale={replies.locale ?? 'en'} />)
  const sent = (action: string) =>
    fetch.mock.calls
      .filter(([address]) => address === `/api/v1/actions/${action}`)
      .map(([, init]) => JSON.parse(init?.body as string) as Record<string, unknown>)
  /** The questions that the child wrote. */
  const asked = () =>
    fetch.mock.calls
      .filter(([address]) => address === '/api/v1/question')
      .map(([, init]) => JSON.parse(init?.body as string) as unknown)
  /** What our own voice was asked to say, and the way to know if nobody waits for it any more. */
  const said = () =>
    fetch.mock.calls
      .filter(([address]) => address === '/api/v1/speech')
      .map(([, init]) => JSON.parse(init?.body as string) as { text: string; language: string })
  const dropped = () =>
    fetch.mock.calls
      .filter(([address]) => address === '/api/v1/speech')
      .map(([, init]) => init?.signal?.aborted)
  /** How many times the page asked if an adult still says yes. */
  const asks = () => fetch.mock.calls.filter(([address]) => address === '/api/v1/microphone').length
  /** The sounds that left the page, with the address that says what they can be. */
  const spoke = () =>
    fetch.mock.calls
      .filter(([address]) => (address as string).startsWith(SPOKEN))
      .map(([address, init]) => ({
        address: address as string,
        sound: init?.body as ArrayBuffer,
        dropped: () => init?.signal?.aborted,
      }))
  return { sent, asked, said, dropped, asks, spoke, page: page.container, leave: page.unmount }
}

export const choices = () => within(screen.getByRole('radiogroup'))
export const pick = async (name: RegExp) =>
  userEvent.click(await screen.findByRole('radio', { name }))
export const confirm = () =>
  userEvent.click(screen.getByRole('button', { name: 'This is my answer' }))
export const cuts = (page: HTMLElement) => page.querySelectorAll('.strip .taken').length
