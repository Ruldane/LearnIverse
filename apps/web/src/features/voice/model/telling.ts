export type Speed = 'slow' | 'usual' | 'quick'

/** What a voice tells while it says one passage. */
export interface Telling {
  starts: () => void
  ends: () => void
  /** Nothing was heard, or not to the end. */
  fails: () => void
}
