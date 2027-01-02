import { act, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import type { microphone } from './fake-microphone'
import { at, question, says } from './lesson-page'

export const yes = says({ allows: 'answering' })
export const only = says({ allows: 'trying' })
export const heard = (what: string) => says({ heard: what })
export const SAY = 'Hold and say your answer'
export const SAID = 'I have said it'
export const YES = 'Yes, this is my answer'
export const OPEN = 'The microphone is open. Say your answer.'
export const NEXT = says(at(2, 'independent_correct', question(4, 2)))

export const button = (name: string) => screen.findByRole('button', { name })
export const quiet = (time: number) => act(() => new Promise((done) => setTimeout(done, time)))
export const touch = async (name: string) => userEvent.click(await button(name))

/** One touch to begin, a voice, one touch to end. */
export async function speak(near: ReturnType<typeof microphone>, strength = 0.1) {
  await touch(SAY)
  await screen.findByText(OPEN)
  near.speak(strength)
  await quiet(250)
  await touch(SAID)
}
