/** The places where the same lesson is done. The server keeps the one of each child, and judges without it. */
export const WORLDS = ['mat', 'harbour', 'workshop'] as const
export type World = (typeof WORLDS)[number]
