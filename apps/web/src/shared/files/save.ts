export interface NamedFile {
  content: Blob
  name: string
}

/** Gives the file to the browser, which puts it where this person keeps their downloads. */
export function save({ content, name }: NamedFile) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(content)
  link.download = name
  link.click()
  // Later: the browser may still be reading it.
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000)
}
