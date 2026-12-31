// The server returns to the page with one of these words in the address.
const PROBLEMS = ['failed', 'unavailable', 'sign_out_incomplete'] as const

export type Problem = (typeof PROBLEMS)[number]

export function readProblem(search: string): Problem | undefined {
  const word = new URLSearchParams(search).get('sign_in')
  return PROBLEMS.find((problem) => problem === word)
}
