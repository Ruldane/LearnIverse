import type { Question } from '../api/lesson'

/** Writes the numbers of this question in a sentence. */
export const withNumbers = (sentence: string, { first, second }: Question) =>
  sentence
    .replace('{bigger}', String(Math.max(first, second)))
    .replace('{smaller}', String(Math.min(first, second)))
